#!/usr/bin/env python3
"""Op-2 census, source tier (Hyggja#29; campaign/spikes/S1-S3-plan.md S3). stdlib only, no Lean, no network.

Reads every *.lean file of each source AT ITS PINNED COMMIT (git ls-tree + git cat-file, never the working tree,
never a copy) and records each source-written declaration. The counted universe (nugent, #29 Q3): source-written
`theorem` and `lemma` declarations, with all source-written declarations and the CTH-linked subset as their own
columns. Declarations a macro or attribute generates (`to_additive`, `simps`, `deriving`) are out of scope; the
attributes are counted so the gap is sized, not silent.

What the source tier can and cannot say (architect, #29 Q1/Q2):
  * `local_sorry`: the declaration's own body contains `sorry`, `admit` or `native_decide`. That is NOT
    sorry-freeness: a proof that uses a sorried lemma has no token of its own. `sorry_free` and `axioms` are
    "unknown" unless an audit taken AT THE SAME COMMIT supplies them (a stale audit is listed, never joined).
  * `source_text_sha` is a sha of the declaration's source text, NOT a statement identity: `variable`, `open`
    and namespace context change what a line means, so they are recorded beside it. S2 keys its leakage check
    on the elaborated type fingerprint (op 4), never on this sha. `type_fingerprint` is absent by design.

Inputs: --sources FILE (JSON, committed: each source's name, 40-hex commit, visibility, licence, optional
exclude prefixes), --checkout NAME=PATH (host paths stay on the command line, never in the repo), and optional
--audit NAME=FILE and --cth NAME=FILE.
Output (--out DIR, outside any git work tree unless --allow-out-in-repo): declarations.jsonl (statement text;
private sources' statements included, so never publish it), files.jsonl (per-file counts) and summary.json
(counts only, publishable).

The known-answer control (#29 Q4): --draw N --seed S lists N files drawn from the pinned file lists only, never
through the scanner, BEFORE the run. A seat other than the tool's author counts their theorem and lemma
declarations by hand; the run's files.jsonl must reproduce each count exactly.

    python3 scripts/census.py --sources S.json --checkout mathlib=/path --draw 20 --seed 7
    python3 scripts/census.py --sources S.json --checkout mathlib=/path --out /tmp/x

Exit: 0 done; 1 refused (a pin mismatch, a bad input); 2 usage or environment error.
"""
import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

DECL_KINDS = ("theorem", "lemma", "def", "abbrev", "instance", "structure", "class", "inductive", "axiom",
              "opaque", "example")
COUNTED = ("theorem", "lemma")
MODIFIERS = ("private", "protected", "noncomputable", "partial", "unsafe", "nonrec", "scoped", "local")
SORRY_TOKENS = ("sorry", "admit", "native_decide")
GENERATED_ATTRS = ("to_additive", "simps")
COMMANDS = set(DECL_KINDS) | {"namespace", "section", "end", "open", "variable", "universe", "mutual", "set_option",
                              "attribute", "import", "noncomputable", "export", "notation", "infix", "infixl",
                              "infixr", "prefix", "postfix", "macro", "macro_rules", "syntax", "elab", "deriving",
                              "omit", "include", "initialize", "builtin_initialize", "alias", "add_decl_doc"}
HEX40 = re.compile(r"^[0-9a-f]{40}$")
SOURCE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
IDENT_CHAR = re.compile(r"[\w'!?.·⁰-₟Α-ωᴀ-ᶿ]")
WORD = re.compile(r"[A-Za-z_À-￿][\w'!?.À-￿]*")


class Refuse(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- lexing

def mask(src):
    """Blank out comments (line and nested block, including doc comments), string and char literals, keeping
    every newline and every character offset, so positions in the masked text are positions in the source."""
    out = list(src)
    i, n = 0, len(src)

    def blank(a, b):
        for k in range(a, b):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        c = src[i]
        if src.startswith("--", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif src.startswith("/-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith("/-", j):
                    depth, j = depth + 1, j + 2
                elif src.startswith("-/", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            blank(i, j)
            i = j
        elif c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            blank(i, min(j + 1, n))
            i = j + 1
        elif c == "'" and (i == 0 or not IDENT_CHAR.match(src[i - 1])):
            m = re.match(r"'(\\.[^']*|[^'\\\n])'", src[i:])
            if m:
                blank(i, i + m.end())
                i += m.end()
            else:
                i += 1
        elif c == "«":  # «quoted identifier»: keep, but never let it hide a keyword
            j = src.find("»", i)
            i = n if j < 0 else j + 1
        else:
            i += 1
    return "".join(out)


def tokens(line):
    return WORD.findall(line)


def strip_attrs(text):
    """Remove leading `@[ ... ]` attribute blocks (bracket-balanced, may span lines). Return (attrs, rest)."""
    attrs, rest = [], text
    while True:
        s = rest.lstrip()
        if not s.startswith("@["):
            return attrs, rest
        depth, j = 0, 0
        for j, ch in enumerate(s):
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    break
        attrs.append(s[2:j])
        rest = s[j + 1:]


# ---------------------------------------------------------------- the scanner

def scan_file(src):
    """Return (declarations, generated_attribute_counts) for one Lean source file."""
    m = mask(src)
    lines = m.split("\n")
    raw_lines = src.split("\n")
    # command starts: a line whose first token (after attributes and modifiers) is a command keyword,
    # or that begins an attribute block
    starts = []
    for i, ln in enumerate(lines):
        s = ln.lstrip()
        if not s:
            continue
        if s.startswith("@[") or s.startswith("#"):
            starts.append(i)
            continue
        toks = tokens(s)
        if toks and (toks[0] in COMMANDS or toks[0] in MODIFIERS) and len(ln) - len(s) <= 2:
            starts.append(i)

    gen = {a: 0 for a in GENERATED_ATTRS + ("deriving",)}
    for ln in lines:
        for a in GENERATED_ATTRS:
            gen[a] += len(re.findall(r"(?<![\w.])" + a + r"(?![\w'])", ln))
        gen["deriving"] += len(re.findall(r"(?<![\w.])deriving(?![\w'])", ln))

    decls, scopes = [], [{"kind": "file", "name": "", "opens": [], "variables": []}]
    idx = 0
    while idx < len(starts):
        i = starts[idx]
        j = starts[idx + 1] if idx + 1 < len(starts) else len(lines)
        idx += 1
        block = "\n".join(lines[i:j])
        attrs, rest = strip_attrs(block)
        if attrs and not rest.strip():
            # an attribute block on its own line(s): it belongs to the next command
            if idx < len(starts):
                j2 = starts[idx + 1] if idx + 1 < len(starts) else len(lines)
                block = "\n".join(lines[i:j2])
                attrs, rest = strip_attrs(block)
                j = j2
                idx += 1
        toks = tokens(rest)
        if toks[:1] == ["open"] and "in" in toks[1:]:
            # `open X in <command>`: the open is local to that one command, so dispatch the command itself
            after_in = re.split(r"\bin\b", rest, maxsplit=1)
            rest = after_in[1] if len(after_in) == 2 else ""
            toks = tokens(rest)
        mods = []
        while toks and toks[0] in MODIFIERS:
            mods.append(toks.pop(0))
        if not toks:
            continue
        head = toks[0]
        if head == "namespace" and len(toks) > 1:
            scopes.append({"kind": "namespace", "name": toks[1], "opens": [], "variables": []})
        elif head == "section":
            scopes.append({"kind": "section", "name": toks[1] if len(toks) > 1 and toks[1] not in COMMANDS else "",
                           "opens": [], "variables": []})
        elif head == "mutual":
            scopes.append({"kind": "mutual", "name": "", "opens": [], "variables": []})
        elif head == "end":
            if len(scopes) > 1:
                scopes.pop()
        elif head == "open" and "in" not in toks[1:]:
            scopes[-1]["opens"].append(" ".join(rest.split()))
        elif head == "variable":
            scopes[-1]["variables"].append(" ".join(rest.split()))
        elif head in DECL_KINDS:
            decls.append(declaration(head, mods, attrs, rest, raw_lines, i, j, scopes, src_mask=lines))
    return decls, gen


def signature_end(text):
    """Index of the first `:=`, `where` or line-leading `|` at bracket depth 0 (linear scan)."""
    depth, at_line_start = 0, False
    for k, ch in enumerate(text):
        if ch == "\n":
            at_line_start = True
            continue
        if at_line_start and ch in " \t":
            continue
        if ch in "([{⦃⟨":
            depth += 1
        elif ch in ")]}⦄⟩":
            depth -= 1
        elif depth == 0:
            if text.startswith(":=", k):
                return k
            if ch == "|" and at_line_start:
                return k
            if text.startswith("where", k) and (k == 0 or not IDENT_CHAR.match(text[k - 1])) \
                    and (k + 5 == len(text) or not IDENT_CHAR.match(text[k + 5])):
                return k
        at_line_start = False
    return len(text)


def declaration(kind, mods, attrs, rest, raw_lines, i, j, scopes, src_mask):
    # name: the token after the keyword (absent for `example` and anonymous `instance`)
    km = re.search(r"(?<![\w.])" + kind + r"(?![\w'])", rest)
    after = rest[km.end():] if km else ""
    m = re.match(r"\s*([^\s:({\[⦃]+)", after)
    name = m.group(1) if m and kind != "example" else ""
    if name == "where":
        name = ""
    sig_text = after[m.end():] if name else after
    ns = ".".join(s["name"] for s in scopes if s["kind"] == "namespace" and s["name"])
    if name.startswith("_root_."):
        full = name[len("_root_."):]
    elif name:
        full = f"{ns}.{name}" if ns else name
    else:
        full = ""
    # statement: binders and type, after the name, up to `:=`, `where` or a line-leading `|` at depth 0
    k = signature_end(sig_text)
    statement = " ".join(sig_text[:k].split())
    body = sig_text[k:]
    btoks = set(tokens(body))
    return {
        "kind": kind, "name": full, "modifiers": mods,
        "attributes": [" ".join(a.split()) for a in attrs],
        "line": i + 1, "end_line": j,
        "statement_text": statement,
        "source_text_sha": sha256((statement + "\n").encode("utf-8")),
        "context": {
            "namespace": ".".join(s["name"] for s in scopes if s["kind"] == "namespace" and s["name"]),
            "opens": [o for s in scopes for o in s["opens"]],
            "variables": [v for s in scopes for v in s["variables"]],
        },
        "local_sorry": any(t in btoks for t in SORRY_TOKENS),
    }


# ---------------------------------------------------------------- sources

def git(path, *args, input=None):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, input=input)
    if r.returncode != 0:
        raise OSError(f"git -C {path} {' '.join(args)}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def lean_files_at(path, commit, exclude):
    out = git(path, "ls-tree", "-r", "-z", "--name-only", commit)
    files = sorted(p for p in out.decode("utf-8").split("\0")
                   if p.endswith(".lean") and not p.startswith(".lake/") and "/.lake/" not in p
                   and not any(p.startswith(e) for e in exclude))
    return files


def read_at(path, commit, files):
    """Stream each file's bytes at the commit through one `git cat-file --batch` (no checkout, no copy)."""
    proc = subprocess.Popen(["git", "-C", str(path), "cat-file", "--batch"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE)
    try:
        for f in files:
            proc.stdin.write(f"{commit}:{f}\n".encode("utf-8"))
            proc.stdin.flush()
            header = proc.stdout.readline().decode("utf-8").split()
            if len(header) != 3 or header[1] != "blob":
                raise OSError(f"{f}: not a blob at {commit}")
            data = proc.stdout.read(int(header[2]))
            proc.stdout.read(1)
            yield f, data
    finally:
        proc.stdin.close()
        proc.wait()


def load_sources(path):
    try:
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refuse(f"--sources: {e}")
    if not isinstance(cfg, dict) or set(cfg) != {"schema_version", "sources"} or cfg["schema_version"] != 1:
        raise Refuse("--sources: {schema_version: 1, sources: [...]}")
    names = set()
    for s in cfg["sources"]:
        if not isinstance(s, dict) or not set(s) <= {"name", "commit", "visibility", "licence", "exclude"}:
            raise Refuse(f"--sources: bad entry {s!r}")
        if not isinstance(s.get("name"), str) or not SOURCE_NAME.match(s["name"]) or s["name"] in names:
            raise Refuse(f"--sources: name must be a unique slug: {s.get('name')!r}")
        names.add(s["name"])
        if not isinstance(s.get("commit"), str) or not HEX40.match(s["commit"]):
            raise Refuse(f"--sources {s['name']}: commit must be a 40-hex sha (a pin, not a branch)")
        if s.get("visibility") not in ("public", "private"):
            raise Refuse(f"--sources {s['name']}: visibility public or private")
        if not isinstance(s.get("licence"), str) or not s["licence"].strip():
            raise Refuse(f"--sources {s['name']}: licence is required")
        ex = s.get("exclude", [])
        if not isinstance(ex, list) or not all(isinstance(e, str) and e for e in ex):
            raise Refuse(f"--sources {s['name']}: exclude is a list of path prefixes")
    return cfg["sources"]


def load_audit(path, commit):
    """Audit tier: {commit, declarations: {name: {sorry_free: bool, axioms: [..]}}}. Joined only at the same
    commit (architect, #29 Q1); otherwise returned as stale and never used."""
    a = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(a, dict) or not isinstance(a.get("declarations"), dict) or not isinstance(a.get("commit"), str):
        raise Refuse(f"--audit {path}: {{commit, declarations: {{name: {{sorry_free, axioms}}}}}}")
    if a["commit"] != commit:
        return None, {"file_sha256": sha256(Path(path).read_bytes()), "commit": a["commit"]}
    for k, v in a["declarations"].items():
        if not isinstance(v, dict) or not isinstance(v.get("sorry_free"), bool) or not isinstance(v.get("axioms"), list):
            raise Refuse(f"--audit {path}: {k}: {{sorry_free: bool, axioms: [...]}}")
    return a["declarations"], None


def pairs(values, flag):
    out = {}
    for v in values or []:
        if "=" not in v:
            raise Refuse(f"{flag} wants NAME=PATH, got {v!r}")
        k, p = v.split("=", 1)
        if k in out:
            raise Refuse(f"{flag}: {k} given twice")
        out[k] = p
    return out


def require_commit(s, path):
    try:
        git(path, "cat-file", "-e", f"{s['commit']}^{{commit}}")
    except OSError:
        raise Refuse(f"{s['name']}: pinned commit {s['commit']} is not in {path}")


def draw(sources, checkouts, n, seed):
    """The control's sample: n (source, path) pairs drawn uniformly from every pinned .lean file. Uses the
    pinned file lists only (git ls-tree), so the draw does not depend on the scanner."""
    universe = []
    for s in sources:
        path = checkouts[s["name"]]
        require_commit(s, path)
        universe += [(s["name"], f) for f in lean_files_at(path, s["commit"], s.get("exclude", []))]
    if n < 1 or n > len(universe):
        raise Refuse(f"--draw {n}: there are {len(universe)} pinned .lean files")
    picked = random.Random(seed).sample(universe, n)
    return [{"source": a, "path": b} for a, b in sorted(picked)]


def run(args):
    sources = load_sources(args.sources)
    checkouts = pairs(args.checkout, "--checkout")
    audits = pairs(args.audit, "--audit")
    cths = pairs(args.cth, "--cth")
    names = {s["name"] for s in sources}
    for flag, d in (("--checkout", checkouts), ("--audit", audits), ("--cth", cths)):
        unknown = sorted(set(d) - names)
        if unknown:
            raise Refuse(f"{flag}: not a source in --sources: {', '.join(unknown)}")
    missing = sorted(names - set(checkouts))
    if missing:
        raise Refuse(f"--checkout missing for: {', '.join(missing)}")
    if args.draw is not None:
        if args.seed is None:
            raise Refuse("--draw needs --seed (fixed in the pre-registration before the run)")
        return {"draw": draw(sources, checkouts, args.draw, args.seed), "seed": args.seed}
    if args.out is None:
        raise Refuse("--out is required for a run")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    inside = subprocess.run(["git", "-C", str(out), "rev-parse", "--is-inside-work-tree"], capture_output=True)
    if inside.returncode == 0 and inside.stdout.strip() == b"true" and not args.allow_out_in_repo:
        raise Refuse(f"--out {out} is inside a git work tree: declarations.jsonl carries private statements")

    summary = {"schema_version": 1, "tool_sha256": sha256(Path(__file__).read_bytes()),
               "sources_sha256": sha256(Path(args.sources).read_bytes()), "sources": {}, "stale_audits": {}}
    recs_path = out / "declarations.jsonl"
    h = hashlib.sha256()
    with recs_path.open("w", encoding="utf-8") as fh, (out / "files.jsonl").open("w", encoding="utf-8") as ff:
        for s in sources:
            path = checkouts[s["name"]]
            require_commit(s, path)
            audit, stale = (load_audit(audits[s["name"]], s["commit"]) if s["name"] in audits else (None, None))
            if stale:
                summary["stale_audits"][s["name"]] = stale
            cth = None
            if s["name"] in cths:
                cth = {ln.strip() for ln in Path(cths[s["name"]]).read_text(encoding="utf-8").splitlines()
                       if ln.strip() and not ln.startswith("#")}
            col = {"files": 0, "declarations": 0, "theorem_lemma": 0, "theorem_lemma_no_local_sorry": 0,
                   "theorem_lemma_cth_linked": None if cth is None else 0,
                   "audited_sorry_free": None if audit is None else 0,
                   "generated_attributes": {a: 0 for a in GENERATED_ATTRS + ("deriving",)},
                   "undecodable_files": 0}
            files = lean_files_at(path, s["commit"], s.get("exclude", []))
            for f, data in read_at(path, s["commit"], files):
                col["files"] += 1
                try:
                    src = data.decode("utf-8")
                except UnicodeDecodeError:
                    col["undecodable_files"] += 1
                    continue
                decls, gen = scan_file(src)
                ff.write(json.dumps({"source": s["name"], "path": f, "declarations": len(decls),
                                     "theorem_lemma": sum(d["kind"] in COUNTED for d in decls)},
                                    sort_keys=True) + "\n")
                for a, n in gen.items():
                    col["generated_attributes"][a] += n
                for d in decls:
                    counted = d["kind"] in COUNTED
                    col["declarations"] += 1
                    a = audit.get(d["name"]) if audit is not None and d["name"] else None
                    rec = {"source": s["name"], "visibility": s["visibility"], "licence": s["licence"],
                           "commit": s["commit"], "path": f, **d,
                           "cth_linked": "unknown" if cth is None else d["name"] in cth,
                           "sorry_free": a["sorry_free"] if a else "unknown",
                           "axioms": sorted(a["axioms"]) if a else "unknown"}
                    if counted:
                        col["theorem_lemma"] += 1
                        col["theorem_lemma_no_local_sorry"] += not d["local_sorry"]
                        if cth is not None:
                            col["theorem_lemma_cth_linked"] += rec["cth_linked"]
                        if a is not None:
                            col["audited_sorry_free"] += bool(a["sorry_free"])
                    line = json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n"
                    fh.write(line)
                    h.update(line.encode("utf-8"))
            summary["sources"][s["name"]] = {"commit": s["commit"], "visibility": s["visibility"],
                                             "licence": s["licence"], **col}
    summary["declarations_sha256"] = h.hexdigest()
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sources", required=True)
    ap.add_argument("--checkout", action="append", help="NAME=PATH (a git checkout holding the pinned commit)")
    ap.add_argument("--audit", action="append", help="NAME=FILE (audit tier, joined only at the same commit)")
    ap.add_argument("--cth", action="append", help="NAME=FILE (CTH-linked declaration names, one per line)")
    ap.add_argument("--out")
    ap.add_argument("--draw", type=int, help="list N files for the hand-counted control, then stop")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--allow-out-in-repo", action="store_true")
    a = ap.parse_args(argv)
    try:
        s = run(a)
    except Refuse as e:
        print(f"census: REFUSED: {e}")
        return 1
    except (OSError, ValueError) as e:
        print(f"census: ERROR: {e}", file=sys.stderr)
        return 2
    if "draw" in s:
        print(json.dumps(s, indent=2))
        return 0
    for name, c in s["sources"].items():
        print(f"{name}: files {c['files']}, declarations {c['declarations']}, theorem/lemma {c['theorem_lemma']}, "
              f"no local sorry {c['theorem_lemma_no_local_sorry']}, cth-linked {c['theorem_lemma_cth_linked']}")
    print(f"census: declarations_sha256 {s['declarations_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

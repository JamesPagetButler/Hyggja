#!/usr/bin/env python3
"""Op-2 census, source tier (Hyggja#29; campaign/spikes/S1-S3-plan.md S3). stdlib only, no Lean, no network.

Reads every *.lean file of each source AT ITS PINNED COMMIT (git ls-tree + git cat-file by blob sha: never the
working tree, never a copy) and records each source-written declaration. The counted universe (nugent, #29 Q3):
source-written `theorem` and `lemma` declarations, with all source-written declarations and the CTH-linked subset
as their own columns. Declarations a macro or attribute generates (`to_additive`, `simps`, `deriving`) are out of
scope; the attributes are counted so the gap is sized, not silent.

How a command is found (Gemini T3 B2 on #36). A command starts at column 0, or at the column of the declarations
inside a `mutual` block; a line indented deeper (a tactic, a `where` field, a macro quotation) never starts one.
Before the keyword the scanner strips, in any order, `@[...]` attributes, modifiers and `open ... in` /
`set_option ... in` prefixes. Any other column-0 word ends the previous declaration.

What the source tier can and cannot say (architect, #29 Q1/Q2):
  * `local_sorry`: the declaration's own text contains `sorry`, `admit` or `native_decide` as a token. That is NOT
    sorry-freeness: a proof that uses a sorried lemma has no token of its own. `sorry_free` and `axioms` are
    "unknown" unless an audit taken AT THE SAME COMMIT supplies them (a stale audit is listed, never joined).
  * `source_text_sha` is a sha of the statement's source text (comments removed, strings kept), NOT a statement
    identity: `variable`, `open` and namespace context change what a line means, so they are recorded beside it.
    S2 keys its leakage check on the elaborated type fingerprint (op 4), never on this sha.

Inputs: --sources FILE (JSON, committed: each source's name, 40-hex commit, visibility, licence, optional
exclude prefixes), --checkout NAME=PATH (host paths stay on the command line, never in the repo), and optional
--audit NAME=FILE and --cth NAME=FILE. Everything is validated before anything is written.
Output (--out DIR, never inside a git repository unless --allow-out-in-repo): declarations.jsonl (statement text;
private sources' statements included, so never publish it; each record cites its context by context_sha),
contexts.jsonl (each distinct namespace/open/variable/universe context once), files.jsonl (per-file counts) and
summary.json (counts only, publishable). All are written to temporaries and renamed at the end, summary last.

Known limits: a theorem whose same-line `| … =>` arms are followed by a later depth-0 `:=` (e.g. `by obtain ⟨⟩ := …`)
gets the arms in its statement; and a char literal inside an interpolated string (`s!"{repr '"'}"`) desynchronises the masker for the rest
of that file. It appears in meta code only; the hand-counted control is what would show it.

The known-answer control (#29 Q4): --draw N --seed S lists N files drawn from the pinned file lists only, never
through the scanner, BEFORE the run. A seat other than the tool's author counts their theorem and lemma
declarations by hand; the run's files.jsonl must reproduce each count exactly.

    python3 scripts/census.py --sources S.json --checkout mathlib=/path --draw 20 --seed 7
    python3 scripts/census.py --sources S.json --checkout mathlib=/path --out /tmp/x

Exit: 0 done; 1 refused (a pin mismatch, a bad input); 2 environment error.
"""
import argparse
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

DECL_KINDS = ("theorem", "lemma", "def", "abbrev", "instance", "structure", "class", "inductive", "axiom",
              "opaque", "example")
COUNTED = ("theorem", "lemma")
MODIFIERS = ("private", "protected", "noncomputable", "partial", "unsafe", "nonrec", "scoped", "local")
SORRY = re.compile(r"(?<![\w.'])(?:sorry|admit|native_decide)(?![\w'])")   # a token, never part of a name
GENERATED = {"to_additive": re.compile(r"(?<![\w.])to_additive(?![\w'])"),
             "simps": re.compile(r"(?<![\w.])simps(?![\w'])"),
             "deriving": re.compile(r"(?<![\w.])deriving(?![\w'])")}
HEX40 = re.compile(r"\A[0-9a-f]{40}\Z")
SOURCE_NAME = re.compile(r"\A[a-z0-9][a-z0-9-]*\Z")
IDENT_START = re.compile(r"[^\W\d]")                       # a letter or _ (Unicode letters included)
IDENT_CHAR = re.compile(r"[\w'!?]")
WORD_AT = re.compile(r"[^\W\d][\w'!?]*")                   # one identifier segment; `.` separates segments
NAME_AT = re.compile(r"(?:«[^»\n]*»|[^\W\d][\w'!?]*)(?:\.(?:«[^»\n]*»|[^\W\d][\w'!?]*))*")
PREFIX_KW = ("open", "set_option", "variable", "omit", "include", "universe")  # `KW … in` scopes ONE command (M2)
CONTINUATIONS = ("termination_by", "decreasing_by", "where")
NEXT_COMMAND = set(DECL_KINDS) | set(MODIFIERS) | set(PREFIX_KW) | {"class"}   # column-0 parts of the previous declaration (M1)
RAW_OPEN = re.compile(r'r(#*)"')
CHAR_LIT = re.compile(r"'(\\.[^']*|[^'\\\n])'")
UNIV_PARAMS = re.compile(r"\.\{[^}\n]*\}")
GIT_ENV = {"GIT_NO_REPLACE_OBJECTS": "1"}                       # a replace ref never changes what the pin holds
GIT_FILE_MODES = ("100644", "100755")


class Refuse(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- lexing

def mask(src, strings=True):
    """Blank out comments (line and nested block, including doc comments) and, if `strings`, string, raw-string and
    char literals. Every newline and every character offset is kept, so offsets in the result are source offsets."""
    out = list(src)
    i, n = 0, len(src)

    def blank(a, b, keep=False):
        if keep:
            return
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
        elif c == "r" and (i == 0 or not IDENT_CHAR.match(src[i - 1])) and RAW_OPEN.match(src, i):
            hashes = RAW_OPEN.match(src, i).group(1)                        # raw string: no escapes (Gemini B3)
            close = '"' + hashes
            j = src.find(close, i + 2 + len(hashes))
            j = n if j < 0 else j + len(close)
            blank(i, j, keep=not strings)
            i = j
        elif c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            blank(i, min(j + 1, n), keep=not strings)
            i = j + 1
        elif c == "'" and (i == 0 or not IDENT_CHAR.match(src[i - 1])):
            m = CHAR_LIT.match(src, i)
            if m:
                blank(i, m.end(), keep=not strings)
                i = m.end()
            else:
                i += 1
        elif c == "«":                                                 # «quoted identifier»: one token
            j = src.find("»", i)
            i = n if j < 0 else j + 1
        else:
            i += 1
    return "".join(out)


def skip_ws(text, k, end):
    while k < end and text[k] in " \t\r\n":
        k += 1
    return k


def match_bracket(text, k, end):
    """`text[k]` is `[` (of `@[`): return the offset just after its matching `]`, or `end`."""
    depth = 0
    while k < end:
        if text[k] == "[":
            depth += 1
        elif text[k] == "]":
            depth -= 1
            if depth == 0:
                return k + 1
        k += 1
    return end


def word_at(text, k):
    m = WORD_AT.match(text, k)
    return (m.group(0), m.end()) if m else ("", k)


# ---------------------------------------------------------------- the scanner

def command_starts(masked, raw):
    """Offsets of command starts: column 0, or the declaration column inside a `mutual` block (B2)."""
    starts, off, in_mutual, mutual_col = [], 0, False, None
    for ln, rl in zip(masked.split("\n"), raw.split("\n")):
        s = ln.lstrip(" \t")
        if s:
            col = len(ln) - len(s)
            raw_col = len(rl) - len(rl.lstrip(" \t"))
            starts_word = IDENT_START.match(s[0]) is not None or s.startswith(("@[", "#"))
            first = WORD_AT.match(s)
            continuation = first is not None and first.group(0) in CONTINUATIONS
            if raw_col == 0 and starts_word and not continuation:   # a column-0 command (a comment may precede it)
                starts.append(off + col)
                w = WORD_AT.match(s)
                if w and w.group(0) == "mutual":
                    in_mutual, mutual_col = True, None
                elif w and w.group(0) == "end" and in_mutual:
                    in_mutual = False
            elif in_mutual and raw_col > 0 and starts_word:
                w = WORD_AT.match(s)
                decl_like = s.startswith("@[") or (w is not None and (w.group(0) in DECL_KINDS or w.group(0) in MODIFIERS))
                if mutual_col is None and decl_like:
                    mutual_col = raw_col                 # set by a declaration, never by a tactic line
                if decl_like and raw_col == mutual_col:
                    starts.append(off + col)
        off += len(ln) + 1
    return starts


def prefix_in(masked, k, end):
    """`KW … in` as a prefix: KW is a PREFIX_KW and the `in` is at bracket depth 0 AND is the command's last token,
    i.e. followed only by whitespace to the end of the block, or by the next command on the same line (architect
    m1 on #36: `variable (h : ∀ᶠ j in F, P j)` has an `in` that is NOT a prefix). Return (KW, offset after in)."""
    kw, i = word_at(masked, k)
    if kw not in PREFIX_KW:
        return None
    depth = 0
    while i < end:
        ch = masked[i]
        if ch in "([{⦃⟨":
            depth += 1
        elif ch in ")]}⦄⟩":
            depth -= 1
        elif depth == 0 and IDENT_START.match(ch) and not IDENT_CHAR.match(masked[i - 1]):
            w, j = word_at(masked, i)
            if w == "in":
                nxt = skip_ws(masked, j, end)
                if nxt >= end or masked.startswith("@[", nxt) or word_at(masked, nxt)[0] in NEXT_COMMAND:
                    return kw, j
            i = j
            continue
        i += 1
    return None


def parse_prefixes(masked, k, end):
    """Strip, in any order, attributes, modifiers and `open/set_option/variable/omit/include/universe ... in`, each
    scoped to the one command that follows. Return (k, attrs, mods, local) where local maps opens, variables and
    universes to the prefixes that apply to that command only."""
    attrs, mods, opens = [], [], {"opens": [], "variables": [], "universes": []}
    while True:
        k = skip_ws(masked, k, end)
        if masked.startswith("@[", k):
            j = match_bracket(masked, k + 1, end)
            attrs.append(" ".join(masked[k + 2:j - 1].split()))
            k = j
            continue
        m = prefix_in(masked, k, end)
        if m:
            kw, j = m
            text = " ".join(masked[k:j].split())
            if kw == "open":
                opens["opens"].append(text)
            elif kw in ("variable", "omit", "include"):
                opens["variables"].append(text)
            elif kw == "universe":
                opens["universes"].append(text)
            k = j
            continue
        w, j = word_at(masked, k)
        if w in MODIFIERS:
            mods.append(w)
            k = j
            continue
        return k, attrs, mods, opens


def signature_end(text, k, end):
    """Offset of the first `:=`, `where`, line-leading `|`, or same-line `| … =>` at bracket depth 0, skipping the
    `:=` of a `let`/`have` inside the type (Gemini M3)."""
    depth, at_line_start, pending, bar = 0, False, 0, None
    i = k
    while i < end:
        ch = text[i]
        if ch == "\n":
            at_line_start = True
            i += 1
            continue
        if at_line_start and ch in " \t":
            i += 1
            continue
        if ch in "([{⦃⟨":
            depth += 1
        elif ch in ")]}⦄⟩":
            depth -= 1
        elif depth == 0:
            if IDENT_START.match(ch) and (i == k or not IDENT_CHAR.match(text[i - 1])):
                w, j = word_at(text, i)
                if w in ("let", "have"):
                    pending += 1
                elif w == "where":
                    return i
                at_line_start = False
                i = j
                continue
            if text.startswith(":=", i):
                if pending:
                    pending -= 1
                    i += 2
                    continue
                return i
            if ch == "|":
                if at_line_start:
                    return i
                line_end = text.find("\n", i, end)
                if bar is None and "=>" in text[i:end if line_end < 0 else line_end]:
                    bar = i      # a same-line `| … =>` ends the signature only if no `:=` follows (M3: |f| =>)
        at_line_start = False
        i += 1
    return end if bar is None else bar


def new_scope(kind, name):
    return {"kind": kind, "name": name, "opens": [], "variables": [], "universes": []}


def scan_file(src):
    """Return (declarations, generated_attribute_counts) for one Lean source file."""
    if src.startswith("\ufeff"):
        src = src[1:]                                                       # a BOM never hides line 1 (B1)
    masked = mask(src)
    cmask = mask(src, strings=False)                                        # statement text keeps strings (M1)
    gen = {a: len(rx.findall(masked)) for a, rx in GENERATED.items()}
    starts = command_starts(masked, src) + [len(masked)]
    scopes = [new_scope("file", "")]
    decls, idx = [], 0
    line_no, line_at = 1, 0                     # a running line count: never re-count from 0 (architect m3)
    while idx < len(starts) - 1:
        a, b = starts[idx], starts[idx + 1]
        idx += 1
        line_no += masked.count("\n", line_at, a)
        line_at = a
        k, attrs, mods, local = parse_prefixes(masked, a, b)
        while k >= b and idx < len(starts) - 1:                             # prefixes alone: join the next command
            b = starts[idx + 1]
            idx += 1
            k2, attrs2, mods2, local2 = parse_prefixes(masked, k if k < b else a, b)
            k, attrs, mods = k2, attrs + attrs2, mods + mods2
            local = {key: local[key] + local2[key] for key in local}
        head, j = word_at(masked, k)
        line = line_no
        if head == "namespace":
            nm = NAME_AT.match(masked, skip_ws(masked, j, b))
            for part in (nm.group(0).split(".") if nm else []):
                scopes.append(new_scope("namespace", part))
        elif head == "section":
            nm = NAME_AT.match(masked, skip_ws(masked, j, b))
            parts = nm.group(0).split(".") if nm and masked.count("\n", j, nm.start()) == 0 else [""]
            for part in parts:
                scopes.append(new_scope("section", part))
        elif head == "mutual":
            scopes.append(new_scope("mutual", ""))
        elif head == "end":
            nm = NAME_AT.match(masked, skip_ws(masked, j, b))
            n_pop = len(nm.group(0).split(".")) if nm and masked.count("\n", j, nm.start()) == 0 else 1
            for _ in range(n_pop):
                if len(scopes) > 1:
                    scopes.pop()
        elif head == "open":
            scopes[-1]["opens"].append(" ".join(masked[k:b].split()))
        elif head in ("variable", "include", "omit"):   # in order, so op 4 can replay them (architect A on #36)
            scopes[-1]["variables"].append(" ".join(masked[k:b].split()))
        elif head == "universe":
            scopes[-1]["universes"].append(" ".join(masked[k:b].split()))   # minor 4: needed to elaborate
        elif head == "class" and word_at(masked, skip_ws(masked, j, b))[0] == "inductive":
            j2 = word_at(masked, skip_ws(masked, j, b))[1]
            decls.append(declaration("class inductive", j2, b, masked, cmask, line, attrs, mods, local, scopes, a))
        elif head in DECL_KINDS:
            decls.append(declaration(head, j, b, masked, cmask, line, attrs, mods, local, scopes, a))
    return decls, gen


def declaration(kind, k, end, masked, cmask, line, attrs, mods, local, scopes, block_start):
    name, start = "", skip_ws(masked, k, end)
    if kind == "instance" and masked.startswith("(", start):                # instance (priority := …) name : …
        depth, j = 0, start
        while j < end:
            depth += masked[j] == "("
            depth -= masked[j] == ")"
            j += 1
            if depth == 0:
                break
        start = skip_ws(masked, j, end)
    if kind != "example":
        nm = NAME_AT.match(masked, start)
        if nm and nm.group(0) != "where":
            name = nm.group(0)
            start = nm.end()
            u = UNIV_PARAMS.match(masked, start, end)                        # universe params: foo.{u} (M2)
            if u:
                start = u.end()
    ns = ".".join(s["name"] for s in scopes if s["kind"] == "namespace" and s["name"])
    if name.startswith("_root_."):
        full = name[len("_root_."):]
    elif name:
        full = f"{ns}.{name}" if ns else name
    else:
        full = ""
    e = signature_end(masked, start, end)
    statement = " ".join(cmask[start:e].split())
    return {
        "kind": kind, "name": full, "modifiers": mods, "attributes": attrs,
        "line": line, "end_line": line - 1 + masked.count("\n", block_start, end),
        "statement_text": statement,
        "source_text_sha": sha256((statement + "\n").encode("utf-8")),
        "context": {
            "namespace": ns,
            "opens": [o for s in scopes for o in s["opens"]] + local["opens"],
            "variables": [v for s in scopes for v in s["variables"]] + local["variables"],
            "universes": [u for s in scopes for u in s["universes"]] + local["universes"],
        },
        "local_sorry": SORRY.search(masked, k, end) is not None,
    }


# ---------------------------------------------------------------- sources

def _no_dup_pairs(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError(f"duplicate key {k!r}")
        seen[k] = v
    return seen


def _no_constants(name):
    raise ValueError(f"non-standard JSON constant {name}")


def git_env():
    return {**os.environ, **GIT_ENV}


def git(path, *args):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, env=git_env())
    if r.returncode != 0:
        raise OSError(f"git -C {path} {' '.join(args)}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def lean_files_at(path, commit, exclude):
    """(path, blob sha) for every plain .lean file at the commit (M4: no symlink, no gitlink, no .lake)."""
    out = git(path, "ls-tree", "-r", "-z", commit)
    files = []
    for entry in out.decode("utf-8").split("\0"):
        if not entry:
            continue
        meta, p = entry.split("\t", 1)
        mode, typ, blob = meta.split(" ")
        if not p.endswith(".lean") or p.startswith(".lake/") or "/.lake/" in p or any(p.startswith(e) for e in exclude):
            continue
        if mode not in GIT_FILE_MODES or typ != "blob":
            continue                                                         # a symlink or submodule is not a file
        files.append((p, blob))
    return sorted(files)


def read_at(path, files):
    """Stream each blob through one `git cat-file --batch`, by sha; sizes and the exit code are checked (M4)."""
    proc = subprocess.Popen(["git", "-C", str(path), "cat-file", "--batch"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, env=git_env())
    ok = False
    try:
        for p, blob in files:
            proc.stdin.write(f"{blob}\n".encode("ascii"))
            proc.stdin.flush()
            header = proc.stdout.readline().decode("ascii").split()
            if len(header) != 3 or header[1] != "blob" or header[0] != blob:
                raise OSError(f"{p}: cat-file answered {header!r}")
            size = int(header[2])
            data = proc.stdout.read(size)
            if len(data) != size or proc.stdout.read(1) != b"\n":
                raise OSError(f"{p}: cat-file stream truncated")
            yield p, data
        ok = True
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        rc = proc.wait()
        if ok and rc != 0:
            raise OSError(f"git cat-file exited {rc}")


def load_json_file(path, flag):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_dup_pairs,
                          parse_constant=_no_constants)   # M4: a second "visibility" never wins silently
    except (OSError, ValueError, UnicodeDecodeError) as e:
        raise Refuse(f"{flag} {path}: {e}")


def load_sources(path):
    cfg = load_json_file(path, "--sources")
    if (not isinstance(cfg, dict) or set(cfg) != {"schema_version", "sources"}
            or type(cfg["schema_version"]) is not int or cfg["schema_version"] != 1
            or not isinstance(cfg["sources"], list) or not cfg["sources"]):
        raise Refuse("--sources: {schema_version: 1, sources: [a non-empty list]}")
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
    """Audit tier: {commit, declarations: {name: {sorry_free: bool, axioms: [str]}}}. Joined only at the same
    commit (architect, #29 Q1); otherwise returned as stale and never used."""
    a = load_json_file(path, "--audit")
    if not isinstance(a, dict) or not isinstance(a.get("declarations"), dict) or not isinstance(a.get("commit"), str):
        raise Refuse(f"--audit {path}: {{commit, declarations: {{name: {{sorry_free, axioms}}}}}}")
    for k, v in a["declarations"].items():
        if (not isinstance(v, dict) or not isinstance(v.get("sorry_free"), bool) or not isinstance(v.get("axioms"), list)
                or not all(isinstance(x, str) for x in v["axioms"])):
            raise Refuse(f"--audit {path}: {k}: {{sorry_free: bool, axioms: [str]}}")
    if a["commit"] != commit:
        return None, {"file_sha256": sha256(Path(path).read_bytes()), "commit": a["commit"]}
    return a["declarations"], None


def load_cth(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise Refuse(f"--cth {path}: {e}")
    return {ln.strip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")}


def pairs(values, flag):
    out = {}
    for v in values or []:
        k, sep, p = v.partition("=")
        if not sep or not k or not p:
            raise Refuse(f"{flag} wants NAME=PATH, got {v!r}")
        if k in out:
            raise Refuse(f"{flag}: {k} given twice")
        out[k] = p
    return out


def require_commit(s, path):
    """The pin must name a commit object (not a tree, a blob, or a tag that peels to one; Gemini m3)."""
    try:
        typ = git(path, "cat-file", "-t", s["commit"]).strip()
    except OSError:
        raise Refuse(f"{s['name']}: pinned commit {s['commit']} is not in {path}")
    if typ != b"commit":
        raise Refuse(f"{s['name']}: {s['commit']} is a {typ.decode()}, not a commit")


def out_guard(out, allow):
    """Refuse an --out inside any git repository (work tree, .git dir or bare repo), and fail closed when git
    cannot say (B4). Checked before anything is created."""
    if allow:
        return
    p = Path(out).resolve()
    anc = p
    while not anc.exists():
        anc = anc.parent
    for q in [anc, *anc.parents]:
        if q.name == ".git" or (q / ".git").exists() or (q / "HEAD").is_file() and (q / "objects").is_dir():
            raise Refuse(f"--out {out} is inside a git repository: declarations.jsonl carries private statements")
    r = subprocess.run(["git", "-C", str(anc), "rev-parse", "--git-dir"], capture_output=True)
    if r.returncode == 0:
        raise Refuse(f"--out {out} is inside a git repository: declarations.jsonl carries private statements")
    if b"not a git repository" not in r.stderr.lower():
        raise Refuse(f"--out {out}: git could not say whether it is inside a repository (fail closed)")


def draw(sources, checkouts, n, seed):
    """The control's sample: n (source, path) pairs drawn uniformly from every pinned .lean file. Uses the pinned
    file lists only (git ls-tree), so the draw does not depend on the scanner, nor on the order of --sources."""
    universe = []
    for s in sources:
        path = checkouts[s["name"]]
        require_commit(s, path)
        universe += [(s["name"], f) for f, _ in lean_files_at(path, s["commit"], s.get("exclude", []))]
    universe.sort()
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
    # minor 3: one repository listed twice (same commit, or same checkout) would be counted twice, possibly with
    # two visibilities
    commits = [s["commit"] for s in sources]
    paths = [str(Path(checkouts[s["name"]]).resolve()) for s in sources]
    if len(set(commits)) != len(commits) or len(set(paths)) != len(paths):
        raise Refuse("--sources/--checkout: a repository is listed twice (same commit or same checkout)")
    if args.draw is not None:
        if args.seed is None:
            raise Refuse("--draw needs --seed (fixed in the pre-registration before the run)")
        return {"draw": draw(sources, checkouts, args.draw, args.seed), "seed": args.seed}
    if args.out is None:
        raise Refuse("--out is required for a run")

    # validate every input before anything is written (Gemini M5)
    prepared = []
    stale_audits = {}
    for s in sources:
        path = checkouts[s["name"]]
        require_commit(s, path)
        audit, stale = (load_audit(audits[s["name"]], s["commit"]) if s["name"] in audits else (None, None))
        if stale:
            stale_audits[s["name"]] = stale
        cth = load_cth(cths[s["name"]]) if s["name"] in cths else None
        prepared.append((s, path, audit, cth))
    out_guard(args.out, args.allow_out_in_repo)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    # minor 2: write to temporaries and rename at the end, summary last, so a failed run never leaves a summary
    # beside records it does not describe
    names_out = ("declarations.jsonl", "files.jsonl", "contexts.jsonl", "summary.json")
    tmp = {n: out / f".{n}.partial" for n in names_out}
    for n in names_out:
        for q in (out / n, tmp[n]):
            if q.is_symlink() or q.exists():
                q.unlink()            # a stale or planted file (or symlink) is removed, never written through

    def fresh(path):                  # architect m2 on #36: O_EXCL|O_NOFOLLOW, so a planted symlink is never followed
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        return os.fdopen(fd, "w", encoding="utf-8", newline="\n")

    summary = {"schema_version": 1, "tool_sha256": sha256(Path(__file__).read_bytes()),
               "sources_sha256": sha256(Path(args.sources).read_bytes()), "sources": {}, "stale_audits": stale_audits}
    h = hashlib.sha256()
    seen_contexts = set()
    with fresh(tmp["declarations.jsonl"]) as fh, fresh(tmp["files.jsonl"]) as ff, fresh(tmp["contexts.jsonl"]) as fc:
        for s, path, audit, cth in prepared:
            col = {"files": 0, "declarations": 0, "theorem_lemma": 0, "theorem_lemma_no_local_sorry": 0,
                   "theorem_lemma_cth_linked": None if cth is None else 0,
                   "cth_list_size": None if cth is None else len(cth),   # names given: the check against lean-link
                   "audited_sorry_free": None if audit is None else 0,
                   "out_of_scope_generated_attributes": {a: 0 for a in GENERATED},
                   "undecodable_files": 0}
            for f, data in read_at(path, lean_files_at(path, s["commit"], s.get("exclude", []))):
                col["files"] += 1
                try:
                    src = data.decode("utf-8")
                except UnicodeDecodeError:
                    col["undecodable_files"] += 1
                    ff.write(json.dumps({"source": s["name"], "path": f, "declarations": 0, "theorem_lemma": 0,
                                         "undecodable": True}, sort_keys=True) + "\n")
                    continue
                decls, gen = scan_file(src)
                ff.write(json.dumps({"source": s["name"], "path": f, "declarations": len(decls),
                                     "theorem_lemma": sum(d["kind"] in COUNTED for d in decls)},
                                    sort_keys=True) + "\n")
                for a, n in gen.items():
                    col["out_of_scope_generated_attributes"][a] += n
                for d in decls:
                    counted = d["kind"] in COUNTED
                    col["declarations"] += 1
                    a = audit.get(d["name"]) if audit is not None and d["name"] else None
                    # minor 6: the context is interned once in contexts.jsonl; a record cites it by sha
                    ctx = json.dumps(d["context"], sort_keys=True, ensure_ascii=False)
                    ctx_sha = sha256(ctx.encode("utf-8"))
                    if ctx_sha not in seen_contexts:
                        seen_contexts.add(ctx_sha)
                        fc.write(json.dumps({"context_sha": ctx_sha, "context": d["context"]}, sort_keys=True,
                                            ensure_ascii=False) + "\n")
                    body = {k: v for k, v in d.items() if k != "context"}
                    rec = {"source": s["name"], "visibility": s["visibility"], "licence": s["licence"],
                           "commit": s["commit"], "path": f, **body, "context_sha": ctx_sha,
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
    with fresh(tmp["summary.json"]) as fsum:
        fsum.write(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    for n in names_out:                                   # summary.json is renamed last
        os.replace(tmp[n], out / n)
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

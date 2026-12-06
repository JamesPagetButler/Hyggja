#!/usr/bin/env python3
"""Hyggja basic repo checks (Hyggja#22, #26). stdlib only, no network, no Lean. Fails closed.

    python3 scripts/check_repo.py --root .

Checks, over the entries git tracks (`git ls-files --stage`, so file modes are seen):
  1. modes     - no tracked symlink (120000) or submodule/gitlink (160000) anywhere: either can point
                 the checks at one path while the content lives at another (Gemini T3 B1).
  2. conflict  - no merge-conflict markers (<<<<<<< ======= >>>>>>> |||||||) in any non-binary file.
                 Files are read as bytes; a file with a NUL byte is binary and skipped (git's rule);
                 an unreadable file is a violation.
  3. links     - every relative Markdown link [x](path) in a tracked .md file resolves to a tracked
                 file or directory inside the repo. URLs, mailto: and pure #anchors are skipped. Text
                 inside fenced code (``` or ~~~, closed only by the same marker) or inline code is
                 ignored. A .md file that is not UTF-8 is a violation, not a skip.
  4. private   - no tracked path has a component naming the private store or held-out text, in any
                 case or spelling: hyggja-private / hyggja_private / hyggjaprivate, heldout / held-out /
                 held_out, with or without a dot prefix or a file extension. Held-out text lives only at
                 ~/.hyggja-private/heldout/ (live-test seq 7084/7085); the repo holds shas only.
  5. cases     - under harness/cases/ only these file types are allowed: *.jsonl (lowercase), *.md,
                 .gitkeep, and a file named MANIFEST.json (anything else is red). Every *.jsonl line and
                 MANIFEST.json must parse as JSON with no duplicate key at any depth. Every *.jsonl line
                 is an object whose `split` is exactly the string `dev` or `held_back` (fail closed: a
                 typo, a missing split or a non-string is red). A `held_back` case may contain, at ANY
                 depth, no key that normalises (NFKC, strip, lowercase) to `statement_lean`,
                 `informal_claim` or `candidate_body`, and no non-ASCII key (SCHEMA.md §1, R3 option a).
  6. stray     - outside harness/cases/, any *.json / *.jsonl object that carries a held_back-looking
                 split together with a forbidden key is red too (structured leaks in the wrong folder).

RESIDUAL: this guards structure and names, not content. Held-out text pasted as a VALUE under an
innocent key (`notes`, a dev case's body, a Markdown file) is not detected here; that stays the author's
and reviewer's job, plus the sha-only rule. And because `on: pull_request` runs the PR's own copy of this
script and workflow, a PR that edits scripts/, tests/ or .github/ can weaken the checks: such PRs are
Tier 3 (architect, seq 7185), so a human reviews every change to the gate itself.

Exit 0 = clean, 1 = violations, 2 = usage. Each violation prints as `FAIL <check> <where>: <why>`.
"""
import argparse
import json
import posixpath
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

CONFLICT = re.compile(r"^(<{7}|>{7}|\|{7})( |$)|^={7}$")
FENCE_OPEN = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"`[^`]*`")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PRIVATE_RE = re.compile(r"(?:^|[._-])(hyggja[-_]?private|held[-_]?out)(?:$|[._-])", re.IGNORECASE)
HELD_BACK_FORBIDDEN = ("statement_lean", "informal_claim", "candidate_body")
SPLITS = frozenset({"dev", "held_back"})
BAD_MODES = {"120000": "symlink", "160000": "submodule/gitlink"}
CASES_DIR = "harness/cases/"


class DuplicateKey(ValueError):
    pass


def _no_dup_pairs(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise DuplicateKey(f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def parse_json(text):
    return json.loads(text, object_pairs_hook=_no_dup_pairs)


def norm_key(k):
    return unicodedata.normalize("NFKC", k).strip().lower()


def walk_keys(obj):
    """Yield every dict key at any depth."""
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for k, v in cur.items():
                yield k
                stack.append(v)
        elif isinstance(cur, list):
            stack.extend(cur)


def private_key(k):
    return (not k.isascii()) or norm_key(k) in HELD_BACK_FORBIDDEN


def held_back_violations(obj):
    """Reasons a held_back case object leaks private text (empty list = clean)."""
    why = []
    for k in walk_keys(obj):
        if not k.isascii():
            why.append(f"non-ASCII key {k!r}")
        elif norm_key(k) in HELD_BACK_FORBIDDEN:
            why.append(f"private text field {k!r}")
    return why


def tracked(root):
    """[(mode, path)] for every index entry."""
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--stage"], capture_output=True, check=True)
    entries = []
    for rec in out.stdout.decode("utf-8", errors="surrogateescape").split("\0"):
        if not rec:
            continue
        meta, path = rec.split("\t", 1)
        entries.append((meta.split(" ", 1)[0], path))
    return entries


def read_utf8(path):
    try:
        return path.read_bytes().decode("utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def check_modes(entries):
    return [("modes", p, f"tracked {BAD_MODES[m]} (mode {m}) is not allowed") for m, p in entries if m in BAD_MODES]


def check_conflict(root, files):
    bad = []
    for f in files:
        try:
            raw = (root / f).read_bytes()
        except OSError as e:
            bad.append(("conflict", f, f"unreadable: {e.__class__.__name__}"))
            continue
        if b"\x00" in raw:
            continue
        text = raw.decode("utf-8", errors="replace")
        if text.startswith("﻿"):
            text = text[1:]
        for i, line in enumerate(text.splitlines(), 1):
            if CONFLICT.match(line):
                bad.append(("conflict", f"{f}:{i}", "merge-conflict marker"))
    return bad


def _parents(f):
    d = posixpath.dirname(f)
    while d:
        yield d
        d = posixpath.dirname(d)


def check_links(root, files):
    present = set(files)
    dirs = {d for f in files for d in _parents(f)}
    bad = []
    for f in files:
        if not f.lower().endswith(".md"):
            continue
        text = read_utf8(root / f)
        if text is None:
            bad.append(("links", f, "Markdown file is not UTF-8 text (fail closed)"))
            continue
        fence = None  # (char, min_len) of the open fence
        for i, line in enumerate(text.splitlines(), 1):
            m = FENCE_OPEN.match(line)
            if fence is not None:
                if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not line[m.end():].strip():
                    fence = None
                continue
            # a backtick fence's info string may not contain a backtick (CommonMark), so ```x``` is inline
            if m and not (m.group(1)[0] == "`" and "`" in line[m.end():]):
                fence = (m.group(1)[0], len(m.group(1)))
                continue
            for target in LINK.findall(INLINE_CODE.sub("", line)):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                    continue
                path = target.split("#", 1)[0]
                if not path:
                    continue
                base = "" if path.startswith("/") else posixpath.dirname(f)
                key = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
                if key == ".." or key.startswith("../") or (key not in present and key not in dirs):
                    bad.append(("links", f"{f}:{i}", f"relative link does not resolve: {target}"))
    return bad


def check_private(paths):
    return [("private", f, "tracked path names the private store or held-out text")
            for f in paths if any(PRIVATE_RE.search(part) for part in Path(f).parts)]


def _jsonl_lines(text):
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip():
            yield i, line


def check_cases(root, files):
    bad = []
    for f in files:
        if not f.startswith(CASES_DIR):
            continue
        name = posixpath.basename(f)
        if name == "MANIFEST.json":
            text = read_utf8(root / f)
            try:
                if text is None:
                    raise ValueError("not UTF-8 text")
                parse_json(text)
            except ValueError as e:  # JSONDecodeError and DuplicateKey are ValueErrors
                bad.append(("cases", f, f"invalid MANIFEST.json: {e}"))
            continue
        if name == ".gitkeep" or name.endswith(".md"):
            continue
        if not name.endswith(".jsonl"):
            bad.append(("cases", f, "file type not allowed under harness/cases/ (fail closed)"))
            continue
        text = read_utf8(root / f)
        if text is None:
            bad.append(("cases", f, "not UTF-8 text"))
            continue
        for i, line in _jsonl_lines(text):
            where = f"{f}:{i}"
            try:
                obj = parse_json(line)
            except ValueError as e:
                bad.append(("cases", where, f"invalid JSON: {e}"))
                continue
            if not isinstance(obj, dict):
                bad.append(("cases", where, "line is not a JSON object"))
                continue
            split = obj.get("split")
            if not isinstance(split, str) or split not in SPLITS:
                bad.append(("cases", where, f"split must be one of {sorted(SPLITS)}, got {split!r} (fail closed)"))
                continue
            if split == "held_back":
                for why in held_back_violations(obj):
                    bad.append(("cases", where, f"held_back case carries {why}"))
    return bad


def _looks_held_back(obj):
    s = obj.get("split")
    return isinstance(s, str) and re.sub(r"[\s_-]", "", s.lower()) == "heldback"


def _stray_hit(doc):
    stack = [doc]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            if _looks_held_back(cur) and any(private_key(k) for k in walk_keys(cur)):
                return True
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return False


def check_stray(root, files):
    """Structured held_back records with private fields outside harness/cases/ (Gemini T3 S3)."""
    bad = []
    for f in files:
        low = f.lower()
        if f.startswith(CASES_DIR) or not (low.endswith(".json") or low.endswith(".jsonl")):
            continue
        text = read_utf8(root / f)
        if text is None:
            continue
        try:
            docs = [("", json.loads(text))]
        except ValueError:
            docs = []
            for i, line in _jsonl_lines(text):
                try:
                    docs.append((f":{i}", json.loads(line)))
                except ValueError:
                    pass
        for suffix, doc in docs:
            if _stray_hit(doc):
                bad.append(("stray", f + suffix, "held_back record with private text outside harness/cases/"))
    return bad


def run(root):
    entries = tracked(root)
    files = [p for m, p in entries if m not in BAD_MODES]
    bad = (check_modes(entries) + check_conflict(root, files) + check_links(root, files)
           + check_private([p for _, p in entries]) + check_cases(root, files) + check_stray(root, files))
    return bad, len(entries)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        bad, n = run(root)
    except subprocess.CalledProcessError:
        print(f"usage: {root} is not a git work tree")
        return 2
    for check, where, why in bad:
        print(f"FAIL {check} {where}: {why}")
    print(f"checked {n} tracked entries; {len(bad)} violation(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

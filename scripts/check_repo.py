#!/usr/bin/env python3
"""Hyggja basic repo checks (Hyggja#22). stdlib only, no network, no Lean.

    python3 scripts/check_repo.py --root .

Checks, over the files git tracks (`git ls-files`):
  1. conflict  - no merge-conflict markers in any text file.
  2. links     - every relative Markdown link [x](path) in a tracked .md file resolves to a tracked
                 file or directory. URLs, mailto: and pure #anchors are skipped. Text inside fenced or
                 inline code is ignored.
  3. private   - no tracked path has a `hyggja-private` or `heldout` component. Held-out text lives only
                 at ~/.hyggja-private/heldout/ (live-test seq 7084/7085); the repo holds shas only.
  4. cases     - every `harness/cases/**/*.jsonl` line parses as a JSON object whose `split` is exactly
                 `dev` or `held_back` (fail closed: a typo or a missing split is red, never treated as
                 dev), and a `held_back` case carries none of `statement_lean`, `informal_claim`,
                 `candidate_body` (SCHEMA.md §1, R3 option a: held-back text is private).
                 RESIDUAL: this guards field NAMES, not content. Held-out text pasted into another field
                 (`notes`, a dev case's body, a Markdown file) is not detected here; that stays the
                 author's and reviewer's job, plus the sha-only rule.
Exit 0 = clean, 1 = violations, 2 = usage. Each violation prints as `FAIL <check> <where>: <why>`.
"""
import argparse
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

CONFLICT = re.compile(r"^(<{7}|>{7})( |$)|^={7}$")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`]*`")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PRIVATE_PARTS = {"hyggja-private", ".hyggja-private", "heldout"}
HELD_BACK_FORBIDDEN = ("statement_lean", "informal_claim", "candidate_body")
SPLITS = frozenset({"dev", "held_back"})


def tracked(root):
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True)
    return [p for p in out.stdout.decode().split("\0") if p]


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def check_conflict(root, files):
    bad = []
    for f in files:
        text = read_text(root / f)
        if text is None:
            continue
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
        if not f.endswith(".md"):
            continue
        text = read_text(root / f)
        if text is None:
            continue
        in_fence = False
        for i, line in enumerate(text.splitlines(), 1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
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


def check_private(files):
    bad = []
    for f in files:
        if PRIVATE_PARTS & set(Path(f).parts):
            bad.append(("private", f, "tracked path under a private/held-out directory name"))
    return bad


def check_cases(root, files):
    bad = []
    for f in files:
        if not (f.startswith("harness/cases/") and f.endswith(".jsonl")):
            continue
        text = read_text(root / f)
        if text is None:
            bad.append(("cases", f, "not UTF-8 text"))
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                bad.append(("cases", f"{f}:{i}", f"invalid JSON: {e.msg}"))
                continue
            if not isinstance(obj, dict):
                bad.append(("cases", f"{f}:{i}", "line is not a JSON object"))
                continue
            split = obj.get("split")
            if split not in SPLITS:
                bad.append(("cases", f"{f}:{i}", f"split must be one of {sorted(SPLITS)}, got {split!r} (fail closed)"))
                continue
            if split == "held_back":
                leaked = [k for k in HELD_BACK_FORBIDDEN if k in obj]
                if leaked:
                    bad.append(("cases", f"{f}:{i}", f"held_back case carries private text field(s): {', '.join(leaked)}"))
    return bad


def run(root):
    files = tracked(root)
    return check_conflict(root, files) + check_links(root, files) + check_private(files) + check_cases(root, files), len(files)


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
    print(f"checked {n} tracked files; {len(bad)} violation(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

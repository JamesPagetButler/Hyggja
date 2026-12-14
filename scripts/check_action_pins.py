#!/usr/bin/env python3
"""Fail if any GitHub Actions `uses:` is not pinned to an immutable ref (Gleipnir#34). stdlib only.

    python3 scripts/check_action_pins.py --root .

Scans .github/workflows/*.yml|*.yaml and .github/actions/**/action.yml|action.yaml. Each `uses:` must be:
  * a local action (`./path`), or
  * `owner/repo[/path]@<40 lowercase hex>` with the release tag in a trailing comment (`# v4.4.0`), or
  * `docker://image@sha256:<64 hex>`.
A tag or branch ref (`@v4`, `@main`), a short sha, or a missing tag comment fails. Finding no workflow
file at all also fails (fail closed). Exit 0 = clean, 1 = violations, 2 = usage.
The key may be spaced or quoted (`uses  :`, `"uses":`, `'uses' :`). Line-based, no YAML parser, so:
  * NOT matched (silently skipped): a bare `uses:` whose value is on the next line, and flow style (`{uses: ...}`);
  * matched and RED (not a pinned ref): a block scalar (`uses: >-`) or an alias (`uses: *ref`).
None of these is used in this repo's workflows; a reviewer must reject the skipped forms by eye (Gleipnir#34, PR #43 F3).
"""
import argparse
import re
import sys
from pathlib import Path

USES = re.compile(r"""^\s*(?:-\s+)?["']?uses["']?\s*:\s*["']?([^\s"'#]+)["']?\s*(?:#\s*(\S.*))?$""")
REMOTE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[^@\s]+)?@([0-9a-f]{40})$")
DOCKER = re.compile(r"^docker://[^@\s]+@sha256:[0-9a-f]{64}$")
TAG_COMMENT = re.compile(r"^v\d+(?:\.\d+)*\S*$")


def files(root):
    gh = root / ".github"
    out = sorted((gh / "workflows").glob("*.yml")) + sorted((gh / "workflows").glob("*.yaml"))
    out += sorted((gh / "actions").rglob("action.yml")) + sorted((gh / "actions").rglob("action.yaml"))
    return out


def check_line(ref, comment):
    """Return None if `uses: ref  # comment` is pinned, else the reason it isn't."""
    if ref.startswith("./"):
        return None
    if ref.startswith("docker://"):
        return None if DOCKER.match(ref) else "docker image not pinned by @sha256 digest"
    if not REMOTE.match(ref):
        return "not pinned to a full 40-hex commit sha"
    if not comment or not TAG_COMMENT.match(comment.split()[0]):
        return "pinned sha has no trailing release-tag comment (e.g. '# v4.4.0')"
    return None


def scan(root):
    paths = files(root)
    if not paths:
        return 0, [f"{root}/.github: no workflow files found (fail closed)"]
    bad, n = [], 0
    for p in paths:
        for i, line in enumerate(p.read_text().splitlines(), 1):
            m = USES.match(line)
            if not m:
                continue
            n += 1
            why = check_line(m.group(1), m.group(2))
            if why:
                bad.append(f"{p.relative_to(root)}:{i}: {m.group(1)}: {why}")
    return n, bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    n, bad = scan(Path(a.root).resolve())
    for b in bad:
        print(f"UNPINNED {b}")
    print(f"checked {n} uses: lines; {len(bad)} violation(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

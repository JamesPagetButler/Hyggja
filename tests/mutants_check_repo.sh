#!/bin/bash
# Mutation check for scripts/check_repo.py (Hyggja#22): each mutant disables one guard, and the unit
# suite must FAIL for every mutant (killed). A mutant whose target text is missing (so it can't be built)
# counts as a failure, never a kill. Exit 1 if any mutant survives or can't be built.
set -u
SRC=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fail=0
for m in conflict links private cases split_enum held_back_fields; do
  W=$(mktemp -d -p "$TMP"); mkdir -p "$W/scripts" "$W/tests"
  cp "$SRC/tests/test_check_repo.py" "$W/tests/"
  python3 -I - "$SRC/scripts/check_repo.py" "$W/scripts/check_repo.py" "$m" <<'PY' || { echo "MUTANT $m: could not be built (check_repo.py changed shape?)"; fail=1; continue; }
import sys
src, dst, m = sys.argv[1:]
s = open(src).read()
ret = "return check_conflict(root, files) + check_links(root, files) + check_private(files) + check_cases(root, files)"
calls = {"conflict": "check_conflict(root, files)", "links": "check_links(root, files)",
         "private": "check_private(files)", "cases": "check_cases(root, files)"}
if m in calls:
    old, new = ret, ret.replace(calls[m], "[]")
elif m == "split_enum":          # drop the fail-closed split check (architect C1, #26)
    old, new = "if split not in SPLITS:", "if False:"
elif m == "held_back_fields":    # drop the held-back private-field check
    old, new = "if split == \"held_back\":", "if False:"
else:
    sys.exit(f"unknown mutant {m}")
if s.count(old) != 1:
    sys.exit(f"target not found exactly once: {old!r}")
open(dst, "w").write(s.replace(old, new))
PY
  if (cd "$W" && python3 -m unittest discover -s tests >/dev/null 2>&1); then echo "MUTANT $m: SURVIVED"; fail=1; else echo "MUTANT $m: killed"; fi
done
exit $fail

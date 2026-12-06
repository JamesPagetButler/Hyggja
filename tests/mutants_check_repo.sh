#!/bin/bash
# Mutation check for scripts/check_repo.py (Hyggja#22): each mutant disables one check, and the
# unit suite must FAIL for every mutant (killed). Exit 1 if any mutant survives.
set -u
SRC=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fail=0
for m in conflict links private cases; do
  W=$(mktemp -d -p "$TMP"); mkdir -p $W/scripts $W/tests
  cp $SRC/tests/test_check_repo.py $W/tests/
  python3 -I - "$SRC/scripts/check_repo.py" "$W/scripts/check_repo.py" "$m" <<'PY' || { echo "MUTANT $m: could not be built (check_repo.py changed shape?)"; fail=1; continue; }
import sys
src,dst,m=sys.argv[1:]; s=open(src).read()
name={"conflict":"check_conflict(root, files)","links":"check_links(root, files)","private":"check_private(files)","cases":"check_cases(root, files)"}[m]
ret="return check_conflict(root, files) + check_links(root, files) + check_private(files) + check_cases(root, files)"
assert ret in s
s=s.replace(ret, ret.replace(name,"[]"))
open(dst,"w").write(s)
PY
  if (cd $W && python3 -m unittest discover -s tests >/dev/null 2>&1); then echo "MUTANT $m: SURVIVED"; fail=1; else echo "MUTANT $m: killed"; fi
done
exit $fail

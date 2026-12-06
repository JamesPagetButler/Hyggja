#!/bin/bash
# Mutation check for scripts/check_repo.py (Hyggja#22, #26): each mutant disables one guard, and the unit
# suite must FAIL for every mutant (killed). A mutant whose target text is missing, or that does not compile,
# counts as a failure, never a kill. Exit 1 if any mutant survives or can't be built.
set -u
SRC=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT
MUTANTS=$(python3 -I "$SRC/tests/mutants_check_repo.py" --list) || exit 1
fail=0
for m in $MUTANTS; do
  W=$(mktemp -d -p "$TMP") || exit 1
  mkdir -p "$W/scripts" "$W/tests"
  cp "$SRC/tests/test_check_repo.py" "$W/tests/"
  if ! python3 -I "$SRC/tests/mutants_check_repo.py" --apply "$m" "$SRC/scripts/check_repo.py" "$W/scripts/check_repo.py"; then
    echo "MUTANT $m: could not be built (check_repo.py changed shape?)"; fail=1; continue
  fi
  if ! python3 -m py_compile "$W/scripts/check_repo.py"; then
    echo "MUTANT $m: does not compile"; fail=1; continue
  fi
  if (cd "$W" && python3 -m unittest discover -s tests >/dev/null 2>&1); then
    echo "MUTANT $m: SURVIVED"; fail=1
  else
    echo "MUTANT $m: killed"
  fi
done
exit $fail

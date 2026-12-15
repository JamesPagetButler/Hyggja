#!/bin/bash
# Mutation check (Hyggja#22, #26, #28, #29): tests/mutants.sh NAME, for NAME in check_repo, freeze_cases, census.
# Each mutant in tests/mutants_NAME.py disables one guard in scripts/NAME.py, and tests/test_NAME.py must
# FAIL for every mutant (killed). A mutant whose target text is missing, or that does not compile, counts as
# a failure, never a kill. Exit 1 if any mutant survives or can't be built; 2 on a usage error.
set -u
NAME=${1:-}
case "$NAME" in
  check_repo|freeze_cases|census) ;;
  *) echo "usage: tests/mutants.sh check_repo|freeze_cases|census" >&2; exit 2 ;;
esac
SRC=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT
MUTANTS=$(python3 -I "$SRC/tests/mutants_$NAME.py" --list) || exit 1
[ -n "$MUTANTS" ] || { echo "no mutants listed for $NAME"; exit 1; }
# The workdir holds what the suite reads: scripts/NAME.py, tests/test_NAME.py and harness/ (architect B1 on #36:
# a test that read a file missing from the workdir made every mutant a "kill"). An UNMUTATED control must pass
# in the same layout before any mutant counts.
setup() {
  mkdir -p "$1/scripts" "$1/tests"
  cp "$SRC/tests/test_$NAME.py" "$1/tests/"
  [ -d "$SRC/harness" ] && cp -r "$SRC/harness" "$1/"
}
C=$(mktemp -d -p "$TMP") || exit 1
setup "$C"
cp "$SRC/scripts/$NAME.py" "$C/scripts/"
if ! (cd "$C" && timeout --foreground 120 python3 -m unittest discover -s tests >/dev/null 2>&1); then
  echo "CONTROL $NAME: the UNMUTATED suite fails in the mutant layout, so no mutant can count"; exit 1
fi
echo "CONTROL $NAME: unmutated suite passes in the mutant layout"
fail=0
n=0
for m in $MUTANTS; do
  n=$((n + 1))
  W=$(mktemp -d -p "$TMP") || exit 1
  setup "$W"
  if ! python3 -I "$SRC/tests/mutants_$NAME.py" --apply "$m" "$SRC/scripts/$NAME.py" "$W/scripts/$NAME.py"; then
    echo "MUTANT $NAME/$m: could not be built ($NAME.py changed shape?)"; fail=1; continue
  fi
  if ! python3 -m py_compile "$W/scripts/$NAME.py"; then
    echo "MUTANT $NAME/$m: does not compile"; fail=1; continue
  fi
  # --foreground keeps the mutant in boxrun's process group, so its thermal pause and RSS cap still reach it
  # (a bare `timeout` starts a new group: the QBP#824 class). A timeout fails the run: no mutant may hang.
  # 120 s, not 30: boxrun's thermal pause stops the suite but not the wall clock (a 4 s suite timed out at 30 s).
  (cd "$W" && timeout --foreground 120 python3 -m unittest discover -s tests >/dev/null 2>&1)
  rc=$?
  if [ "$rc" -eq 0 ]; then
    echo "MUTANT $NAME/$m: SURVIVED"; fail=1
  elif [ "$rc" -eq 124 ]; then
    echo "MUTANT $NAME/$m: TIMED OUT (a hang is not a kill)"; fail=1   # Gemini T3 m13 on #35
  else
    echo "MUTANT $NAME/$m: killed"
  fi
done
echo "$NAME: $n mutants, $([ $fail = 0 ] && echo 'all killed' || echo 'FAILURES above')"
exit $fail

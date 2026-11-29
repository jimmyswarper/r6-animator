#!/bin/bash
# Runs the headless tests against a temp copy of the rig file (the original is never opened for writing).
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
RIG="${R6_RIG:-$HOME/Documents/Algorig.blend}"
TMP="$(mktemp -d)"
cp "$RIG" "$TMP/rig.blend"
"$BLENDER" -b "$TMP/rig.blend" --python-exit-code 1 --python "$HERE/test_all.py" > "$TMP/log.txt" 2>&1
code=$?
grep -E "^(PASS|FAIL|RESULT)|Traceback|AssertionError|Error:" "$TMP/log.txt" | grep -v "Region not found"
[ $code -ne 0 ] && echo "full log: $TMP/log.txt"
exit $code

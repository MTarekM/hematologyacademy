#!/bin/sh
# One-line runner for the lettered-run fixture. Exit 0 = the marker reader behaves; exit 1 = it does not.
# usage: run.sh <gate.py> <fetch-receipt.json>
# The gate refuses a receipt older than 15 minutes; fetch the pointer and the record first.
set -e
G=${1:?gate path}; R=${2:?fetch receipt path}
D=$(cd "$(dirname "$0")" && pwd)
for piece in clean planted; do
  F="$D/$piece-50-step1.json"
  S=$(sha256sum "$F" | cut -c1-16)
  python3 "$G" "$F" --candidate --fetch-receipt "$R" --family usmle_step1 --served-form --expect-served-sha "$S" > "$D/.out-$piece.txt" 2>&1 || true
done
count(){ grep -h "read from the containers" "$D/.out-$1.txt" | sed -n 's/.*: \([0-9]*\) item(s) carry a LETTERED note container.*/\1/p' | head -1; }
fails(){ grep -c "FAIL .*: NOTE AT EVERY WRONG OPTION" "$D/.out-$1.txt" || true; }
READC=$(count clean); FAILC=$(fails clean); READP=$(count planted); FAILP=$(fails planted)
echo "clean: read=$READC fail=$FAILC | planted: read=$READP fail=$FAILP"
if [ "$FAILC" = "0" ] && [ "$FAILP" = "1" ] && [ "$READC" = "50" ] && [ "$READP" = "50" ]; then
  echo "PASS: the marker reader reads a container that lost its first note and is not fooled by prose"
  exit 0
fi
echo "FAIL: expected clean 50 read / 0 fail and planted 50 read / 1 fail"
exit 1

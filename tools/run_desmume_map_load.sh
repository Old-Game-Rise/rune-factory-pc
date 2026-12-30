#!/bin/sh
# Task M2 follow-up: DeSmuME map-load trace runner.
#
# Launches desmume-cli with --arm9gdb, attaches gdb, sources
# tools/trace_desmume_map_load.py. The script sets Z0 breakpoints at
# FUN_02018654 (0x02018654, high-level FS loader) and FS_OpenFileFast
# (0x020b9414, universal chokepoint) and logs every file_id opened.
#
# YOU (the user) must, once the DeSmuME window is up:
#   1. boot/continue to a MAP (farm),
#   2. walk to the house side-wall trigger (evt=2 record),
#   3. PRESS INTO THE WALL to trigger the transition.
# The script logs every FS open; correlate file_ids with
# extracted/fs/manifest.json to identify the destination .map.
#
# DeSmuME specifics (verified 2026-12-28/29):
#  - stub has NO detach packet -> runner kills the emulator instead.
#  - Z0 instruction breakpoints work; hardware watchpoints do NOT (use Z0).
#  - CLI auto-disables JIT while the stub is on.
#
# Usage: sh tools/run_desmume_map_load.sh [total_seconds]
#   env: DESMUME_BIN, ROM_PATH, GDB_PORT, FS_BUDGET
# Output: analysis/reports/map_load_trace.log (+ .gdb stderr)
set -u

LIMIT=${1:-600}
DESMUME=${DESMUME_BIN:-/home/gigabyte/desmume/desmume/src/frontend/posix/build/cli/desmume-cli}
ROM=${ROM_PATH:-roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds}
PORT=${GDB_PORT:-3336}
FS_BUDGET=${FS_BUDGET:-2000}
TRACE_LOG="analysis/reports/map_load_trace.log"
GDB_LOG="$TRACE_LOG.gdb"
DLOG=/tmp/desmume_map_load.out

if [ ! -f "$ROM" ]; then
    echo "ERROR: ROM not found: $ROM" >&2
    exit 1
fi
if [ ! -x "$DESMUME" ]; then
    echo "ERROR: desmume-cli not found/executable: $DESMUME" >&2
    exit 1
fi

"$DESMUME" --arm9gdb "$PORT" "$ROM" > "$DLOG" 2>&1 &
DPID=$!

cleanup() {
    kill "$DPID" 2>/dev/null
    sleep 1
    kill -9 "$DPID" 2>/dev/null
}
trap cleanup INT TERM

echo "desmume-cli started (pid $DPID, ARM9 stub port $PORT, ROM: $ROM)"
echo ">>> Boot to a MAP (farm), walk to the house side-wall trigger,"
echo ">>> then PRESS INTO THE WALL to trigger the transition."
echo ">>> FS-open log lives in $TRACE_LOG; watch with: tail -f $TRACE_LOG"
sleep 5

TRACE_LIMIT="$LIMIT" TRACE_LOG="$TRACE_LOG" FS_BUDGET="$FS_BUDGET" \
    timeout $((LIMIT + 60)) gdb --batch \
    -ex 'set pagination off' \
    -ex 'set confirm off' \
    -ex 'set can-use-hw-watchpoints 0' \
    -ex 'set architecture arm' \
    -ex "target remote localhost:$PORT" \
    -ex 'source tools/trace_desmume_map_load.py' \
    > "$GDB_LOG" 2>&1
echo "gdb exited rc=$? (no detach sent; DeSmuME stub lacks the D packet)"

echo "=== trace log ($TRACE_LOG) ==="
if [ -f "$TRACE_LOG" ]; then
    wc -l "$TRACE_LOG"
    head -60 "$TRACE_LOG"
    echo "(... full log in $TRACE_LOG)"
else
    echo "(no trace log produced)"
fi
echo "=== gdb stderr (tail) ==="
tail -5 "$GDB_LOG" 2>/dev/null

kill "$DPID" 2>/dev/null
sleep 1
kill -9 "$DPID" 2>/dev/null
wait "$DPID" 2>/dev/null
echo "desmume stopped."
#!/bin/sh
# Task M1b: DeSmuME walkability-layer capture runner (ARM9 stub).
#
# Launches desmume-cli with --arm9gdb, attaches gdb, sources
# tools/trace_desmume_walkability.py. The script sets an instruction
# breakpoint (Z0) at the player terrain-probe call (0x020826dc) and, on the
# first valid hit, dumps the walkability layer struct {width,height,data}
# plus the full 2-bpp data blob to the trace log.
#
# YOU (the user) must, once the DeSmuME window is up:
#   1. boot/continue to a MAP (window needs keyboard focus; arrows = D-pad),
#   2. WALK A FEW STEPS so the player-vs-terrain probe fires.
# The script dumps the layer once, then gdb exits; this runner kills DeSmuME.
#
# DeSmuME specifics (verified 2026-12-28/29):
#  - stub has NO detach packet -> runner kills the emulator instead.
#  - Z0 instruction breakpoints work; hardware watchpoints do NOT (use Z0).
#  - CLI auto-disables JIT while the stub is on.
#
# Usage: sh tools/run_desmume_walkability.sh [total_seconds]
#   env: DESMUME_BIN, ROM_PATH, GDB_PORT, WALK_BUDGET, DATA_CAP
# Output: analysis/reports/map_walkability_layer.log (+ .gdb stderr)
set -u

LIMIT=${1:-240}
DESMUME=${DESMUME_BIN:-/home/gigabyte/desmume/desmume/src/frontend/posix/build/cli/desmume-cli}
ROM=${ROM_PATH:-roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds}
PORT=${GDB_PORT:-3336}
WALK_BUDGET=${WALK_BUDGET:-3}
DATA_CAP=${DATA_CAP:-65536}
TRACE_LOG="analysis/reports/map_walkability_layer.log"
GDB_LOG="$TRACE_LOG.gdb"
DLOG=/tmp/desmume_walkability.out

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
echo ">>> Boot to a MAP, then WALK A FEW STEPS (window must have focus)."
echo ">>> Layer dump logs live to $TRACE_LOG; watch with: tail -f $TRACE_LOG"
sleep 5

TRACE_LIMIT="$LIMIT" TRACE_LOG="$TRACE_LOG" WALK_BUDGET="$WALK_BUDGET" \
    DATA_CAP="$DATA_CAP" \
    timeout $((LIMIT + 60)) gdb --batch \
    -ex 'set pagination off' \
    -ex 'set confirm off' \
    -ex 'set can-use-hw-watchpoints 0' \
    -ex 'set architecture arm' \
    -ex "target remote localhost:$PORT" \
    -ex 'source tools/trace_desmume_walkability.py' \
    > "$GDB_LOG" 2>&1
echo "gdb exited rc=$? (no detach sent; DeSmuME stub lacks the D packet)"

echo "=== trace log ($TRACE_LOG) ==="
if [ -f "$TRACE_LOG" ]; then
    wc -l "$TRACE_LOG"
    head -40 "$TRACE_LOG"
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

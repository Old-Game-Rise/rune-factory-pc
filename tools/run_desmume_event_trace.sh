#!/bin/sh
# Task M4a: DeSmuME event interpreter trace.
#
# Breaks at every BL instruction inside FUN_02021f98 (transition executor)
# to capture the call tree. The user triggers a dialogue/event in-game;
# the trace logs which functions are called, helping locate the event VM.
#
# YOU must:
#   1. Boot to a MAP (farm or house),
#   2. Walk up to an NPC and press A to talk (trigger dialogue),
#   3. OR enter/exit a building to trigger a map transition.
# The script logs every BL target + registers inside the transition executor.
#
# Usage: sh tools/run_desmume_event_trace.sh [total_seconds]
set -u

LIMIT=${1:-300}
DESMUME=${DESMUME_BIN:-/home/gigabyte/desmume/desmume/src/frontend/posix/build/cli/desmume-cli}
ROM=${ROM_PATH:-roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds}
PORT=${GDB_PORT:-3336}
TRACE_LOG="analysis/reports/event_trace.log"
GDB_LOG="$TRACE_LOG.gdb"
DLOG=/tmp/desmume_event_trace.out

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
echo ">>> Boot to a MAP, talk to an NPC (press A) or enter/exit a building."
echo ">>> BL-trace log: $TRACE_LOG; watch with: tail -f $TRACE_LOG"
sleep 5

TRACE_LIMIT="$LIMIT" TRACE_LOG="$TRACE_LOG" \
    timeout $((LIMIT + 60)) gdb --batch \
    -ex 'set pagination off' \
    -ex 'set confirm off' \
    -ex 'set can-use-hw-watchpoints 0' \
    -ex 'set architecture arm' \
    -ex "target remote localhost:$PORT" \
    -ex 'source tools/trace_desmume_event.py' \
    > "$GDB_LOG" 2>&1
echo "gdb exited rc=$? (no detach sent; DeSmuME stub lacks the D packet)"

echo "=== trace log ($TRACE_LOG) ==="
if [ -f "$TRACE_LOG" ]; then
    wc -l "$TRACE_LOG"
    head -80 "$TRACE_LOG"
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
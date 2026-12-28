#!/bin/sh
# Task L4 Phase 2n diagnostic runner: wire capture ('set debug remote 1') of
# the raw-Z2 ent-write watchpoint trace, to see gdb's exact handling of the
# stub's watchpoint stop reply. Sources the raw-Z2 ent_writer script.
# Usage: sh tools/run_desmume_wire_capture.sh [total_seconds]
set -u

LIMIT=${1:-180}
DESMUME=${DESMUME_BIN:-/home/gigabyte/desmume/desmume/src/frontend/posix/build/cli/desmume-cli}
ROM=${ROM_PATH:-roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds}
PORT=${GDB_PORT:-3338}
TRACE_LOG="analysis/reports/map_collision_trace7_desmume.log"
GDB_LOG="analysis/reports/map_collision_wire_capture2.log.gdb"
DLOG=/tmp/desmume_wire_capture.out

if [ ! -f "$ROM" ]; then
    echo "ERROR: ROM not found: $ROM" >&2
    exit 1
fi

"$DESMUME" --arm9gdb "$PORT" "$ROM" > "$DLOG" 2>&1 &
DPID=$!
echo "desmume-cli started (pid $DPID, ARM9 stub port $PORT)"
echo ">>> Boot/continue to a MAP, then walk into a WALL."
sleep 5

TRACE_LOG="$TRACE_LOG" TRACE_LIMIT="$LIMIT" TRAP_BUDGET="${TRAP_BUDGET:-2}" \
    timeout $((LIMIT + 60)) gdb --batch \
    -ex 'set pagination off' \
    -ex 'set confirm off' \
    -ex 'set can-use-hw-watchpoints 0' \
    -ex 'set architecture arm' \
    -ex 'set debug remote 1' \
    -ex "target remote localhost:$PORT" \
    -ex 'source tools/trace_desmume_ent_writer.py' \
    > "$GDB_LOG" 2>&1
echo "gdb exited rc=$?"

echo "=== trace log ==="
cat "$TRACE_LOG" 2>/dev/null
echo "=== gdb wire log (tail 100) ==="
tail -100 "$GDB_LOG" 2>/dev/null

kill "$DPID" 2>/dev/null
sleep 1
kill -9 "$DPID" 2>/dev/null
wait "$DPID" 2>/dev/null
echo "desmume stopped."
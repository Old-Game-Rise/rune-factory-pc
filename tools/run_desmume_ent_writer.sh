#!/bin/sh
# Task L4 Phase 2i: DeSmuME watchpoint-trace runner (ARM9 stub).
#
# Launches desmume-cli with --arm9gdb, attaches gdb, sources
# tools/trace_desmume_ent_writer.py. The script anchors on the map-update
# function, then arms write-watchpoints on the player entity's X/Z words.
#
# YOU (the user) must, once the DeSmuME window is up:
#   1. boot/continue to a MAP (window needs keyboard focus; arrows = D-pad),
#   2. walk around a bit, then PRESS INTO A WALL and hold the direction.
# After TRAP_BUDGET write-traps the script stops the target, gdb dumps the
# trap context (pc/lr/stack) and exits; this runner then kills DeSmuME.
#
# DeSmuME specifics (verified 2026-12-28):
#  - stub has NO detach packet -> runner kills the emulator instead of
#    sending 'detach' (gdb would error "Remote doesn't know how to detach").
#  - watchpoint stops require the patched gdbstub.cpp (T06->T05 signal;
#    backup gdbstub.cpp.orig_t06). Unpatched build => no watchpoint traps.
#  - CLI auto-disables JIT while the stub is on.
#
# Usage: sh tools/run_desmume_ent_writer.sh [total_seconds]
#   env: DESMUME_BIN, ROM_PATH, GDB_PORT, MAX_HITS, TRAP_BUDGET
# Output: analysis/reports/map_collision_trace7_desmume.log (+ .gdb stderr)
set -u

LIMIT=${1:-240}
DESMUME=${DESMUME_BIN:-/home/gigabyte/desmume/desmume/src/frontend/posix/build/cli/desmume-cli}
ROM=${ROM_PATH:-roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds}
PORT=${GDB_PORT:-3336}
MAX_HITS=${MAX_HITS:-6}
TRAP_BUDGET=${TRAP_BUDGET:-2}
TRACE_LOG="analysis/reports/map_collision_trace7_desmume.log"
GDB_LOG="$TRACE_LOG.gdb"
DLOG=/tmp/desmume_ent_writer.out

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

# Clean up the emulator on Ctrl-C / termination so a manual stop is safe.
cleanup() {
    kill "$DPID" 2>/dev/null
    sleep 1
    kill -9 "$DPID" 2>/dev/null
}
trap cleanup INT TERM

echo "desmume-cli started (pid $DPID, ARM9 stub port $PORT, ROM: $ROM)"
echo ">>> Play to a MAP, then walk and press INTO A WALL."
echo ">>> Traps log live to $TRACE_LOG; watch with: tail -f $TRACE_LOG"
echo ">>> Press Ctrl-C here once you see WATCH-CTX lines (or wait for timeout)."
sleep 5

TRACE_LIMIT="$LIMIT" TRACE_LOG="$TRACE_LOG" MAX_HITS="$MAX_HITS" \
    TRAP_BUDGET="$TRAP_BUDGET" \
    timeout $((LIMIT + 60)) gdb --batch \
    -ex 'set pagination off' \
    -ex 'set confirm off' \
    -ex 'set can-use-hw-watchpoints 0' \
    -ex 'set debug remote 1' \
    -ex 'set architecture arm' \
    -ex "target remote localhost:$PORT" \
    -ex 'source tools/trace_desmume_ent_writer.py' \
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
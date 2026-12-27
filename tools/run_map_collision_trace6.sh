#!/bin/sh
# Task L4 Phase 2g: watchpoint trace to catch the position-writing code.
#
# Launches melonDS with the Rune Factory ROM, attaches gdb (ARM, port 3335),
# sources tools/trace_map_collision6.py which:
#   - waits for the map scene, reads the player entity from ctx+0x28,
#   - sets hardware write watchpoints on the world-position fields,
#   - logs the PC (+ backtrace) of every position write until the hit limit.
#
# SAFETY RULES (from STATE.md melonDS caveats):
#  - ONLY gdb connects (raw sockets reset the stub / poison the port).
#  - No bulk memory reads.
#  - Never send raw 0x03.
#  - melonDS pauses while gdb is attached; detach resumes it.
#  - Clean /tmp/melonds_launch*.log if the stub froze.
#
# Usage: sh tools/run_map_collision_trace6.sh [trace_limit_seconds] [hit_limit]
# Output: analysis/reports/map_collision_trace6.log (+ .gdb for gdb's stderr)
set -u

LIMIT=${1:-60}
HITS=${2:-150}
ROM="roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds"
TRACE_LOG="analysis/reports/map_collision_trace6.log"
GDB_LOG="analysis/reports/map_collision_trace6.log.gdb"
MLOG="/tmp/melonds_l4g.log"

if [ ! -f "$ROM" ]; then
    echo "ERROR: ROM not found: $ROM" >&2
    exit 1
fi

rm -f /tmp/melonds_launch*.log 2>/dev/null

melonDS "$ROM" > "$MLOG" 2>&1 &
MPID=$!
echo "melonDS started (pid $MPID); giving the GDB stub time to come up..."
sleep 4

attempt=1
while [ $attempt -le 3 ]; do
    echo "gdb attempt $attempt (TRACE_LIMIT=${LIMIT}s HIT_LIMIT=${HITS})..."
    TRACE_LIMIT="$LIMIT" HIT_LIMIT="$HITS" TRACE_LOG="$TRACE_LOG" \
    timeout $((LIMIT + 40)) gdb --batch \
        -ex 'set architecture arm' \
        -ex 'set pagination off' \
        -ex 'set confirm off' \
        -ex 'target remote localhost:3335' \
        -ex 'source tools/trace_map_collision6.py' \
        > "$GDB_LOG" 2>&1
    rc=$?
    echo "gdb exited rc=$rc"
    if [ $rc -ne 0 ] && grep -qi 'connection refused\|could not connect\|remote failure' "$GDB_LOG" 2>/dev/null; then
        echo "  connection problem, retrying in 3s..."
        sleep 3
        attempt=$((attempt + 1))
        continue
    fi
    break
done

echo "=== gdb output ($GDB_LOG) ==="
cat "$GDB_LOG" 2>/dev/null
echo "=== trace log ($TRACE_LOG) ==="
if [ -f "$TRACE_LOG" ]; then
    wc -l "$TRACE_LOG"
    head -50 "$TRACE_LOG"
else
    echo "(no trace log produced)"
fi

kill "$MPID" 2>/dev/null
sleep 1
kill -9 "$MPID" 2>/dev/null
wait "$MPID" 2>/dev/null
echo "melonDS stopped."

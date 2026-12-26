#!/bin/sh
# Task L4 Phase 2e: wall-only terrain-blocking trace via the melonDS GDB stub.
#
# Launches melonDS with the Rune Factory ROM, attaches gdb (ARM, port 3335),
# sources tools/trace_map_collision5.py which samples per-frame:
#   - cursor fields ctx+0x2d0 (x/y) and ctx+0x2dc (step result)
#   - entity world pos ent[0..2] and direction nibble ent+0x10
#   - interactable hit-test results (hit vs miss)
# until TRACE_LIMIT seconds elapse, then detaches and stops melonDS.
#
# SAFETY RULES (from STATE.md melonDS caveats):
#  - ONLY gdb connects (raw sockets reset the stub / poison the port).
#  - No bulk memory reads (trace5 reads <= 20 bytes per frame).
#  - Never send raw 0x03.
#  - melonDS pauses while gdb is attached; detach resumes it.
#  - Clean /tmp/melonds_launch*.log if the stub froze.
#
# Usage: sh tools/run_map_collision_trace5.sh [trace_limit_seconds]
# Output: analysis/reports/map_collision_trace5.log (+ .gdb for gdb's stderr)
set -u

LIMIT=${1:-20}
ROM="roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds"
TRACE_LOG="analysis/reports/map_collision_trace5.log"
GDB_LOG="analysis/reports/map_collision_trace5.log.gdb"
MLOG="/tmp/melonds_l4e.log"

if [ ! -f "$ROM" ]; then
    echo "ERROR: ROM not found: $ROM" >&2
    exit 1
fi

# Clean stale frozen-stub logs from previous sessions
rm -f /tmp/melonds_launch*.log 2>/dev/null

# Launch melonDS (Qt GUI; needs DISPLAY). Background it.
melonDS "$ROM" > "$MLOG" 2>&1 &
MPID=$!
echo "melonDS started (pid $MPID); giving the GDB stub time to come up..."
sleep 4

# Run gdb under timeout. Retry a few times if the stub wasn't ready yet.
attempt=1
while [ $attempt -le 3 ]; do
    echo "gdb attempt $attempt (TRACE_LIMIT=${LIMIT}s)..."
    TRACE_LIMIT="$LIMIT" TRACE_LOG="$TRACE_LOG" \
    timeout $((LIMIT + 40)) gdb --batch \
        -ex 'set architecture arm' \
        -ex 'set pagination off' \
        -ex 'set confirm off' \
        -ex 'target remote localhost:3335' \
        -ex 'source tools/trace_map_collision5.py' \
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
    head -40 "$TRACE_LOG"
else
    echo "(no trace log produced)"
fi

# Stop melonDS
kill "$MPID" 2>/dev/null
sleep 1
kill -9 "$MPID" 2>/dev/null
wait "$MPID" 2>/dev/null
echo "melonDS stopped."

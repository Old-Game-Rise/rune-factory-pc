#!/bin/sh
# Task I6b: trace title-screen FS opens via the melonDS GDB stub (batch).
#
# Launches melonDS with the Rune Factory ROM, attaches gdb (ARM, port 3335),
# sources tools/trace_title.py which breaks on FS_ConvertPathToFileID /
# FS_OpenFileFast and logs paths+ids until TRACE_LIMIT seconds elapse, then
# detaches and stops melonDS.
#
# Safety rules (from STATE.md melonDS caveats):
#  - ONLY gdb connects (raw sockets reset the stub / poison the port).
#  - No bulk memory reads (trace_title.py reads <=96 bytes per hit).
#  - Never send raw 0x03.
#  - Clean /tmp/melonds_launch*.log if the stub froze.
#
# Usage: sh tools/run_title_trace.sh [trace_limit_seconds]
# Output: analysis/reports/title_trace_raw.log (+ .gdb for gdb's own stderr)
set -u

LIMIT=${1:-90}
ROM="roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds"
TRACE_LOG="analysis/reports/title_trace_raw.log"
GDB_LOG="analysis/reports/title_trace_raw.log.gdb"
MLOG="/tmp/melonds_i6b.log"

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
        -ex 'source tools/trace_title.py' \
        > "$GDB_LOG" 2>&1
    rc=$?
    echo "gdb exited rc=$rc"
    # If gdb could not connect at all, the trace log won't exist / be empty
    # and gdb's log will show a connection error -> retry.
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
    cat "$TRACE_LOG"
else
    echo "(no trace log produced)"
fi

# Stop melonDS
kill "$MPID" 2>/dev/null
sleep 1
kill -9 "$MPID" 2>/dev/null
wait "$MPID" 2>/dev/null
echo "melonDS stopped."
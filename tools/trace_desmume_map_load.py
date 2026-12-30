# Task M2 follow-up: capture the destination .map file_id during a real
# door/warp transition, to resolve the evt->map mapping (evt_field_trace.md §8).
#
# Two Z0 breakpoints (DeSmuME stub handles multiple):
#   A) FUN_02018654 entry (0x02018654): high-level FS loader. r1 = file_id.
#   B) FS_OpenFileFast  (0x020b9414): universal chokepoint. r2 = file_id.
#      (called as FUN_020b9414(struct, archive, file_id) from the wrapper)
#
# On every hit, log the file_id + lr (caller) + a short stack scan.
# Correlate captured file_ids with extracted/fs/manifest.json to find the
# destination .map for the evt=2 farm door.
#
# The user must:
#   1. Boot to a MAP (farm),
#   2. Walk to the house side-wall trigger (evt=2 record),
#   3. Press INTO the wall / trigger the transition.
#
# DeSmuME constraints (verified 2026-12-28/29):
#  - Z0 instruction breakpoints work; hardware watchpoints do NOT (crash gdb).
#  - No detach packet -> runner kills the emulator instead.
#  - set can-use-hw-watchpoints 0 required.
#
# Usage: TRACE_LIMIT=.. TRACE_LOG=.. FS_BUDGET=.. gdb --batch ... \
#        -ex 'source tools/trace_desmume_map_load.py'
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "300"))
OUTPATH = os.environ.get("TRACE_LOG",
                         "analysis/reports/map_load_trace.log")
FS_BUDGET = int(os.environ.get("FS_BUDGET", "60"))

FS_LOAD_ENTRY = 0x02018654     # FUN_02018654; r1 = file_id
FS_OPEN_FAST  = 0x020b9414     # FS_OpenFileFast; r2 = file_id
VALID_LO, VALID_HI = 0x02000000, 0x03000000

_out = open(OUTPATH, "w")
_hits = [0]


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "little")


def reg(name):
    try:
        return int(gdb.parse_and_eval("$" + name))
    except Exception:
        return None


def stack_scan(sp, depth=8):
    """Scan stack words for code-like values (potential return addresses)."""
    addrs = []
    try:
        blob = rd(sp, depth * 4)
    except Exception:
        return addrs
    for i in range(depth):
        v = u32(blob, i * 4)
        if 0x02000000 <= v < 0x02122db8:
            addrs.append(v)
    return addrs


log("attached; bp Z0@%#010x (FUN_02018654) + %#010x (FS_OpenFileFast); budget %d; limit %.0fs"
    % (FS_LOAD_ENTRY, FS_OPEN_FAST, FS_BUDGET, LIMIT))
log(">>> Boot to a MAP (farm), walk to the house side-wall trigger, and")
log(">>> PRESS INTO THE WALL to trigger the transition. Every FS open is logged.")
log(">>> Correlate file_ids with extracted/fs/manifest.json afterwards.")

gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("break *0x%08x" % FS_LOAD_ENTRY)
gdb.execute("break *0x%08x" % FS_OPEN_FAST)

while _hits[0] < FS_BUDGET and time.time() - START < LIMIT:
    try:
        gdb.execute("continue")
    except Exception as e:
        log("continue failed (stopping trap loop): %s" % e)
        break
    _hits[0] += 1
    pc = reg("pc")
    lr = reg("lr")
    r0 = reg("r0")
    r1 = reg("r1")
    r2 = reg("r2")
    r3 = reg("r3")
    sp = reg("sp")
    # Determine which breakpoint and the file_id
    if pc == FS_LOAD_ENTRY:
        fid = r1
        tag = "LOAD"
    elif pc == FS_OPEN_FAST:
        fid = r2
        tag = "OPEN"
    else:
        fid = None
        tag = "???"
    line = "FS-HIT #%d [%s] pc=%#010x r0=%#010x r1=%#010x r2=%#010x r3=%#010x lr=%#010x" % (
        _hits[0], tag, pc or 0, r0 or 0, r1 or 0, r2 or 0, r3 or 0, lr or 0)
    if fid is not None:
        line += "  file_id=%d (0x%x)" % (fid, fid)
    log(line)
    # stack scan for backtrace clues
    if sp:
        addrs = stack_scan(sp)
        if addrs:
            log("  stack code-words: %s" % " ".join(hex(a) for a in addrs[:6]))

log("FINAL: hits=%d" % _hits[0])
if _hits[0] == 0:
    log("NOTE: no FS loads captured. Ensure you reached a MAP and triggered")
    log("      a door/warp transition (press into the trigger wall).")
_out.close()
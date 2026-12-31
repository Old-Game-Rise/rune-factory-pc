# Task M4a: Event interpreter trace via BL-in-function breakpoint.
#
# Strategy: Set a Z0 breakpoint at FUN_02021f98 (transition executor entry).
# When hit, scan the function body for all BL instructions and set temporary
# breakpoints at each, logging the target + registers on every hit.
# This captures the full call tree of the transition executor, which should
# include the event script interpreter when a dialogue/event fires.
#
# DeSmuME constraints:
#  - Z0 instruction breakpoints work; hardware watchpoints do NOT.
#  - No detach packet -> runner kills emulator.
#  - Limited breakpoint slots (~16-32 depending on stub version).
#
# Alternative simpler approach (used here): just break at FUN_02021f98 entry
# and dump the full backtrace + stack scan. If the user triggers multiple
# events, we get multiple captures with different call paths.
#
# Usage: TRACE_LIMIT=.. TRACE_LOG=.. gdb --batch ... \
#        -ex 'source tools/trace_desmume_event.py'
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "300"))
OUTPATH = os.environ.get("TRACE_LOG",
                         "analysis/reports/event_trace.log")

TRANSITION_EXECUTOR = 0x02021f98   # FUN_02021f98
INTERACTION_SM = 0x02021b34        # FUN_02021b34 (calls transition executor)
MAP_STATE_UPDATE = 0x02020f88      # FUN_02020f88 (calls interaction SM)
VALID_LO, VALID_HI = 0x02000000, 0x03000000

MAX_HITS = 200  # safety limit

_out = open(OUTPATH, "w")
_hits = [0]


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    try:
        return bytes(gdb.selected_inferior().read_memory(addr, size))
    except Exception:
        return b'\x00' * size


def u32(b, o=0):
    if o + 4 > len(b):
        return 0
    return int.from_bytes(b[o:o + 4], "little")


def reg(name):
    try:
        return int(gdb.parse_and_eval("$" + name))
    except Exception:
        return None


def stack_scan(sp, depth=16):
    """Scan stack words for code-like values (potential return addresses)."""
    addrs = []
    blob = rd(sp, depth * 4)
    for i in range(depth):
        v = u32(blob, i * 4)
        if VALID_LO <= v < VALID_HI:
            addrs.append(v)
    return addrs


log("attached; bp Z0@%#010x (transition executor entry); budget %d; limit %.0fs"
    % (TRANSITION_EXECUTOR, MAX_HITS, LIMIT))
log(">>> Boot to a MAP, talk to an NPC (press A) or enter/exit a building.")
log(">>> Each transition/dialogue trigger will be captured here.")

gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("break *0x%08x" % TRANSITION_EXECUTOR)

while _hits[0] < MAX_HITS and time.time() - START < LIMIT:
    try:
        gdb.execute("continue")
    except Exception as e:
        log("continue failed (stopping): %s" % e)
        break
    _hits[0] += 1
    pc = reg("pc")
    lr = reg("lr")
    r0 = reg("r0")
    r1 = reg("r1")
    r2 = reg("r2")
    r3 = reg("r3")
    sp = reg("sp")
    
    log("HIT #%d pc=%#010x lr=%#010x" % (_hits[0], pc or 0, lr or 0))
    log("  r0=%#010x r1=%#010x r2=%#010x r3=%#010x sp=%#010x" %
        (r0 or 0, r1 or 0, r2 or 0, r3 or 0, sp or 0))
    
    # Stack scan for backtrace
    if sp:
        addrs = stack_scan(sp)
        if addrs:
            log("  stack code-words: %s" % " ".join(hex(a) for a in addrs[:10]))
    
    # Read first few bytes at r0/r1 to see if they point to event data
    for rn, rv in [("r0", r0), ("r1", r1), ("r2", r2)]:
        if rv and VALID_LO <= rv < VALID_HI:
            data = rd(rv, 16)
            hex_str = ' '.join(f'{b:02x}' for b in data)
            ascii_str = ''.join(chr(b) if 32 <= b < 127 else '.' for b in data)
            log("  %s -> [%s]  %s" % (rn, hex_str, ascii_str))

log("FINAL: hits=%d" % _hits[0])
if _hits[0] == 0:
    log("NOTE: no transitions captured. Talk to an NPC or enter a building.")
_out.close()
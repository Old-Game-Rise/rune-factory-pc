# Task M1b: capture the walkability layer struct + data at runtime.
#
# Breakpoint at 0x020826dc (the probe wrapper's `bl 0x0203a6d8`):
#   at this PC, r0 = layer-struct ptr, r1 = ent X, r2 = ent Z.
#   layer struct = {u16 width, u16 height, u32 *data}  (probe 0x0203a6d8).
# On the first valid hit we dump width/height/data-ptr and the full 2-bpp
# data blob (height*(width>>2) bytes, capped) as hex, so the layer can be
# decoded offline and matched against the .map file.
#
# Z0 instruction-breakpoint technique (proven in M1a; watchpoints are broken
# on this stub). The user must boot to a MAP and walk a few steps so the
# player-vs-terrain probe fires.
#
# Usage: TRACE_LIMIT=.. TRACE_LOG=.. WALK_BUDGET=.. gdb --batch ... \
#        -ex 'source tools/trace_desmume_walkability.py'
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "240"))
OUTPATH = os.environ.get("TRACE_LOG",
                         "analysis/reports/map_walkability_layer.log")
WALK_BUDGET = int(os.environ.get("WALK_BUDGET", "3"))
DATA_CAP = int(os.environ.get("DATA_CAP", "65536"))

PROBE_CALL = 0x020826DC          # runtime; wrapper's bl to 0x0203a6d8
VALID_LO, VALID_HI = 0x02000000, 0x03000000   # plausible RAM range

_out = open(OUTPATH, "w")
_hits = [0]


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


def u16(b, o=0):
    return int.from_bytes(b[o:o + 2], "little")


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "little")


def reg(name):
    try:
        return int(gdb.parse_and_eval("$" + name))
    except Exception:
        return None


def dump_layer(layer, x, z, lr):
    """Read the layer struct and dump width/height/data + data blob."""
    hdr = rd(layer, 8)
    width = u16(hdr, 0)
    height = u16(hdr, 2)
    data = u32(hdr, 4)
    log("  layer=%#010x width=%d height=%d data=%#010x (x=%d z=%d lr=%#010x)"
        % (layer, width, height, data, x, z, lr))
    if not (1 <= width <= 4096 and 1 <= height <= 4096):
        log("  SKIP: implausible width/height (layer not filled yet?)")
        return False
    if not (VALID_LO <= data < VALID_HI):
        log("  SKIP: data ptr out of RAM range")
        return False
    # data size from the confirmed indexing: rows=height, cols=width>>2 bytes
    cols = max(1, width >> 2)
    size = min(height * cols, DATA_CAP)
    log("  dumping %d data bytes (height*cols=%d, capped %d) ..."
        % (size, height * cols, DATA_CAP))
    try:
        blob = rd(data, size)
    except Exception as e:
        log("  data read failed: %s" % e)
        return False
    # hex dump, 32 bytes/line
    for i in range(0, len(blob), 32):
        chunk = blob[i:i + 32]
        log("  DATA+%06x: %s" % (i, chunk.hex()))
    log("  === layer dump complete (%d bytes) ===" % len(blob))
    return True


log("attached; bp Z0@%#010x (player terrain probe call); budget %d; limit %.0fs"
    % (PROBE_CALL, WALK_BUDGET, LIMIT))
log(">>> Boot to a MAP, then WALK A FEW STEPS. The probe fires on the first")
log(">>> player-vs-terrain check; the layer struct + data dump once, then stop.")

gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("break *0x%08x" % PROBE_CALL)

done = False
while _hits[0] < WALK_BUDGET and time.time() - START < LIMIT and not done:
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
    log("HIT #%d pc=%#010x lr=%#010x r0=%#010x r1=%d r2=%d"
        % (_hits[0], pc or 0, lr or 0, r0 or 0, r1 or 0, r2 or 0))
    if r0 and VALID_LO <= r0 < VALID_HI:
        try:
            if dump_layer(r0, r1 or 0, r2 or 0, lr or 0):
                done = True   # got a valid layer; one dump is enough
        except Exception as e:
            log("  dump_layer failed: %s" % e)

log("FINAL: hits=%d dumped=%s" % (_hits[0], done))
if not done:
    log("NOTE: no valid layer captured. Ensure you reached a MAP and walked;")
    log("      the probe only fires on player-vs-terrain checks on a map.")
_out.close()

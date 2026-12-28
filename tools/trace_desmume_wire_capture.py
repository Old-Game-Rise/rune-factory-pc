# Task L4 Phase 2n diagnostic: capture raw GDB<->DeSmuME wire traffic during
# the ent-write watchpoint trap, to see why gdb logs no WATCH lines even though
# the stub stalls (STALL/UNSTALL) on watchpoint hits.
#
# Uses the SAFE plain-bp approach (no Python anchor handler, watchpoints created
# from the main flow, EntWatch handlers always return False). Run with
# 'set debug remote 1' so every packet is logged.
import gdb
import time
import os

START = time.time()
OUTPATH = os.environ.get("TRACE_LOG",
                         "analysis/reports/map_collision_wire_capture.log")
TRAP_BUDGET = int(os.environ.get("TRAP_BUDGET", "3"))
MAP_UPDATE = 0x02020F88
_ent = [0]
_all_watches = []

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


class EntWatch(gdb.Breakpoint):
    def __init__(self, base, off, name):
        super().__init__("*(int*)0x%08x" % (base + off),
                         type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_WRITE)
        self.name = name
        self.hits = 0

    def stop(self):
        self.hits += 1
        total = sum(w.hits for w in _all_watches)
        log("WATCH %s trap #%d (total %d/%d) addr=0x%08x"
            % (self.name, self.hits, total, TRAP_BUDGET, self.base))
        return False   # NEVER True (crashes gdb 18.1)


# ---- Phase A: plain-bp anchor + main-flow polling loop ----
log("attached; wire capture on (plain-bp anchor)")
gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("set can-use-hw-watchpoints 0")
gdb.execute("break *0x%08x" % MAP_UPDATE)

ent = 0
polls = 0
while time.time() - START < 60:
    gdb.execute("continue")
    polls += 1
    try:
        ctx = int(gdb.parse_and_eval("$r0"))
        ent = u32(rd(ctx + 0x28, 4))
    except Exception as e:
        log("anchor read failed: %s" % e)
        ent = 0
    if 0x02000000 <= ent < 0x03000000:
        break
    try:
        gdb.execute("delete")
    except Exception:
        pass
    gdb.execute("break *0x%08x" % MAP_UPDATE)

if not (0x02000000 <= ent < 0x03000000):
    log("anchor expired; no valid ent")
    _out.close()
    raise SystemExit(0)

_ent[0] = ent
log("ANCHOR READY ent=0x%08x (polls=%d)" % (ent, polls))

# ---- Phase B: watchpoints from the MAIN flow ----
try:
    gdb.execute("delete")
except Exception:
    pass
_all_watches.append(EntWatch(ent, 0x00, "X"))
_all_watches.append(EntWatch(ent, 0x08, "Z"))
log(">>> watchpoints ARMED. Walk into a wall. Wire traffic logged by gdb.")
gdb.execute("continue")
log("continue returned; watch hits=%s" % [w.hits for w in _all_watches])
_out.close()
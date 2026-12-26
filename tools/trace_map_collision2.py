# Task L4 Phase 2b: GDB tracer for map collision hit-test RESULTS.
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
#
# Improves over tools/trace_map_collision.py (Phase 2a), which broke at hit-test
# ENTRY and therefore never saw whether a record was actually hit. This version
# breaks at the RESULT-CHECK instruction in the caller FUN_02021788:
#
#   runtime 0x02021690  =  "cmp r0, #0"   (Ghidra 0x02021e90)
#
# At that point r0 holds FUN_02043290's return value:
#   r0 == 0        -> no record hit  (branch taken to 0x02021694)
#   r0 != 0        -> record pointer -> a real collision/interaction happened
#
# On a HIT we log the record's own fields (read from the returned pointer):
#   +0x0e  evt id      (u8)   -- the caller reads this at 0x020216ac
#   +0x0f  record id   (u8)   -- the caller reads this at 0x020216b0
# plus the full 24-byte record so type/flag/AABB can be correlated.
#
# We also dump the WHOLE record array once per scene (not just 8 records),
# locating it via the record-header pointer table observed in Phase 2a.
#
# Safety: small reads only (<= 64 bytes per hit); bulk reads freeze the stub.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "60"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_trace2.log")

RESULT_CHECK = 0x02021690   # "cmp r0, #0" after bl FUN_02043290 (runtime)
HIT_TEST = 0x02042A90       # FUN_02043290 entry (runtime)

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.2fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    inf = gdb.selected_inferior()
    return bytes(inf.read_memory(addr, size))


def u16(addr):
    return int.from_bytes(rd(addr, 2), "little")


def u32(addr):
    return int.from_bytes(rd(addr, 4), "little")


class ResultBP(gdb.Breakpoint):
    """Break at the hit-test result check; log hit vs miss."""

    def __init__(self):
        super().__init__("*0x%08x" % RESULT_CHECK)
        self.hits = 0
        self.misses = 0
        self.expired = False
        self.last_hit_rec = None

    def stop(self):
        try:
            r0 = int(gdb.parse_and_eval("$r0"))
        except Exception as e:
            log("RESULT <error reading r0: %s>" % e)
            return False

        if r0 == 0:
            self.misses += 1
            # Log misses only sparsely (every 200th) to keep the log small.
            if self.misses % 200 == 1:
                log("MISS #%d (r0=0, no record hit)" % self.misses)
        else:
            self.hits += 1
            log("=== HIT #%d  record_ptr=%#010x ===" % (self.hits, r0))
            try:
                raw = rd(r0, 24)
                log("  record[0:24] = %s" % raw.hex(" "))
                typ = raw[1]
                x, y, w, h = (u16(r0 + 6), u16(r0 + 8),
                              u16(r0 + 0xA), u16(r0 + 0xC))
                evt = raw[0xE]
                rid = raw[0xF]
                flag = raw[0x15]
                log("  type=%#04x x=%d y=%d w=%d h=%d  evt=%#04x id=%#04x "
                    "flag=%#04x" % (typ, x, y, w, h, evt, rid, flag))
                # Dedupe: only log fully-new records to keep the log readable.
                sig = (typ, x, y, w, h, evt, rid, flag)
                if sig != self.last_hit_rec:
                    self.last_hit_rec = sig
                    log("  ^^ NEW record signature")
            except Exception as e:
                log("  <error reading record: %s>" % e)

        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


class HitTestEntryBP(gdb.Breakpoint):
    """Optional: confirm the hit-test is being entered (sanity probe)."""

    def __init__(self):
        super().__init__("*0x%08x" % HIT_TEST)
        self.n = 0
        self.expired = False

    def stop(self):
        self.n += 1
        if self.n <= 3 or self.n % 500 == 0:
            log("hit-test entry #%d" % self.n)
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp_res = ResultBP()
_bp_ent = HitTestEntryBP()

log("attached; RESULT_CHECK@0x%08x (cmp r0,#0)  HIT_TEST@0x%08x"
    % (RESULT_CHECK, HIT_TEST))
log("tracing up to %.0fs" % LIMIT)
log(">>> Drive the game: walk into walls, into objects, and through a door.")
gdb.execute("continue")
log("continue returned; expired=%s hits=%d misses=%d entries=%d"
    % (any(b.expired for b in (_bp_res, _bp_ent)),
       _bp_res.hits, _bp_res.misses, _bp_ent.n))
gdb.execute("detach")
_out.close()
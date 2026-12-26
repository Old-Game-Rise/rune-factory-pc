# Task L4 Phase 2c: GDB tracer for map collision hit-test RESULTS (normal boot).
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
#
# Same mechanism as tools/trace_map_collision2.py (Phase 2b): break at the
# RESULT CHECK in the caller FUN_02021788:
#
#   runtime 0x02021690  =  "cmp r0, #0"   (Ghidra 0x02021e90)
#
# r0 == 0 -> miss; r0 != 0 -> record pointer (a real hit).
#
# Differences from Phase 2b, aimed at a NORMAL BOOT (no emulator save state):
#  - Logs EVERY distinct record signature (not just the first), so walking
#    through several areas samples records beyond idx 0.
#  - Counts hits/misses per record so repeated contact with the same record is
#    visible but not spammy.
#  - Raises TRACE_LIMIT default to 180 s (a normal boot + several areas takes
#    longer than a save-state jump).
#  - Logs a running summary every 30 s so a long run is still readable.
#
# Safety: small reads only (<= 24 bytes per hit); bulk reads freeze the stub.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "180"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_trace3.log")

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


class ResultBP(gdb.Breakpoint):
    """Break at the hit-test result check; log every distinct hit record."""

    def __init__(self):
        super().__init__("*0x%08x" % RESULT_CHECK)
        self.hits = 0
        self.misses = 0
        self.expired = False
        self.seen = {}          # signature -> hit count
        self.last_summary = 0.0

    def stop(self):
        now = time.time()
        try:
            r0 = int(gdb.parse_and_eval("$r0"))
        except Exception as e:
            log("RESULT <error reading r0: %s>" % e)
            return False

        if r0 == 0:
            self.misses += 1
        else:
            self.hits += 1
            try:
                raw = rd(r0, 24)
                typ = raw[1]
                x, y, w, h = (u16(r0 + 6), u16(r0 + 8),
                              u16(r0 + 0xA), u16(r0 + 0xC))
                evt = raw[0xE]
                rid = raw[0xF]
                flag = raw[0x15]
                sig = (typ, x, y, w, h, evt, rid, flag)
                n = self.seen.get(sig, 0) + 1
                self.seen[sig] = n
                log("HIT #%d  ptr=%#010x  type=%#04x x=%d y=%d w=%d h=%d "
                    "evt=%#04x id=%#04x flag=%#04x  (contact #%d)"
                    % (self.hits, r0, typ, x, y, w, h, evt, rid, flag, n))
                if n == 1:
                    log("   NEW record: raw=%s" % raw.hex(" "))
            except Exception as e:
                log("HIT #%d <error reading record: %s>" % (self.hits, e))

        # Periodic summary so a long run stays readable.
        if now - self.last_summary >= 30.0:
            self.last_summary = now
            log("--- summary: %d distinct records, %d hits, %d misses ---"
                % (len(self.seen), self.hits, self.misses))

        if now - START > LIMIT:
            self.expired = True
            return True
        return False


class HitTestEntryBP(gdb.Breakpoint):
    """Sanity probe: confirms the hit-test is being entered."""

    def __init__(self):
        super().__init__("*0x%08x" % HIT_TEST)
        self.n = 0
        self.expired = False

    def stop(self):
        self.n += 1
        if self.n <= 3 or self.n % 1000 == 0:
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
log(">>> NORMAL BOOT: start a new game / load from the in-game menu, then")
log(">>> walk through several areas (farm, town, dungeon) and bump into walls,")
log(">>> objects, doors, and crops. Every distinct record hit is logged.")
gdb.execute("continue")
log("continue returned; expired=%s hits=%d misses=%d distinct=%d entries=%d"
    % (any(b.expired for b in (_bp_res, _bp_ent)),
       _bp_res.hits, _bp_res.misses, len(_bp_res.seen), _bp_ent.n))
log("=== distinct records hit ===")
for sig, n in sorted(_bp_res.seen.items(), key=lambda kv: -kv[1]):
    typ, x, y, w, h, evt, rid, flag = sig
    log("  type=%#04x x=%5d y=%5d w=%4d h=%4d evt=%#04x id=%#04x "
        "flag=%#04x  contacts=%d" % (typ, x, y, w, h, evt, rid, flag, n))
gdb.execute("detach")
_out.close()
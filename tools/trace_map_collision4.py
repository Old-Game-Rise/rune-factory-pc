# Task L4 Phase 2d: GDB tracer for terrain-blocking detection (wall-only session).
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
#
# Strategy: the user runs a SHORT session (a few seconds) where they ONLY hit
# walls/terrain -- no doors, no objects, no tools. This isolates the terrain
# blocking path. We set breakpoints on candidate movement/collision functions
# and log every call with registers + a small memory snapshot, so we can see
# which function is actually consulted when the player is blocked.
#
# Candidate functions (runtime addresses = Ghidra - 0x800):
#   0x02020f88  FUN_02021788  map-state update (entry; liveness probe)
#   0x02021690  result-check  cmp r0,#0 after bl FUN_02043290 (interactable hit)
#   0x02041868  FUN_02042068  bounds-checked cursor step (may gate movement)
#   0x0205cc28  FUN_0205d428  projection (called by movement candidates)
#
# Because we don't yet know the exact movement function, this tracer logs
# EVERY hit-test result (hit vs miss) AND samples the player position fields
# from the map context so we can correlate "blocked" frames with position
# deltas. If the player is blocked, position should NOT change across frames
# while input is held.
#
# Safety: small reads only (<= 32 bytes per hit); bulk reads freeze the stub.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "20"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_trace4.log")

RESULT_CHECK = 0x02021690   # cmp r0,#0 after bl FUN_02043290
MAP_UPDATE = 0x02020F88     # FUN_02021788 entry
CURSOR_STEP = 0x02041868    # FUN_02042068 bounds-checked step

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    inf = gdb.selected_inferior()
    return bytes(inf.read_memory(addr, size))


class ResultBP(gdb.Breakpoint):
    """Log every interactable hit-test result (hit vs miss)."""

    def __init__(self):
        super().__init__("*0x%08x" % RESULT_CHECK)
        self.hits = 0
        self.misses = 0
        self.expired = False

    def stop(self):
        try:
            r0 = int(gdb.parse_and_eval("$r0"))
        except Exception as e:
            log("RESULT <error: %s>" % e)
            return False
        if r0 == 0:
            self.misses += 1
        else:
            self.hits += 1
            try:
                raw = rd(r0, 24)
                typ = raw[1]
                x = int.from_bytes(raw[6:8], "little")
                y = int.from_bytes(raw[8:10], "little")
                w = int.from_bytes(raw[10:12], "little")
                h = int.from_bytes(raw[12:14], "little")
                evt = raw[0xE]
                log("INTERACT-HIT #%d type=%#04x %d,%d %dx%d evt=%#04x"
                    % (self.hits, typ, x, y, w, h, evt))
            except Exception as e:
                log("INTERACT-HIT #%d <error: %s>" % (self.hits, e))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


class MapUpdateBP(gdb.Breakpoint):
    """Liveness probe + sample player position fields from the map context.

    r0 at entry = ctx pointer. We sample a few candidate position fields
    (HYPOTHESIS offsets) to see if they change frame-to-frame. If the player
    is blocked by terrain, position should freeze while input is held.
    """

    def __init__(self):
        super().__init__("*0x%08x" % MAP_UPDATE)
        self.n = 0
        self.expired = False
        self.last_pos = None
        self.pos_field = 0x28   # *(ctx+0x28) is used as the cursor/entity ptr

    def stop(self):
        self.n += 1
        try:
            ctx = int(gdb.parse_and_eval("$r0"))
            # Sample the entity/cursor pointer and a few dwords around it.
            ent = int.from_bytes(rd(ctx + self.pos_field, 4), "little")
            if 0x02000000 <= ent < 0x03000000:
                snap = rd(ent, 16).hex(" ")
            else:
                snap = "<bad ptr %#010x>" % ent
            if self.n <= 5 or self.n % 30 == 0:
                log("MAPUPDATE #%d ctx=%#010x ent=%#010x ent[0:16]=%s"
                    % (self.n, ctx, ent, snap))
            # Detect position freeze: if ent[0:8] unchanged across frames
            if snap != "<bad ptr %#010x>" % ent:
                if self.last_pos is not None and snap == self.last_pos:
                    if self.n % 30 == 0:
                        log("  (position frozen -- possibly blocked)")
                self.last_pos = snap
        except Exception as e:
            log("MAPUPDATE #%d <error: %s>" % (self.n, e))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


class CursorStepBP(gdb.Breakpoint):
    """Log calls to the bounds-checked cursor step (may gate movement)."""

    def __init__(self):
        super().__init__("*0x%08x" % CURSOR_STEP)
        self.n = 0
        self.expired = False

    def stop(self):
        self.n += 1
        if self.n <= 5 or self.n % 100 == 0:
            try:
                r0 = int(gdb.parse_and_eval("$r0"))
                r1 = int(gdb.parse_and_eval("$r1"))
                r2 = int(gdb.parse_and_eval("$r2"))
                r3 = int(gdb.parse_and_eval("$r3"))
                log("CURSORSTEP #%d r0=%#010x r1=%#010x r2=%#010x r3=%#010x"
                    % (self.n, r0, r1, r2, r3))
            except Exception as e:
                log("CURSORSTEP #%d <error: %s>" % (self.n, e))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp_res = ResultBP()
_bp_map = MapUpdateBP()
_bp_cur = CursorStepBP()

log("attached; RESULT@0x%08x MAPUPDATE@0x%08x CURSORSTEP@0x%08x"
    % (RESULT_CHECK, MAP_UPDATE, CURSOR_STEP))
log("tracing up to %.0fs" % LIMIT)
log(">>> WALL-ONLY SESSION: walk into a wall and HOLD the direction against it.")
log(">>> Do NOT touch doors, objects, or tools. Just press into the wall.")
gdb.execute("continue")
log("continue returned; expired=%s interact_hits=%d misses=%d mapupdates=%d "
    "cursorsteps=%d"
    % (any(b.expired for b in (_bp_res, _bp_map, _bp_cur)),
       _bp_res.hits, _bp_res.misses, _bp_map.n, _bp_cur.n))
gdb.execute("detach")
_out.close()
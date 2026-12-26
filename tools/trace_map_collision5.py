# Task L4 Phase 2e: GDB tracer for terrain-blocking detection (wall-only session).
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
#
# Fixes the Phase 2d mistake: trace4 sampled ent[0:16] of *(ctx+0x28) and
# treated the whole block as "position", but those bytes include timers.
# Phase 2e samples the fields identified statically in FUN_02021788:
#
#   ctx+0x2d0  u16  cursor x        (written by FUN_02042068 cursor step)
#   ctx+0x2d2  u16  cursor y        (ditto)
#   ctx+0x2dc  u32  cursor-step result (0 = step rejected: off-screen/blocked)
#   ctx+0x28   ptr  player entity
#   ent+0x00   i32  world pos x?    (HYPOTHESIS: FUN_0205d428 projects ent[0..2])
#   ent+0x04   i32  world pos y?
#   ent+0x08   i32  world pos z?
#   ent+0x10   i32  direction/facing (nibble = (v >> 13) + 4 & 7 used as step dir)
#
# Freeze detection: world pos ent[0..2] unchanged across consecutive frames
# while the direction nibble is stable => player is blocked (wall).
# Cursor freeze alone is NOT proof (cursor is a per-frame derived output).
#
# Safety: small reads only (<= 32 bytes per frame); bulk reads freeze the stub.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "20"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_trace5.log")

RESULT_CHECK = 0x02021690   # cmp r0,#0 after bl FUN_02043290 (interactable hit)
MAP_UPDATE = 0x02020F88     # FUN_02021788 entry; r0 = ctx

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
    """Per-frame sampler: cursor fields + entity world pos + direction.

    r0 at entry = ctx pointer. Reads (all small):
      - ctx+0x2d0 .. 0x2dc  (12 bytes: cursor x/y, step result)
      - ctx+0x28            (4 bytes: entity pointer)
      - ent+0x00 .. 0x13    (20 bytes: world pos 0..2 + direction at +0x10)
    Logs a compact line every frame and flags position freezes.
    """

    def __init__(self):
        super().__init__("*0x%08x" % MAP_UPDATE)
        self.n = 0
        self.expired = False
        self.last_world = None
        self.last_dir = None
        self.dir_same = False
        self.freeze_frames = 0
        self.frozen_logged = False

    def stop(self):
        self.n += 1
        try:
            ctx = int(gdb.parse_and_eval("$r0"))
            cur = rd(ctx + 0x2D0, 12)
            cur_x = int.from_bytes(cur[0:2], "little")
            cur_y = int.from_bytes(cur[2:4], "little")
            step_res = int.from_bytes(cur[8:12], "little")
            ent = int.from_bytes(rd(ctx + 0x28, 4), "little")
            if not (0x02000000 <= ent < 0x03000000):
                log("MAPUPDATE #%d ctx=%#010x <bad ent ptr %#010x>"
                    % (self.n, ctx, ent))
                return self._expire()
            entblk = rd(ent, 20)
            wx = int.from_bytes(entblk[0:4], "little", signed=True)
            wy = int.from_bytes(entblk[4:8], "little", signed=True)
            wz = int.from_bytes(entblk[8:12], "little", signed=True)
            dirv = int.from_bytes(entblk[16:20], "little", signed=True)
            dirn = ((dirv >> 13) + 4) & 7
            world = (wx, wy, wz)

            # Freeze detection on world position with stable direction.
            frozen = False
            if self.last_world is not None:
                self.dir_same = (self.last_dir == dirn)
                if world == self.last_world:
                    self.freeze_frames += 1
                    if self.dir_same:
                        frozen = True
                else:
                    self.freeze_frames = 0
            self.last_world = world
            self.last_dir = dirn

            if frozen and not self.frozen_logged:
                self.frozen_logged = True
                log("FREEZE-START frame=%d world=(%d,%d,%d) dir=%d cur=(%d,%d) stepres=%d"
                    % (self.n, wx, wy, wz, dirn, cur_x, cur_y, step_res))
            elif not frozen and self.frozen_logged:
                self.frozen_logged = False
                log("FREEZE-END frame=%d (after %d frozen frames)"
                    % (self.n, self.freeze_frames))

            # Compact per-frame log (short lines; ~1200 lines per 20s is fine).
            log("F=%d cur=(%d,%d) stepres=%d ent=%#010x world=(%d,%d,%d) dir=%d(%#x)"
                % (self.n, cur_x, cur_y, step_res, ent, wx, wy, wz, dirn, dirv))
        except Exception as e:
            log("MAPUPDATE #%d <error: %s>" % (self.n, e))
        return self._expire()

    def _expire(self):
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp_res = ResultBP()
_bp_map = MapUpdateBP()

log("attached; RESULT@0x%08x MAPUPDATE@0x%08x" % (RESULT_CHECK, MAP_UPDATE))
log("tracing up to %.0fs" % LIMIT)
log(">>> WALL-ONLY SESSION: walk into a wall and HOLD the direction into it,")
log(">>> then walk away, repeat. Note when you start/stop pressing (real time).")
log(">>> Do NOT touch doors, objects, or tools.")
gdb.execute("continue")
log("continue returned; expired=%s interact_hits=%d misses=%d mapupdates=%d"
    % (any(b.expired for b in (_bp_res, _bp_map)),
       _bp_res.hits, _bp_res.misses, _bp_map.n))
gdb.execute("detach")
_out.close()

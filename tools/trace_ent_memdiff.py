# Task L4 Phase 2h: scoped per-frame memory trace (walk vs wall-press diff).
#
# This is the feasible version of a "full memory session". melonDS's GDB stub
# cannot single-step or hardware-watchpoint, so a true call-trace is impossible;
# instead we sample a window of RAM around the player entity every frame and
# diff walk vs freeze to surface any written blocked-flag / walkability cache.
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
# Per-frame anchor: MAP_UPDATE entry (runtime 0x02020F88), r0 = ctx.
#   ent = *(ctx+0x28)
#   world pos = ent[0..2] (i32), direction = ent[0x10]
# Window dumped: ent-0x40 .. ent+0x100 (320 B/frame; small reads keep stub alive).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "5"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_memdiff.log")
MAP_UPDATE = 0x02020F88
WIN_LO, WIN_HI = -0x40, 0x100

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


class FrameBP(gdb.Breakpoint):
    def __init__(self):
        super().__init__("*0x%08x" % MAP_UPDATE)
        self.n = 0
        self.expired = False
        self.last_world = None
        self.last_dir = None
        self.freeze = 0
        self.frozen_logged = False
        self.windows = {}  # frame -> window bytes (kept for freeze boundaries)

    def stop(self):
        self.n += 1
        try:
            ctx = int(gdb.parse_and_eval("$r0"))
            ent = int.from_bytes(rd(ctx + 0x28, 4), "little")
            if not (0x02000000 <= ent < 0x03000000):
                log("F=%d <bad ent %#010x>" % (self.n, ent))
                return self._expire()
            blk = rd(ent, 0x14)
            wx = int.from_bytes(blk[0:4], "little", signed=True)
            wy = int.from_bytes(blk[4:8], "little", signed=True)
            wz = int.from_bytes(blk[8:12], "little", signed=True)
            dirv = int.from_bytes(blk[16:20], "little", signed=True)
            dirn = ((dirv >> 13) + 4) & 7
            win = rd(ent + WIN_LO, WIN_HI - WIN_LO)

            frozen = False
            if self.last_world is not None:
                same_dir = (self.last_dir == dirn)
                if (wx, wy, wz) == self.last_world:
                    self.freeze += 1
                    if same_dir:
                        frozen = True
                else:
                    self.freeze = 0
            self.last_world = (wx, wy, wz)
            self.last_dir = dirn

            if frozen and not self.frozen_logged:
                self.frozen_logged = True
                log("FREEZE-START F=%d world=(%d,%d,%d) dir=%d" % (self.n, wx, wy, wz, dirn))
                self.windows["freeze_start_%d" % self.n] = win
            elif not frozen and self.frozen_logged:
                self.frozen_logged = False
                log("FREEZE-END F=%d (after %d frames)" % (self.n, self.freeze))
                self.windows["freeze_end_%d" % self.n] = win
            else:
                log("F=%d world=(%d,%d,%d) dir=%d" % (self.n, wx, wy, wz, dirn))
        except Exception as e:
            log("F=%d <error: %s>" % (self.n, e))
        return self._expire()

    def _expire(self):
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp = FrameBP()
log("attached; MAPUPDATE@0x%08x limit=%.0fs window=[ent%+d,ent%+d)"
    % (MAP_UPDATE, LIMIT, WIN_LO, WIN_HI))
log(">>> WALK 2s, then PRESS INTO A WALL ~2s, release, repeat. Note real times.")
gdb.execute("continue")
# Emit stored boundary windows as hex for offline diffing.
for k, v in _bp.windows.items():
    log("WINDOW %s %s" % (k, v.hex()))
log("done frames=%d expired=%s" % (_bp.n, _bp.expired))
gdb.execute("detach")
_out.close()
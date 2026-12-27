# Task L4 Phase 2h: candidate-breakpoint trace.
#
# Sets a SW breakpoint on each candidate writer (runtime addr) plus the
# per-frame map-update anchor. The anchor, once per frame, reports the
# per-frame delta of each candidate's hit count together with whether the
# entity world position changed. The true writer fires on movement frames and
# its position store stops during a wall-press freeze.
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "12"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_candbp.log")
MAP_UPDATE = 0x02020F88
# runtime addresses of the unverified static candidates.
# Overridable via env CAND_ADDRS (comma-separated hex) to test subsets.
_DEFAULT = {
    0x020B81E0: "c_b81e0",
    0x020A0580: "c_a0580",
    0x020993DC: "c_993dc",
    0x0202BE98: "c_2be98",
    0x02055360: "c_55360",
}
if "CAND_ADDRS" in os.environ:
    _env = os.environ["CAND_ADDRS"].strip()
    CANDS = {int(a, 16): "c%d" % i for i, a in enumerate(_env.split(",")) if a.strip()}
else:
    CANDS = _DEFAULT

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


class CandBP(gdb.Breakpoint):
    def __init__(self, addr, name):
        super().__init__("*0x%08x" % addr)
        self.name = name
        self.count = 0

    def stop(self):
        self.count += 1
        return False  # never stop execution, just count


class Anchor(gdb.Breakpoint):
    """Once per frame: report per-candidate hit deltas + world-pos change."""

    def __init__(self, cands):
        super().__init__("*0x%08x" % MAP_UPDATE)
        self.n = 0
        self.expired = False
        self.last_world = None
        self.cands = cands
        self.prev = {bp.name: 0 for bp in cands.values()}

    def stop(self):
        self.n += 1
        moved = None
        world = None
        try:
            ctx = int(gdb.parse_and_eval("$r0"))
            ent = int.from_bytes(rd(ctx + 0x28, 4), "little")
            if 0x02000000 <= ent < 0x03000000:
                blk = rd(ent, 0x14)
                wx = int.from_bytes(blk[0:4], "little", signed=True)
                wz = int.from_bytes(blk[8:12], "little", signed=True)
                world = (wx, wz)
                if self.last_world is not None:
                    moved = world != self.last_world
                self.last_world = world
        except Exception as e:
            log("F=%d <err %s>" % (self.n, e))

        deltas = []
        for bp in self.cands.values():
            d = bp.count - self.prev[bp.name]
            self.prev[bp.name] = bp.count
            if d:
                deltas.append("%s+%d" % (bp.name, d))
        log("F=%d moved=%s world=%s hits=%s"
            % (self.n, moved, world, ",".join(deltas) if deltas else "-"))

        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


cands = {a: CandBP(a, n) for a, n in CANDS.items()}
anchor = Anchor(cands)
log("attached; anchor@0x%08x limit=%.0fs cands=%s"
    % (MAP_UPDATE, LIMIT, sorted(CANDS.values())))
log(">>> WALK ~3s, PRESS INTO A WALL ~3s, RELEASE, repeat.")
gdb.execute("continue")
log("done frames=%d expired=%s totals=%s"
    % (anchor.n, anchor.expired,
       {bp.name: bp.count for bp in cands.values()}))
gdb.execute("detach")
_out.close()
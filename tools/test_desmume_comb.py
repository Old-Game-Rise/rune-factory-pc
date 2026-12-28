# Task L4 Phase 2i (diag C): combined Z0 anchor + Z2 watchpoint.
# Z0 at 0x02000c68 (startup fn, confirmed reachable) proves execution; Z2 on
# 0x0211b3d4 (the global that fn writes) proves the write-watchpath traps.
# If Z0 hits but Z2 never does, Z2 is genuinely broken; if both hit, all good.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("COMB_LIMIT", "15"))
Z0_ADDR = 0x02000c68
Z2_ADDR = int(os.environ.get("COMB_WATCH", "0x0211b3d4"), 0)
_out = open(os.environ.get("COMB_LOG", "/tmp/rf_wp_comb.log"), "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


class Anchor(gdb.Breakpoint):
    def __init__(self):
        super().__init__("*0x%08x" % Z0_ADDR, type=gdb.BP_BREAKPOINT)
        self.hits = 0
        self.expired = False

    def stop(self):
        self.hits += 1
        log("Z0-HIT #%d pc=0x%08x (startup fn reached)" %
            (self.hits, int(gdb.parse_and_eval("$pc"))))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


class Watch(gdb.Breakpoint):
    def __init__(self):
        super().__init__("*0x%08x" % Z2_ADDR,
                         type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_WRITE)
        self.hits = 0
        self.expired = False

    def stop(self):
        self.hits += 1
        try:
            pc = int(gdb.parse_and_eval("$pc"))
        except Exception:
            pc = -1
        log("Z2-HIT #%d on 0x%08x pc=0x%08x  <-- WRITE WATCHPOINT FIRED" %
            (self.hits, Z2_ADDR, pc))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_a = Anchor()
_w = Watch()
log("armed Z0@0x%08x + Z2@0x%08x (limit %.0fs)" % (Z0_ADDR, Z2_ADDR, LIMIT))
try:
    cur = bytes(gdb.selected_inferior().read_memory(Z2_ADDR, 4))
    log("value at 0x%08x before = %s" % (Z2_ADDR, cur.hex()))
except Exception as e:
    log("pre-read err: %s" % e)
gdb.execute("continue")
log("continue returned; Z0 hits=%d Z2 hits=%d" % (_a.hits, _w.hits))
_out.close()
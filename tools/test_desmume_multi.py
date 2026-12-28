# Task L4 Phase 2i (diag D): multi-address Z2 sanity check.
# Watches several work-RAM words at once; logs ANY write-watchpoint hit.
# Purpose: confirm Z2 fires on a real store (the single-addr probe at
# 0x0211b3d4 may simply not be written during boot/title).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("MULTI_LIMIT", "20"))
_out = open(os.environ.get("MULTI_LOG", "/tmp/rf_wp_multi.log"), "w")

# Candidate words: scene BSS globals (H4) + record-table BSS ptrs (L4) + RAM start.
ADDRS = [0x0211b3d4, 0x0211b3d8, 0x0211b3dc, 0x0211b3e0,
         0x022c9d8c, 0x022c9d90, 0x0223e2dc, 0x02000000]


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


class W(gdb.Breakpoint):
    def __init__(self, addr):
        super().__init__("*0x%08x" % addr,
                         type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_WRITE)
        self.addr = addr
        self.hits = 0
        self.expired = False

    def stop(self):
        self.hits += 1
        try:
            pc = int(gdb.parse_and_eval("$pc"))
        except Exception:
            pc = -1
        log("Z2-HIT addr=0x%08x pc=0x%08x  <-- WRITE WATCHPOINT FIRED" %
            (self.addr, pc))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


bps = [W(a) for a in ADDRS]
log("armed %d write-watchpoints (limit %.0fs)" % (len(bps), LIMIT))
gdb.execute("continue")
log("continue returned; total hits=%d" % sum(b.hits for b in bps))
_out.close()
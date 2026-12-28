# Task L4 Phase 2i (diag B): verify DeSmuME GDB-stub INSTRUCTION breakpoint (Z0)
# stop propagation. If this fires, the stop-reply path works and the earlier Z2
# miss was address-related, not a mechanism failure.
# Sourced after 'target remote'. BP_ADDR via env (default 0x02000c68 startup fn).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("BP_LIMIT", "12"))
ADDR = int(os.environ.get("BP_ADDR", "0x02000c68"), 0)
_out = open(os.environ.get("BP_LOG", "/tmp/rf_wp_bp.log"), "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


class BpBP(gdb.Breakpoint):
    def __init__(self, addr):
        super().__init__("*0x%08x" % addr, type=gdb.BP_BREAKPOINT)
        self.hits = 0
        self.expired = False

    def stop(self):
        self.hits += 1
        try:
            pc = int(gdb.parse_and_eval("$pc"))
        except Exception as e:
            pc = -1
            log("  stop() parse err: %s" % e)
        log("BP-HIT #%d at 0x%08x (pc=0x%08x)" % (self.hits, ADDR, pc))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp = BpBP(ADDR)
log("armed instruction-breakpoint at 0x%08x (limit %.0fs)" % (ADDR, LIMIT))
try:
    log("pc before continue = 0x%08x" % int(gdb.parse_and_eval("$pc")))
except Exception as e:
    log("pc read err: %s" % e)
gdb.execute("continue")
log("continue returned; expired=%s hits=%d" % (_bp.expired, _bp.hits))
_out.close()
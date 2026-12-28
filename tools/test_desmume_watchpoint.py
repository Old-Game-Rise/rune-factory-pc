# Task L4 Phase 2i: verify DeSmuME GDB-stub WRITE watchpoint (Z2) actually fires.
#
# Sourced by gdb AFTER 'target remote localhost:<port>' (ARM9 stub).
# Sets a write watchpoint on a scratch RAM word, continues, and logs every stop.
# If the emulator writes that word (game init / any store), the stub should trap.
#
# This is a MECHANISM test, not the real entity trace. Pass WATCH_ADDR via env
# (default 0x02000000). Runs for WATCH_LIMIT seconds (default 8).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("WATCH_LIMIT", "8"))
ADDR = int(os.environ.get("WATCH_ADDR", "0x02000000"), 0)

_out = open(os.environ.get("WATCH_LOG", "/tmp/rf_wp_mechanism.log"), "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


class WatchBP(gdb.Breakpoint):
    def __init__(self, addr):
        super().__init__("*0x%08x" % addr,
                         type=gdb.BP_WATCHPOINT,
                         wp_class=gdb.WP_WRITE)
        self.hits = 0
        self.expired = False

    def stop(self):
        self.hits += 1
        try:
            pc = int(gdb.parse_and_eval("$pc"))
            lr = int(gdb.parse_and_eval("$lr"))
            val = int(gdb.parse_and_eval("$r0"))
        except Exception:
            pc = lr = val = 0
        log("WATCH-HIT #%d addr=0x%08x pc=0x%08x lr=0x%08x" %
            (self.hits, ADDR, pc, lr))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp = WatchBP(ADDR)
log("armed write-watchpoint on 0x%08x (limit %.0fs)" % (ADDR, LIMIT))
log(">>> continuing; game should write RAM shortly")
gdb.execute("continue")
log("continue returned; expired=%s hits=%d" % (_bp.expired, _bp.hits))
_out.close()
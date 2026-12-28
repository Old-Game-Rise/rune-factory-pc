# Task L4 Phase 2i (diag E): autonomous watchpoint-trap reproduction.
# Arms write-watchpoints on IO registers the NDS startup writes within ms of
# 'continue' (DISPCNT/POSTFLG/IE/IME), using the SAME handler shape as
# trace_desmume_ent_writer.py (parse_and_eval $pc/$lr/$sp + memory read +
# stack scan). Purpose: confirm whether the FIRST watchpoint trap crashes gdb
# (T05watch stop-reply parse) or is delivered cleanly — no user needed.
# IO_ADDR via env (comma list). IO_LIMIT via env (default 15).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("IO_LIMIT", "15"))
ADDRS = [int(a, 16) for a in
         os.environ.get("IO_ADDR", "0x04000000,0x04000050,0x04000200,0x04000208").split(",")]
CODE_LO, CODE_HI = 0x02000000, 0x02100000
_out = open(os.environ.get("IO_LOG", "/tmp/rf_wp_io.log"), "w")
_bps = []


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


class W(gdb.Breakpoint):
    def __init__(self, addr):
        super().__init__("*(int*)0x%08x" % addr,
                         type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_WRITE)
        self.addr = addr
        self.hits = 0

    def stop(self):
        self.hits += 1
        try:
            pc = int(gdb.parse_and_eval("$pc"))
            lr = int(gdb.parse_and_eval("$lr"))
            sp = int(gdb.parse_and_eval("$sp"))
            val = u32(rd(self.addr, 4))
            stack = [u32(rd(sp, 64), i * 4) for i in range(16)]
        except Exception as e:
            log("TRAP addr=%#010x #%d <err %s>" % (self.addr, self.hits, e))
            return False
        log("TRAP addr=%#010x #%d pc=%#010x lr=%#010x sp=%#010x val=%#x"
            % (self.addr, self.hits, pc, lr, sp, val))
        codeish = ["%#010x" % w for w in stack if CODE_LO <= w < CODE_HI]
        log("  stack code-like: %s" % (" ".join(codeish) if codeish else "(none)"))
        if self.hits >= 3:
            log("3 traps; removing watchpoints, stopping target")
            for w in _bps:
                try:
                    w.delete()
                except Exception:
                    pass
            return True
        return False


_bps = [W(a) for a in ADDRS]
log("armed IO write-watchpoints: %s (limit %.0fs)"
    % ([hex(a) for a in ADDRS], LIMIT))
gdb.execute("continue")
log("continue returned; hits=%s" % [w.hits for w in _bps])
_out.close()
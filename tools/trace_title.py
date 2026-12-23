# Task I6b: GDB Python breakpoint tracer for title-screen FS opens.
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
# Sets software breakpoints on the two FS entry points identified in I6a:
#   FS_ConvertPathToFileID @ 0x020b94e8  (r1 = path string)
#   FS_OpenFileFast        @ 0x020b9414  (r1 = file_id.arc, r2 = file_id field)
# Each hit is logged with a wall-clock timestamp; the tracer keeps running
# (stop() returns False) until TRACE_LIMIT seconds have elapsed, then stops
# so the script can detach cleanly.
#
# Run via tools/run_title_trace.sh (do NOT invoke gdb by hand).
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "90"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/title_trace_raw.log")

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.2fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def read_cstr(addr, maxlen=96):
    """Read a NUL-terminated string from inferior memory (small read: safe
    with the melonDS stub — bulk reads freeze it)."""
    inf = gdb.selected_inferior()
    raw = bytes(inf.read_memory(addr, maxlen))
    z = raw.find(b"\0")
    if z >= 0:
        raw = raw[:z]
    return raw.decode("latin-1")


class TraceBP(gdb.Breakpoint):
    def __init__(self, spec, label):
        super().__init__(spec)
        self.label = label
        self.n = 0
        self.expired = False

    def stop(self):
        self.n += 1
        pc = int(gdb.parse_and_eval("$pc"))
        try:
            if self.label == "PATH2ID":
                r1 = int(gdb.parse_and_eval("$r1"))
                log("%s #%d pc=%#010x r1=%#010x path=%r"
                    % (self.label, self.n, pc, r1, read_cstr(r1)))
            else:  # OPENFAST
                r1 = int(gdb.parse_and_eval("$r1"))
                r2 = int(gdb.parse_and_eval("$r2"))
                log("%s #%d pc=%#010x arc=%#010x id=%#010x"
                    % (self.label, self.n, pc, r1, r2))
        except Exception as e:
            log("%s #%d pc=%#010x <error: %s>" % (self.label, self.n, pc, e))
        if time.time() - START > LIMIT:
            self.expired = True
            return True   # stop the program so we can detach
        return False      # keep the game running


_bp1 = TraceBP("*0x020b94e8", "PATH2ID")
_bp2 = TraceBP("*0x020b9414", "OPENFAST")

log("attached; breakpoints: PATH2ID@0x020b94e8 OPENFAST@0x020b9414; "
    "tracing up to %.0fs" % LIMIT)
gdb.execute("continue")   # blocks until expiry stop or gdb error
log("continue returned; expired=%s hits=%d/%d"
    % (any(b.expired for b in (_bp1, _bp2)), _bp1.n, _bp2.n))
gdb.execute("detach")
_out.close()
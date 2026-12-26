# Task L4 Phase 2: GDB tracer for the map collision hit-test.
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
#
# Goal: settle the wall-vs-interactable semantics question that static analysis
# could not resolve (see analysis/reports/map_collision_re.md §6).
#
# Breakpoints (RUNTIME addresses = Ghidra address - 0x800, because this Ghidra
# session imported arm9.bin as raw-binary at base 0x02000800):
#
#   0x02042a90  FUN_02043290  map collision hit-test (point-in-AABB, stride 0x18)
#   0x02020f88  FUN_02021788  map-state per-frame update (the only caller)
#
# At each hit-test entry we read (small reads only -- bulk reads freeze the
# melonDS stub, STATE.md melonDS caveats #5):
#   r0 = record-header pointer   (param_1)
#   r1 = cursor/entity pointer   (param_2)
# and dump:
#   * r0          the record header (count at +0x0c, array ptr at +0x14)
#   * r0+0x0c     u32  (candidate record count)
#   * r0+0x14     u32  (candidate record array pointer)
#   * first 8 records of the array, if the pointer looks valid
#
# The tracer keeps running (stop() returns False) until TRACE_LIMIT seconds
# have elapsed, then stops so the shell script can detach cleanly.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "60"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_trace.log")

HIT_TEST = 0x02042A90     # FUN_02043290
MAP_UPDATE = 0x02020F88   # FUN_02021788

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.2fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    """Small read from inferior memory. Raises on unmapped memory."""
    inf = gdb.selected_inferior()
    return bytes(inf.read_memory(addr, size))


def u32(addr):
    return int.from_bytes(rd(addr, 4), "little")


def u16(addr):
    return int.from_bytes(rd(addr, 2), "little")


def hexdump_small(addr, nbytes):
    try:
        return rd(addr, nbytes).hex(" ")
    except Exception as e:
        return "<unreadable: %s>" % e


class HitTestBP(gdb.Breakpoint):
    """Log the record header + first records at each hit-test entry."""

    def __init__(self):
        super().__init__("*0x%08x" % HIT_TEST)
        self.n = 0
        self.expired = False

    def stop(self):
        self.n += 1
        try:
            r0 = int(gdb.parse_and_eval("$r0"))
            r1 = int(gdb.parse_and_eval("$r1"))
            log("HIT #%d pc=%#010x r0(hdr)=%#010x r1(cursor)=%#010x"
                % (self.n, int(gdb.parse_and_eval("$pc")), r0, r1))

            # Record header bytes (small read).
            log("  hdr[0:24] = %s" % hexdump_small(r0, 24))

            # Candidate count / array pointer from the header.
            cnt = u32(r0 + 0x0C)
            arr = u32(r0 + 0x14)
            log("  hdr+0x0c(count?)=%#x (%d)   hdr+0x14(arr?)=%#010x"
                % (cnt, cnt, arr))

            # If the array pointer looks like a valid RAM address, dump the
            # first few 24-byte records.  Guard the range so a bad pointer
            # cannot make us read a huge region.
            if 0x02000000 <= arr < 0x03000000:
                nrec = min(cnt if cnt else 8, 8)
                log("  dumping first %d records @ arr:" % nrec)
                for i in range(nrec):
                    off = arr + i * 0x18
                    try:
                        idx = rd(off, 1)[0]
                        typ = rd(off + 1, 1)[0]
                        x, y, w, h = (u16(off + 6), u16(off + 8),
                                      u16(off + 0xA), u16(off + 0xC))
                        flag = rd(off + 0x15, 1)[0]
                        evt = rd(off + 0xE, 1)[0]
                        log("    rec[%d] idx=%d type=%#04x x=%d y=%d "
                            "w=%d h=%d flag=%#04x evt=%#04x"
                            % (i, idx, typ, x, y, w, h, flag, evt))
                    except Exception as e:
                        log("    rec[%d] <unreadable: %s>" % (i, e))
                        break
            else:
                log("  arr pointer out of expected RAM range; skipped dump")
        except Exception as e:
            log("HIT #%d <error: %s>" % (self.n, e))

        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


class MapUpdateBP(gdb.Breakpoint):
    """Cheap liveness probe: confirms the map handler is actually running."""

    def __init__(self):
        super().__init__("*0x%08x" % MAP_UPDATE)
        self.n = 0
        self.expired = False

    def stop(self):
        self.n += 1
        if self.n <= 5 or self.n % 100 == 0:
            log("MAPUPDATE #%d pc=%#010x" % (self.n, int(gdb.parse_and_eval("$pc"))))
        if time.time() - START > LIMIT:
            self.expired = True
            return True
        return False


_bp_hit = HitTestBP()
_bp_map = MapUpdateBP()

log("attached; HIT_TEST@0x%08x MAP_UPDATE@0x%08x; tracing up to %.0fs"
    % (HIT_TEST, MAP_UPDATE, LIMIT))
log(">>> Now drive the game into a map/field area and move the cursor.")
gdb.execute("continue")
log("continue returned; expired=%s hit_test_hits=%d map_update_hits=%d"
    % (any(b.expired for b in (_bp_hit, _bp_map)), _bp_hit.n, _bp_map.n))
gdb.execute("detach")
_out.close()
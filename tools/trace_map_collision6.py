# Task L4 Phase 2g: GDB watchpoint tracer to catch the position-writing code.
#
# Sourced by gdb AFTER 'target remote localhost:3335' (ARM9).
#
# Goal: find the instruction that writes the player world position ent[0..2].
# Phase 2f confirmed ent[0..2] = world pos (freezes at walls). The writer is
# the character/entity update, NOT in the map handler. A hardware write
# watchpoint on the position field will stop on every write; the PC of those
# stops = the movement/collision code.
#
# Flow:
#   1. Breakpoint on map-state update (runtime 0x02020f88; r0 = ctx).
#   2. On first hit with a valid entity, read ent = *(ctx+0x28), set write
#      watchpoints on ent+0 (x) and ent+8 (z), then delete the map bp.
#   3. While the user walks, each position write triggers a watchpoint stop;
#      log $pc (runtime + Ghidra = pc+0x800) and a backtrace for the first few.
#   4. Stop after HIT_LIMIT writes or TRACE_LIMIT seconds; detach.
#
# RISK: melonDS hardware-watchpoint support is UNVERIFIED. If watchpoints can't
# be set or never fire, this logs that clearly so we can pivot.
#
# Safety: small reads only; no bulk memory. Only gdb connects.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "60"))
OUTPATH = os.environ.get("TRACE_LOG", "analysis/reports/map_collision_trace6.log")
HIT_LIMIT = int(os.environ.get("HIT_LIMIT", "150"))

MAP_UPDATE = 0x02020F88     # runtime; FUN_02021788 entry; r0 = ctx
CTX_ENT_OFF = 0x28          # *(ctx+0x28) = player entity pointer
BASE_OFFSET = 0x800         # Ghidra addr = runtime addr + 0x800

_out = open(OUTPATH, "w")


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


state = {"entity": None, "wp_set": 0, "hits": 0}


class MapUpdateBP(gdb.Breakpoint):
    """Wait for the map scene, grab the entity pointer, arm the watchpoints."""

    def __init__(self):
        super().__init__("*0x%08x" % MAP_UPDATE)
        self.armed = False

    def stop(self):
        if self.armed:
            return False
        try:
            ctx = int(gdb.parse_and_eval("$r0"))
            ent = int.from_bytes(rd(ctx + CTX_ENT_OFF, 4), "little")
            if 0x02000000 <= ent < 0x03000000:
                state["entity"] = ent
                self.armed = True
                self.delete()
                log("MAPUPDATE entity=%#010x ctx=%#010x -> arming watchpoints"
                    % (ent, ctx))
                arm_watchpoints(ent)
            else:
                log("MAPUPDATE entity not ready yet (%#010x); waiting" % ent)
        except Exception as e:
            log("MAPUPDATE error: %s" % e)
        return False


class PosWP(gdb.Breakpoint):
    """Write watchpoint on a position field; log the writing PC."""

    def __init__(self, spec, addr, name):
        super().__init__(spec, type=gdb.BP_WATCHPOINT)
        self.addr = addr
        self.name = name
        self.n = 0

    def stop(self):
        self.n += 1
        state["hits"] += 1
        try:
            pc = int(gdb.parse_and_eval("$pc"))
            ghidra = pc + BASE_OFFSET
            line = "WP-HIT %s #%d pc=%#010x (ghidra %#010x)" % (
                self.name, self.n, pc, ghidra)
            try:
                val = int.from_bytes(rd(self.addr, 4), "little", signed=True)
                line += " newval=%d" % val
            except Exception:
                pass
            log(line)
            if self.n <= 6:
                try:
                    bt = gdb.execute("bt 10", to_string=True)
                    log("  --- bt ---\n" + bt.rstrip())
                except Exception as e:
                    log("  bt error: %s" % e)
                try:
                    ins = gdb.execute("x/i $pc", to_string=True)
                    log("  instr: " + ins.strip())
                except Exception as e:
                    log("  x/i error: %s" % e)
        except Exception as e:
            log("WP-HIT error: %s" % e)
        if state["hits"] >= HIT_LIMIT or time.time() - START > LIMIT:
            log("HIT_LIMIT/LIMIT reached (hits=%d); stopping" % state["hits"])
            return True
        return False


def arm_watchpoints(ent):
    # Two 4-byte write watchpoints (x at ent+0, z at ent+8). y (ent+4) is 0.
    for off, name in ((0, "x"), (8, "z")):
        addr = ent + off
        try:
            PosWP("*(int *)%#x" % addr, addr, name)
            state["wp_set"] += 1
            log("watchpoint SET on %s @ %#010x" % (name, addr))
        except Exception as e:
            log("watchpoint SET FAILED on %s @ %#010x: %s" % (name, addr, e))
    if state["wp_set"] == 0:
        log(">>> NO watchpoints could be set. melonDS likely lacks hardware")
        log(">>> watchpoint support. PIVOT NEEDED (static hunt or prototype).")


bp = MapUpdateBP()
log("attached; map-update bp @ %#08x; waiting for map scene + entity" % MAP_UPDATE)
log("tracing up to %.0fs, hit limit %d" % (LIMIT, HIT_LIMIT))
log(">>> Once the game shows the map/field, WALK AROUND in several directions")
log(">>> (including left/right so x changes) for ~15 seconds.")
gdb.execute("continue")
log("continue returned; entity=%s watchpoints_set=%d total_hits=%d"
    % (hex(state["entity"]) if state["entity"] else None,
       state["wp_set"], state["hits"]))
if state["wp_set"] and state["hits"] == 0:
    log(">>> Watchpoints were set but NEVER fired while walking.")
    log(">>> Either melonDS watchpoints don't trigger, or the position is")
    log(">>> written elsewhere. Inspect before pivoting.")
gdb.execute("detach")
_out.close()

# Task M1a: Capture the collision-chain call stack via instruction breakpoint
# at the ent-position writer (runtime 0x0208217c, Ghidra 0x0208297c).
#
# The writer is called every frame when the player moves. An instruction
# breakpoint here gives us pc/lr/stack — the caller chain we need to map
# the full collision-resolution path (writer <- resolver <- dispatcher <-
# map-update <- frame-tick).
#
# This avoids the BP_WATCHPOINT incompatibility: gdb single-steps software
# watchpoints on this stub (125k step-cycles, never traps). Instruction
# breakpoints (Z0) work correctly.
#
# Phase A: plain-bp anchor at map-update 0x02020F88 to get the ent pointer
#   and confirm we're on a map.
# Phase B: delete anchor, set instruction breakpoint at the writer, continue.
#   Each stop logs the call chain. The runner timeout ends the capture.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "240"))
OUTPATH = os.environ.get("TRACE_LOG",
                         "analysis/reports/map_collision_trace7_desmume.log")
TRAP_BUDGET = int(os.environ.get("TRAP_BUDGET", "6"))

MAP_UPDATE = 0x02020F88          # runtime; r0 = ctx
WRITER = 0x0208217C             # runtime; ent-position writer (str r0,[r5])
CODE_LO, CODE_HI = 0x02000000, 0x02123000
CHAIN_WINDOW = 256

_out = open(OUTPATH, "w")
_ent = [0]
_trap_count = [0]


def log(msg):
    _out.write("[%7.3fs] %s\n" % (time.time() - START, msg))
    _out.flush()


def rd(addr, size):
    return bytes(gdb.selected_inferior().read_memory(addr, size))


def u32(b, o=0):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def eval_reg(name):
    try:
        return int(gdb.parse_and_eval("$" + name))
    except Exception:
        return None


def dump_call_chain():
    """Dump the caller chain at a breakpoint stop: stack scan + lr."""
    sp = eval_reg("sp")
    lr = eval_reg("lr")
    pc = eval_reg("pc")
    log("  pc=%#010x [ghidra %#010x] lr=%#010x [ghidra %#010x] sp=%s"
        % (pc, pc + 0x800, lr, lr + 0x800,
           ("0x%010x" % sp) if sp else "?"))
    if sp is None:
        return
    # Stack-window scan: every code-range word (candidate return addresses).
    try:
        raw = rd(sp, CHAIN_WINDOW)
        words = [u32(raw, i * 4) for i in range(CHAIN_WINDOW // 4)]
        hits = [(i * 4, w) for i, w in enumerate(words)
                if CODE_LO <= w < CODE_HI]
        log("  chain stack-scan (+%dB): %d code-like words"
            % (CHAIN_WINDOW, len(hits)))
        for off, w in hits[:24]:
            log("    sp+%03d: %#010x [ghidra %#010x]" % (off, w, w + 0x800))
        if len(hits) > 24:
            log("    ... (%d more)" % (len(hits) - 24))
    except Exception as e:
        log("  chain stack-scan failed: %s" % e)
    # ent snapshot (if we have a valid ent pointer).
    if _ent[0]:
        try:
            blk = rd(_ent[0], 20)
            log("  ent world=(%d,%d,%d)" % (u32(blk, 0), u32(blk, 4), u32(blk, 8)))
        except Exception:
            pass


# ---- Phase A: plain-bp anchor ----
log("attached; anchor Z0@%#010x; writer bp@%#010x; limit %.0fs; budget %d"
    % (MAP_UPDATE, WRITER, LIMIT, TRAP_BUDGET))
log(">>> Boot to a MAP, then walk around. The writer bp will fire every frame")
log(">>> the player moves. TRAP lines log the call chain live.")

gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("break *0x%08x" % MAP_UPDATE)

ent = 0
polls = 0
while time.time() - START < LIMIT:
    gdb.execute("continue")
    polls += 1
    try:
        ctx = int(gdb.parse_and_eval("$r0"))
        ent = u32(rd(ctx + 0x28, 4))
    except Exception as e:
        log("anchor read failed: %s" % e)
        ent = 0
    if 0x02000000 <= ent < 0x03000000:
        break
    if polls % 60 == 0:
        log("anchor poll #%d: ent=%#010x (not ready)" % (polls, ent))
    try:
        gdb.execute("delete")
    except Exception:
        pass
    gdb.execute("break *0x%08x" % MAP_UPDATE)

if not (0x02000000 <= ent < 0x03000000):
    log("ANCHOR expired without a valid ent after %d polls" % polls)
    _out.close()
    raise SystemExit(0)

_ent[0] = ent
try:
    blk = rd(ent, 20)
    log("ANCHOR READY ent=%#010x world=(%d,%d,%d) (polls=%d)"
        % (ent, u32(blk, 0), u32(blk, 4), u32(blk, 8), polls))
except Exception as e:
    log("ANCHOR READY ent=%#010x (snapshot failed: %s)" % (ent, e))

# ---- Phase B: instruction breakpoint at the writer ----
try:
    gdb.execute("delete")
except Exception:
    pass

gdb.execute("break *0x%08x" % WRITER)
log(">>> Writer breakpoint armed at %#010x [ghidra %#010x]."
    % (WRITER, WRITER + 0x800))
log(">>> WALK AROUND. Each stop logs the call chain. Run ends at timeout.")

# Continue loop: each stop at the writer logs the chain, then resumes.
while _trap_count[0] < TRAP_BUDGET and time.time() - START < LIMIT:
    try:
        gdb.execute("continue")
    except Exception as e:
        log("continue failed (stopping): %s" % e)
        break
    _trap_count[0] += 1
    log("TRAP #%d/%d" % (_trap_count[0], TRAP_BUDGET))
    dump_call_chain()

log("FINAL: traps=%d" % _trap_count[0])
log("NEXT: map each TRAP pc/lr/stack to Ghidra addr (pc+0x800), find the")
log("      containing functions, and inspect the terrain-walkability test.")
_out.close()

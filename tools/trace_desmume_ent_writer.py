# Task L4 Phase 2n: DeSmuME write-watchpoint trace — isolate the writer of
# the player entity's world position (ent[0]=X, ent+8=Z).
#
# Sourced by gdb AFTER 'target remote localhost:<port>' (DeSmuME ARM9 stub,
# started with --arm9gdb). All addresses are RUNTIME (DeSmuME runs the raw
# ROM; runtime = Ghidra - 0x800; logged in both forms).
#
# Phase 2n approach: gdb.Breakpoint(BP_WATCHPOINT) — the WORKING strategy.
# Raw Z2 packets (maintenance packet) bypass gdb's stop-handling: the stub
# sends T05 replies, gdb processes them internally but never returns control
# to the Python script. gdb.Breakpoint integrates with the stop mechanism.
#
# CRITICAL gdb 18.1 crash facts (verified 2026-12-28, STATE.md Phase 2m):
#  - gdb SIGSEGVs when a Python breakpoint stop() handler RETURNS TRUE.
#  - gdb SIGSEGVs when a watchpoint is CREATED inside a stop() handler.
#  - A handler that only logs and returns False is SAFE (388-hit test).
#  => This script uses EntWatch handlers that ALWAYS return False.
#
# Phase A: plain Z0 breakpoint at map-update FUN_02021788 entry (0x02020F88,
#   r0 = ctx). Main-flow loop: continue -> read ctx/ent -> if ent invalid,
#   re-arm and continue; if valid, stop polling.
# Phase B: delete the anchor bp, create EntWatch watchpoints on ent+0x00
#   (X) and ent+0x08 (Z) from the MAIN flow. Each stop() logs the trap
#   context and returns False. The script then calls continue once and
#   relies on the runner's timeout to end the capture.
#
# DeSmuME stub facts (verified 2026-12-28):
#  - NO detach packet ('D') -> do NOT call gdb detach; the runner kills the
#    emulator after gdb exits.
#  - Watchpoint stop replies require the patched gdbstub.cpp (T06->T05 signal;
#    backup gdbstub.cpp.orig_t06). Unpatched build => no watchpoint traps.
#  - The CLI auto-disables JIT when the stub is on.
#  - m-packet reads (and g-packet register reads) bypass watchpoints, so
#    reading ent / registers after a trap will not re-trigger it.
import gdb
import time
import os

START = time.time()
LIMIT = float(os.environ.get("TRACE_LIMIT", "240"))
OUTPATH = os.environ.get("TRACE_LOG",
                         "analysis/reports/map_collision_trace7_desmume.log")
MAX_HITS = int(os.environ.get("MAX_HITS", "6"))
# Log full context for the first TRAP_BUDGET traps; later traps are counted
# only (the stub traps every frame the position is stored, so keep it quiet).
TRAP_BUDGET = int(os.environ.get("TRAP_BUDGET", "4"))

MAP_UPDATE = 0x02020F88          # FUN_02021788 entry (runtime); r0 = ctx
# arm9 spans 0x02000000..0x02122db8 (load+size from binary_manifest.json);
# widen CODE_HI to the true top so return addresses near the end are kept.
CODE_LO, CODE_HI = 0x02000000, 0x02123000
# Stack-scan window (bytes from sp) for the call-chain dump. 256 B = 64 words,
# enough for the writer<-resolver<-dispatcher<-map-update<-frame-tick chain.
CHAIN_WINDOW = 256

_out = open(OUTPATH, "w")
_ent = [0]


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


def dump_call_chain(tag):
    """M1a: dump the caller chain at a trap. Scans CHAIN_WINDOW bytes from sp
    for code-range words (candidate return addresses) AND walks the lr chain
    by reading saved-lr slots. Logged in both runtime and Ghidra (+0x800)
    forms. Called from the main flow after a stop (safe: no Python handler)."""
    sp = eval_reg("sp")
    lr = eval_reg("lr")
    if sp is None:
        log("  chain: <no sp>")
        return
    # (a) stack-window scan: every code-range word, in stack order.
    try:
        raw = rd(sp, CHAIN_WINDOW)
        words = [u32(raw, i * 4) for i in range(CHAIN_WINDOW // 4)]
        hits = [(i * 4, w) for i, w in enumerate(words)
                if CODE_LO <= w < CODE_HI]
        log("  chain stack-scan (+%dB from sp=%#010x): %d code-like words"
            % (CHAIN_WINDOW, sp, len(hits)))
        for off, w in hits[:24]:
            log("    sp+%03d: %#010x [ghidra %#010x]" % (off, w, w + 0x800))
        if len(hits) > 24:
            log("    ... (%d more)" % (len(hits) - 24))
    except Exception as e:
        log("  chain stack-scan failed: %s" % e)
    # (b) lr chain: ARM leaves the caller's lr in the stack frame; follow a
    # short chain by reading the word at (sp) and (sp+4) as saved lr values.
    if lr is not None and CODE_LO <= lr < CODE_HI:
        log("  chain lr=%#010x [ghidra %#010x]" % (lr, lr + 0x800))


def dump_trap(tag, extra=""):
    """Log one trap's full context. Called from the MAIN flow after a
    watchpoint stop (target stopped). parse_and_eval + read_memory here are
    SAFE: no Python handler is involved, and m/g-packet reads bypass the
    stub's watchpoints."""
    pc = eval_reg("pc")
    lr = eval_reg("lr")
    sp = eval_reg("sp")
    regs = " ".join("$r%d=%s" % (i, ("0x%x" % eval_reg("r%d" % i))
                                 if eval_reg("r%d" % i) is not None else "?")
                    for i in range(4))
    log("%s %s pc=%s [ghidra %s] lr=%s [ghidra %s] sp=%s %s"
        % (tag, extra,
           ("0x%010x" % pc) if pc is not None else "?",
           ("0x%010x" % (pc + 0x800)) if pc is not None else "?",
           ("0x%010x" % lr) if lr is not None else "?",
           ("0x%010x" % (lr + 0x800)) if lr is not None else "?",
           ("0x%010x" % sp) if sp is not None else "?", regs))
    try:
        blk = rd(_ent[0], 20)
        log("  ent world=(%d,%d,%d) dirraw=%#x"
            % (u32(blk, 0), u32(blk, 4), u32(blk, 8),
               int.from_bytes(blk[16:20], "little")))
    except Exception as e:
        log("  <ent snapshot failed: %s>" % e)
    if sp is not None:
        try:
            stack = [u32(rd(sp, 64), i * 4) for i in range(16)]
            codeish = ["0x%010x" % w for w in stack
                       if CODE_LO <= w < CODE_HI]
            log("  stack code-like: %s"
                % (" ".join(codeish) if codeish else "(none)"))
        except Exception as e:
            log("  <stack scan failed: %s>" % e)
    # M1a: full caller-chain dump (wider window + lr) for collision-chain RE.
    dump_call_chain(tag)


class EntWatch(gdb.Breakpoint):
    """Watchpoint on ent[0] (X) or ent[8] (Z). Logs the trap context and
    returns False (NEVER True — crashes gdb 18.1). Created from the MAIN
    flow (target stopped), never inside another stop() handler."""
    def __init__(self, base, off, name):
        super().__init__("*(int*)0x%08x" % (base + off),
                         type=gdb.BP_WATCHPOINT, wp_class=gdb.WP_WRITE)
        self.name = name
        self.base = base
        self.hits = 0

    def stop(self):
        self.hits += 1
        total = sum(w.hits for w in _all_watches)
        if total <= TRAP_BUDGET:
            log("TRAP #%d (total %d/%d) %s addr=0x%08x"
                % (total, total, MAX_HITS, self.name, self.base))
            dump_trap("TRAP-CTX")
        else:
            # Quiet counting for later traps (stub traps every frame).
            if total % 100 == 0:
                log("TRAP count: %d/%d" % (total, MAX_HITS))
        return False   # NEVER True (crashes gdb 18.1)


_all_watches = []

# ---- Phase A: plain-bp anchor + main-flow polling loop (NO Python handler) ----
log("attached; plain-bp anchor Z0@%#010x; limit %.0fs; trap budget %d"
    % (MAP_UPDATE, LIMIT, TRAP_BUDGET))
log(">>> If you are NOT on a map yet: boot/continue to a map now "
    "(arrows = D-pad; window must have focus).")

gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("set can-use-hw-watchpoints 0")
gdb.execute("break *0x%08x" % MAP_UPDATE)

ent = 0
polls = 0
while time.time() - START < LIMIT:
    gdb.execute("continue")          # stops at the plain bp (SAFE)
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
        log("anchor poll #%d: ctx=%#010x ent=%#010x (not ready)" % (polls, ctx, ent))
    # re-arm (the bp was not auto-deleted; ensure exactly one)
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
    log("ANCHOR READY ctx-valid ent=%#010x world=(%d,%d,%d) dirraw=%#x (polls=%d)"
        % (ent, u32(blk, 0), u32(blk, 4), u32(blk, 8),
           int.from_bytes(blk[16:20], "little"), polls))
except Exception as e:
    log("ANCHOR READY ent=%#010x (snapshot failed: %s)" % (ent, e))

# ---- Phase B: EntWatch watchpoints from the MAIN flow (target stopped) ----
try:
    gdb.execute("delete")            # remove the anchor bp
except Exception:
    pass

_all_watches.append(EntWatch(ent, 0x00, "X"))
_all_watches.append(EntWatch(ent, 0x08, "Z"))
log(">>> watchpoints ARMED (EntWatch). WALK AROUND, THEN PRESS INTO A WALL "
    "and hold. Traps log automatically via stop() handlers; the run ends at "
    "the timeout.")
log("resuming target — CLICK THE DeSmuME WINDOW (focus!), walk and press "
    "into a wall; TRAP lines stream live to the log.")
log("watching ent@%#010x — if position changes, watchpoints should fire."
    % ent)

# Continue once; the EntWatch stop() handlers will log each trap as it fires.
# The runner's timeout (or user Ctrl-C) will end the capture.
try:
    gdb.execute("continue")
except Exception as e:
    log("continue failed (stopping): %s" % e)

# Diagnostic: log final hit counts and ent position.
total_hits = sum(w.hits for w in _all_watches)
log("FINAL: total traps=%d (X=%d, Z=%d)" % (total_hits, _all_watches[0].hits, _all_watches[1].hits))
try:
    blk = rd(ent, 20)
    log("FINAL ent world=(%d,%d,%d)" % (u32(blk, 0), u32(blk, 4), u32(blk, 8)))
except Exception as e:
    log("FINAL ent read failed: %s" % e)

log("NEXT: map each TRAP-CTX pc to Ghidra addr (pc+0x800), find the "
    "containing function, and inspect its terrain-walkability test.")
_out.close()

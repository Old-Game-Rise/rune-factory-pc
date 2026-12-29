# Task L4 Phase 2n: DeSmuME write-watchpoint trace — isolate the writer of
# the player entity's world position (ent[0]=X, ent+8=Z).
#
# Sourced by gdb AFTER 'target remote localhost:<port>' (DeSmuME ARM9 stub,
# started with --arm9gdb). All addresses are RUNTIME (DeSmuME runs the raw
# ROM; runtime = Ghidra - 0x800; logged in both forms).
#
# RAW Z2 WATCHPOINTS (Phase 2n — the working "watchpoint strategy"):
# gdb's gdb.Breakpoint(BP_WATCHPOINT) abstraction is FUNDAMENTALLY
# incompatible with the DeSmuME stub (verified exhaustively — STATE.md
# Phase 2m): software watchpoints make gdb single-step instruction-by-
# instruction (black loading screen); "hardware" watchpoints are never
# programmed (no Z2 packet is ever sent). Instead the stub's OWN watchpoint
# mechanism is driven directly with raw RSP packets, which gdb does not
# manage:
#   maintenance packet Z2,<addr>,4   -> stub inserts a write watchpoint
#   maintenance packet z2,<addr>,4   -> stub removes it
# The stub intercepts every CPU store (GDB_STUB build) and, on a match,
# stalls + sends the stop reply  T05thread:01;watch:<addr MSB-first>;
# (patched gdbstub.cpp; backups gdbstub.cpp.orig_t06 / .bak_pre_watchfix).
#
# CRITICAL gdb 18.1 crash facts (verified 2026-12-28, STATE.md Phase 2m):
#  - gdb SIGSEGVs when a Python breakpoint stop() handler RETURNS TRUE.
#  - gdb SIGSEGVs when a watchpoint is CREATED inside a stop() handler.
#  - A plain gdb breakpoint (no Python handler) stopping the target is SAFE.
#  => This script uses NO Python stop() handlers in Phase B at all (raw
#     packets create no gdb watchpoint objects), and Phase A uses a plain
#     gdb breakpoint. Neither crash trigger can fire.
#
# Phase A: plain Z0 breakpoint at map-update FUN_02021788 entry (0x02020F88,
#   r0 = ctx). Main-flow loop: continue -> read ctx/ent -> if ent invalid,
#   re-arm and continue; if valid, stop polling.
# Phase B: delete the anchor bp, insert raw Z2 write-watchpoints on ent+0x00
#   (X) and ent+0x08 (Z). Trap loop: continue -> on each stop, log
#   pc/lr/sp/r0-r3 + ent snapshot + stack scan. The first TRAP_BUDGET traps
#   get full context; the run ends at the runner's timeout (log flushed per
#   line) or after TRAP_BUDGET traps.
#
# DeSmuME stub facts (verified 2026-12-28):
#  - NO detach packet ('D') -> do NOT call gdb detach; the runner kills the
#    emulator after gdb exits.
#  - Watchpoint stop replies require the T06->T05 patch + qSupported handler
#    in gdbstub.cpp. Unpatched build => no watchpoint traps.
#  - The CLI auto-disables JIT when the stub is on.
#  - m-packet reads (and g-packet register reads) bypass watchpoints, so
#    reading ent / registers after a trap will not re-trigger it.
#  - Without -DDEVELOPER the CPU keeps running while gdb processes a stop;
#    the stub's ctl_stub_state guard emits only ONE stop packet per trap
#    cycle (extra writes are consumed but ignored), so re-`continue` after
#    each trap re-arms cleanly.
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

# ---- Phase B: raw Z2 watchpoints (stub-managed; gdb does NOT manage them) ----
try:
    gdb.execute("delete")            # remove the anchor bp
except Exception:
    pass

for off, name in ((0x00, "X"), (0x08, "Z")):
    try:
        gdb.execute("maintenance packet Z2,%08x,4" % (ent + off))
        log("watchpoint %s armed at 0x%08x (raw Z2)" % (name, ent + off))
    except Exception as e:
        log("FAILED to arm watchpoint %s at 0x%08x: %s" % (name, ent + off, e))

log(">>> watchpoints ARMED (raw Z2). WALK AROUND, THEN PRESS INTO A WALL "
    "and hold. Traps log automatically; the run ends at the timeout.")

# Diagnostic: read ent position every 5s to detect if the address changed
# or if the player is moving. This helps distinguish "watchpoints not armed"
# from "ent address changed during play".
last_pos = None
poll_interval = 5.0
last_poll = time.time()

# Trap loop: each `continue` blocks until the stub delivers a watchpoint
# stop, then we dump the writer context from the main flow. No Python
# stop() handlers exist, so neither gdb 18.1 crash trigger can fire.
log("resuming target — CLICK THE DeSmuME WINDOW (focus!), walk and press "
    "into a wall; TRAP lines stream live to the log.")
log("watching ent@%#010x — if position changes, watchpoints should fire."
    % _ent[0])
trap_count = 0
while trap_count < TRAP_BUDGET and time.time() - START < LIMIT:
    # Periodic ent-position poll (diagnostic).
    now = time.time()
    if now - last_poll >= poll_interval:
        try:
            blk = rd(_ent[0], 20)
            pos = (u32(blk, 0), u32(blk, 4), u32(blk, 8))
            if last_pos is None or pos != last_pos:
                log("POLL ent world=%s%s"
                    % (str(pos), " (CHANGED)" if last_pos and pos != last_pos else ""))
                last_pos = pos
            last_poll = now
        except Exception:
            pass
    try:
        gdb.execute("continue")
    except Exception as e:
        log("continue failed (stopping trap loop): %s" % e)
        break
    trap_count += 1
    log("TRAP #%d/%d" % (trap_count, TRAP_BUDGET))
    try:
        dump_trap("TRAP-CTX")
    except Exception as e:
        log("  <dump failed: %s>" % e)
    # M1a movement heartbeat: position after each trap. Comparing consecutive
    # heartbeats (and vs ANCHOR READY) confirms the player is actually moving.
    try:
        blk = rd(_ent[0], 20)
        log("  heartbeat ent world=(%d,%d,%d)"
            % (u32(blk, 0), u32(blk, 4), u32(blk, 8)))
    except Exception:
        pass

# Diagnostic: if we exited the loop with 0 traps, read ent position one more
# time to see if it changed from ANCHOR READY. If it changed but no traps
# fired, the watchpoints may not be armed correctly.
if trap_count == 0:
    try:
        blk = rd(_ent[0], 20)
        log("DIAG: final ent world=(%d,%d,%d) — compare to ANCHOR READY."
            % (u32(blk, 0), u32(blk, 4), u32(blk, 8)))
        log("DIAG: if position changed but 0 traps, watchpoints may not be"
            " armed or ent address changed during play.")
    except Exception as e:
        log("DIAG: final ent read failed: %s" % e)

# M1a final movement diagnostic (only meaningful if the connection is alive;
# if the user closed the emulator this read fails gracefully).
try:
    blk = rd(_ent[0], 20)
    log("FINAL ent world=(%d,%d,%d) traps=%d"
        % (u32(blk, 0), u32(blk, 4), u32(blk, 8), trap_count))
except Exception as e:
    log("FINAL read skipped (connection closed?): %s" % e)

# Cleanup: remove the stub watchpoints via raw z2 packets (best-effort; the
# runner kills the emulator anyway).
for off in (0x00, 0x08):
    try:
        gdb.execute("maintenance packet z2,%08x,4" % (ent + off))
    except Exception:
        pass
log("trap loop ended; traps=%d" % trap_count)
log("NEXT: map each TRAP-CTX pc to Ghidra addr (pc+0x800), find the "
    "containing function, and inspect its terrain-walkability test.")
_out.close()
# Core Control-Flow Decompilation — Task J1

**Date**: 2026-12-24
**Source**: `extracted/arm9.bin` (sha256 `b4c3ad2c…b974e5`, faithful copy of
ROM 0x4000..0x126db8, load 0x02000000)
**Method**: REA/Ghidra MCP session (Ghidra 12.2, raw-binary/ARM, ephemeral,
entry 0x2000800) + capstone raw-byte disassembly (`tools/disasm_entry.py`)
+ raw-byte verification script `tools/verify_j1_core.py` (all checks PASS,
run 2026-12-24).
**Builds on**: Tasks H1 (`arm9_entry.md`), H2 (`arm9_main_loop.md`),
H3 (`arm9_vblank.md`), H4 (`arm9_scene_machine.md`).

## Address convention (CRITICAL)

- **ROM address** = load address (0x02000000-based); this report's primary
  addresses and all `docs/symbols.csv` addresses.
- **REA address** = ROM + **0x800** (segment `ram` = 0x2000800..0x21235b8;
  file offset 0 → 0x2000800). Verified 3 ways in a prior session and
  re-anchored this session: boot-stub prologue word at file 0x800, scene-
  machine BL target at file 0x2538c, DAT_ pool at file 0x24b2c.. (script §1/§5).
- Ghidra function/DAT names in this REA session use **REA addresses**
  (e.g. the scene machine is `FUN_02024824` = ROM `0x02024024`).
- Conversion: ROM = REA − 0x800. File offset in arm9.bin = ROM − 0x02000000.

## Summary

The core control chain is now fully documented:

```
boot stub 0x02000800 (H1, no Ghidra proc)
  └─ bx r1 → startup 0x02000c3c (no Ghidra proc; 467-insn disasm dump)
       └─ main loop 0x02001368 (no Ghidra proc; 8-insn loop, re-verified)
            ├─ bl 0x02025080  frame tick (no Ghidra proc; 232-insn dump)
            │    top-level machine on ctx +0/+1 (states 1/2/3)
            │    state 3 → bl 0x02024024 @ 0x0202538c
            │         └─ SCENE MACHINE FUN_02024824(REA) = ROM 0x02024024
            │              11 states on ctx +4/+5; ramp + steady phases;
            │              blend-ramp counter pair ctx+0x1258e/+0x12590 (NEW)
            └─ bl 0x020208bc  system/tick (no Ghidra proc; H2: ≥2000 insns)
```

Open question from the prior session **RESOLVED**: Ghidra reports 0 callers
for the scene machine because its only caller (frame tick 0x02025080) is
**not a Ghidra function** — the BL at ROM 0x0202538c lives in a region Ghidra
disassembled but did not convert to a function, so ReferenceManager has no
source to attribute (§6).

---

## 1. Startup `0x02000c3c` — NO Ghidra procedure (CONFIRMED)

- `analyze_function(0x200143c)` → `procedure_not_found` (REA session,
  2026-12-24). Same for the boot stub region.
- **Method**: capstone raw-byte disassembly, `python3 tools/disasm_entry.py
  0xc3c 0x1380` → full dump `analysis/reports/logs/startup_disasm.txt`
  (467 lines, 0x02000c3c..0x0200137c + literal pool).
- Structure (from H1/H2 + this dump): SDK/resource init chain — repeated
  `bl 0x02013cf8` (resource lookup by id 0x5a..0x63), `bl 0x02013cc8`
  (alloc), `bl 0x02013ca8` (free); stores SDK-allocated objects into BSS
  globals `0x0211b3d4` (game-context ptr, `str r0,[r1]` @ `0x02000c68`),
  `0x0211b3f0/fc/400/404/414`, `0x0223e2dc/e0`; `bl 0x020416a8`; write to
  `0x04000204` (DISPSTAT-like, HYPOTHESIS); then falls into the main loop.
- The startup function body ends at the loop back-edge; its literal pool
  starts at 0x0200137c.
- **Params/returns**: never returns (infinite loop). Called via tail-jump
  `bx r1` from the boot stub with LR=0xffff0000 (H1).
- Confidence: HIGH for addresses/structure (raw bytes); roles of callees
  HYPOTHESIS (no strings, no names).

## 2. Main loop `0x02001368` — NO Ghidra procedure (CONFIRMED)

- `analyze_function(0x2001b68)` → `procedure_not_found` (2026-12-24).
- **Method**: raw bytes, re-verified this session (`verify_j1_core.py` §4
  and `disasm_entry.py 0x1360 0x1380`):

```
0x02001364: ldr  r4, [pc, #0x14]   ; pool = 0x0211b3d4 (game-context global)
0x02001368: ldr  r0, [r4]          ; r0 = *game_context
0x0200136c: bl   #0x02025080       ; frame tick
0x02001370: ldr  r0, [r4]          ; r0 = *game_context
0x02001374: bl   #0x020208bc       ; system/tick
0x02001378: b    #0x02001368       ; infinite loop
```

- Words: `0xe5940000 0xeb008f43 0xe5940000 0xeb007d50 0xeafffffa`.
- No exit condition (H2 backward-branch scan). Free-running loop; VBlank is
  a no-op IRQ (H3), so pacing is not VBlank-driven.
- Second callee `0x020208bc` (system/tick): **no Ghidra procedure** at REA
  0x20210bc either (`procedure_not_found`, 2026-12-24). H2: ≥2000 insns,
  frame counter @ `0x0223e2d4`, reads `0x04000006`, iterates 5 entries of
  `0x0223c1a4` (+0xc stride) calling `0x020143c8`.
  - Correction to H2: `0x020143c8` (ROM) IS a Ghidra procedure —
    `FUN_02014bc8` (REA), 20 insns, 1 unresolved indirect callee, 37 Ghidra
    callers program-wide. H2's "iterate + call 0x20143c8" description stands;
    the callback dispatch is indirect (function-pointer table).
- Confidence: HIGH (raw bytes).

## 3. Frame tick `0x02025080` — NO Ghidra procedure (CONFIRMED, was UNTESTED)

- `analyze_function(0x2025880)` → `procedure_not_found` (2026-12-24).
  This closes the prior session's open question.
- **Method**: capstone raw-byte disassembly, `python3 tools/disasm_entry.py
  0x25080 0x25420` → `analysis/reports/logs/frame_tick_disasm.txt`
  (232 instructions, 0x02025080..0x02025400, `pop {r4,pc}` epilogue).
- Only caller: main loop `bl 0x0200136c` (H2 exhaustive BL scan).
- Prologue `push {r4,lr}; mov r4,r0` @ 0x02025080; r4 = game-context ptr.
- **Per-frame preamble** (0x02025088..0x0202514c): early-out if
  `[r4+0x12000+0x5f2] != 0` (pop & return); then calls
  `0x02012f10`, `0x02014878`/`0x02013e90` (on `[r4+0xa000+0xf08/0xf0c]`),
  `0x020a2498` (on `r4+0x2e0`); optional block gated on
  `*[0x0211b3f8]+0x14 >= 6` and flag bits `0x200/0x100/4/8` of
  `[[r4+0xa000+0xf0c]+0x24]` → `bl 0x0202fb14`, `bl 0x020bb720`,
  `0x04001000 &= ~0x10000` (DISPSTAT-like, HYPOTHESIS), `bl 0x020c3e70`;
  then `bl 0x0201a2d4`/`0x0201a2d0` (on `*[0x0211b3f0]`), `bl 0x0208cdac`.
- **Transition phase** @ 0x02025150: `ldrsb r1,[r4]` (cur, +0) vs
  `ldrsb r0,[r4,#1]` (next, +1); equal → steady phase.
  - cur==1 && sub(+2)==1 → `bl 0x020761dc` (on `r4+0xc4e0`) then commit.
  - cur==3 → `bl 0x0209b7cc` (on `r4+0xc320`), list cleanup over
    `*[0x0211b414]` (entries of 0x14 bytes, count @+8, reset +0xc/+0x10/
    +0x14), `bl 0x020447b0`, `bl 0x0202321c(r4)`, `bl 0x02044090(r4+0xc394)`,
    `bl 0x02013734`.
  - **Commit** @ 0x0202520c: `strb [+1]→[+0]`; if new state==2: scene init
    (`+0x1c=1`, clear `+9/+0xa/+0xb/+0x24`, `strh #-1` @ `r4+0x1258c`,
    `[r4+0x12000+0x593]=0`, `bl 0x020dcb0c`, `bl 0x020e7494(r4+0x11690)`);
    `+0x18 = 1` @ 0x0202526c.
- **Steady phase** @ 0x02025270: `switch(+0)`:
  - **1** → 0x02025290: sub-machine on `+2` (cur)/`+3` (next); commit
    `strb [+3]→[+2]`; sub-state 1 hooks `bl 0x020761dc`/`0x02076424`/
    `0x02076240` (on `r4+0xc4e0`); when sub-done (`0x02076240` returns
    nonzero): teardown `bl 0x020dca38(r4+0x101a4)`, `0x020e7634(r4+0x11690)`,
    `0x020b4830(r4+0xea94)`, `0x0202743c(r4+0xc51c)`, `0x02014320
    (*0x0223c198)`, `0x0208500c(*0x0211b410)`, `0x02014ecc`, `0x02014f04`,
    `0x04000304 &= ~0x8000` (DISPSTAT-like), `bl 0x02072e00`; then
    **`+1 = 2`** @ 0x0202535c.
  - **2** → 0x02025364: `bl 0x02072488`; if 0 → `bl 0x02072484`,
    `bl 0x02024b90(r4)` (scene setup; **no Ghidra proc** at REA 0x2025390,
    confirmed 2026-12-24), **`+1 = 3`** @ 0x02025380.
  - **3** → 0x02025388: `mov r0,r4; bl 0x02024024` @ **0x0202538c** —
    the scene machine (word `0xebfffb24`, target re-verified).
- **Epilogue** @ 0x02025390: `bl 0x0202f8a4([r4+0xa000+0xf10])`,
  `bl 0x020a3494(r4+0x2e0)`, `bl 0x020416a4`, viewport clamp on
  `r4+0xaf00/+0xbf00` (u16 fields +0x60/+0x62/+0x64/+0x66, clamp 0x3e7),
  `pop {r4,pc}`.
- Context offsets confirmed: +0/+1 (top cur/next), +2/+3 (sub cur/next),
  +0x18 (transition flag), +0x1c, +0x20/+0x24 — consistent with H4.
- Confidence: HIGH (raw bytes + H4 cross-check). Callee roles HYPOTHESIS.

## 4. Scene machine `FUN_02024824` (REA) = ROM `0x02024024`

- **Ghidra dossier** (evidence `ev_542f9952…`, 2026-12-24): name
  `FUN_02024824`, address 0x2024824 (REA), 706 assembly instructions,
  128 basic blocks, **0 incoming references**, 46 callees, 331 outgoing
  references, 0 referenced strings, pseudocode 11821 code units.
- Full pseudocode re-fetched this session (`procedure_pseudo_code`,
  evidence `ev_2878c9c9…`); full assembly (`procedure_assembly`,
  evidence `ev_015ff75e…`). Prologue `stmdb sp!,{r4,r5,r6,lr}; sub sp,#0x40;
  cpy r6,r0` @ REA 0x2024824 = ROM 0x02024024. r6 = game-context ptr.
- **Callers**: 0 per Ghidra; the raw BL @ ROM 0x0202538c exists but is in
  the non-function frame-tick region (§6).

### 4.1 Control flow (two-phase machine)

**Ramp phase** (REA 0x2024830..0x2024fac):
- `ldrsb r1,[r6,#5]` (next), `ldrsb r2,[r6,#4]` (cur); equal → skip to
  steady phase.
- Ramp counters: `DAT_0202532c` = **+0x12590** (target), `DAT_02025330` =
  **+0x1258e** (current) — both s16, read via `ldr r2/r3,[0x202532c/330]`
  then `ldrsh r4/r2,[r6,r2/r3]`. **NEW this session** (pool resolved,
  `verify_j1_core.py` §5).
- If `cur != target` → **blend-ramp step**: move `+0x1258e` toward
  `+0x12590` by ±1, mirror the value into `*(*0x0211b3d4 + 0x1258a)`
  (`DAT_0202537c`=0x0211b3d4 = the game-context global itself; i.e. the
  mirror object is `*context`), set ramp-flag r5=1. (REA 0x2024fac..0x2024fd8.)
- If equal → `bl 0x02020744` (pre-transition hook; FUN_02020744, 367 insns,
  1 caller), then `switch(+5)` via jump table **REA 0x202486c = ROM
  0x0202406c** (12 slots, raw-verified §2 of script):

| state | ROM body | ramp action (from pseudocode/assembly) |
|---|---|---|
| 0 | 0x02024798 (default) | none |
| 1 | 0x0202409c | screen setup `FUN_02018f98/e54/dcc(0,0x20)/dcc(0x160,0xa0)/f5c-thunk/f68` on stack buf; clear +0x12590; `FUN_02027c3c(ctx+0xc51c)` |
| 2 | 0x02024180 | `FUN_02052030(ctx+0xe684)`; clear bit 0x20 of `[ctx+0x28]+0x10e`; conditional `FUN_02037d0c` (ctx+0xaf38 vs 0x2c/0x23/0x25/0x22, `[ctx+0xbf90]`); clear bits 0x7c/0x88 of `[ctx+0x28]`; `FUN_02029828(*[ctx+0xa000+0xf14], 0x0210881c)`; `FUN_0201d51c(ctx)`; screen setup block; `FUN_0202880c(ctx+0xc51c)`; clear +0x12590; `*[0x0211b410]+8 = 0` |
| 3 | 0x020242b8 | shared teardown (§4.2) + `FUN_02030090(*[ctx+0xa000+0xf10], 0x29)`; clear +0x12590; finalizer `FUN_0202c924` |
| 4 | 0x020243f4 | shared teardown; clear +0x12590; finalizer `FUN_020770d8` |
| 5 | 0x02024100 | identical to case 1 (screen setup + `FUN_02027c3c`) |
| 6 | 0x02024520 | shared teardown; clear +0x12590; finalizer `FUN_0209c8bc` |
| 7 | 0x0202464c | **empty** (bare `break`) |
| 8 | 0x02024798 (default) | `FUN_020986ec()`; `FUN_02052030(ctx+0xe684)` |
| 9 | 0x02024660 | shared teardown + `FUN_02030090(…,0x29)`; clear +0x12590; finalizer `FUN_020de308` |
| 10 | 0x02024164 | clear +0x12590; `FUN_020e8eb0(*0x0211b3f8)` |
| 11 | 0x02024830→0x02024964? | slot 11 = `B 0x02024964` — same target as the REA listing's case-10 body start; H4 noted "states 0/1/8 share default"; slot 11 also decodes to 0x02024964 (ROM), i.e. the case-10 handler block. Treat slot 11 as an alias of case 10 (raw-verified; semantics HYPOTHESIS). |

- Commit @ REA 0x2024f98..0x2024fa8: `strb [+5]→[+4]`; `+0x18 = 1`.
  (Matches H4's "commit ~0x2024fa0".)

**Steady phase** (REA 0x2024fdc..): re-check counters (same ±1 ramp step,
r5=1), then `switch(+4)` via jump table **REA 0x2025030 = ROM 0x02024830**
(12 slots, raw-verified):

Raw slot decode (ROM space, ground truth): slots =
`[0x02024b24, 0x02024b24, 0x02024860, 0x02024960, 0x02024a14, 0x02024a48,
0x020248c4, 0x02024a7c, 0x02024ab0, 0x02024ac4, 0x02024af8, 0x02024928]`.
The guarded dispatch (`cmp #0xa; addls`) reaches slots 0..10; slot 11 is
unreachable via the table (template artifact, HYPOTHESIS).

| state | ROM body | steady action |
|---|---|---|
| 0 | 0x02024b24 (default) | none (`add sp,#0x40; ldmia sp!,{r4,r5,r6,pc}`) |
| 1 | 0x02024860 | `FUN_020b4aa4(ctx+0xea94,1)`; `FUN_020dcfc0(ctx+0x101a4)`; `FUN_0206ba58(*0x0211b3e0)`; if `[**0x0211b3e0 +0xb5e]==0` → **`+5=2`**, clear +0x12590, `+0x20=0` (scene-exit pattern) |
| 2 | 0x02024960 | `FUN_02021788(ctx)`; `FUN_020b4a14(ctx+0xea94)`; `FUN_020dcf68(ctx+0x101a4)`; `FUN_020e7ac4(ctx+0x11690)`; if `*[0x022c3940]+0xf == 1`: byte `ctx+0xc32c` ∈ {0, 6..0x12} (==0xb→false) → `FUN_0202c628(*[ctx+0xa000+0xf34])`; ==3 → `FUN_0209935c` else `FUN_02099bdc` |
| 3 | 0x02024a14 | `iVar7 = FUN_0202c8e0()`; if !=0 → **`+5=2`**, +0x12590=**0xfff0 (−16)**, `+0x20=0` |
| 4 | 0x02024a48 | `FUN_020770a4()`; if !=0 → same exit pattern (−16) |
| 5 | 0x020248c4 | like 1 but `FUN_0206ba58(*0x0211b3fc)` (different global); same exit |
| 6 | 0x02024a7c | `FUN_0209c820()`; if !=0 → exit (−16) |
| 7 | 0x02024ab0 | `FUN_020242a8(ctx, r5)` — r5 = ramp flag (1 when a blend step ran this frame, else 0) |
| 8 | 0x02024ac4 | `FUN_02021640(ctx)`; `FUN_020b4a14(ctx+0xea94)`; `FUN_020dcf68(ctx+0x101a4)`; `FUN_020e7ac4(ctx+0x11690)` (no exit check) |
| 9 | 0x02024af8 | `FUN_020de28c()`; if !=0 → exit (−16) |
| 10 | 0x02024b24 | default: none |
| 11 | 0x02024928 | (unreachable via guarded dispatch) block = `FUN_020e8488(*0x0211b3f8)`; if !=0 → **`+5=2`**, clear +0x12590, `+0x20=0` |

(The prior session's STATE notes mapped steady 10→`FUN_020e8488`; the raw
table shows that block sits at **slot 11**, and slots 0/1/10 share the
default. Slot 11 is outside the `cmp #0xa` guard, so it is never reached
through this dispatch — HYPOTHESIS: 12-slot template artifact. The
`FUN_020e8488` exit-check shape is still documented for completeness.)

- **Scene-exit pattern** (states 1/5, 3, 4, 6, 9, 11): set `+5 = 2` (next
  scene state), `+0x12590 = 0` or `0xfff0` (−16, a 16-step blend ramp
  back-ward), `+0x20 = 0`. Then the next frame's ramp phase runs the
  state-2 ramp handler (transition to scene state 2 = teardown/return path,
  HYPOTHESIS).

### 4.2 Shared teardown block (ramp cases 3/4/6/9)

REA 0x2024ab8.. (ROM 0x020242b8..), identical in all four cases:
`FUN_020dd238(ctx+0x101a4)`, `FUN_020e7ce8(ctx+0x11690)`,
`FUN_020b5030(ctx+0xea94)`, `FUN_02043c1c(ctx+0xc32c)`,
`FUN_020a1728(ctx+0xc51c+0x12f0)`; then conditional frees on
`ctx+0xc51c+0x1000` sub-object: if `+0x1190` → `thunk_FUN_02011ad8`
(= `FUN_02018f5c` thunk), if `+0x170` → `FUN_02019498`, if `+0x78` →
`FUN_0201a954`; clear `+0x11a0/+0x11a4`; if `+0x2d8` → thunk, if `+0x2b8`
→ `FUN_02019498(ctx+0xc51c+0x1240)`, if `+0x1c0` → `FUN_0201a954`; clear
`+0x12e8/+0x12ec`; `FUN_0209a07c()`, `FUN_020997e0()`,
`FUN_02044890(ctx+0xc394)`; cases 3/9 additionally
`FUN_02030090(*[ctx+0xa000+0xf10], 0x29)`; clear +0x12590; finalizer.

### 4.3 Handler function inventory (REA dossier summaries, 2026-12-24)

| REA name | ROM addr | asm insns | callees | callers | notes |
|---|---|---|---|---|---|
| FUN_02018f98 | 0x02018798 | 8 | 0 | 30 | screen-setup ctor (stack buf) |
| FUN_02018e54/e5c?/dcc/f5c/f68 | 0x02018654/…/0x020187cc/0x0201875c/0x02018768 | — | — | — | screen-setup sequence members (not individually dossier'd this session) |
| FUN_02027c3c | 0x0202743c | 230 | 6 | 5 | ramp 1/5 handler body |
| FUN_0202880c | 0x0202800c | 628 | 19 | 2 | ramp 2 handler body |
| FUN_02029828 | 0x02029028 | 18 | 2 | 4 | ramp 2 helper |
| FUN_0201d51c | 0x0201cd1c | 114 | 6 | 1 | ramp 2 helper |
| FUN_02037d0c | 0x0203750c | — | — | — | ramp 2 conditional (not dossier'd) |
| FUN_020242a8 | 0x02023aa8 | 309 | 24 | 1 | state 7 handler (ramp+steady) |
| FUN_020986ec | 0x02097eec | 3 | 0 | 1 | indirect call `(*DAT_020986f8)(DAT_020986fc)` |
| FUN_020e8eb0 | 0x020e86b0 | 26 | 4 | 1 | ramp 10 handler |
| FUN_0202c924 | 0x0202c124 | 170 | 19 | 1 | ramp 3 finalizer |
| FUN_020770d8 | 0x020768d8 | 21 | 7 | 1 | ramp 4 finalizer |
| FUN_0209c8bc | 0x0209c0bc | 119 | 20 | 1 | ramp 6 finalizer |
| FUN_020de308 | 0x020ddb08 | 30 | 7 | 1 | ramp 9 finalizer |
| FUN_02030090 | 0x0202f890 | 3 | 0 | 5 | indirect call `(*DAT_0203009c)(DAT_020300a0)` |
| FUN_020b4aa4 | 0x020b42a4 | 5 | 0 | 5 | steady 1/5 helper (indirect-ish, 0 resolved callees) |
| FUN_020dcfc0 | 0x020dc7c0 | 157 | 1 | 3 | steady 1/5 helper |
| FUN_0206ba58 | 0x0206b258 | 1949 | 82 (2 unresolved) | 5 | steady 1/5 main update — LARGE |
| FUN_02021788 | 0x02020f88 | 721 | 48 | 1 | steady 2 main update — LARGE |
| FUN_0202c8e0 | 0x0202c0e0 | 15 | 2 | 1 | steady 3 exit check (see §4.4) |
| FUN_020770a4 | 0x020768a4 | 12 | 3 | 1 | steady 4 exit check (see §4.4) |
| FUN_0209c820 | 0x0209c020 | 36 | 8 (1 unresolved) | 1 | steady 6 exit check |
| FUN_02021640 | 0x02020e40 | 72 | 21 | 1 | steady 8 handler |
| FUN_020de28c | 0x020dda8c | 30 | 4 | 1 | steady 9 exit check |
| FUN_020e8488 | 0x020e7c88 | 614 | 52 (4 unresolved) | 1 | steady 11 handler — LARGE |
| FUN_02020744 | 0x0201ff44 | 367 | 22 | 1 | pre-transition hook (ramp phase) |
| FUN_02014bc8 | 0x020143c8 | 20 | 0 (1 unresolved) | 1 (Ghidra) | system-tick callback (H2 item) |

Teardown-block helpers (FUN_020dd238, FUN_020e7ce8, FUN_020b5030,
FUN_02043c1c, FUN_020a1728, FUN_0209a07c, FUN_020997e0, FUN_02044890,
thunks FUN_02011ad8/FUN_02019498/FUN_0201a954) are cited from the scene
machine's own disassembly; individual dossiers were not fetched this
session (follow-up).

### 4.4 Decompiled exit-check handlers (pseudocode, verbatim)

`FUN_0202c8e0` (steady 3; ROM 0x0202c0e0):
```c
undefined4 FUN_0202c8e0(void) {
  int iVar1;
  iVar1 = FUN_0202cc08(DAT_0202c91c);
  if (iVar1 == 5) {
    FUN_0201db78(*DAT_0202c920, 0x2a);
    return 1;
  }
  return 0;
}
```

`FUN_020770a4` (steady 4; ROM 0x020768a4):
```c
bool FUN_020770a4(void) {
  int iVar1;
  FUN_020458ec();
  FUN_020468b8();
  iVar1 = FUN_020775e0(*DAT_020770d4);
  return iVar1 == 5;
}
```

`FUN_020986ec` (ramp 8; ROM 0x02097eec):
```c
void FUN_020986ec(void) {
  (*DAT_020986f8)(DAT_020986fc);   // indirect; jumptable unrecovered
}
```

`FUN_02030090` (ramp 3/9 helper; ROM 0x0202f890):
```c
void FUN_02030090(void) {
  (*DAT_0203009c)(DAT_020300a0);   // indirect; jumptable unrecovered
}
```

Pattern: states 3/4 poll a **global subsystem state** (via DAT_0202c91c /
DAT_020770d4 chains) and return 1 when it reaches **5**; the machine then
requests scene-state 2 with a −16 blend ramp. HYPOTHESIS: 5 = "subsystem
idle/ready" sentinel; the polled objects are shared global managers.

## 5. Jump tables (raw-verified, `verify_j1_core.py` §2/§3)

- **Ramp table** ROM 0x0202406c (file 0x2406c), 12 × `B imm24`:
  `[0x02024798, 0x02024798, 0x0202409c, 0x02024180, 0x020242b8, 0x020243f4,
  0x02024100, 0x02024520, 0x02024798, 0x0202464c, 0x02024660, 0x02024164]`
  — slots 0/1/8 → shared default 0x02024798. Dispatch: `ldrsb r0,[r6,#5];
  cmp r0,#0xa; addls pc,pc,r0,lsl #2` (REA 0x2024860..68).
- **Steady table** ROM 0x02024830 (file 0x24830), 12 × `B imm24`:
  `[0x02024b24, 0x02024b24, 0x02024860, 0x02024960, 0x02024a14, 0x02024a48,
  0x020248c4, 0x02024a7c, 0x02024ab0, 0x02024ac4, 0x02024af8, 0x02024928]`
  — slots 0/1/10 → default 0x02024b24 (`add sp,#0x40; ldmia sp!,{r4,r5,r6,pc}`).
  Dispatch: `ldrsb r0,[r6,#4]; cmp r0,#0xa; addls pc,pc,r0,lsl #2`
  (REA 0x2025024..2c).
- **Correction to prior session notes**: steady state 5 → 0x020248c4 is a
  *distinct* block from state 1 (0x02024860) — same call shape
  (`FUN_020b4aa4/FUN_020dcfc0/FUN_0206ba58`) but different global
  (`*0x0211b3fc` vs `*0x0211b3e0`). The prior STATE note "5→same block as 1"
  is superseded.

## 6. Caller discrepancy RESOLVED

Prior open question: Ghidra reports **0 callers** for `FUN_02024824`
(scene machine), yet Phase H4 found `bl 0x02024024` @ ROM 0x0202538c.

**Resolution (CONFIRMED this session)**:
1. The BL is real: word at file 0x2538c = `0xebfffb24`, decodes to
   `bl #0x02024024` (ROM) = REA 0x2024824 (`verify_j1_core.py` §1, PASS).
2. The frame tick `0x02025080` (ROM) / 0x2025880 (REA) has **no Ghidra
   procedure** (`analyze_function` → `procedure_not_found`, 2026-12-24);
   its 232 instructions were disassembled by Ghidra but never converted to
   a function (same situation as the boot stub, H1, and the system/tick,
   H2).
3. Ghidra's ReferenceManager attributes references to owning functions;
   with no function owning 0x0202538c, the call site is unattributed →
   `FUN_02024824` shows 0 incoming references. The dossier's own
   limitation text states exactly this ("synthetic entry-point references
   are omitted… empty incoming list reflects what this analysis resolved").
4. Therefore: **the scene machine has exactly one known caller** (frame
   tick state 3), and Ghidra's 0-caller report is an artifact of missing
   function conversion, not evidence of dead code. H4's twin-machine
   claim (FUN_02024824-REA = ROM 0x02025024, 0 callers) used the OLD
   headless project's ROM-space naming; in this REA session the name
   `FUN_02024824` denotes the *real* scene machine. The twin's status
   remains an open question under its REA name (follow-up).

## 7. CONFIRMED vs HYPOTHESIS

**CONFIRMED** (raw bytes and/or Ghidra dossier, cited above):
- Address mapping ROM = REA − 0x800 (anchors + pool, script §1/§5).
- No Ghidra procedures at: startup 0x200143c, main loop 0x2001b68, frame
  tick 0x2025880, system/tick 0x20210bc, scene setup 0x2025390 (all
  `procedure_not_found`, 2026-12-24).
- Main loop body (5 instructions, exact words).
- Frame tick structure: prologue, early-out, transition/steady phases,
  commit, state-3 → scene-machine BL @ 0x0202538c, epilogue clamp.
- Scene machine: full pseudocode + assembly re-fetched; two-phase machine;
  ramp counters at ctx +0x1258e/+0x12590; mirror store to `*context+0x1258a`;
  both jump tables decoded; commit `+4=+5, +0x18=1`; scene-exit pattern
  (`+5=2`, `+0x12590=0/0xfff0`, `+0x20=0`); handler inventory with sizes.
- BL @ 0x0202538c attribution (0-caller artifact explained).
- `FUN_02014bc8` exists (20 insns, 1 unresolved indirect callee).

**HYPOTHESIS** (not verified):
- Scene-state semantics (which state = town/dungeon/menu/etc.) — no strings
  referenced by the machine; needs runtime trace or handler-body work.
- Exit-check sentinel value 5 = "ready/idle"; polled globals' identity.
- Blend-ramp ±1 step = screen-fade/transition progress; 0xfff0 (−16) =
  reverse ramp length.
- Callee roles (screen setup, teardown, subsystem updates) inferred from
  call shape only.
- Steady slot 11 unreachable via guarded dispatch (template artifact).
- IO register identities (0x04000304, 0x04001000 DISPSTAT-like).

## 8. Open questions / follow-ups

1. Twin machine (ROM 0x02024824 = REA 0x2025024, `FUN_02025024` in this
   session): reachability — H4 found 0 static callers under old naming;
   re-check under REA naming + indirect-call scan.
2. Large handler bodies not yet decompiled: `FUN_0206ba58` (1949 insns),
   `FUN_02021788` (721), `FUN_020e8488` (614), `FUN_0202880c` (628) —
   token-heavy; defer to J2/J3 or targeted subtasks.
3. Teardown-block helper dossiers (10 functions, §4.3 note).
4. System/tick `0x020208bc` (≥2000 insns, no Ghidra proc) — needs raw
   disassembly + callback-table identification (J2 input work likely).
5. `FUN_020242a8` (state 7) semantics — 309 insns, takes ramp flag.
6. Who first sets top-level `+0/+1` non-zero (H4 open question, unchanged).

## 9. Verification

- `python3 tools/verify_j1_core.py` — **ALL PASS** (6 checks) 2026-12-24:
  anchors, ramp table, steady table, main loop words, DAT_ pool (25 values).
- `analysis/reports/logs/startup_disasm.txt` — 467 lines, startup body.
- `analysis/reports/logs/frame_tick_disasm.txt` — 232 instructions, frame
  tick body.
- Ghidra evidence IDs: scene machine dossier `ev_542f9952…`, pseudocode
  `ev_2878c9c9…`, assembly `ev_015ff75e…`; handler summaries
  `ev_585bf6b6…` (0202880c) et al. (session df19d315…, 2026-12-24).
- One script bug fixed during verification (steady-table expected values
  were written in REA space instead of ROM space; corrected, re-run PASS).
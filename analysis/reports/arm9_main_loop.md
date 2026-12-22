# ARM9 Main Loop — Task H2 Findings

**Date**: 2026-12-22
**Source**: `extracted/arm9.bin` (faithful copy of ROM 0x4000..0x126db8; load 0x02000000)
**Method**: capstone disassembly of raw bytes (ground truth per .rules); cross-checked
against `analysis/reports/arm9_functions.csv` (Task D6) and raw-byte literal pools.
**Scope**: startup chain from Task H1 tail-jump target 0x02000c3c.

## Summary

The ARM9 **main loop is at 0x02001368**, an infinite loop at the tail of the
startup function (which begins at 0x02000c3c, the tail-jump target from the
boot stub — Task H1). Each iteration:

1. loads the game-context pointer from global `0x0211b3d4` (BSS),
2. calls **`0x02025080`** (frame/scene update — large function, ≥565 insns),
3. calls **`0x020208bc`** (per-frame system/tick update — large function, ≥2000 insns),
4. branches back to 0x02001368 (no exit condition found in the loop body).

```
0x02001364: ldr  r4, [pc, #0x14]   ; pool[0x02001380] = 0x0211b3d4 (game-context global)
0x02001368: ldr  r0, [r4]          ; r0 = *game_context
0x0200136c: bl   #0x2025080        ; frame/scene update
0x02001370: ldr  r0, [r4]          ; r0 = *game_context
0x02001374: bl   #0x20208bc        ; per-frame system/tick update
0x02001378: b    #0x2001368        ; infinite loop
```

## 1. How the loop was located

- Task H1 established the boot stub (0x02000800..0x02000914) tail-jumps
  (`bx r1`, LR=0xffff0000) to the **real startup at 0x02000c3c**.
- Disassembling 0x02000c3c..0x0200137c (the startup function body; its literal
  pool begins at 0x0200137c) and scanning for backward branches found exactly
  one: **0x02001378 `b 0x02001368`**. The loop body 0x02001368..0x02001378 has
  no other branch out — it is an unconditional infinite loop.
- The startup body before the loop is SDK/resource initialization: repeated
  `bl 0x02013cf8` (HYPOTHESIS: OS resource-alloc/lookup by id — called with
  ids 0x5a..0x63 and sizes), `bl 0x02013cc8` (alloc), `bl 0x02013ca8` (free),
  scene/global stores into BSS globals (0x0211b3d4, 0x0211b3f0, 0x0211b3fc,
  0x0211b400, 0x0211b404, 0x0211b414, 0x0223e2dc, 0x0223e2e0), plus
  `bl 0x020416a8` and a write to `0x04000204` (DISPSTAT-like, HYPOTHESIS)
  just before the loop.

## 2. The two per-frame functions

| Address | Evidence | Role (HYPOTHESIS) |
|---------|----------|-------------------|
| `0x02025080` | `push {r4,lr}; mov r4,r0; bl 0x2012f10; ...` operates on `r4+0x12000`, `r4+0xa000`, `r4+0x2e0`, `r4+0x14`; ≥565 insns to first `bx lr`; 15+ distinct bl targets in first 200 insns; references no strings | frame/scene update (game logic tick) |
| `0x020208bc` | `push {r4-r7,lr}; sub sp,#4`; reads global `0x0223e2d4` (frame counter — `ldr r3,[r1]; add r3,#1; str r3,[r1]`), reads `0x04000006` (IME/KEYINPUT-like), iterates 5 entries of `0x0223c1a4` (+0xc stride) calling `0x20143c8`; ≥2000 insns; 15+ bl targets | per-frame system/tick update (input, timers, subsystems) |

Neither address is a Ghidra function start in `arm9_functions.csv` (auto-analysis
did not create functions there — same situation as the boot stub in Task H1).
They are real code, not thunks (both begin with prologues and contain long
call chains).

## 3. Game-context global

- `0x0211b3d4` lies in static BSS `[0x0211ae80, 0x022c9d80)` (Task C1/ModuleParams),
  so it is zeroed at runtime and written by the startup before the loop
  (`str r0,[r1]` at 0x02000c68 with r1=0x0211b3d4).
- 423 u32 references to `0x0211b3d4` exist in arm9.bin (pointer table / code
  ldr-pool hits) — it is a widely-used global, consistent with a "current
  game/scene context" pointer. HYPOTHESIS: this is the scene/state pointer
  that Task H4 should document.

## 4. Notes / follow-ups

- **H3 (VBlank handler)**: not located here. The loop is a free-running
  game tick, not a VBlank-driven loop. VBlank is likely an IRQ handler
  (cf. Task C1: IRQ dispatcher 0x01ff815c in ITCM block0, installed at
  DTCM+0x3FFC). Separate task.
- **H4 (scene/state machine)**: the game-context global 0x0211b3d4 and the
  scene stores in the startup (0x0211b3f0 etc.) are the natural starting
  points. HYPOTHESIS only.
- Register identities for 0x04000006 / 0x04000204 are HYPOTHESIS (GBATEK
  IO map); unverified.
- Function roles are HYPOTHESIS (no strings, no Ghidra names); addresses and
  loop structure are VERIFIED from raw bytes.

## 5. Verification

- Loop back-edge 0x02001378 → 0x02001368 re-read from raw bytes; no exit
  branch in body. Verified 2026-12-22.
- Startup tail-jump target 0x02000c3c confirmed in Task H1 report.
- Global 0x0211b3d4 confirmed inside BSS range; 423 raw u32 refs counted.
- Per-frame functions confirmed non-thunk (prologues + call chains) and
  absent from `arm9_functions.csv` function starts.
# Task M1 — Collision Chain Re-anchor Findings

**Date**: 2026-12-29 · **Status**: IN PROGRESS — M1a (re-anchor) partially done,
M1b/M1c blocked pending M1a completion.

## Summary

M1 (terrain-bitmap decode + wall collision) hit a blocking discovery: the
function addresses in `map_collision_re.md` §13 (the Phase 2n collision-chain
RE) **cannot be reproduced in the current arm9 binary analysis**. The report's
*semantic* descriptions (ent struct offsets, 2-bpp bitmap algorithm, slide
velocity) remain valid porting specs, but its *address mapping* is partially
wrong. This document records the evidence and the corrected anchor points.

## Environment note

The Ghidra project from Phases D/E was **lost** (build/ contained only CMake
output; no .rep/.opj). Re-imported arm9.bin fresh (2026-12-29):

- `analyzeHeadless build rf` + `import_arm9.java` → `/arm9/arm9` @ 0x02000000,
  ARM:LE:32:v5t, 1 block, size 0x122db8.
- `add_mem_blocks.java` → ITCM/DTCM/IO blocks (same as Task D4).
- `run_analysis.java` → auto-analysis clean: 216,616 instructions, 3,399
  functions, 0 ERROR-level events (54 s).
- Anchor functions created (Ghidra auto-analysis missed them; valid ARM
  prologues verified): `maybe_scene_machine` @ 0x02024024, `maybe_frame_tick`
  @ 0x02025080. Frame tick matches L5 exactly (calls keypad scanner
  `FUN_02013e90`, reads held_out +0x24, L+R+SELECT+START combo 0x200|0x100|4|8).

## Finding 1: §13 addresses do not reproduce

`m1_probe_gate.java` / `m1_dump_chain.java` checked the report's cited
addresses against the fresh analysis:

| Report label | Report addr | Fresh analysis result |
|---|---|---|
| dispatcher | 0x02082d84 | inside FUN_02082d4c (entity-anim helper, not dispatcher) |
| resolver | 0x020830b0 | `pop {r4,r5,pc}` epilogue (capstone-verified) |
| gate | 0x02082eb4 | small div helper `mov r2,#0x2d; mul; smull; asr` (capstone) |
| bitmap probe | 0x0203aed8 | bitfield setter (FUN_0203ae04 body), not 2-bpp probe |
| record probe | 0x02043524 | FUN_02043518 = record-table *free* function |
| map ctx DAT_02083098 | 0x02083098 | contains ARM **instructions** (0xebfea07f = BL), not a data pointer |

Semantic scans also empty: no immediate `0x5000` anywhere; no LDR/STR with
register+displacement 0xaf00..0xaf40 (raw-encoding decode, `m1_dec_disp.java`);
no references to 0x02083098.

**Root cause (HYPOTHESIS)**: the lost Ghidra project had different function
boundaries than the fresh import (Ghidra function discovery is analysis-order
dependent). The report's addresses came from the old project; the fresh
project's boundaries differ. The wire-capture PCs (runtime ground truth) are
still valid, but the report's Ghidra↔runtime mapping is not reproducible.

## Finding 2: Writer region IS confirmed (capstone ground truth)

`m1_capstone_check.py` disassembled the report's writer runtime address
0x020828fc (file 0x828fc). The code there **matches the report's writer
description**:

- references `ent+0x10f` (blocked flag: `ldrb r2,[sb,#0x10f]; orr r2,r2,#2;
  strb r2,[sb,#0x10f]`)
- references `ent+0x18` / `ent+0x20` (velocity X/Z: `ldr r0,[sb,#0x18]`,
  `ldr r0,[sb,#0x20]`)
- calls `bl #0x20826b4` (twice: 0x020828c8, 0x020829e0) and the jump-table
  dispatcher `0x02038464` (`push {r4,lr}; cmp r1,#4; addls pc,pc,r1,lsl #2`)
- upstream caller: `0x020826a8` → `0x020828b0`

So the ent struct offsets (velocity +0x18/+0x20, blocked flag +0x10f) and the
writer region are CONFIRMED. The gate/resolver/bitmap addresses are NOT.

## Finding 3: Seasonal-variant diff is a dead end (negative result)

`tools/diff_map_seasons.py` (new): compared CITY_01 SPRING vs AUTUMN/WINTER.
Result: only ~10% of bytes identical (41,401 / 382,496 B); SUMMER differs in
size. The largest identical span is the 1,524 B header (0x0..0x5f4). Seasonal
variants differ far too much for a clean structural-vs-graphic separation —
the .map format interleaves data such that this diff cannot isolate the
walkability layer. **Negative result recorded; approach abandoned.**

## Corrected anchor points (for M1a continuation)

Confirmed via capstone (runtime addresses; file offset = runtime − 0x02000000):

- Writer region: 0x02082800..0x02082a00 (ent velocity/blocked-flag code)
- Writer callee A: 0x020826b4 (called 2x from writer region)
- Writer callee B: 0x02038464 (jump-table dispatcher, `cmp r1,#4`)
- Writer upstream caller: 0x020826a8
- Scene machine: 0x02024024 (maybe_scene_machine; case 2 reads param_1+0xaf14)
- Frame tick: 0x02025080 (maybe_frame_tick; keypad + combo check confirmed)

## Next steps (M1 split)

- **M1a** (re-anchor, IN PROGRESS): capstone-walk the call chain from the
  confirmed writer region (0x020826b4, 0x02038464, 0x020826a8) to locate the
  real gate/probe functions and the map-struct field that holds the walkability
  layer pointer. Deliverable: corrected address table in this report.
- **M1b** (decode): once the layer pointer source is known, decode the 2-bpp
  walkability data from .map file bytes; verify against 172 maps.
- **M1c** (port): C-side walkability loader + gate (0=pass/2=blocked) + slide
  resolver (vel ±0x5000); unit test + melonDS spot-check.

## Tools created this session

- `tools/diff_map_seasons.py` — seasonal .map diff (negative result)
- `tools/m1_capstone_check.py` — capstone verification of §13 addresses
- `tools/m1_trace_writer.py` — capstone caller/callee trace of writer region
- `analysis/scripts/m1_probe_gate.java`, `m1_dump_chain.java`,
  `m1_find_chain.java`, `m1_verify_anchors.java`, `m1_create_anchors.java`,
  `m1_region_scan.java`, `m1_trace_af.java`, `m1_dbg_ldr.java`,
  `m1_dec_disp.java`, `m1_dump3.java` — Ghidra probes/dumps

## Evidence files

- `/tmp/m1_*.log` (transient; key outputs reproduced in this report)
- `analysis/reports/map_collision_wire_capture2.log.gdb` (runtime ground truth)
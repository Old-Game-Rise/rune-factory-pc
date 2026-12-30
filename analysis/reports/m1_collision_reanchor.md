# Task M1 — Collision Chain Re-anchor Findings

**Date**: 2026-12-29 · **Status**: M1a DONE (corrected address table in §6);
M1b/M1c next.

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

## Finding 4: Trap capture SUCCEEDED (2026-12-29, DeSmuME Z0 technique)

After 6 failed attempts (watchpoints broken on this stub — see Pitfalls in
STATE.md), a **plain instruction breakpoint (Z0)** at the ent-position writer
worked on the first try: `TRAP_BUDGET=6 sh tools/run_desmume_ent_writer.sh 420`.
User booted to the farm map and walked; **6 traps captured in ~2 s** (t=20.2 s).
Full trace: `analysis/reports/map_collision_trace7_desmume.log` (99 lines).

### 4.1 Trap evidence (all 6 traps identical pc/lr/sp)

- **pc = 0x0208217c** (runtime) = 0x0208297c (Ghidra, flat +0x800) — inside
  the ent-writer's position-integration sequence
- **lr = 0x02082800** (runtime) = 0x02083000 (Ghidra) — return address into
  the gate function (see §4.3)
- sp = 0x00027e3748; ent = 0x02194308; world X constant 6,963,200; world Z
  increased 20480 per trap: 2606848 → 2627328 → … → 2709248
- **Δ Z = exactly 20480 = 0x5000 per trap** — confirms the §13 slide-velocity
  semantics (the per-frame walk step); velocity X = 0 (user walked along Z)

**Interpretation (user-confirmed)**: the user walked on open ground and did
NOT collide with any solid object. The traps therefore capture the *movement*
path (writer fires every frame the player moves), **not** the collision
chain. The collision chain below is established statically; dynamic
collision capture (walking into a wall) remains an M1c verification step.

### 4.2 The ent-writer function (0x020820fc) — CONFIRMED

Capstone ground truth (`tools/m1a_resolve_writer.py`):

```
0x020820fc: push {r4, r5, lr}        ; function entry (found via backward scan)
0x02082104: mov r5, r0               ; r5 = ent
0x02082108: ldr r0, [r5, #0x18]      ; velX
0x02082118: ldr r1, [r5, #0x20]      ; velZ
0x02082168: ldr r1, [r5]             ; ent X
0x0208216c: ldr r0, [r5, #0x18]      ; velX
0x02082174: add r0, r1, r0
0x02082178: str r0, [r5]             ; ent X += velX   <- trap pc 0x0208217c is the NEXT insn
0x0208217c: ldr r1, [r5, #8]         ; ent Z
0x02082180: ldr r0, [r5, #0x20]      ; velZ
0x02082184: add r0, r1, r0
0x02082188: str r0, [r5, #8]         ; ent Z += velZ
```

Matches §13.2's writer description exactly (ent[0]+=ent[0x18], ent[8]+=ent[0x20]).

**Real caller found via stack-scan correlation**: the trap's stack word at
`sp+012: 0x02031bb4` is the return address of `bl #0x020820fc` at **0x02031bb0**
(inside the map-update region 0x02031b80..0x02031bb4, which reads
`[ctx+0xe000+0x6cc]` before calling). Other direct callers of 0x020820fc:
0x02030af8, 0x02031278, 0x02031c3c, 0x02031c88, 0x02031cd8, 0x02033e18,
0x02033f90, 0x0204128c, 0x0204150c, 0x02081ab0, 0x020913d0, 0x02091650,
0x02093f08 (13 total; the 0x02031xxx cluster is the movement path).

### 4.3 The gate function G (0x02082700..0x02082894) — CORRECTED probes

The trap's lr=0x02082800 is the instruction immediately after
`bl #0x020dc6a4` at **0x020827fc** — i.e. the trap fired while the gate was
calling the NPC/overlap probe (probe 5 below). The full gate:

| # | runtime addr | §13 label | corrected status |
|---|---|---|---|
| 1 | 0x0203b678 | probe2 3D-object matcher | MATCHES §13.4 (runtime addr exact) |
| 2 | 0x0201d3c0 + 0x02092304 | (ray projection pair) | new detail: §13 probe1's inner chain |
| 3 | 0x02042d24 | probe3 record-table SOLID | MATCHES §13.4 |
| 4 | 0x020e6edc | probe4 POI/region matcher | MATCHES §13.4 |
| 5 | 0x020dc6a4 | probe5 NPC/monster overlap | MATCHES §13.4; real function (full prologue `push {r4..fp,lr}`), NOT a thunk |
| 6 | 0x02038464 | jump-table dispatcher | MATCHES §13 (`cmp r1,#4; addls pc,pc,r1,lsl #2`) |

**NEW — the map-context pointer chain** (literal pool at 0x02082898):

- Gate reads `[0x0211b3d4]` → scene/map **context pointer** (global at BSS
  0x0211b3d4; the pool word 0x02082898 = 0x0211b3d4 is loaded by
  `ldr r0,[pc,#0x190]`-style instructions throughout G and by the probe
  wrapper 0x020826b4).
- Probe wrapper **0x020826b4**: `ldr r2,[pool]` (=0x0211b3d4); `ldr r1,[r2]`
  (ctx); `add r0, r1, #0xa000`; `ldr r0, [r0, #0xf1c]` → **layer pointer at
  ctx+0xaf1c** — this is §13's `map+0xaf1c` field, CONFIRMED with the exact
  instruction sequence. Then `bl #0x0203a6d8` (layer probe) with ent X/Z
  (r5+0/r5+4); result mapped 0→0, nonzero→2 (blocked).
- **0x0203a6d8 = the 2-bpp terrain walkability probe** (§13.4 probe1, runtime
  addr exact): reads layer struct `{u16 width, u16 height, u32 *data}`;
  clamps x/z; computes `data[(z>>2)*width + (x>>2)]`; extracts bits
  `((3-(x&3))*2)..+1` → 0..3 per 4×4-tile block. Algorithm matches §13.4
  verbatim. **This is the primary player-vs-terrain test and the M1b target.**

Gate control flow (capstone-verified): probe1 via 0x0203b678 → if 0, fall to
0x0208277c; else ray pair (0x0201d3c0/0x02092304) → `add r0,#0xff; and
r0,#0xff; cmp r0,#1; movls r0,#2` → blocked. probe3/probe4 nonzero ⇒ return 2.
probe5 (0x020dc6a4) result → 2-bit jump table `addls pc,pc,r0,lsl #2` at
0x02082824; cases 1–3 → `mov r4,#2` (blocked); case 3 also tests
`ldrh r1,[r6,#0x38]` bit0/bit6 → dispatcher 0x02038464 with r1=0.
Literal pool 0x02082898..0x020828ac: {0x0211b3d4, 0xc32c, 0x11690, 0x101a4,
0xafa6, 0xc321} — these are the §13 DAT_020830xx equivalents (offsets into
the map struct: +0xc32c etc.; 0xafa6 ≈ the +0xaf1c region family).

### 4.4 The resolver function W (0x020828b0) — CONFIRMED, single caller

- Entry `push {r4..sl,lr}; sub sp,#0x20`; early-out via `bl #0x020826b4`
  (the probe wrapper) at 0x020828c8 and again in a 2-iteration loop at
  0x020829e0.
- **blocked flag**: `ldrb r2,[sb,#0x10f]; orr r2,r2,#2; strb r2,[sb,#0x10f]`
  (0x020828d8–0x020828e8) — ent+0x10f bit1 set = blocked.
- velocity X `ldr r0,[sb,#0x18]` (0x0208292c), velocity Z `ldr r0,[sb,#0x20]`
  (0x02082958); ±1 tile adjustments into stack slots sp+0x10/0x14 (X) and
  sp+0x18/0x1c (Z); axis selector r7 ∈ {0,1,2,3}.
- zeroes ent+0x18/ent+0x20 when the resolved probe value == 2
  (0x020829f8–0x02082a14).
- slide-axis jump table `addls pc,pc,r7,lsl #2` at 0x02082a34 (r7=0..3 →
  0x02082a3c/40/44/48); slide cases build ±1-tile probe pairs from r8.
- **Single caller**: `bl #0x020828b0` at **0x020826a8** (inside function
  0x02082584 `push {r4,r5,lr}; sub sp,#0x1c` — the blocked-flag state
  machine: reads/sets ent+0x10f bits 1/2, calls W with the slide pair).
  No other direct callers found (static scan).

## 6. Corrected address table (M1a deliverable)

All runtime addresses; Ghidra = runtime + 0x800 (flat, verified). File offset
= runtime − 0x02000000.

| runtime | Ghidra | role | status |
|---|---|---|---|
| 0x020820fc | 0x0208287c | ent-writer (pos integration; trap pc 0x0208217c inside) | CONFIRMED (capstone + trap) |
| 0x02031bb0 | 0x020323b0 | movement-path caller of writer (map-update region) | CONFIRMED (stack-scan correlation) |
| 0x02082584 | 0x02082d84 | blocked-flag state machine; sole caller of resolver W | CONFIRMED |
| 0x020826a8 | 0x020832a8 | `bl W` site | CONFIRMED |
| 0x020826b4 | 0x02082eb4 | probe wrapper: reads ctx+0xaf1c layer ptr, calls 0x0203a6d8, maps 0/≠0 → 0/2 | CONFIRMED (capstone) |
| 0x0203a6d8 | 0x0203aed8 | **2-bpp terrain walkability probe** (§13.4 probe1) | CONFIRMED (capstone; algo matches §13.4) |
| 0x02082700..0x02082894 | +0x800 | gate function G (prologue not yet located; body verified) | CONFIRMED body; prologue OPEN |
| 0x020827fc | 0x02082ffc | `bl 0x020dc6a4` (probe5); lr=0x02082800 = trap lr | CONFIRMED |
| 0x0203b678 | 0x0203bf78 | probe2 3D-object matcher (§13.4) | MATCHES §13.4 |
| 0x0201d3c0 / 0x02092304 | +0x800 | ray-projection pair (probe1 inner) | new |
| 0x02042d24 | 0x02043524 | probe3 record-table SOLID (§13.4; inert in this ROM) | MATCHES §13.4 |
| 0x020e6edc | 0x020e76dc | probe4 POI/region matcher (§13.4) | MATCHES §13.4 |
| 0x020dc6a4 | 0x020dcea4 | probe5 NPC/monster overlap (§13.4); real function | MATCHES §13.4 |
| 0x02038464 | 0x02038c64 | jump-table dispatcher (`cmp r1,#4`) | MATCHES §13 |
| 0x020828b0 | 0x020830b0 | resolver W (wall-slide; ±0x5000 semantics) | CONFIRMED (capstone) |
| 0x0211b3d4 | n/a (BSS) | scene/map context pointer (global) | CONFIRMED (literal pool) |
| ctx+0xaf1c | n/a | walkability-layer pointer field (§13's `map+0xaf1c`) | CONFIRMED (0x020826b4 seq) |
| ent+0x0/+0x8 | n/a | world X/Z (s32, 1/256 px units) | CONFIRMED (§11.1 + trap) |
| ent+0x18/+0x20 | n/a | velocity X/Z | CONFIRMED |
| ent+0x10f | n/a | blocked flags (bit1 set by W; bit2 state machine) | CONFIRMED |
| 0x5000 | n/a | slide/walk velocity = 20480 | CONFIRMED (trap ΔZ) |

**§13 address verdict**: §13.4's five probe runtime addresses are ALL exact
matches. §13.3's *Ghidra* labels (FUN_02082d84 dispatcher, FUN_020830b0
resolver, FUN_02082eb4 gate) map to the old project's function boundaries;
in the fresh analysis the same code sits at 0x02082584/0x020828b0/0x02082700
(region). The *semantics* of §13 are fully confirmed; only the Ghidra
function-boundary labels were wrong.

## Open items (carry into M1b/M1c)

1. **Gate G prologue** not yet located (backward scan from 0x02082700 found
   only mid-function code at 0x020823d4; the function likely starts earlier —
   search backward past 0x020823d4, or find its callers via BL scan).
2. **Dynamic collision capture** (user must walk INTO a wall) to confirm the
   gate/resolver fire under blocking — M1c verification step.
3. **M1b**: decode the 2-bpp layer from `.map` bytes using the confirmed
   probe algorithm (0x0203a6d8) + layer struct {u16 w, u16 h, u32 *data};
   the layer pointer lives at ctx+0xaf1c — find the map-loader that writes it
   (scan for `str` to +0xaf1c region or the .map parser).
4. ent+0x38 (bit0/bit6 tested in gate case 3) — entity flags; layout still
   HYPOTHESIS (§11.3).

## Finding 5: M1b — walkability layer source (IN PROGRESS, 2026-12-29)

Goal: locate + decode the 2-bpp walkability layer. Progress:

### 5.1 CONFIRMED — the map loader + layer slot

The map-init function **0x020255d4** (`push {r4..sl,lr}`, r8 = ctx) is called
once per scene entry from the main scene loop at **0x02001360**. The loop
(0x02001358..0x02001378):

```
0x02001358: ldr r0,[pool 0x0211b3d4]; ldr r0,[r0]   ; ctx = *scene_ctx_ptr
0x02001360: bl 0x020255d4                          ; map init (once)
0x02001368: ldr r0,[r4]; bl 0x02025080            ; maybe_frame_tick (L5 anchor)
0x02001374: bl 0x020208bc                          ; scene/map update
0x02001378: b 0x02001368                           ; frame loop
```

This CONFIRMS 0x02025080 = frame tick (matches L5) and anchors the scene loop.

Map-init loads resources via the dispatcher **0x02013cf8** (key = id | cat<<24,
tail-calls resource manager 0x02013958). Three relevant lookups (type, cat=0x12,
id → ctx slot):

| type | id | ctx slot (rel) | post-call | role (HYPOTHESIS) |
|---|---|---|---|---|
| 4 | 6 | +0xa000+0xf14 | `bl 0x202928c` | ? |
| 0x2c4 (708) | 7 | +0xa000+0xf18 | `bl 0x20397e4`, `bl 0x2039784` | ? |
| **8** | **8** | **+0xa000+0xf1c = ctx+0xaf1c** | `bl 0x203a754` (**zeroes header**) | **walkability layer** |

The walkability-layer slot (ctx+0xaf1c) is **zero-initialized** (0x203a754 sets
width=height=data=0) at every map load. The probe wrapper (0x020826b4) reads
this slot and passes it to the 2-bpp probe (0x0203a6d8).

### 5.2 NEGATIVE RESULT — no sparse 2-bpp layer in `.map` files

`tools/m1b_find_walkability_layer.py` (new) scanned FARM_01_SPRING.map (786,608 B):

- A walkability map is mostly-walkable (2-bit value 0 → mostly 0x00 bytes;
  probe wrapper maps 0→pass, nonzero→blocked). Scanned for long zero-runs +
  plausible (u16 w, u16 h) grid headers.
- **58 zero-runs ≥64 B**, but they are the **u16 tile-ID allocation table**
  (sequential u16 runs e.g. 0x0276..0x0279, 0x034c..0x0360, interleaved with
  zeros) — the same table §5 of `map_collision_re.md` documented at the file
  tail. The largest (12,102 B @ 0x0bc8fe, all-zero) is surrounded by tile-ID
  data → padding within that table, NOT a walkability layer.
- **No plausible (w,h) grid header** with sparse following data found.
- Consistent with §5: the `.map` bulk is high-entropy (compressed/encoded
  graphics); LZ10/zlib ruled out there.

**Conclusion**: the walkability layer is NOT stored raw in the `.map` file. It
is either (a) decoded at runtime from the `.map` tilemap (tiles with a "solid"
attribute → blocked), or (b) loaded from a separate resource. The layer slot is
zeroed at load and **filled later** (scene update 0x020208bc or a deferred
decode) — the fill function is NOT inside map-init (verified: 0x020255d4..0x02025940
only zeroes slots + inits ~10 resource objects).

### 5.3 Probe callers (all collision CHECK sites, none fill the layer)

BL callers of 0x0203a6d8: 0x0201bd88, 0x0201bf78, 0x0201c408, 0x0201f284..0x0201f9d4
(cluster, each preceded by `ldr r12,[r0,#0xf1c]` = layer-slot read),
0x0203a6cc, 0x020826dc (the wrapper), 0x020a6590..0x020a69d0, 0x020c81b4.
These read the layer to test walkability; none write width/height/data.

### 5.4 DYNAMIC TRACE SUCCESS (2026-12-29) — layer format DECODED + VALIDATED

`tools/run_desmume_walkability.sh` (Z0 bp at 0x020826dc, the wrapper's probe
call) captured the layer while the user walked inside the **player's home**
(a relatively big house). Log: `analysis/reports/map_walkability_layer.log`.

**Captured ground truth (house map):**

- layer struct @ 0x021a0900: **width=128, height=64** (tiles),
  **data=0x022c9e04 = BSS+0x84** → a fixed statically-allocated scratch
  buffer (BSS starts 0x022c9d80); the game keeps ONE active layer (current
  map) at a time. Confirms the layer is **runtime-generated, not raw .map data**.
- probe call site 0x020826dc hit with r1=68, r2=18 (tile coords), lr=0x020828cc
  (return into resolver W 0x020828b0) → this is the wall-slide resolver's
  walkability check, i.e. the live collision path.
- data blob = 2048 bytes = height(64) × (width>>2 = 32) — matches the
  confirmed indexing `data[z*(width>>2) + (x>>2)]`.

**2-bpp decode CONFIRMED** (`tools/m1b_render_layer.py`, render saved to
`analysis/reports/map_walkability_house_render.txt`):

- byte = `data[z*32 + (x>>2)]`; 2-bit value per tile = `(byte >> ((3-(x&3))*2)) & 3`
  (MSB-first pair order: x&3=0 → bits 7-6, x&3=3 → bits 1-0).
- **value 0 = walkable ('.'), nonzero = blocked ('#')** — matches the probe
  wrapper (0→pass, nonzero→blocked). 0x55 = all-4-subtiles-blocked (wall fill);
  0x00 = all-walkable (floor); 0x40 = first subtile blocked (wall edge).
- Histogram: **22.3% walkable / 77.7% blocked** — a house is mostly walls.
- **SANITY CHECK PASS**: the render is an unmistakable house floor plan —
  thick wall border, a large central walkable room (~cols 61-105, rows 13-49),
  and a narrow 3-wide corridor/doorway at the bottom (cols ~81-83, rows 50-55).
  Aligns with the user's "player's home" context. Decode is correct, not inverted.

**Remaining M1b question (feeds M1c planning):** the layer is generated at
runtime in BSS; its ultimate source (the `.map` tilemap codec — §5 unknown —
or a separate file/attribute table) is NOT yet identified. Two port paths:

- **(A) Precompute via capture** (pragmatic, recommended): run the walkability
  trace per map, dump the 2-bpp blob, ship precomputed layer files. Sidesteps
  the unknown `.map` codec entirely; capture script already exists. Gate 1
  needs only a few maps; expand to all 172 later.
- **(B) Decode `.map` tilemap** (faithful): reverse the high-entropy tilemap
  codec + tile-attribute table to build the layer from `.map` bytes. Much more
  RE effort (§5 codec still unknown).

**M1b status**: layer format DECODED + sanity-checked on ≥1 map (house) →
explicit done-when met. `.map`-source/codec question deferred to M1c planning.

### 5.5 PATH B SUCCESS (2026-12-30) — layer decoded from `.map` bytes, 172/172

The walkability layer is stored **RAW (uncompressed)** in the `.map` file.
Decisive evidence + formula:

- **Exact match**: the captured house layer (2048 B) appears verbatim in
  `FARM_ROOM01A.map` @ **0x84** (`tools/m1b_search_map_for_layer.py`).
- **Structure** (`tools/m1b_locate_layer_any.py` + header diff): the layer
  header `{u16 width, u16 height}` sits at **`u32@0x04 + 0x10`** — K3's
  "field_04, purpose unknown" (header offset 0x04) is the section pointer.
  Verified on 4 maps by hand (FARM_ROOM01A 0x70→0x80, FARM_01 0x148→0x158,
  CITY_01 0x148→0x158, DUNG_A01 0x13c→0x14c; all +0x10).
- **172/172 VERIFIED** (`tools/m1b_verify_layer_formula.py`): for every map,
  `layer_off = u32@0x04 + 0x10`; `{u16 w, u16 h}` there; data = `(w>>2)*h`
  bytes with low distinct-byte count (2-bpp signature). 0 problem maps.
  Widths 32–276, heights 24–120; seasonal variants share identical offsets/dims.
- **Format** (identical to the runtime struct): header `{u16 width, u16 height}`
  then raw 2-bpp data; `byte = data[z*(w>>2) + (x>>2)]`,
  `value = (byte >> ((3-(x&3))*2)) & 3`, **0 = walkable, nonzero = blocked**.
  Farm histogram: 63.8% value-0 (open), 24.7% v1, 11.1% v3, 0.3% v2 — all
  nonzero block (the wrapper maps any nonzero → 2).
- **Sanity**: house render = floor plan (§5.4); farm render = open fields +
  buildings + bordered edges (`analysis/reports/map_walkability_farm01_render.txt`).

**Path B verdict: SUCCESS.** The collision walkability data for ALL 172 maps is
decodable directly from `.map` bytes — faithful, complete, no emulator capture,
no accessibility problem. (The `.map` graphics-tilemap codec remains unknown,
but it is NOT needed for collision; the port renders via converted assets — M2/M3.)

**M1c input (the complete C-side spec):**
```
.map file:
  u32 @ 0x04            = section offset S
  @ S+0x10:  u16 width, u16 height
             u8  data[(w>>2)*h]      ; 2-bpp, MSB-first pairs
walkability(x,z): byte = data[z*(w>>2) + (x>>2)]
                  v = (byte >> ((3-(x&3))*2)) & 3
                  return v==0 ? 0 (pass) : 2 (blocked)
```

## Next steps (M1 split)

- **M1a** (re-anchor): DONE — corrected address table in §6 above.
- **M1b** (decode): decode the 2-bpp walkability data from .map file bytes;
  verify against 172 maps. Algorithm confirmed (0x0203a6d8); layer-ptr field
  confirmed (ctx+0xaf1c); remaining: find the .map payload section + loader.
- **M1c** (port): C-side walkability loader + gate (0=pass/2=blocked) + slide
  resolver (vel ±0x5000); unit test + emulator spot-check (incl. walking into
  a wall for dynamic confirmation).

## Tools created this session

- `tools/diff_map_seasons.py` — seasonal .map diff (negative result)
- `tools/m1_capstone_check.py` — capstone verification of §13 addresses
- `tools/m1_trace_writer.py` — capstone caller/callee trace of writer region
- `tools/m1a_resolve_writer.py` — trap-linkage resolution: writer/BLE
  disassembly, thunk check, prologue scan, gate/resolver re-dump
- `tools/run_desmume_ent_writer.sh` + `tools/trace_desmume_ent_writer.py` —
  Z0 instruction-breakpoint trap capture (the working technique)
- `analysis/scripts/m1_probe_gate.java`, `m1_dump_chain.java`,
  `m1_find_chain.java`, `m1_verify_anchors.java`, `m1_create_anchors.java`,
  `m1_region_scan.java`, `m1_trace_af.java`, `m1_dbg_ldr.java`,
  `m1_dec_disp.java`, `m1_dump3.java` — Ghidra probes/dumps

## Evidence files

- `/tmp/m1_*.log` (transient; key outputs reproduced in this report)
- `analysis/reports/map_collision_wire_capture2.log.gdb` (runtime ground truth)
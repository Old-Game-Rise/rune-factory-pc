# Map Collision / Object Record Reverse Engineering (Task L4)

**Date**: 2026-12-27 · **Target**: `extracted/arm9.bin` (Ghidra, `ARM:LE:32:v7`,
raw-binary @ `0x02000800`) · **Scope**: static analysis + `.map` byte verification

## Address convention

This Ghidra session imported `arm9.bin` as a raw binary with base `0x02000800`,
so **Ghidra address = ROM offset + 0x800**. This matches the REA convention used
in `analysis/reports/core_decompilation.md`. All addresses below are Ghidra-space.
(`symbols.csv` records ROM-space; subtract `0x800` when comparing.)

> **Caveat**: this session's profile reports `language_id: ARM:LE:32:v7`, while
> the persistent Task-D3 project used `ARM:LE:32:v5t` (ARM9 is ARMv5TE). The
> decompilation below is self-consistent and its memory-access patterns are
> unambiguous, but v7-vs-v5t fidelity was **not** re-verified. Treat conclusions
> as medium confidence until cross-checked against the v5t project.

## 1. Call chain (confirmed)

Steady scene state 2 (map) dispatches to the map-state update handler:

```
scene machine  FUN_02024824  (steady slot 2)
  └─ FUN_02021788(ctx)                     ; map-state per-frame update, 721 insns / 48 callees
       ├─ FUN_02043290(ctx+DAT_020222fc, *(ctx+0x28))   ; <-- hit-test, returns record ptr
       ├─ FUN_02042320(&iStack_28, &iStack_24)          ; -> FUN_0205d428 (screen projection)
       ├─ FUN_02042068(ctx+0x2d0, *(ctx+0x28), dir, 0x17) ; bounds-checked cursor step
       ├─ FUN_02042254(&iStack_20, aiStack_1c, ...)     ; tile -> screen-space conversion
       └─ FUN_020913d8(ctx+DAT_0202231c, ctx+0x2d4, ctx+0x2d8)
```

`FUN_02043290` has **exactly one caller** — `FUN_02021788` (verified via
`procedure_callers`). Same for `FUN_02042068` and `FUN_020905d0`. This isolates
the collision path to the map handler.

## 2. `FUN_02043290` — the collision hit-test (CONFIRMED)

Ghidra `0x02043290`. Decompiled behaviour:

```c
char *FUN_02043290(char *param_1, undefined4 param_2)
{
    iVar3 = FUN_0205d428(param_2, &local_30, local_2c);   // project cursor -> map coords
    if ((param_1[3] == 1) || (iVar3 != 0)) return NULL;  // already-interacting / off-map

    // add camera offset from ctx+0xaf20 +0x20 / +0x22
    local_30 += *(short *)(*(int *)(DAT_0204351c + 0xaf20) + 0x20);
    local_2c[0] += *(short *)(*(int *)(DAT_0204351c + 0xaf20) + 0x22);

    iVar3 = FUN_020911a0(...);                  // runtime record count
    local_48 = **(byte **)(param_1 + 0xc);     // count from record header
    if (*param_1 == 0) local_48 = (local_48 - 7) + iVar3;

    for (uVar5 = 0; 0 < local_48; uVar5++) {
        pcVar4 = (char *)(uVar5 * 0x18 + *(int *)(param_1 + 0x14));   // STRIDE 0x18
        if ((-1 <  (int)(local_30 - (uint)*(ushort *)(pcVar4 + 6))) &&   // x >= rec.x
            (-1 <  (int)(local_2c[0] - (uint)*(ushort *)(pcVar4 + 8))) && // y >= rec.y
            ((int)(local_30 - (uint)*(ushort *)(pcVar4 + 6)) < (int)(uint)*(ushort *)(pcVar4 + 10)) && // x < rec.x+rec.w
            ((int)(local_2c[0] - (uint)*(ushort *)(pcVar4 + 8)) < (int)(uint)*(ushort *)(pcVar4 + 0xc))) // y < rec.y+rec.h
        {
            if (pcVar4[0x15] == -1) return NULL;        // flag -1 => blocked/ignored
            if (pcVar4[0x15] == 0)  FUN_0201dbd4(*piVar2, uVar5, 1);  // flag 0 => register touch
            ... state machine on param_1[0] ...
            if ((pcVar4[0xe] != -0x7d) && (pcVar4[0xe] != -1)) {
                param_1[3] = 1;
                return pcVar4;                          // HIT: return record pointer
            }
        }
    }
    return NULL;
}
```

**Record layout (CONFIRMED against bytes, see §4):**

| Offset | Size | Field | Notes |
|---|---|---|---|
| `+0x00` | 1 | index | self-validating marker; equals record number (u8 wrapping) |
| `+0x01` | 1 | type/layer | `0xff` for leading structural records, else `0x00..0x05` (HYPOTHESIS: layer) |
| `+0x06` | 2 | `x` | pixel-space AABB left |
| `+0x08` | 2 | `y` | pixel-space AABB top |
| `+0x0a` | 2 | `w` | pixel-space AABB width |
| `+0x0c` | 2 | `h` | pixel-space AABB height |
| `+0x0e` | 1 | event id | `-0x7d` (-125) and `-1` mean "no interaction" |
| `+0x15` | 1 | flag | `-1` = skip/blocked, `0` = register touch, else active |
| stride | — | `0x18` (24) | from `uVar5 * 0x18` |

The test is a plain **point-in-AABB** containment check of the projected cursor
against each record's `[x, x+w) × [y, y+h)` rectangle.

## 3. Supporting functions

| Ghidra addr | Role | Evidence |
|---|---|---|
| `FUN_0205d428` | 3×3 matrix projection, 0x800 (4096) fixed-point scale, `0xbf`=191 height range | matrix from `DAT_0205d5a8[0..0xf]`; bounds-check `< 0x1001`; returns -1 when off-map |
| `FUN_02042320` | thin wrapper: `return FUN_0205d428(p3,p1,p2) == 0` | 4 insns |
| `FUN_02042068` | bounds-checked 8-way directional cursor step; `param_3 & 7` = direction; step `0x17`=23px; validates against map dims at `*(ctx+0xaf20)+0x16/+0x18` | only caller = `FUN_02021788` |
| `FUN_02042254` | `out = tile * 0x18 - camera`; writes screen-space `<<0xc` into `ctx+0xc520+0x1c0/+0x1c4` | 24px = 3 tiles @ 8px/tile |
| `FUN_020dcf68` | entity-pool update: 32 records × `0x94` stride, gated on `*(param+6)` | NOT collision |

`ctx+0x2d4` / `ctx+0x2d8` hold the projected cursor position and are consumed by
`FUN_020913d8`. `ctx+0xc520+0x1d8` bit `0x20000` is set when the cursor is
**over a valid record** and cleared otherwise — a "can interact" flag channel.

## 4. `.map` file verification (CONFIRMED)

`tools/parse_map_collision.py` parses the record array. Verified on all 172
`.map` files in `extracted/fs/res/`:

- **Record array begins at file offset `0x36`** in every file that has records.
- **Stride 24 bytes**, byte 0 = record index (wrapping at 256) — this doubles as
  a self-validating marker, which is how the scan locates the array without a
  pointer table.
- **172/172 maps parse, 550 records total.**
- Record-count distribution: 1×44, 2×44, 3×35, 4×18, 5×11, 6×6, 7×2, 11×8, 12×4.
- `type` byte values observed: `0`×80, `1`×20, `2`×9, `3`×9, `4`×8, `5`×8, `255`×416.
- `flag` byte values: `0`×543, `1`×7.
- **All observed `w`/`h` are multiples of 8** → 8-pixel tile granularity, so these
  are **pixel-space AABBs**, not tile indices. Max extent `2144×960` px =
  `268×120` tiles.
- Seasonal variants (`CITY_01_{SPRING,SUMMER,AUTUMN,WINTER}`) share **identical**
  record arrays — collision geometry is season-independent, confirming the
  records are structural rather than decorative.

Example — `CITY_01_SPRING.map`, 11 records:

```
[  0] type=255 x=  664 y= 184 w= 232 h=   8    <- leading structural bounds
[  1] type=255 x=  120 y=  96 w=  48 h=  32
[  2] type=255 x=  720 y=  64 w= 112 h=  48
[  3] type=255 x= 1384 y=  96 w=  48 h=  32
[  4] type=255 x= 1512 y= 136 w=  24 h=  48
[  5] type=  0 x=  264 y=  96 w=  32 h=  32    <- sequential gameplay objects
[  6] type=  1 x=  432 y=  96 w=  32 h=  32
...
```

## 5. What is NOT in `.map` (important negative result)

The bulk of each `.map` file is **not** a tile grid and **not** collision:

- Entropy is 7.2–7.55 bits/byte with 91–95% non-zero bytes, but the data is
  **not encrypted** — byte histograms are highly clustered per region
  (`0xf1/0xf2/0xf3` around `0x1000`; `0x55` runs), and there are 43 long
  constant-byte runs. This is a non-standard codec or interleaved layout.
- **LZ10 does not decode it** (no expansion >20 KB at any offset in `0x00..0x60`).
- **zlib/deflate does not decode it** (tested wbits 15/-15/14/12/10/9 across
  `0x00..0x2000`; no hit).
- The tail of the file (from `0x5d61c`) is a **sequential u16 tile-ID allocation
  table** (`677,678,679,…` with gaps), not a spatial grid.
- K3's "tile-like ID regions" (`analysis/reports/map_format.md`) were a
  **false positive** — its detector matched a monotonic counter ramp, and its
  `< 1000` threshold missed values above 1000.

The two large season-varying blobs (`0x5ee..0x4b243` and `0x1f684..0x4b243`,
~127 KB and ~179 KB differing between SPRING and WINTER) remain undecoded.

**Conclusion**: the *collision* data needed for L4 is fully recovered. The
*graphics/tilemap* payload of `.map` is a separate, still-unknown encoding and is
**not** required for collision.

## 6. HYPOTHESES (unverified)

1. `type` byte (`+0x01`) is a **layer or object class**; `0xff` marks leading
   structural/boundary records, `0x00..0x05` sequential gameplay objects.
2. `flag` (`+0x15`) `0` = "register first touch" (matches the `FUN_0201dbd4`
   call), `-1` = blocked/ignored, `1` = active interactable.
3. `+0x0e` is an **event/interaction id**; `-125` and `-1` are sentinels.
4. The record header (`param_1`) lives elsewhere in the loaded map struct with
   `+0x0c` = count, `+0x14` = array pointer; the on-disk array starts at `0x36`.
   The exact runtime header offsets are **not** established.
5. Coordinate origin: `y` grows downward (record `y` values start at 16 and the
   projection in `FUN_0205d428` subtracts from `0xbf`).

## 7. Reproduce

```
python3 tools/parse_map_collision.py --all
python3 tools/parse_map_collision.py --json /tmp/maps.json --all
python3 tools/parse_map_collision.py extracted/fs/res/CITY_01_SPRING.map
```

## 8. Phase 2 — melonDS GDB dynamic trace (2026-12-27)

Tracer: `tools/trace_map_collision.py` + `tools/run_map_collision_trace.sh`
(ARM9 GDB stub, port 3335, JIT off). Raw log:
`analysis/reports/map_collision_trace.log` (39,400 lines, 58 s window).

### 8.1 CONFIRMED — static parser is correct

The live game was on **`FARM_01`** (farm home). Every record the tracer dumped
matches `extracted/fs/res/FARM_01_SPRING.map` **exactly** — 8/8 on type, x, y,
w, h:

| idx | runtime | file | match |
|---|---|---|---|
| 0 | type=0x01 x=296 y=200 w=32 h=40 | same | OK |
| 1 | type=0xff x=424 y=0 w=80 h=16 | same | OK |
| 2 | type=0xff x=0 y=248 w=16 h=32 | same | OK |
| 3 | type=0xff x=440 y=656 w=48 h=16 | same | OK |
| 4 | type=0x00 x=552 y=128 w=32 h=32 | same | OK |
| 5 | type=0x00 x=648 y=128 w=32 h=32 | same | OK |
| 6 | type=0x00 x=744 y=128 w=32 h=32 | same | OK |
| 7 | type=0x00 x=840 y=128 w=32 h=32 | same | OK |

This upgrades `tools/parse_map_collision.py` from *plausible* to
**verified against runtime ground truth**. The record layout, stride, and
offset `0x36` are all confirmed.

### 8.2 Runtime header is a POINTER TABLE (corrects §2)

The record-header pointer (`r0` at hit-test entry) was constant at
`0x0214ce6c` across all 3,280 hits. Its first 24 bytes:

```
00 cd cd 00 | cd cd cd cd | 8c 9d 2c 02 | b2 9d 2c 02 | b4 9d 2c 02 | b6 9d 2c 02
```

i.e. u32s `0x022c9d8c`, `0x022c9db2`, `0x022c9db4`, `0x022c9db6` — a table of
**pointers into BSS**, not inline fields. The tracer's guess that the array
pointer lives at `hdr+0x14` happened to land on a valid array for FARM_01 (the
records matched), but the header is genuinely a pointer table and the exact
slot semantics are **not** established. Do not treat `+0x0c`/`+0x14` as fixed
field offsets.

### 8.3 flag does NOT distinguish walls from objects (HYPOTHESIS revised)

`flag` (`+0x15`) was `0x00` for **all 8** FARM_01 records — including the
`type=0xff` structural ones and the `type=0x00` sequential ones. So the §6
hypothesis that `flag == -1` marks walls is **not supported** by this data:
no record in FARM_01 has a non-zero flag. The wall-vs-interactable distinction
must come from somewhere else (likely the `type` byte, or a field outside the
24-byte record, or the `evt` id).

`evt` (`+0x0e`) values observed: `0x02`, `0x0d`, `0x08`, `0x06` (records 0–3),
`0xff` (records 4–7), plus `0x00`/`0x01`/`0x0f` in a later block. `0xff` may be
the "no interaction" sentinel from §2.

### 8.4 Trace limitations (why the door/hoe/wall hits were not captured)

- The tracer broke at hit-test **entry**, so it never observed the **return
  value** (NULL = no hit, record ptr = hit). Without that, individual wall vs
  object collisions cannot be attributed.
- It dumped only the **first 8** records; FARM_01 has 11.
- The cursor pointer (`r1`) stayed constant at `0x02194308`, so the tracer
  captured the *static record array*, not the dynamic collision outcomes.
- One block at ~9.0 s showed `0x55555555` fill — that is the **door transition**
  to another scene, where the array pointer was stale during the swap. This
  confirms scene transitions reload the record array.

### 8.5 Phase 2b — result-check trace (2026-12-27, CONCLUSIVE)

Tracer `tools/trace_map_collision2.py` + `tools/run_map_collision_trace2.sh`.
Raw log `analysis/reports/map_collision_trace2.log` (90 s window).

Breakpoint moved to the **result check** in the caller: runtime `0x02021690`
= `cmp r0, #0` (Ghidra `0x02021e90`), immediately after `bl FUN_02043290`.
At that point `r0` is the return value: `0` = miss, non-zero = record pointer.

**Result: 2,800+ misses, only 2 hits.** The hit-test runs every frame but
almost always misses — hits are *rare events*, not per-frame wall contact.

| # | ts | record_ptr | type | x | y | w | h | evt | id | flag |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 29.6 s | `0x022c9db6` | `0x01` | 296 | 200 | 32 | 40 | `0x02` | `0x00` | **`0x01`** |
| 2 | 35.1 s | `0x022c9db6` | `0xff` | 632 | 424 | 56 | 40 | `0x00` | `0x00` | **`0x01`** |

Both match `.map` file records exactly:
- HIT #1 → `FARM_01_SPRING.map` idx 0 (type 0x01, 296/200/32/40)
- HIT #2 → `FARM_ROOM01A.map` idx 0 (type 0xff, 632/424/56/40)

### 8.6 CONFIRMED — `flag` is a runtime-mutable "touched" bit

Byte-for-byte comparison of the runtime record against the `.map` file record
shows **exactly one differing byte** in both cases — offset `+0x15`:

```
HIT #1  runtime: 00 01 28 01 c8 00 28 01 c8 00 20 00 28 00 02 00 38 01 00 01 04 01 00 00
        file   : 00 01 28 01 c8 00 28 01 c8 00 20 00 28 00 02 00 38 01 00 01 04 00 00 00
                                                        ^ +0x15: 0x00 -> 0x01
HIT #2  runtime: ... 01 00 00      file: ... 00 00 00
                     ^ +0x15: 0x00 -> 0x01
```

This confirms the §2 reading of `FUN_02043290`: when `flag == 0` the function
calls `FUN_0201dbd4(*piVar2, uVar5, 1)` to **register the touch**, and the flag
is then set to `1` so the same record is not re-registered. **`flag` is a
"has been touched" latch, not a wall/block indicator.**

### 8.7 Wall-vs-interactable: RESOLVED (partially)

- `flag` does **not** distinguish walls from objects (it is a touch latch).
- `type` does **not** cleanly separate them either: HIT #1 (`type=0x01`) and
  HIT #2 (`type=0xff`) are both interactable-looking records.
- **The distinguishing data is not in the 24-byte record.** Wall/blocking
  behaviour must come from the tilemap layer (the still-undecoded `.map` bulk
  payload, §5) or from a separate structure.
- `evt` (`+0x0e`) is the **interaction id**: `0x02` on HIT #1 vs `0x00` on
  HIT #2. The caller reads `+0x0e`/`+0x0f` and branches on `+0x0e` being
  `1..3` (assembly `0x02021eac`..`0x02021f08`), which selects a scene-transition
  type. `evt == 0` means "no interaction".

**Conclusion for L4**: the record array is an **interactable/trigger table**,
not a collision table. Player-vs-terrain blocking is a separate system that
still needs to be found (likely in the undecoded `.map` tilemap payload or a
tile-attribute layer).

### 8.8 Caveat — save-state loads limit the sample (user-reported)

Both Phase 2 traces were run from **melonDS save states**, skipping the main
menu and normal boot. Consequences:

- The trace only ever saw the maps reachable from those states: `FARM_01`
  (Phase 2a) and `FARM_ROOM01A` (Phase 2b). **2 hits total.**
- Both hits landed on **record idx 0** — the first record of each map. Across
  all 172 maps, idx 0 exists in every map and is `type=0xff` in 168 of them and
  `type=0x01` in only 4 (all `FARM_01_*`). So idx 0 is a **special/structural
  record**, not a random sample — it is likely a spawn point, door, or warp
  trigger rather than ordinary geometry.
- The **hoe** and **wall-bumping** interactions produced **no hits at all**.
  This is consistent with §8.7: those are terrain/tool interactions that do not
  go through the record table at all.

**To get a representative sample**, a future trace should be run from a **normal
boot into live gameplay** (not a save state), walking through several areas
(CITY, DUNG, ROOM) so records beyond idx 0 are exercised. Until then, treat the
record-array semantics as confirmed for *interactables* but unverified for
ordinary geometry.

### 8.9 Phase 2c — normal-boot trace (2026-12-27, REPRESENTATIVE SAMPLE)

Tracer `tools/trace_map_collision3.py` + `tools/run_map_collision_trace3.sh`
(180 s window). Raw log `analysis/reports/map_collision_trace3.log`.
Previous save-state trace preserved as `map_collision_trace2_savestate.log`.

**7,128 misses vs 9 hits** across **5 distinct maps** — a representative sample.
Every hit matched a `.map` file record exactly, including the `evt` (`+0x0e`)
and `id` (`+0x0f`) bytes:

| # | record | match | evt | id |
|---|---|---|---|---|
| 1 | `0xff` 632,424 56×40 | `FARM_ROOM01A` idx 0 | `0x00` | `0x00` |
| 2 | `0xff` 424,0 80×16 | `FARM_01` idx 1 | `0x0d` | `0x00` |
| 3 | `0xff` 664,184 232×8 | `CITY_01` idx 0 | `0x00` | `0x01` |
| 4 | `0xff` 440,656 48×16 | `FARM_01` idx 3 | `0x06` | `0x00` |
| 5 | `0xff` 296,0 56×16 | `F_MAP01` idx 0 | `0x00` | `0x03` |
| 7 | `0xff` 720,64 112×48 | `CITY_01` idx 2 | `0x0e` | `0x01` |
| 8 | `0xff` 64,184 96×8 | `CITY_02` idx 0 | `0x0d` | `0x01` |
| 9 | `0x01` 432,96 32×32 | `CITY_01` idx 6 | `0x15` | `0x00` |

(HIT #6 was a repeat contact with HIT #2's record.)

**Confirmations:**
- Records **beyond idx 0** are exercised (idx 1, 2, 3, 6) — the save-state
  caveat is resolved.
- `evt` and `id` read from the runtime record match the `.map` file bytes
  exactly in all 7 distinct cases.
- `flag` was `0x01` on every hit while the file says `0x00` — the touch-latch
  behaviour (§8.6) reproduces across all maps.
- New `evt` ids observed: `0x06`, `0x0d`, `0x0e`, `0x15` (previously only
  `0x00`/`0x02`). These are interaction/trigger types.

**The wall question is now settled negatively:** the user actively bumped terrain
walls and objects throughout the run, yet the table produced only 9 hits against
7,128 misses. **Terrain walls are not in this record table.** Several hit
records are thin strips (`h=8`/`16`) — edges/borders — while others are
block-shaped (`112×48`, `32×32`), but none correspond to the walls the player
was blocked by.

**Final L4 conclusion**: the 24-byte record array is an
**interactable/trigger table** (doors, signs, crops, warps, edge strips). It is
**not** the terrain-collision system. Player-vs-terrain blocking lives
elsewhere — most likely in the undecoded `.map` tilemap payload (§5) or a
tile-attribute layer. That is the remaining piece of L4.

## 9. Next steps for L4 implementation

1. Port `parse_map_collision` output to a C-side loader (`src/`) — records are
   plain `{x,y,w,h}` pixel AABBs.
2. Add a player hitbox (currently a 16×16 sprite) and test point/box vs AABB.
3. Decide semantics: records with `flag == -1` should block; `flag == 0/1` are
   interactables, not walls. **This needs confirmation** — the `0xff` structural
   records look like they may be the actual walls, but that is a HYPOTHESIS.
4. If wall-vs-interactable semantics cannot be resolved statically, use melonDS
   GDB tracing (Phase 2) on a known wall tile to read the live record flag.

## 10. Phase 2e (2026-12-27): static sweep of the movement path — terrain
## blocking is NOT in the map handler

After Phase 2c/2d settled that the record table is interactables-only, a static
sweep of every function in the map-state update's call graph was done to locate
the terrain-blocking system. **Result: it is not there.** Evidence below; all
addresses Ghidra-space (ROM = Ghidra − 0x800).

### 10.1 Cursor step `FUN_02042068` (ROM `0x02041868`) — bounds clamp only

Decompiled: projects the entity 3-D position via `FUN_0205d428`, adds ±0x17
(23 px) per the 8-way direction nibble `((*(ent+0x10) >> 13) + 4) & 7`, then
**clamps to map width/height** read from the map struct (`+0x16`/`+0x18`,
scaled by `DAT_02042250`). Returns 1 on success, 0 if the stepped position is
outside `[0, map_w/h)`. **No tile-walkability test anywhere.** Caller: only
`FUN_02021788`.

### 10.2 Projection `FUN_0205d428` (ROM `0x0205cc28`) — pure 3×3 matrix projection

Transforms a 3-D point by the matrix at `DAT_0205d5a8` (camera/view), returns
screen x/y, and returns `-1` only when the result is off the 0..0x1000 screen
range. **Not a walkability gate.** All six callers checked:
`FUN_02041f9c`, `FUN_02042068` (cursor step), `FUN_02042320` (wrapper),
`FUN_02043290` (hit-test), `FUN_02092c88` + `FUN_02092cd8` (both thin
projection wrappers, ruled out).

### 10.3 Farming system `FUN_0201f7bc` (ROM `0x0201efbc`) — hoe, not movement

Reads per-tile u32 attributes from a decoded tile array (row pointers at
`DAT_0203bf24`, per-map counts at `DAT_0203bcb0`) and checks
`FUN_0203bfbc`: bits 24–28 == 1 ⇒ "plantable", then clears bit 24. This is the
crop/planting check, **not** terrain collision. The tile-attribute arrays have
**exactly one xref each** (`FUN_0203bf14`, `FUN_0203bca0`) — both farming-only.
So walkability is **not** read from these arrays by any movement code.

### 10.4 Other map-handler callees ruled out

- `FUN_020212e0` (ROM `0x02020ae0`): redraws touched interactable records
  (flip `flag`, blit via `FUN_02016e34`) + camera setup. Visual only.
- `FUN_0201b1e0` (ROM `0x0201b1e0`... ROM `0x0201b1e0`): camera/viewport clamp —
  clamps a target position to map bounds (`+0x54`/`+0x5c`/`+0x60`/`+0x68`),
  smooth-follow branch via `FUN_020bbb80`/`FUN_020bba38`. Camera, not player.
- `FUN_020905d0` (ROM `0x020905d0`): NPC overlap — point-in-AABB over a
  16-byte-stride array at `param+0x200`. NPC interaction, not terrain.
- `FUN_02090718`, `FUN_02043de8`, `FUN_0209bd20`, `FUN_020dab6c`,
  `FUN_020dbf3c`, `FUN_02091464`, `FUN_020913d8`: previously ruled out
  (animation/sequencer/record-accessor; see §7).

### 10.5 Conclusion + Phase 2e trace

The terrain-blocking system is **not reachable from the map handler**. It lives
in the entity/character update path (outside this call graph), most likely
reading a tile-attribute layer we have not identified, or doing its own point
test against decoded tile data. The player's world position is HYPOTHESIS
`ent[0..2]` (the three ints `FUN_020bac24` transforms as a point when
`FUN_0205d428` projects `*(ctx+0x28)`); direction/facing is `ent+0x10`.

Phase 2d failed because it sampled `ent[0:16]` as one block — those bytes
include per-frame timers, so the "frozen position" heuristic fired spuriously.
**Phase 2e** (`tools/trace_map_collision5.py` +
`tools/run_map_collision_trace5.sh`) samples the correct fields per frame:

cursor `ctx+0x2d0` (u16 x/y), step result `ctx+0x2dc` (u32), entity world pos
`ent[0..2]` (3×i32), direction nibble from `ent+0x10`. Freeze detection runs on
`ent[0..2]` with a stable direction nibble. Protocol: short wall-only session —
walk into a wall, hold the direction into it, walk away, repeat; note real-time
start/stop of each press.

## 11. Phase 2f (2026-12-27): wall-only trace CONFIRMS `ent[0..2]` = world pos

User ran a 30 s wall-only session (1 s walk, 3 s press-into-wall, ×5 cycles).
Log `analysis/reports/map_collision_trace5.log` (1,844 lines, 1,803 frames).
The 5 freeze periods the tracer flagged match the user's 5 wall presses exactly
(3.0–5.9 s, 7.9–11.3 s, 13.6–17.0 s, 18.8–22.3 s, 23.6–27.5 s).

### 11.1 `ent[0..2]` is the player world position (CONFIRMED)

- **Walking** (746 frames): `ent[0]` (x) and `ent[2]` (z) change by a fixed
  per-frame increment; `ent[1]` (y) is **always 0** (flat world).
  - Axis-aligned moves: **±20480** /frame.
  - Diagonal moves: **±14480** /frame = 20480/√2 ≈ 14482 → diagonal speed is
    normalized (same resultant speed as axis).
  - Observed delta set: wx ∈ {+20480, −20480, +14480, −14480}, same for wz.
- **Wall press** (1057 frames across 5 presses): the world tuple is frozen —
  e.g. press 3 holds `(4496347, 0, 4507453)` for **208/215** frames (2 outlier
  frames advance one step; brief slip / transition). Position does NOT change
  while the direction is held into the wall.
- **Corrects Phase 2d**: `ent[0..2]` is position, not timers. The Phase 2d
  "oscillation" was real movement (and/or the `ent[3..15]` tail holds animation
  counters). The 16-byte block conflated position with those fields.

### 11.2 Cursor `ctx+0x2d0` is a derived screen-space output, not world pos

Cursor values stay small (x 13–17, y 9–12) and lag the world movement — it is
the projected + stepped screen position written by `FUN_02042068`, useful for
UI/farming but **not** the collision position. `stepres` (`ctx+0x2dc`) varies
per frame and is not a wall signal.

### 11.3 Entity struct layout (HYPOTHESIS, partial)

From `*(ctx+0x28)` (runtime `0x02194308` this session):

| offset | type | meaning (confidence) |
|--------|------|----------------------|
| +0x00 | i32 | world x (CONFIRMED by trace) |
| +0x04 | i32 | world y = 0 (CONFIRMED; flat) |
| +0x08 | i32 | world z (CONFIRMED by trace) |
| +0x0c | ? | unknown |
| +0x10 | i32 | direction/facing; move dir = `(v>>13)+4 & 7` (medium) |

World coords span ~4.5–5.3 M (a different space from the record table's
pixel AABBs, max 2144×960). Movement 20480 units/frame @60 Hz.

### 11.4 Conclusion + next step

**Terrain blocking is confirmed to live in the character/entity update that
writes `ent[0..2]`** — the position simply stops changing when the candidate
(next = cur + dir·20480) is rejected. That writer is NOT in the map handler
(§10). To finish L4 we must find the character-update function and the terrain
walkability source it tests the candidate against (the undecoded `.map` payload
or a separate collision layer — §5).

Candidate next approaches (pick one):
1. **GDB hardware watchpoint** on `*(ent+0)` while walking → catch the exact
   writing instruction = the movement/collision code. (melonDS watchpoint
   support unverified; entity addr varies per session.)
2. **Static hunt** for the character update: search for the movement constants
   (0x5000 / 0x3890) or functions writing struct offsets 0/+8 reading +0x10.
3. **Defer** exact blocking RE; prototype movement + record-table triggers now,
   approximate terrain collision, refine later.

## 12. Phase 2g (2026-12-27): hardware watchpoint trace FAILED — gdb crash

Prepared `tools/trace_map_collision6.py` + `run_map_collision_trace6.sh`: after
reading the player entity from `ctx+0x28`, set GDB **hardware write-watchpoints**
on the position fields (`ent+0` x, `ent+8` z) to catch the instruction that
writes the player position.

Result: the tracer attached, reached the map scene, read the entity
(`0x02194308`), and both watchpoint constructors returned ("watchpoint SET"
logged), but **gdb then segfaulted** — core dump `Signal 11 (SEGV), si_code
SI_TKILL` (gdb's crash handler re-raising; backtrace shows the fault inside gdb
reached from `PyEval_EvalCode`, i.e. during watchpoint insertion). **No `WP-HIT`
was ever logged**, and the melonDS session terminated with gdb.

**Conclusion**: melonDS's GDB stub does not support hardware watchpoints —
arming/using one crashes gdb. **The watchpoint approach is a dead end.** (The
movement-constant search — §11.4 option 2 — was also a dead end: 20480/14480
are not stored as i32 literals; speed is computed.)

**Status at session end**: terrain blocking remains unresolved. The blocking
code is hidden (not in the map handler) and the walkability data lives in the
undecoded `.map` payload. Next-session options: (a) decode the `.map` payload,
(b) bounded static hunt for the character update, or (c) pivot to the prototype
(movement + record-table triggers) and defer wall collision.

## 13. Phase 2n (2026-12-29): WRITER FOUND + terrain-blocking chain RE'd

### 13.1 Method: raw-Z2 watchpoint wire capture (DeSmuME)

melonDS multi-bp tracing froze the emulator (Phase 2h); the winning strategy
was the user's "watchpoint strategy" on DeSmuME: software watchpoints (Z2) on
the player entity's X (`ent+0` = `0x02194308`) and Z (`ent+8` = `0x02194310`),
with gdb `set debug remote 1` wire capture (gdb 18.1 SIGSEGVs on this stub's
stop replies, so the wire log — not gdb's Python API — is the data source).

- Wire log: `analysis/reports/map_collision_wire_capture2.log.gdb` (59,723 lines).
- Parser: `tools/extract_wire_pcs.py` (extracts T05 watch stops + `$g` register
  dumps; output `analysis/reports/wire_pc_extract.txt`).
- **1,266 traps** in ~22 s of gameplay: 633 on X, 633 on Z.

### 13.2 The writer (CONFIRMED, runtime evidence + static disassembly)

Trap PCs (reported by the stub after the store executed):

| watch | runtime pc | Ghidra pc | traps | actual store (Ghidra) |
|-------|-----------|-----------|-------|----------------------|
| X `ent+0` | `0x0208217c` | `0x0208297c` | 632 | `0x02082978: str r0,[r5]` |
| Z `ent+8` | `0x0208218c` | `0x0208298c` | 632 | `0x02082988: str r0,[r5,#8]` |
| outlier | `0x0208321c` | `0x02083a1c` | 1 | `FUN_020839f8` pos-writer helper |
| outlier | `0x02083228` | `0x02083a28` | 1 | same helper |

The stub reports the pc *after* the store (the instruction at the reported pc
is a load, `0xe5951008` = `LDR r1,[r5,#8]`; the stores sit 4 bytes earlier).
Trap registers (first X trap): `r5=ent=0x02194308`, `r10=r12=ctx=0x02140b40`,
`r0=r1=0x6a4000` (= 6,963,200 = world X, the value being stored),
`lr=0x02082800` (runtime) → Ghidra `0x02083000`, inside `FUN_02082eb4`'s
caller chain. Z trap: `r0=0x281700` (2,606,848 = world Z), `r1=0x27c700`
(Z − 8192).

**Writer function**: `FUN_020828fc` (Ghidra; runtime `0x020820fc`) —
unconditional position integration:

```
ent[0]  += ent[0x18]   ; X  += vx   (0x02082978)
ent[8]  += ent[0x20]   ; Z  += vz   (0x02082988)
```

plus footstep/animation SFX selection (`FUN_0202ba9c`) and a per-frame flag
clear at `+0x10e`. **No walkability test inside the writer** — blocking is
enforced upstream by zeroing the velocity components.

### 13.3 The collision chain (CONFIRMED, static; Ghidra addresses)

```
FUN_02082d84 (0x02082d84)  dispatcher: world->tile via FUN_02041f9c,
                           clamps tile delta to +-1, calls resolver
  -> FUN_020830b0 (0x020830b0)  wall-slide resolver (the BLOCKING code):
       1. gate(current probe)  -> if blocked: set ent+0x10f flag;
          zero each velocity component whose axis-probe returns 2
       2. if both vels zero -> slide probes (x+-1, z), (x, z+-1):
          unblocked axis gets vel = +-0x5000 (20480)  <- Phase 2f step!
       3. always ent[0x1c] (vy) = 0
  -> FUN_02082eb4 (0x02082eb4)  WALKABILITY GATE, returns 0=pass / 2=blocked:
       probe1 FUN_0203aed8(*(map+0xaf1c), x, z)   != 0 -> BLOCKED
       probe2 FUN_0203be78(map[0xc32c], x, z)     hit + ray-projection
                                                    FUN_02092b04 in {1,2} -> BLOCKED
       probe3 FUN_02043524(map+DAT_0208309c, x*8, z*8) != 0 -> BLOCKED
       probe4 FUN_020e76dc(map+DAT_020830a0, x, z)      != 0 -> BLOCKED
       probe5 FUN_020dcea4(map+DAT_020830a4, ...)       NPC overlap; flag&0xe0
                                                    -> BLOCKED / trigger SFX
```

`*DAT_02083098` = current map-context pointer (read 8x inside the gate).
`FUN_02041f9c` (Ghidra `0x02041f9c`, runtime `0x0204179c`): projects the
entity with `FUN_0205d428` (3x3 matrix, the known projection), adds the map
origin `*(map+0xaf20)+0x20/+0x22` (s16), `>>3` -> **tile coordinates**.
The gate probes in tile space; `FUN_02043524` scales tile*8 for the record
AABB space (8 px/tile).

### 13.4 The five probes (all decompiled)

1. **`FUN_0203aed8` (Ghidra `0x0203aed8`, runtime `0x0203a6d8`) — TERRAIN
   WALKABILITY BITMAP.** Reads the 2-bpp layer at `*(param_1+8)` (header:
   `param_1[0]`=width, `param_1[1]`=height in tiles), indexes
   `(z>>2)*width + (x>>2)`, extracts bits `((3-(x&3))*2)..+1` -> 0..3 per
   **4x4-tile block**. Gate: value 0 = walkable, non-zero = BLOCKED.
   8 callers (incl. the gate, `0x0201c494`, `0x0201f9c4`, `0x02020390`,
   `0x020a6ca8`, `0x020a6fb4`, `0x020c8794`). **This is the primary
   player-vs-terrain test.** Data source = the layer described by the map
   struct at `map+0xaf1c` (likely the undecoded `.map` payload — HYPOTHESIS,
   not yet verified against file bytes).
2. **`FUN_0203be78` (Ghidra `0x0203be78`, runtime `0x0203b678`) — 3D-object
   matcher.** Searches global tables `DAT_0203bf08` (ptrs), `DAT_0203bf0c`
   (counts), `DAT_0203bf10` (record arrays) for a 2-byte tile pair match
   (`x*3`, `z*3`); on hit, projects a camera ray via `FUN_02092b04` — if the
   ray result is 1 or 2, BLOCKED. (Objects the player must not walk into.)
3. **`FUN_02043524` (Ghidra `0x02043524`, runtime `0x02042d24`) — record-table
   SOLID test.** Same 24-byte record layout as the interactable hit-test
   `FUN_02043290`, but the containment test returns `*(char*)(rec+0x15) == -1`
   — i.e. it blocks ONLY on records whose flag is `-1`. **NEGATIVE RESULT**:
   all 550 records in 172/172 maps have flag 0 (543) or 1 (7); ZERO records
   have flag `0xff`. So this probe is inert for this ROM's `.map` files
   (verified with `tools/parse_map_collision.py --all` + flag histogram).
   **Corrects §9/§12**: walls are NOT flag==-1 records either; the record
   table remains interactables-only. (The flag==-1 branch exists in code but
   no shipped map uses it.)
4. **`FUN_020e76dc` (Ghidra `0x020e76dc`, runtime `0x020e6edc`) — POI/region
   matcher.** Linear search of 16 records, stride 0x4e, comparing 16.16
   fixed-point x/z (multiplied by `DAT_020e7750`) against record bytes +3/+5
   (`*3` scaled). Non-null -> BLOCKED. (Probably event/region zones.)
5. **`FUN_020dcea4` (Ghidra `0x020dcea4`, runtime `0x020dc6a4`) — NPC/monster
   overlap.** Entity pool `DAT_020dcf64` (count `DAT_020dcf60`), each entry:
   map-id u16 @ +2, record count u8 @ +6, 3-byte tile-coord records (stride
   3). On overlap: if `*rec >> 5 == 0` -> pass; else switch `*rec & 3`:
   cases 1/3 -> BLOCKED (return 2); case 0/2 -> trigger `FUN_02038c64`
   (push/interact SFX) and pass. (Walking into NPCs bumps/blocks.)

### 13.5 Outlier traps

`FUN_020839f8` (Ghidra; runtime `0x020831f8`) — small helper writing
`{x, 0, z}` (via `FUN_02041f50`/`FUN_02041f8c`) to a 12-byte output struct;
fired once per session (map-load/respawn path). Not part of the per-frame
movement; noted, not chased.

### 13.6 Consistency checks

- Slide velocity `0x5000` = 20480 = the exact per-frame walk step measured
  in Phase 2f (axis), and diagonal 14480 = 20480/sqrt(2) normalized. ✓
- Trap register `r0` = the stored world coordinate (6,963,200 X / 2,606,848
  Z) = the anchor's world tuple. ✓
- Trap LR `0x02082800` (runtime) resolves inside the gate's caller chain
  (`FUN_02082eb4` region). ✓
- Writer stores are 16 bytes apart in one function, matching two adjacent
  `STR`s. ✓

### 13.7 Remaining unknowns (next steps)

1. **Decode the `map+0xaf1c` terrain-bitmap layer** — the actual walkability
   data. Need the map struct loader (who writes `map+0xaf1c`) and the `.map`
   payload section it points into. This is the last piece for a faithful
   C-side collision implementation.
2. Verify the 2-bpp semantics (which of values 1/2/3 block; probe1 returns
   non-zero -> blocked, so all non-zero block — confirm against a decoded
   layer).
3. `FUN_02092b04` ray-projection semantics (probe2) — lower priority.
4. Map struct base: `*DAT_02083098` (Ghidra `0x02083098`, BSS pointer) —
   identify the writer (map-load path) to anchor the struct layout.

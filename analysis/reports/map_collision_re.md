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

## 8. Next steps for L4 implementation

1. Port `parse_map_collision` output to a C-side loader (`src/`) — records are
   plain `{x,y,w,h}` pixel AABBs.
2. Add a player hitbox (currently a 16×16 sprite) and test point/box vs AABB.
3. Decide semantics: records with `flag == -1` should block; `flag == 0/1` are
   interactables, not walls. **This needs confirmation** — the `0xff` structural
   records look like they may be the actual walls, but that is a HYPOTHESIS.
4. If wall-vs-interactable semantics cannot be resolved statically, use melonDS
   GDB tracing (Phase 2) on a known wall tile to read the live record flag.
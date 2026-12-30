# NSBMD (.nsbmd) 3D Model Format — Task M3a

**Date**: 2026-12-30 · **Scope**: reverse-engineer + verify the NSBMD model
format against real ROM-extracted files, per GBATEK
`dsfiles3dvideobmd0nsbmdmodeldata.md` + J5 prior findings
(`asset_converters.md`). Builds the foundation for M3b (converter), M3d
(renderer), M3e (integration).

**Tool**: `tools/probe_nsbmd.py` — parses BMD0 → MDL0 → Model Dict → Model →
Material info / Bone Matrices / Meshes / InvBindMatrices. Run:
`python3 tools/probe_nsbmd.py [file.nsbmd ...]` (default: board + RAGNA).

## Validation

Parsed cleanly (no errors) on **12/12 sampled models** + board + RAGNA +
BOSS00, spanning:
- **Characters** (30-bone Biped skeletons): `RAGNA` (player, file_id 4849 per
  map-load trace), `N22`, `NB05`, `BOSS00` (36 bones / 970 verts).
- **Props** (1 bone): `board` (signboard "kanban01"), `I_Cook*`, `I_Acce11`,
  `I_Crop14`, `efc_guard_00`, `efc_inferno`.
- **Effects** (multi-bone/mesh): `efc_ivy` (27 bones / 6 mats / 26 meshes).

FS inventory: **804 `.nsbmd`** + **579 `.nsbca`** (+ 35 BMA0, 10 BTA0, 27 BTP0,
22 BVA0). All NSBMD are version 2, byte order 0xFEFF (LE).

## Verified layout (GBATEK + ROM bytes)

### BMD0 header (16 B + chunk offsets)
```
0x00 "BMD0" | 0x04 u16 byte_order (0xFEFF) | 0x06 u16 version (2)
0x08 u32 filesize | 0x0C u16 hdr_size (0x10) | 0x0E u16 num_chunks (1 or 2)
0x10 u32 MDL0_off | 0x14 u32 TEX0_off (if 2 chunks)
```
✓ board: MDL0@0x18, TEX0@0x874. RAGNA: MDL0@0x18, TEX0@0x2B2C.

### MDL0 chunk
`"MDL0" u32 id + u32 size`, then **Model Dict** at MDL0+8 (32-bit offsets
from MDL0 to each Model).

### Dict (Patricia tree) — J5 gotcha CONFIRMED
```
+0x00 dummy u8 | +0x01 N u8 | +0x02 size u16 | +0x04 tree_off u16 (8)
+0x06 data_off u16 (0x0C + X*4) | tree @ +0x08 (root 4B + X*4B)
then u16 ent_size, u16 info_size, N*ent_size data, N*16 name strings
```
X (tree entries) derived as `(data_off - 0x0C) / 4`. board ModelDict: N=1,
X=1, ent_size=4, info_size=8 → "board" @ MDL0+0x30.

### Model (at MDL0 + dict offset)
```
0x00 u32 size | 0x04 u32 rc_off | 0x08 u32 matinfo_off | 0x0C u32 meshdict_off
0x10 u32 invbind_off | 0x14..0x16 unk (00/00/02) | 0x17 u8 n_bones
0x18 u8 n_mats | 0x19 u8 n_meshes | 0x1A u16 unk1A | 0x1C u32 scale_up
0x20 u32 scale_down | 0x24 u16 n_verts | 0x26 u16 n_polys | 0x28 u16 n_tris
0x2A u16 n_quads | 0x2C.. bbox (origin i16 x3 + size u16 x3, 1.3.12)
0x40 BoneMatrices Dict | [rc] RenderCommandList | [matinfo] | [meshdict] | [invbind]
```
**bbox = origin/size** (GBATEK errata), origin signed. board origin
[-1.56, 0, -0.53] size [3.13, 4.02, 1.04]; RAGNA origin [-1.50, -1.68, 1.88]
size [4.30, 3.39, 2.94].

Verified counts:
| model | bones | mats | meshes | verts | polys (tri/quad) |
|-------|-------|------|--------|-------|------------------|
| board | 1 | 1 | 1 | 120 | 38 (10/28) |
| RAGNA | 30 | 3 | 2 | 353 | 179 (179/0) |
| BOSS00 | 36 | 3 | 2 | 970 | 600 (600/0) |

### Material info (model + matinfo_off) — J5 finding CONFIRMED + extended
```
mi+0x00 u16 tex_pair_off (rel. to mi) | mi+0x02 u16 pal_pair_off (rel. to mi)
mi+0x04 Materials Dict (entry offsets rel. to mi, NOT dict base)
```
- **Materials Dict** entries = u32 offset (rel. to mi) → Material.
- **Material** (0x2C B): dummy u16, size u16, dif_amb u32, spe_emi u32,
  poly_attr u32, poly_attr_mask u32 (0x3F1FF8FF), teximage_params u32,
  unk18 (0xFFFFFFFF), unk1C (0x1FCE0000), tex_w/h u16, unk24/28.
  ✓ board "17___Default": poly_attr=0x001F0081, mask=0x3F1FF8FF, 32×32.
- **Pairing dicts** (TexPair/PalPair): entries = u32 `{u16 list_off (rel. to
  mi), u8 count, u8 dummy}` → list of `count` 8-bit **material indices**.
  Reversed assignment ("texture X is used by materials [...]"), per GBATEK.
  ✓ RAGNA: tex "RAGNA" + pal "RAGNA_pl" → materials [1, 2].

### BoneMatrices Dict (model + 0x40)
Entries = u32 offset (rel. to dict base) → BoneMatrix. **BoneMatrix**:
```
+0x00 u16 flags | +0x02 i16 rot_m0 (alignment)
if !(flags&1):  translation XYZ (3 × i32, 1.19.12 signed)   [12 B]
if !(flags&8) && !(flags&2): rotation 3×3 (9 × i16, 1.3.12) [18 B]
elif (flags&8) && !(flags&2): pivot A/B (2 × i16)           [ 4 B]
if !(flags&4):  scale XYZ (3 × i32, 1.19.12 signed)         [12 B]
```
**flags bits**: 0=disable-trans, 1=disable-rot, 2=disable-scale,
3=pivot-form (else 3×3). **Translation/scale are SIGNED 1.19.12** (J5/M3a
fix — unsigned gave 1048575.x artifacts; signed gives correct near-zero).

✓ RAGNA = standard **Biped** skeleton: `world_root`, `Bip01` (root, trans
Y=52.85), `Bip01_Pelvis/Spine/L_Thigh/.../R_Toe0Nub` (30 bones). L/R thighs
mirror (Y=±6.74 lateral → model uses Y-lateral convention; resolve axis in
M3d via render command list). Toe0Nub scale X=-1 (mirror trick).

**Open (M3b)**: board "kanban01" bone trans Y=85.11 — large vs mesh bbox
(size Y=4.02). Likely a tall signpost pivot; not blocking (prop, not char).

### Mesh Dict (model + meshdict_off)
Entries = u32 offset → VertexMesh:
```
+0x00 u16 dummy (0) | +0x02 u16 unk (0x0010) | +0x04 u32 unk
+0x08 u32 gxfifo_off | +0x0C u32 gxfifo_size
```
GXFIFO blob = GPU geometry command stream. Byte-aligned histogram (M3a probe)
of known cmds (NOP/MTX_RESTORE/MTX_SCALE/BEGIN_VTXS/END_VTXS/COLOR/NORMAL/
TEXCOORD/VTX_16/VTX_10/VTX_XY/VTX_XZ/VTX_YZ/VTX_DIFF):
- board "kanban01": BEGIN_VTXS×7, TEXCOORD×120, NORMAL×80, VTX_16×43, ...
- RAGNA "heimin_man_p": BEGIN_VTXS×54, TEXCOORD×320, NORMAL×316, VTX_16×308,
  MTX_RESTORE×113, MTX_SCALE×101, ... (2 meshes)

**Full GXFIFO vertex decode deferred to M3b** (needs per-command param sizes +
MTX_LOAD/MATRIX_STACK semantics from `ds3dgeometrycommands.md`). Histogram is
byte-scan (params may contain false-positive cmd bytes) — indicative only.

### InvBindMatrices (model + invbind_off)
**Absent** when `invbind_off >= model size` (board, RAGNA, BOSS00 all have
invbind_off == size). GBATEK: each 0x54 B (3×4 pos + 3×3 vector, 1.19.12).
Used only for multi-bone skinning (render cmd 09h); single-bone-weight models
store verts directly in bone space. Characters here appear single-weight
(no invbind) — confirm in M3b via render command list.

## Render command list (model + rc_off) — NOT yet parsed
Software script (cmd bytes + params, terminated by 01h). Builds skinning
matrices via matrix stack + bone matrices, binds materials, draws meshes.
Needed for M3d renderer (how bones → world transforms, which mesh uses which
material). GBATEK cmd table in `dsfiles3dvideobmd0nsbmdmodeldata.md`.

## TEX0 chunk — NOT yet parsed
Texture data (same format as BTX0/.nsbtx). Needed for M3b/M3d (texture +
palette sampling). board TEX0@0x874, RAGNA TEX0@0x2B2C.

## Conclusions for M3b (converter)
1. **Parser structure is solid** — BMD0/MDL0/Dict/Model/Material/Bone/Mesh all
   verify against ROM bytes on 15 models. Reuse `probe_nsbmd.py` logic.
2. **Fixes applied**: Materials Dict offsets rel. to mi; pairing entries are
   `{off,count,dummy}` → material-index lists; bone trans/scale SIGNED 1.19.12;
   bbox origin signed; invbind absent when off>=size.
3. **Remaining RE for M3b**: GXFIFO vertex decode (param sizes, VTX_* formats),
   RenderCommandList execution (bone→world), TEX0 texture parse. These need
   `ds3dgeometrycommands.md` + a GXFIFO-aware decoder; recommend prototyping
   vertex extraction on RAGNA mesh 0 and cross-checking vert count (353).
4. **No NSBCA yet** — M3c handles skeletal animation (separate format, spec
   already read: JNT0/J.AC/Track/Curve/Pivot/Basis).

## Evidence
- `tools/probe_nsbmd.py` (this task) — parser + validator.
- board.nsbmd J5 cross-check: material @0x150 size 0x2C poly_attr 0x001F0081
  mask 0x3F1FF8FF unk1C 0x1FCE0000 tex 32×32 — matches `asset_converters.md`.
- RAGNA.nsbmd = player model (file_id 4849, `evt_field_trace.md` §8.5 run 2/3).
- GBATEK: `docs/reference/raw/gbatek/dsfiles3dvideobmd0nsbmdmodeldata.md`,
  `dsfiles3dvideo.md` (Dict + errata).

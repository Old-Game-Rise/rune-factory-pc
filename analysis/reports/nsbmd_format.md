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

---

# M3b — NSBMD → JSON Converter (2026-12-30)

**Tool**: `tools/convert_nsbmd.py` (self-contained: parser + GXFIFO decoder +
TEX0 parser + JSON writer). Validation: `tools/test_gxfifo_decode.py`.
Output: `converted/nsbmd/<name>.json` (gitignored derived data; 804 files).
Run: `python3 tools/convert_nsbmd.py [files|--all]`.

## GXFIFO vertex decode — VERIFIED on entire corpus

**Packed-command encoding** (the key M3b finding): each 32-bit GXFIFO word
packs up to 4 geometry commands, **command1 = LOW byte**. Command count from
the highest non-zero byte: `bits24-31!=0 → 4 cmds; elif bits16-23!=0 → 3;
else → 2`. Dropped top commands are always 0x00 (NOP, 0 params), so parameter
consumption is unaffected — the decode stays byte-aligned. Each command is
followed by its parameter words (counts per GBATEK `ds3diomap.md` table).

Confirmed on RAGNA mesh 0 word 0 = `0x23212240` → bytes [0x40,0x22,0x21,0x23]
= BEGIN_VTXS(prim=2 tri-strip), TEXCOORD, NORMAL, VTX_16 — the canonical
"TexCoord→Normal→Vertex" order GBATEK recommends.

**Vertex formats decoded** (GBATEK `ds3dpolygondefinitionsbyvertices.md`):
VTX_16 (2 params, signed 12-bit frac /4096), VTX_10 (1 param, signed 6-bit
frac /64), VTX_XY/XZ/YZ (partial, reuse prior axis), VTX_DIFF (relative,
9-bit frac ×8 → 12-bit frac added to prior). TEXCOORD (S/T 4-bit frac /16),
NORMAL (10-bit signed /512), COLOR (5-bit RGB).

**Corpus validation** (`--all`, 804 files / 810 model entries):
- **Vertex count: 810/810 MATCH** the Model header `n_verts` (0 mismatches).
- **Polygon count: 810/810 MATCH** — derived tris/quads (from vertex-list
  primitive types: separate/strip) equal header `n_tris`+`n_quads` exactly.
- 0 decode errors, 0 unknown commands.

Sample: RAGNA 353 verts / 179 tris (2 meshes, 48+11 tri-strips); board 120
verts / 10 tri + 28 quad; BOSS00 970 verts / 600 tris (36 bones).

## TEX0 texture/palette parse — VERIFIED

TEX0 chunk (GBATEK `dsfiles3dvideobtx0nsbtxtexturedata.md`): Texture Dict
(8-byte entries: TEXIMAGE_PARAM value + 11-bit W/H) + Palette Dict (4-byte:
PLTT_BASE). Data offsets relative to the TEX0 data blocks; PLTT_BASE ×8.
Palette = BGR555 → RGB. Texture formats decoded to RGBA8 (base64 in JSON):
fmt 2 (2bpp/4c), 3 (4bpp/16c), 4 (8bpp/256c), 6 (A5I3), 1 (A3I5), 7 (RGB555+A);
fmt 5 (4×4 compressed) + fmt 0 left raw. RAGNA: tex "RAGNA" fmt 4 64×64 +
pal "RAGNA_pl" 248 colors; material pairing links `2___Default`/`Material__11`
→ tex RAGNA / pal RAGNA_pl (reversed assignment handled).

**Minor open (M3d)**: RAGNA palette has 248 colors but fmt 4 allows 256 —
indices 248-255 map to black via bounds-check; refine if those texels matter.

## JSON output schema

```
{name, filesize, version, models:[...], textures:[...], palettes:[...]}
model: {name, offset, size, counts{bones,materials,meshes,verts,polys,tris,quads},
        bbox{origin[3],size[3]}, bones:[{name,flags,trans,scale,rot?}],
        materials:[{name,dif_amb,...,tex_w,tex_h,texture,palette}],
        meshes:[{name,gxfifo_off,gxfifo_size,vert_count,
                 vertex_lists:[{prim,verts:[{x,y,z,s,t,nx,ny,nz,r,g,b}]}]}],
        derived{verts,tris,quads}}
texture: {name,format,width,height,pixels_b64}
palette: {name,colors:[[r,g,b],...]}
```

Vertex lists keep primitive type (`prim`: 0 tri / 1 quad / 2 tri-strip /
3 quad-strip) so the M3d renderer reconstructs polygon topology; strips need
alternating-winding handling at render time.

## M3b done-when met

≥1 character model (RAGNA, the player) converts with plausible vert/poly/mat
counts — in fact **all 804 NSBMD convert** with exact vert+poly counts.

## Remaining for M3d (renderer)

- RenderCommandList execution (bone matrices → world/skinning transforms);
  mesh verts are bone-local (no InvBind on these models = single-weight).
- Camera/projection matching the original view (J2 3D dispatch).
- Strip winding + texture/palette sampling from the JSON.
- Coordinate-axis convention (RAGNA thighs mirror on Y → confirm up-axis).

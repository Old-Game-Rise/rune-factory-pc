# Asset Converters (Task J5)

**Date**: 2026-12-26 · **Scope**: 2D Nintendo formats (NCGR/NCLR/NSCR/NANR/NCER) → JSON.
3D formats (NSBMD/NSBCA/NSBMA/NSBTA/NSBTP/NSBVA) and VX media are **not converted** — they
require full vertex/mesh/skeleton parsing and are deferred to a follow-up task.

## Tools

- `tools/probe_j5_formats.py` — header probe; verified all 11 detected formats against
  GBATEK before writing parsers (run: `python3 tools/probe_j5_formats.py`).
- `tools/convert_nitro_assets.py` — converts `extracted/fs/` 2D assets to `converted/`.
  Run: `python3 tools/convert_nitro_assets.py` (3529 files, 0 errors).
- `tools/verify_j5_converters.py` — independent re-parse + spot-check of converted JSON
  (28/28 PASS).

## Format layouts (verified against ROM bytes, not just spec)

### NCLR (Nitro Color Resource, palette) — 367 files

GBATEK `dsfiles2dvideo.md` §Nitro Color Palette. Header `RLCN` + `TTLP` chunk.
Palette data at `TTLP+8+palette_offset` (offset field = 0x10), 16-bit BGR555.

**Verified**: `res/10th_logo.NCLR` → 256 colors, entry 0 = `0x7FE0` → RGB(0,255,255) ✓.

### NCGR (Nitro Character Graphics, tiles) — 1058 files

GBATEK §Nitro Character Tiles. `RGCN` + `RAHC` chunk; tile data at `RAHC+8+0x18`.
Color depth 3 = 4bpp (32 B/tile), 4 = 8bpp (64 B/tile).

**4bpp decode verified** against `10th_logo.NCGR`: planar layout, plane0 = bytes 0–15
(rows 0–7, 2 B/row), plane1 = bytes 16–31, bit 7 = leftmost pixel. Tile 1 decodes to a
valid glyph shape (mixed pixels 1/3 in bottom rows). Tile 0 of the logo is all-`0xFF`
(solid palette index 3) — consistent with a filled background tile.

**8bpp decode verified** against `ed_bg.NCGR`: direct 64-byte tiles, 765/768 nonzero ✓.

### NSCR (Nitro Screen Resource, BG map) — 122 files

GBATEK §Nitro BG Maps Screens. `RCSN` + `NRCS`; 16-bit map entries at `NRCS+0x14`.
Size field = `(width/8)*(height/8)*2` ✓ (10th_logo: 256×192 → 1536 B).

### NANR (Nitro Animation Resource) — 991 files

GBATEK §Nitro OBJ Animations. `RNAN` + `KNBA`; animation blocks (16 B) and frame blocks
(8 B) at KNBA-relative offsets. Converted block/frame counts + first-frame metadata.
Full frame-data decoding deferred (cell indices are game-specific).

### NCER (Nitro Cell Resource, metatiles) — 991 files

GBATEK §Nitro OBJ Metatile Cells. `RECN` + `KBEC`; metatile table (8 or 16 B entries,
flag at KBEC+0x0A). Converted metatile counts + per-metatile OBJ count/offset.
`camp_num01.NCER`: 10 metatiles, 16-B entries ✓.

## NSBMD structure findings (for the deferred 3D converter)

Probed `res/board.nsbmd` (2852 B) against GBATEK `dsfiles3dvideobmd0nsbmdmodeldata.md`:

- **BMD0 header**: version 2, MDL0 at 0x18, TEX0 at 0x874.
- **Dict parsing gotcha**: after the Patricia tree there are two extra u16 fields
  (data-entry size, data-info size) *before* the data section — the GBATEK Dict diagram
  hides this. With them, `board.nsbmd` parses cleanly:
  - Model Dict: 1 model "board", offset 0x30 from MDL0 → Model at 0x48.
  - Model: size 0x82c, 1 bone, 1 material, 1 mesh, 120 verts, 38 polys (10 tri + 28 quad),
    bbox ≈ 3.1×4.0×1.0 — all plausible ✓.
  - `model+8` (material info) is **not** a Dict: it is `{u16 tex_pairing_off, u16
    pal_pairing_off}` followed by the Materials Dict. Materials Dict data offsets are
    relative to `model+8` (not the Dict base) — Material "17___Default" at 0x150:
    `dummy=0, size=0x2C, poly_attr=0x3F1FF8FF` (mask 0x1F3FF8FF per GBATEK errata),
    `unk=0x1FCE0000` ✓.
- **Not yet parsed**: vertex meshes (GXFIFO blobs), bone matrices, render command list,
  TEX0 texture data. These need the full GBATEK 3D-video chapter + scurest/nsbmd_docs.

## NFTR (custom font) — 2 files, NOT converted

`res/ed_font12x12.NFTR` (8760 B) and `res/font12x12.NFTR` (6800 B). Custom format
(magic `NFTR`/`RTFN` reversed), **no GBATEK section**. Chunk walk verified:
`FNIF` (info: glyph 12×12 / 9×9, counts), `PLGC` (glyph bitmaps), `HDWC` (horizontal
data, 0x2A0 B = identical prefix in both files), `PAMC` ×3 (page/unicode map: first
page `0x20–0x7E` ASCII, second `0xA0–0xFF`, third maps 0x1B–0x… to glyph indices).
Full decode deferred — needs more probing of PLGC layout (12×12 @ 2bpp? planar?).

## VX (Actimagine video) — 1 file, NOT converted

`res/scr1_audio_stereo.vx` (8.9 MB, magic `VXDS`). Actimagine VX media (G1 SDK module);
needs a VX decoder. Intro video only; low priority for the minimal playable.

## Output

`converted/` (not committed — derived data): 3529 JSON files:
1058 `*_tiles.json`, 991 `*_anim.json`, 991 `*_cells.json`, 367 palettes, 122 `*_map.json`.

## Follow-ups

1. NSBMD/NSBCA/NSBMA/NSBTA/NSBTP/NSBVA converter (3D models + skeletal animation).
2. NFTR font decoder (glyph bitmaps → renderable font).
3. VX decoder (or drop — single intro file).
4. PNG output mode for tiles/palettes (needs PIL or manual PNG writer).
# NSBMD runtime loader — Task M3d-1

**Date**: 2026-12-30 · **Status**: M3d-1 DONE (loader). M3d-2..M3d-6 remain.

## Scope

M3d (3D software renderer) was split into M3d-1..M3d-6 in `docs/TASKS.md`
(scope > 15 tool calls). This report covers **M3d-1: the model loader** —
the binary sidecar format, the packer, and the C loader.

## Decision: binary sidecar over JSON-in-C

The runtime needs NSBMD model data (bones, materials, meshes, textures,
palettes). Two options were considered:

| Option | Pros | Cons |
|---|---|---|
| **A. Parse JSON in C** (cjson) | cjson already linked in `rf_pal`; no new tool | base64 decode + JSON parse in game code; blurs the PAL boundary; larger runtime deps |
| **B. Binary sidecar** (chosen) | runtime free of JSON/base64; fixed-layout LE; round-trip validated; compact | one extra pipeline step (pack after convert) |

**Chosen: B (binary sidecar).** Rationale: the game runtime stays free of a
JSON parser and base64 decoder; the format is purpose-built for the renderer
(fixed-size records, absolute offsets, no parser ambiguity); and the packer is
validated by a full round-trip against the already-corpus-verified JSON
(M3b: 804/804 vert+poly counts). cjson remains linked-but-unused in `rf_pal`
(pre-existing; not introduced here).

Pipeline: `extracted/fs/**/*.nsbmd` → `tools/convert_nsbmd.py` →
`converted/nsbmd/*.json` (M3b, gitignored) → `tools/pack_nsbmd.py` →
`converted/models/*.rfm` (gitignored) → C loader `src/game/model_loader.c`.

## RFM1 binary format

Full spec is in the `tools/pack_nsbmd.py` module docstring (authoritative).
Summary — all little-endian, absolute file offsets, 4-byte aligned (the packer
pads the string table so every section/record/blob offset stays aligned):

- **Header (52 B)**: magic `RFM1`, version 1, counts (models/textures/
  palettes/strings), section offsets (models/tex/pal/str/data), data size.
- **String table**: NUL-terminated names, padded to 4 B.
- **Record arrays**: model (64 B), texture (24 B), palette (12 B).
- **Data blob** (in order): per-model bones (76 B) / materials (36 B) /
  meshes (16 B); then contiguous vertex-list records (12 B) per mesh; then
  vertex data (36 B); then texture pixels (RGBA8); then palette colors (RGB888).

Key layout facts (verified against the packer + loader):
- Vertex-list records are **contiguous** per mesh (the loader indexes them as
  a 12 B array at `mesh->lists_off`); vertex data follows all records, each
  vlist's `verts_off` pointing into it.
- Bone `trans`/`scale` and 32-bit values are **signed** 1.19.12 (M3a/M3b);
  the packer stores the already-decoded floats from the JSON, so no fixed-point
  re-encoding happens here.
- Material `tex_idx`/`pal_idx` are **string indices** (resolved by the loader
  via `rf_model_file_find_texture/palette`, linear scan — few textures/model).
- Texture pixels are pre-decoded to RGBA8 by the converter (M3b); fmt 0/5
  (compressed) textures pack as zero pixels (none in the tested sample).

## Tools

- `tools/pack_nsbmd.py` — JSON → `.rfm`. Usage: `python3 tools/pack_nsbmd.py
  [name ...] | --all` (default board RAGNA BOSS00). **804/804 pack with 0
  errors** (`--all`).
- `tools/test_m3d_loader.py` — round-trip validator. Packs (if missing),
  builds a C harness against `src/game/model_loader.c`, loads each `.rfm`,
  and compares counts/bbox/bones/materials/meshes/vertices/textures/palettes
  against the source JSON.

## C loader

`src/game/model_loader.{h,c}` (added to `src/game/CMakeLists.txt`):
- `rf_model_file_load(path, err, err_size)` — validates magic/version,
  section bounds + 4-byte alignment, string-table NUL termination; returns an
  opaque handle owning the buffer.
- Accessors return pointers directly into the buffer (validated once at load):
  models, bones, materials, meshes, vertex lists, vertices, textures,
  palettes, strings, and material→texture/palette resolution.
- Packed record structs with `_Static_assert` size checks (64/76/36/16/12/36/
  24/12 B) catch packer/loader drift at compile time.
- Builds clean under `-Wall -Wextra -Werror`.

## Validation

`python3 tools/test_m3d_loader.py` over the **full corpus (804 models)**:

```
M3d-1 loader round-trip: 12309 checks, 0 failures
```

Checks per model: file-level counts; per-model bone/material/mesh/vert/tri/
quad counts; bbox; every bone name/flags/trans; every material name/attr/
tex/pal resolution; every mesh name/vert_count; every vertex-list prim/count;
every vertex (x,y,z,s,t,nx,ny,nz,r,g,b); texture format/dims/pixel-sum;
palette color count/sum. All match the JSON exactly.

Spot-checked models: board (prop, 120 v), RAGNA (player, 353 v / 30 bones /
3 mats), BOSS00 (970 v / 36 bones), plus a 40-model random sample (607
checks, 0 failures).

## Open items / next

- **M3d-2** math (4×4 matrices, projection, viewport; convention by test-render).
- **M3d-3** skinning (bone matrices from NSBMD bones; static pose first).
- **M3d-4** rasterizer (tris/quads, texture+palette sampling, POLYGON_ATTR
  culling, z-buffer → RGBA8 buffer).
- **M3d-5** camera (match original view; J2 3D dispatch `0x0205b408`/
  `0x0205b6bc` if needed).
- **M3d-6** integration (debug scene in `main.c`, render board then RAGNA).
- NSBCA (animation) sidecar + loader is M3e scope (tracks/curves/pivot/basis).
- RAGNA palette has 248 colors but fmt 4 allows 256 — indices ≥248 map to
  black via the converter's bounds-check (carried over from M3b; refine if
  those texels matter).
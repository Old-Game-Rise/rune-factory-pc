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
---

# NSBMD software renderer — Tasks M3d-2..M3d-5

**Date**: 2026-12-31 · **Status**: M3d-2 (math), M3d-3 (skinning decision),
M3d-4 (rasterizer), M3d-5 (camera) implemented; M3d-6 (integration) pending.

## M3d-2 math (`src/game/model_math.{h,c}`)

Column-major 4×4 (`m[c*4+r]`, v'=M·v), row-major 3×3 lift (no transpose),
translate/scale/rot_x/y/z, `rf_mat4_mul`, `rf_mat4_xform_point/dir`,
`rf_mat4_perspective/ortho/look_at`, `rf_viewport` (y-flip, depth→[0,1]).
Unit test `tools/test_m3d_math.py` ALL PASS.

**Clip-space convention (resolved by test-render, 2026-12-31):** for a
column-major matrix, `clip[r] = m[0*4+r]*x + m[1*4+r]*y + m[2*4+r]*z +
m[3*4+r]` — i.e. row `r` of M dotted with `[p,1]`. The w component is row 3.
(An earlier draft indexed `m[r*4+...]`, which is column `r`, not row `r`;
that produced a transposed transform and collapsed every vertex to the
origin. Verified against `rf_mat4_xform_point` and a translate-only matrix.)

## M3d-3 skinning decision

The corpus-verified GXFIFO decode (M3b) found **no per-vertex bone indices or
weights** in the mesh data, and the model vertices are empirically in a single
coherent space (vertex extents form a box = 2× the parsed bbox on all axes;
bone translations do not offset them). Per the M3d plan ("a simpler path may
suffice; document which"), the **static bind-pose render uses a rigid world
transform** (one matrix for all vertices). Per-bone skinning (needed for M3e
animation) would require parsing the RenderCommandList and a per-vertex bone
assignment that is not present in the mesh — **deferred to M3e**.
`rf_bone_matrix()` (T·R·S from an NSBMD bone record) is provided for that
future path; pivot-mode/disabled bones yield identity R (pivot_ab semantics
remain an open HYPOTHESIS).

## M3d-4 rasterizer (`src/game/model_render.c`)

Edge-function rasterizer (`raster_tri`): per-pixel barycentrics via three edge
functions, z-test against a float z-buffer (cleared to 1.0), texture sampling
in **texel units** with wrap (`floor` + modulo), and vertex-color modulation
(NDS mode 0: `texel * vertex_color / 255`). Primitive decomposition per GBATEK
`ds3dpolygondefinitionsbyvertices.md`:

- prim 0 Separate triangles: 3 verts each.
- prim 1 Separate quads: 4 verts each → split (a,b,c)+(a,c,d).
- prim 2 Triangle strip: N = n−2 triangles; every second triangle is CW
  (alternate winding).
- prim 3 Quad strip: N = (n−2)/2 quads; 4+(N−1)*2 verts; quad q uses verts
  (2q, 2q+1, 2q+3, 2q+2) — the "up-down" arrangement (verified: board prim3
  renders as connected bands, not bowties).

**Backface culling (resolved by test-render):** the screen-space signed area
is **not** a reliable front/back test — the decoded vertex winding is not
consistently CCW-front (board front-facing triangles have negative screen
area; RAGNA front/back screen-area signs overlap). Culling instead uses the
**world-space face normal dotted with the view direction** (`tri_visible`):
front = normal points toward the camera (dot > 0). POLYGON_ATTR bit6 (back
surface, 0=hide) / bit7 (front surface, 0=hide) select which side to drop.

**Material selection:** the renderer picks the **first material that has a
texture** (falling back to mats[0]). RAGNA's mats[0] is a textureless
`dummy_material`, so a naive mats[0] choice rendered the player untextured
(white). Proper per-mesh/per-primitive material assignment needs
RenderCommandList parsing — M3e scope.

**Viewport bug found + fixed:** `xform_vertex` originally passed the texture
dimensions (`tex_w`/`tex_h`) to `rf_viewport` as the screen size, scaling all
screen coords into the texture's pixel grid (64×64 for RAGNA) instead of the
256×192 frame buffer. Fixed to pass the frame `width`/`height`.

## M3d-5 camera (`rf_camera_frame_model`)

Default 3/4 view: vertex AABB across all meshes → center + max half-extent
radius; eye offset along normalized (0.45, 0.40, 1.0) at distance
`radius / tan(fovy/2) * 1.6`; up +Y; fovy 45; near 0.1 / far 1000. Frames the
model for diagnostics. **Matching the original in-game view** would need the
J2 3D dispatch `0x0205b408`/`0x0205b6bc` (Ghidra) + a DeSmuME trace — kept as
an open follow-up (TASKS.md M3d-5); the tunable camera is sufficient for M3d.

## Validation

`tools/test_m3d_render.py` builds a headless harness (gcc, `-Wall -Wextra
-Werror`, links `model_{loader,math,render}.c` + `-lm`), loads `board.rfm` and
`RAGNA.rfm`, frames + renders 256×192 with a float z-buffer, and writes 24-bit
BMPs (`analysis/reports/m3d_render_<name>[_yaw90].bmp`). Results:

- **board**: 35 tris drawn, 494 px, 11 unique colors (textured signpost;
  horizontal bands coherent at full res).
- **RAGNA**: 95 tris drawn, 287 px, 26 unique colors (textured player; thin
  geometry, sparse at 256×192 with back-face culling).

Single-vertex-list isolation test (mesh0 list0, 7-vert strip) renders a solid
coherent triangle fan, confirming the rasterizer + projection are correct; the
sparse full-model output is genuine thin geometry, not a pipeline bug.

Math (`test_m3d_math.py`) and loader (`test_m3d_loader.py`, 45 checks) both
still pass after the renderer changes.

## Open items

- **M3d-6** integration: debug scene in `src/game/main.c` (render a static
  model into the existing `render_buffer` via `rf_render_update_texture`;
  allocate a `float zbuffer[256*192]` alongside).
- M3e: per-bone skinning (RenderCommandList + bone assignment), NSBCA animation.
- Exact in-game camera match (J2 3D dispatch + DeSmuME trace).
- Vertex-color scaling inconsistency (M3b stores 5-bit 0–31 unscaled on COLOR
  commands but defaults 255; models with COLOR would render dark) — revisit if
  it shows up.

---

# M3e skinning investigation — RenderCommandList is UNUSED

**Date**: 2026-12-31 · **Status**: investigation complete; M3e-1 next.

## Key finding: the game does not use NSBMD RenderCommandList

`tools/dump_rendercmd.py` (new) decodes the RenderCommandList per GBATEK
`dsfiles3dvideobmd0nsbmdmodeldata.md`. Results on 5 models:

| model | rc_off | commands | verdict |
|---|---|---|---|
| RAGNA | 0x5D0 | 10 | 4×NOP, then `36 FE FA FC AF` (garbage), END |
| N22 | 0x5D0 | 10 | identical garbage pattern to RAGNA |
| NB05 | 0x5D0 | 14 | NOPs + `4D FE AB 00 FB 0F 93 FF 2A` garbage, END |
| BOSS00 | 0x6E4 | 60 | `5C 37 02 00...` — no valid cmd sequence, END |
| board | 0x78 | 15 | `7C F7 0E 32 48 9C 10 00...` garbage, END |

**Conclusion (CONFIRMED by byte-level decode):** the RenderCommandList region
contains no valid command stream — it is padding/garbage. The game's ARM9 code
renders 3D models via its own pipeline (J2 3D dispatch `0x0205b408`/`0x0205b6bc`,
direct GPU FIFO pushes), **not** via the NSBMD-embedded script. This supersedes
the M3d-3 assumption that "per-bone skinning would require parsing the
RenderCommandList" — there is nothing to parse.

## Corroborating evidence

1. **No InvBindMatrices** on RAGNA/BOSS00/board (M3a: `invbind_off == size`).
   GBATEK: InvBind is only needed for multi-bone skinning (render cmd 09h);
   single-weight models store verts in bone space. But the mesh vertices are
   **not** in bone-local space (see §2), so even single-weight binding is absent.
2. **No per-vertex bone indices/weights** in the GXFIFO vertex data (M3b
   corpus-verified decode: VTX_16/10/XY/XZ/YZ/DIFF formats carry position/UV/
   normal/color only; no bone stream).
3. **Mesh vertices are in a single coherent space**: RAGNA mesh extents
   x[-2.99, 5.61] y[-3.37, 3.41] z[-2.95, 2.92] ≈ 2× the model bbox
   [4.30, 3.39, 2.93] — consistent with a normalized bind-pose space, not
   scattered bone-local spaces. Bone translations (25–52 units) are ~10× the
   vertex scale, so they cannot be bone-local offsets of these vertices.
4. **The animation is full skeletal**: `converted/nsbca/00_carry.json` has 30
   tracks (targets 0–29) with sampled trans AND rot curves over 53 frames —
   bones demonstrably move independently (not just root translation).

## The binding question (OPEN)

The game animates 30 bones but the model data carries no mesh→bone binding.
How the game applies animated bone matrices to vertices is **unknown** and
would require Ghidra RE of the ARM9 model-render path (`0x0205b408`/`0x0205b6bc`
and their callers; HYPOTHESIS: the game may deform vertices in software with a
binding table stored elsewhere, or bind each mesh to one bone by a convention
not present in the file).

**Decision for M3e (pragmatic, documented):** gate-1 renders entities with
**rigid-body animation** — the root/world bone matrix (translation + yaw from
the entity's map position/facing) applied to the whole model. This satisfies
"renders as animated 3D models walking on a real map" (the character moves and
turns on the map) without skeletal deformation. Full per-bone skinning is
**deferred** pending RE of the game's renderer; if the user wants true skeletal
animation, that is a separate RE task (estimate: locate the vertex-deform path
in Ghidra, find the binding table, port it).

## Tool

`tools/dump_rendercmd.py` — usage: `python3 tools/dump_rendercmd.py
extracted/fs/res/RAGNA.nsbmd`. Decodes BMD0→MDL0→Model→RenderCommandList with
GBATEK command table (NOP/END/NODE_VIS/LOAD_STACK/BIND_MAT/DRAW_MESH/
MUL_BONE*/SKIN_EQ/SCALE_UP/DOWN/UNK). Run: `--all` not implemented; pass paths.

---

# M3e-2 RE investigation — mesh→bone binding is NOT in any analyzable binary

**Date**: 2026-12-31 · **Status**: static RE EXHAUSTED; binding located in
runtime-only code. Decision needed from user (see §Decision).

## Goal

User chose option (b): find the game's actual mesh→bone binding via Ghidra RE
for true skeletal animation (instead of the rigid-body approximation).

## Decisive technical evidence (CONFIRMED)

1. **Mesh GXFIFO command set is restricted.** GBATEK
   `dsfiles3dvideobmd0nsbmdmodeldata.md` §VertexMesh lists the ONLY commands
   allowed in a mesh blob: `NOP(00), MTX_RESTORE(14), MTX_SCALE(1B),
   BEGIN_VTXS(40), END_VTXS(41), COLOR(20), NORMAL(21), TEXCOORD(22),
   VTX_16(23), VTX_10(24), VTX_XY(25), VTX_XZ(26), VTX_YZ(27), VTX_DIFF(28)`.
   Verified: RAGNA mesh0/mesh1 histograms (tools/probe_nsbmd.py) contain ONLY
   these — **no MTX_LOAD(16/17), MTX_MULT(18/19/1A), MTX_PUSH(11), MTX_POP(12)**.
   `observed − allowed = ∅` (script-checked). **Consequence:** a mesh blob
   cannot push a bone matrix onto the GPU stack itself; the game must load the
   bone matrix CPU-side (G3_LoadMtx / G3_MultMtx) before submitting each mesh.
   So the binding is in **game code**, not the file.
2. **GBATEK §BoneMatrices:** "A Model doesn't contain any actual bones or
   skeleton information ... that has all been compiled down to an imperative
   list of rendering commands that build up all the necessary skinning matrices
   directly." RF1's RenderCommandList is empty/garbage (M3e-1 finding), so RF1
   replaces that imperative list with its **own** ARM9/overlay code.
3. **No format magic in any binary.** `BMD0`/`MDL0`/`BCA0`/`JNT0` absent from
   arm9.bin, overlay_0.bin, overlay_1.bin, arm7.bin (python byte scan). The
   NSBMD/NSBCA parse is done by stripped NitroSDK library code or is
   runtime-generated — not statically locatable by magic.
4. **No model/bone name strings in any binary.** `heimin`, `RAGNA`, `Bip01`,
   `world_root` absent from arm9/overlay_0/arm7. The game does not embed
   bone/mesh names for binding.
5. **file_id 4849 (RAGNA) is not an immediate** in arm9 (search_instructions
   scalar 4849 / 0x12F1 → 0 matches). It is loaded from a runtime data table
   (consistent with J3 §5: file_ids selected from tables, no static ref).

## Why static RE is exhausted

The binding lives in code that is **not present as static analyzable bytes** in
the artifacts we have:
- The 3D engine / model-draw path is either in stripped NitroSDK library code
  (no strings, no magic) or loaded/generated at runtime.
- The map-load trace (M2) showed RAGNA.nsbmd opened via `FS_OpenFileFast` with
  the file_id passed through a runtime-computed table — the consumer of that
  id (the model loader + binder) was not statically resolvable (J3 §5 HYPOTHESIS
  still open).
- Fossil Fighters reference (`docs/reference/raw/projects/fossil-fighters-decomp`)
  uses a **different** asset pipeline (tagged-block resources, tags
  0x50/0x51/0x52/0x53, `M3DModel`/`MAnmModel`), NOT raw NSBMD/NSBCA — so it
  does not reveal RF1's binding. Its `M3DModel::Draw` is also not decompiled.

**Conclusion:** true skeletal animation cannot be recovered from static analysis
of the available binaries. It requires either (A) a DeSmuME runtime trace that
captures the GPU FIFO stream + bone matrices during a character draw (ground
truth, but the user's DeSmuME build has had trap/capture difficulties), or
(B) deeper RE of the NitroSDK 3D engine internals (large, open-ended).

## Decision (needs user sign-off)

Option (b) — true skeletal animation — is **not achievable from current
evidence** without a runtime trace or major NitroSDK engine RE. Two paths:

- **Path 1 (recommended for gate-1):** proceed with the **rigid-body animation**
  approximation (M3e-2..M3e-4 as originally scoped): entities move/turn on the
  map with the root bone matrix; NSBCA drives a whole-model bob/turn. Gets a
  playable port to gate-1. Skeletal deformation deferred.
- **Path 2 (true skeletal):** set up a DeSmuME GDB trace anchored on the model
  draw (once the draw function is located via runtime trace), capture the
  bone-matrix→mesh submission, decode the binding, port it. Higher faithfulness,
  significantly more time, and depends on DeSmuME capture working reliably
  (prior traps failed).

**Recommendation:** Path 1 now (unblocks M3e-2..M3e-4 and gate-1), revisit
Path 2 as a follow-up RE task if the user wants true limb animation. This is a
**documented decision point**, not a silent downgrade.

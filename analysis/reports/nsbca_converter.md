# NSBCA (.nsbca) Skeletal Animation — Task M3c Converter

**Date**: 2026-12-30 · **Scope**: parse + convert NSBCA skeletal animations to
JSON, building on the M3a/M3b NSBMD work. Player/NPCs are animated by NSBCA
bone tracks driving the NSBMD BoneMatrices.

**Tool**: `tools/convert_nsca.py` (BCA0 → JNT0 → Joint Dict → J.AC → JSON).
Output: `converted/nsbca/<name>.json` (gitignored; 579 files).
Run: `python3 tools/convert_nsca.py [files|--all]`.

**Spec**: GBATEK `dsfiles3dvideobca0nsbcacharacterskeletalanimation.md`.

## Corpus

**579 `.nsbca`** files (min 124 B, max 38 KB, avg 6 KB). **All 579 convert with
0 errors.** 40 share a name with an `.nsbmd`; the rest are action clips named
`NN_action.nsbca` (e.g. `00_carry`, `00_cut`, `00_dmg1_shock`) that target a
character model's bones **by index** — `00_*` = player (RAGNA, 30 bones → 30
tracks). No `RAGNA.nsbca` exists; animations are separate action files.

## Verified layout

### BCA0 / JNT0 / J.AC
- BCA0 header v1, 1 chunk (JNT0). JNT0 = Joint Dict (32-bit offsets → J.AC).
- **J.AC** (`"J",00h,"AC"`): `+0x04` frames, `+0x06` tracks (T), `+0x0C`
  PivotMatrices off, `+0x10` BasisMatrices off, `+0x14` T×u16 track offsets
  (from J.AC), then tracks, pivots, basis, sampled-curve data (to EOF).
- 00_carry: 53 frames, 30 tracks, 205 pivots, 476 basis. 00_cut: 51/30/113/445.

### Track flags — DERIVED EMPIRICALLY (GBATEK ambiguous)
GBATEK's flag diagram is uncertain ("why 2bit?" on several fields, bit0
"No Channel" unused in observed data). **Derived + verified by track-size
match (30/30 tracks in 00_carry):**
```
bits1-2  ==0 -> translation present   (nonzero = absent)
bit3/4/5     -> trans X/Y/Z constant  (else sampled curve)
bits6-7  ==0 -> rotation present
bit8         -> rotation constant     (else sampled)
bits9-10 ==0 -> scale present
bit11/12/13  -> scale X/Y/Z constant  (else sampled)
bit0: reserved/unused (observed)
```
Track size = 4 (hdr) + per-channel: const trans/rot = 4 B, sampled = 8 B
(descriptor); const scale = 8 B, sampled = 8 B. All tracks size-match.

### Curves
- **Constant**: trans = i32 1.19.12; rot = u16 {index, type bit15}; scale =
  i32 val + i32 unk.
- **Sampled** descriptor (8 B): frameinfo u32 {bits0-15 start, bits16-27 end,
  bits28-29 width, bits30-31 rate} + u32 offset (from J.AC) to SampledCurve.
  `num_samples = (end-start) >> rate` (rate field 0..3 = step 1,2,4,8).
- **Sample sizes** (verified vs region strides): rot = 2 B {index,type};
  trans width=0 → 4 B (i32), width≥1 → 2 B (i16); scale width=0 → 8 B,
  width≥1 → 4 B. Observed widths: trans {0, 2}.
- **Signed 1.19.12** for all 32-bit trans/scale values (unsigned gave
  1048569.x artifacts — same fix as M3b bones). Verified: 00_carry const
  trans z = -6.800; width=0 transy samples ≈ 51 (matches root-bone height).

### Pivot / Basis matrices — region-bounded, index-validated
- **PivotMatrix** (6 B): flags u16 (bit0-3 Form 0-8, bit4 NegI, bit5 NegC,
  bit6 NegD) + A i16 + B i16 (1.3.12) → 3×3 per GBATEK Form table.
- **BasisMatrix** (10 B): 5×u16 packing a0,a1,a2,b0,b1 (13-bit 1.0.12, bits
  3-15) + b2 (13-bit, bits scattered across words); `c = a × b` cross product →
  3×3 `[a0 b0 c0; a1 b1 c1; a2 b2 c2]`.
- **Counts**: pivots at J.AC+piv, `count = (bas-piv)//6`; basis at J.AC+bas,
  `count = (min_sampled_off - bas)//10`. **00_carry: 205 pivots (max referenced
  idx 204), 476 basis (max idx 475); basis region = 4760 B = 476×10 exactly.**
- **Validation**: all rotation sample indices in range; basis matrices
  orthonormal (worst col-norm/dot error **0.005** over 200 = 13-bit
  quantization) → bit-packing + cross-product decode correct.

## JSON schema
```
{name, filesize, version, joints:[{name, frames, tracks:[...],
  pivot_matrices:[{flags,form,A,B,negI,negC,negD,m[9]}],
  basis_matrices:[{a[3],b[2],c[3],m[9]}]}]}
track: {target, flags, trans?:{x,y,z:curve}, rot?:curve, scale?:{x,y,z:curve}}
curve: {const: val|{index,type}} | {start,end,width,rate,ns,samples:[...]}
rot sample: {index, type}  (type 0=basis, 1=pivot)
```

## M3c done-when met
≥1 animation converts with plausible track/frame counts — **all 579 do**
(30 tracks/clip for player actions, frames 21-61, samples + matrices decoded).

## Remaining for M3d (renderer / animation playback)
- **Bone matrix assembly**: per frame, for each track compute the target
  BoneMatrix = Translation × Rotation(pivot/basis 3×3) × Scale, write into the
  NSBMD BoneMatrices (target index → BoneMatrices Dict index).
- **Row/column convention** of the basis/pivot 3×3 vs the NSBMD matrix stack
  (GBATEK flags the a/b/c row-vs-column ambiguity) — resolve by rendering.
- **Frame stepping**: sample rate / loop; NSBCA `frames` = clip length.
- Map `00_*` action clips to the player model; confirm track target ↔ bone
  index alignment (30 tracks ↔ RAGNA 30 bones).

## Evidence
- `tools/convert_nsca.py` (this task); exploration via inline capstone-free
  byte probes (track-size match, region strides, index ranges, orthogonality).
- GBATEK `dsfiles3dvideobca0nsbcacharacterskeletalanimation.md` (layout +
  Form tables + BasisMatrix packing + errata).
- Pairs with M3a/M3b: `nsbmd_format.md` (NSBMD BoneMatrices driven by these).

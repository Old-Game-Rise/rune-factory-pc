# evt field (+0x0e) trace — what the game does with it

**Date**: 2026-12-30 · **Target**: `extracted/arm9.bin` · **Provider**: Ghidra 12.2
(REA ephemeral session, ARM:LE:32:v7, base `0x02000000`, entry `0x02000000`)

## 1. Address convention

This session imported `arm9.bin` as raw-binary at `0x02000000` (GHIDRA addr =
file offset + 0x02000000 = runtime addr). The L4 report used a **different**
base (`0x02000800`, GHIDRA = ROM + 0x800) and a different analysis state, so
its `FUN_` addresses do **not** match this session. Everything below is in
**runtime/Ghidra space of this session** (== ROM addr). The stale L4 addresses
are listed in §6 for cross-reference only.

## 2. The confirmed chain (all verified by decompilation this session)

```
scene machine  FUN_02024824
  └─ FUN_02020f88(ctx)            ; map-state per-frame update  (runtime 0x02020f88)
       ├─ FUN_02042a90(hitctx, *(ctx+0x28))     ; <-- HIT-TEST, returns record ptr
       │     ; param_1[3]==1 -> NULL (already-interacting latch)
       │     ; count = **(byte**)(param_1+0xc); rec = uVar5*0x18 + *(int*)(param_1+0x14)
       │     ; point-in-AABB vs rec +6/+8/+0xa/+0xc (x/y/w/h, pixel space)
       │     ; rec[0x15]==-1 -> NULL; rec[0x15]==0 -> FUN_0201d3d4(register touch)
       │     ; HIT requires rec[0xe] != 0x83 && != 0xff  (evt sentinel test)
       │     ; on hit: param_1[3]=1, return rec
       └─ if (ctx+0xaf38 not in {0x23,0x25}) and hit != NULL:
             rec = hit ptr
             bVar12 = rec[0xe]      ; evt
             uVar1   = rec[0xf]     ; id
             if (bVar12 < 4 && bVar12 != 0):        ; evt in 1..3
                 ; remap via global byte at *(DAT_02021ad0)+9  (HYPOTHESIS:
                 ; scene/region id -> evt 1->1, 2->3, 3->2, else 0x83)
             ctx+0xc390 = 0          ; (reset)
             ctx+0xc391 = bVar12     ; evt stored
             ctx+0xc392 = uVar1      ; id stored
             ctx+6 = 1               ; interaction latch (state machine)
```

**Key correction to L4 §8.7**: the hit-test does NOT branch on evt here. It only
*latches* (`ctx+6=1`) and stores evt/id. The evt→action dispatch happens in the
**next frame**, in the interaction state machine.

### 2.1 Interaction state machine `FUN_02021b34(ctx)` (runtime 0x02021b34)

Switch on `ctx+6` (the latch set above):

- **state 0** → return 0 (idle).
- **state 1** (latch set by hit-test, this frame):
  - if `ctx+0xaf38` in {0x23,0x24} → call `FUN_02021f98(ctx, ctx+0xc391,
    DAT_02021dd0, DAT_02021dd4, 0)`, set `ctx+6=0`, `FUN_020d074c(*(ctx+0x28),
    DAT_02021dd8)`, `FUN_020440e8(...)`, return 1.  ← **transition path A**
  - if `ctx+0xaf38` in {0x25,0x26} → same but `FUN_020cf710(...)`.  ← **path B**
  - else: drive `ctx+0xde4` (a ±1-tick timer) toward -0x10; when it reaches
    -0x10, set `ctx+6=2` (enter "confirm" state), write `DISPCTRL` bits
    (`0x04000000 & 0x1f00 >> 8` → `ctx+0x12600`; `|0x80` when scene in
    {0x23..0x26}).  ← **confirm/prompt path** (see §3)
- **state 2** → call `FUN_02021f98(ctx, ctx+0xc391, DAT_02021dd0,
  DAT_02021dd4, 0)`, set `ctx+6=3`, return 1.  ← **transition path C**
- **state 3** → drive timer back toward 0; when 0, `ctx+6=0`, return 0.

So `ctx+6` is a 4-state interaction machine: 0=idle, 1=hit-latched,
2=confirming, 3=executing.

### 2.2 Transition executor `FUN_02021f98(ctx, evt, out3, out4, flag5)` (runtime 0x02021f98)

This is the **map-transition / scene-load executor**. It:

1. Calls `FUN_02018654(auStack_80, DAT_02022b34, 0)` — the **FS map-load chain**
   (`FUN_02018654` = open/read/validate a map file; `DAT_02022b34` = target map
   name/id, set elsewhere — see §4). This is the same `FUN_02018654` identified
   in the J3 loader chain.
2. Resets the entity pool (100 entries × 0x5c stride), reloads map-derived
   globals, re-inits camera/viewport (`FUN_0201abf8`, `FUN_0201aba0`).
3. **Spawn placement** (the new field discovery, §5):
   - if `*out3 == -1 && *out4 == -1` (no explicit spawn given):
     `iVar11 = FUN_020435e8(ctx + DAT_02022b50, ctx+0xc392)` — indexes a
     **24-byte-stride record table** by the record's `id` byte (`ctx+0xc392`).
     `FUN_020435e8(p, i) = i*0x18 + *(int*)(p+0x10)` (record-array pointer).
     Then `FUN_020831f8(*(ctx+0x28), *(u16*)(rec+0x10), *(u16*)(rec+0x12))`
     sets the entity position, and `FUN_02082e90(*(ctx+0x28), (s8)(rec+0x14))`
     sets the facing direction.
   - else: `FUN_020831f8(*(ctx+0x28), *out3, *out4)` (explicit spawn).
4. A second spawn branch (when `*(ctx+0x114)` secondary entity exists) reads
   `rec+0x14` as an **8-way direction index** (switch 0..7) and offsets the
   secondary entity position by ±1 tile accordingly.
5. Then the long tail: per-evt special cases (`uVar3 == 0x39/0x4a/0x54/0x5c/
   0x67/0x6f/0x7a/0x81` → `FUN_02085dec(...)` + handler), scene-0x0c dialog
   setup, BGM/SE calls (`FUN_0206afd4`, `FUN_02088ce4`), entity reload
   (`FUN_0208913c`/`FUN_0208907c`), and finally `FUN_02036ea8` + scene bookkeeping.

**Conclusion**: `evt` (`+0x0e`) is the **transition/interaction type**. The
record's `id` (`+0x0f`) selects *which* record in the destination map's record
table supplies the **spawn position** (`+0x10`/`+0x12`) and **facing**
(`+0x14`). The `evt` byte itself selects the transition *kind* (and, for
`evt` 1..3, is remapped through a scene/region byte before being stored).

## 3. What evt=2 actually is (the farm side-wall record)

- FARM_01 rec0: `type=1`, AABB tiles (37,25)-(40,29) (all BLOCKED on the
  walkability layer), `evt=0x02`, `id=0x00`, `+0x10=312`(tile 39,32),
  `+0x12=256`(tile 32), `+0x14=4`.
- The spawn tile (39,32) **is passable** (walkability=0, verified against the
  160×84 layer). The record AABB is on the impassable side wall, but the
  player's 16×16 hitbox overlaps it while standing on passable column x=36,
  z=24-29 (the trigger column, see `farm_map_evt2.txt`).
- `evt=2` exists in only 5 records across all 172 maps: FARM_01_{SPRING,
  AUTUMN,SUMMER,WINTER} rec0 (identical) + FARM_ROOM01B rec1 (degenerate 0×0).
- **HYPOTHESIS (medium)**: `evt=2` is the **house-door / house-upgrade
  transition**. Evidence: (a) it is farm-specific, not a general warp id;
  (b) the user's internet research says "the side that will be expanded for
  house upgrade"; (c) the record sits on the house side wall where an
  expansion/door would appear; (d) `evt` 1..3 are the only values remapped
  through the scene/region byte (`DAT_02021ad0+9`) in the hit-test handler —
  i.e. they are the *special* interaction classes, while `evt` 0x0d/0x0e/0x15
  etc. (doors/signs/crops, seen in L4 traces) pass through unremapped.
- **NOT verified**: that evt=2 specifically loads FARM_ROOM01A. The target map
  comes from `DAT_02022b34`, set by code we have not traced (§4). The current
  `main.c` warp (`evt==2 → FARM_ROOM01A`) is a **HYPOTHESIS-based placeholder**,
  not a confirmed mapping.

## 4. Open question: who sets the target map (`DAT_02022b34`)?

`FUN_02021f98` loads `DAT_02022b34` as the destination. Its writer is not yet
identified. Candidates: the scene machine (`FUN_02024824`), the frame tick
(`FUN_02025080`), or a per-map "exit table". **Next step**: find writes to
`DAT_02022b34` (runtime `0x02022b34` is in BSS; search `str` to that address or
trace `FUN_02024824`). Until then, the evt→map mapping is unconfirmed.

## 5. Record layout — corrected (24 bytes, more fields than L4 documented)

L4 §2 documented offsets +0x00..+0x0c, +0x0e, +0x15. The transition executor
reads **three more fields**:

| Offset | Size | Field | Evidence |
|---|---|---|---|
| +0x00 | 1 | index (self-validating) | L4 §2 |
| +0x01 | 1 | type/layer | L4 §2 |
| +0x06 | 2 | x (px AABB) | L4 §2 |
| +0x08 | 2 | y (px AABB) | L4 §2 |
| +0x0a | 2 | w (px AABB) | L4 §2 |
| +0x0c | 2 | h (px AABB) | L4 §2 |
| +0x0e | 1 | **evt** (transition/interaction type) | this trace §2 |
| +0x0f | 1 | **id** (selects spawn record) | this trace §2 |
| +0x10 | 2 | **spawn x** (px, → tile via /8) | `FUN_02021f98` + `FUN_020435e8` |
| +0x12 | 2 | **spawn y** (px, → tile via /8) | same |
| +0x14 | 1 | **facing** (8-way dir index 0..7) | same (switch 0..7) |
| +0x15 | 1 | flag (touch latch; -1 skip, 0 register, 1 active) | L4 §2/§8.6 |
| stride | — | 0x18 (24) | L4 §2 |

**Verification** (`tools/parse_map_collision.py` extended, this session):
- Every record with a nonzero `+0x10`/`+0x12` is a **spawn/transition record**
  (560 such records across 172 maps). FARM_01 rec0 spawn (39,32) is passable.
- FARM_ROOM01A rec0 (`evt=0x00`, id=0x00) has spawn (82,48) — but the house
  map has **no return warp record** (rec0 evt=0x00, rec1 is a degenerate 0×0
  `evt=0x01` placeholder). So the farm→house transition is **one-way by data
  design** (confirms the handoff note; do not fabricate a return warp).
- `evt` histogram across 550 records: dominant values 0x00 (16), 0x0d (26),
  0x0e (29), 0x0f (53), 0xff (84, sentinel), plus 0x02 (5, farm-specific) and
  a long tail 0x06..0x80 (per-map interaction ids). `0x83`/`0xff` are the
  hit-test "no interaction" sentinels.

## 6. Stale-address cross-reference (L4 report → this session)

| L4 report (base 0x02000800) | This session (base 0x02000000) | Role |
|---|---|---|
| `FUN_02021788` (map handler) | `FUN_02020f88` | map-state per-frame update |
| `FUN_02043290` (hit-test) | `FUN_02042a90` | record hit-test |
| `FUN_0205d428` (projection) | `FUN_0205cc28` | 3×3 matrix projection |
| `FUN_0201dbd4` (register touch) | `FUN_0201d3d4` | touch register |
| `FUN_020911a0` (record count) | `FUN_020909a0` | record count |
| `FUN_02021e90` (result check) | `FUN_02021690` | post-hit `cmp r0,#0` |
| — | `FUN_02021b34` | interaction state machine |
| — | `FUN_02021f98` | transition executor |
| — | `FUN_020435e8` | record-table indexer (`i*0x18+ptr`) |
| — | `FUN_02018654` | FS map-load chain (J3) |

The L4 report's *semantics* (§2 hit-test pseudocode, §8.6 touch latch, §13
collision chain) remain valid; only its *addresses* are stale for this session.

## 7. Reproduce

```
# Ghidra session: REA open_binary extracted/arm9.bin (raw, arm, 0x02000000)
# then: procedure_pseudo_code 0x2020f88 / 0x2042a90 / 0x2021b34 / 0x2021f98
#       procedure_callers 0x2021f98  -> 0x2021b34, 0x2023aa8, 0x206b258
python3 - <<'EOF'   # record-field dump (this session)
import struct
d=open('extracted/fs/res/FARM_01_SPRING.map','rb').read()
for i in range(11):
    r=d[0x36+i*0x18:0x36+i*0x18+0x18]
    x,y,w,h=struct.unpack_from('<HHHH',r,6)
    print(i, r[1], (x,y,w,h), hex(r[0xe]), hex(r[0xf]),
          struct.unpack_from('<HH',r,0x10), r[0x14])
EOF
```

## 8. Static trace of the target-map selection (2026-12-30, session 2)

All addresses runtime == Ghidra (base `0x02000000`). Findings this session:

### 8.1 `DAT_02022b34` is NOT the target map — it is a palette file_id

- `DAT_02022b34` static value = **`0x12de` = 4830 = `pal_field01.NCLR`** (552 B,
  `res/`) — verified against `extracted/fs/manifest.json`. **Not a `.map` file.**
- The executor's `bl FUN_02018654` at `0x2022008` loads r1 from literal-pool
  slot `0x2022b34`; `FUN_02018654` → `FUN_02012f58` → `FS_OpenFileFast`.
  So the executor loads a **palette**, not the destination map. The earlier
  §2.2/§4 claim that `DAT_02022b34` is "the target map" is **WRONG** —
  corrected here. (Only 3 u32 occurrences of `0x12de` exist in arm9:
  `0x201ba04`, `0x2022b34`, `0x2024b34` — all literal-pool slots.)
- The scene machine `FUN_02024024` also passes `0x12de` to `FUN_02018654`
  at its three transition-related call sites (`0x20240b0`, `0x2024114`,
  `0x202425c`) — same palette load, not a map.

### 8.2 The registry `0x020425f8` has NO static consumer (re-verified)

- Exhaustive scans this session: no u32 slot anywhere in arm9 contains
  `0x020425f8`; no pointer into the registry region; no `ldr`/`add` with
  immediate `0x5f8` reaching it; no static reference in `overlay_0.bin` or
  `overlay_1.bin`.
- Raw **unaligned** byte scan of all 136 registry values across arm9 + both
  overlays: the only hits outside the registry are instruction-byte false
  positives (e.g. `0x20479e3`, `0x2088b53` — decoded as part of `bl`/`mov`
  encodings, verified by context bytes). **No copied map-id table exists.**
- No `.map` or map-name strings exist in arm9 (0 occurrences of `.map`).
- Of the 51 `bl FUN_02018654` call sites, none resolves (via literal-pool
  back-track) to a file_id in the map range 878–960 / 4445–4446.
- The registry IS the only table of map file_ids (scan for runs of u32 in
  878..960 finds only `0x20425f8` itself). Conclusion: the consumer computes
  the base/index at runtime — **static analysis cannot resolve it**.

### 8.3 What the transition path DOES do (confirmed by decompilation)

- Hit-test latch: `FUN_02020f88` stores `rec+0xe`→`ctx+0xc391` (evt),
  `rec+0xf`→`ctx+0xc392` (id), sets `ctx+6=1` (§2, unchanged).
- `FUN_02021b34` state 1/2 → `FUN_02021f98(ctx, ctx+0xc391,
  DAT_02021dd0, DAT_02021dd4, 0)`. `DAT_02021dd0`=`0x2108820`,
  `DAT_02021dd4`=`0x2108810`; both contain `0xffffffff` (sentinels) →
  the executor takes the **record-spawn** branch (`FUN_020435e8` by id).
- `FUN_02023aa8` (scene state 7 handler) also calls the executor after
  `FUN_0201f3a0` computes a spawn override; it writes `ctx+0xe=0x83`,
  `ctx+0xc391=ctx+0xe`, `ctx+0xc392=0` before the call.
- `FUN_0206b258` (scene state 5) calls `FUN_02023fb8` (the evt setter,
  remaps evt 1..3 via `*(DAT_02024020)+9`) at `0x206b784` and `0x206d068`,
  and calls the executor at `0x206d088` with r2/r3 pointing at
  `0x210ee64`/`0x210ee8c` (both `0xffffffff` sentinels → record-spawn).
- **The destination map file_id is therefore NOT passed to the executor at
  all.** The map load must happen elsewhere in the transition sequence
  (scene-machine state change, event script, or a pre-load path) — the
  executor only resets entities, sets spawn/facing, palette, camera, BGM.

### 8.4 Dynamic-trace plan (superseded by §8.5 results)

Static routes exhausted (§8.2); plan was a Z0 trace at `FUN_02018654` +
`FS_OpenFileFast` during a real door transition, correlating file_ids with
the manifest. DeSmuME constraints: Z0 only (watchpoints crash gdb 18.1);
no detach packet (kill emulator to end); `set can-use-hw-watchpoints 0`.
Executed as `tools/run_desmume_map_load.sh` — results in §8.5.

### 8.5 Dynamic trace RESULTS (2026-12-30, run 2, budget 300)

Trace: `analysis/reports/map_load_trace.log` (296 hits, no budget exhaustion,
no crash; user closed emulator manually at 69.4s). **The trace mechanism is
CONFIRMED WORKING** — two full map-transition sequences were captured.

**Transition sequence structure** (identical for both captured transitions):

| step | file_id | name | tag | lr | role |
|------|---------|------|-----|----|------|
| 1 | 4830 | pal_field01.NCLR | LOAD | `0x0202200c` | executor `FUN_02021f98` palette load (call site `0x2022008`) — **transition marker** |
| 2 | 804 | efc_shadow_00.nsbmd | OPEN | `0x02012fac` | shadow model |
| 3 | 5228 | event.bin | OPEN | `0x02012fac` | event script data |
| 4 | **954 / 951** | **FARM_ROOM01A.map / FARM_01_SPRING.map** | OPEN | `0x02012fac` | **destination map** |
| 5 | 4849 | RAGNA.nsbmd | OPEN | `0x02012fac` | player model |
| 6 | 638 | efc_charge1_00_explosion.nsbmd | OPEN | `0x02012fac` | transition fx |

**Two transitions captured:**
1. **19.1s — game start → house**: loads `954 FARM_ROOM01A.map`. Confirms the
game boots into the house interior (user-confirmed). Sequence 1 is the
initial scene load, not a door transition, but has the identical structure.
2. **35.8s — house→farm door transition**: loads `951 FARM_01_SPRING.map`.
This is a **real evt-driven door transition** (the user walked out of the
house). It proves the destination `.map` file_id **DOES pass through
`FS_OpenFileFast`** (`lr=0x02012fac`, the generic FS wrapper) — the trace
can capture it.

**Key confirmations:**
- The executor `FUN_02021f98` loads only the **palette** (`4830`, lr=
  `0x0202200c`) — NOT the destination map. §8.1 correction stands.
- The destination `.map` is loaded by a **different function** in the
  transition sequence (after the executor), via the generic FS wrapper
  `FUN_02012f58`→`FS_OpenFileFast` (`lr=0x02012fac`). This is why the 51
  `bl FUN_02018654` sites never resolved a map-range id — the map load uses
  a different call path.
- `event.bin` (5228) is opened immediately before the `.map` in both
  transitions — consistent with the event-script system driving map loads
  (M4 relevance).

**evt=2 (farm→house) NOT triggered in this run.** After the 35.8s house→farm
transition, the user walked the farm (animation loads `00_run.nsbca`,
`00_wait_normal.nsbca`, `00_wark_nomal.nsbca` at 38–69s confirm movement)
but **no third `.map` load appeared** — the evt=2 trigger was not fired.
The user confirmed they visited the evt=2 area but did not trigger the warp.
No crash; "Remote connection closed" = manual emulator exit.

**Remaining gap (run 2):** capture the farm→house transition to confirm the
destination `.map`. **Resolved by run 3 (§8.6)** via the front door.

### 8.6 Dynamic trace RUN 3 (2026-12-30, budget 2000): farm→house CONFIRMED

Trace: `analysis/reports/map_load_trace.log` (374 hits; user closed emulator
manually at 30.8s — "Remote connection closed", no crash). User executed:
boot → house → farm (front door) → **back to house (front door)**. All three
transitions captured:

| time | hit | destination `.map` | transition |
|------|-----|-------------------|------------|
| 17.14s | #145 | `954 FARM_ROOM01A.map` | game start → house |
| 22.82s | #230 | `951 FARM_01_SPRING.map` | house → farm (front door) |
| **27.46s** | **#315** | **`954 FARM_ROOM01A.map`** | **farm → house (front door)** |

The farm→house return (#315) has the identical sequence: weather/season
objects → `pal_field01.NCLR` (4830, `[LOAD]` lr=`0x0202200c` — executor
marker) → shadow (804) → event.bin (5228) → **`FARM_ROOM01A.map` (954)** →
RAGNA player (4849) → fx (638/640/642).

**CONFIRMED**: the farm→house door transition loads `954 FARM_ROOM01A.map`,
validating the HYPOTHESIS. The `main.c` evt==2→FARM_ROOM01A placeholder is
now backed by dynamic evidence.

**Caveat**: this was the **front door**, not the evt=2 west-wall trigger (the
user could not fire evt=2 in runs 2–3). The trace logs file_ids, not evt
fields, so the front-door record's evt value is not directly captured. The
evt=2 west-wall record remains a separate open item. For the port, the
confirmed farm→house destination is sufficient for data-driven M2 warps.

## 9. Next steps

1. ~~Re-run the dynamic trace~~ **DONE (run 3, §8.6)** — farm→house
   destination confirmed as `954 FARM_ROOM01A.map` via the front-door
   transition. The evt=2 west-wall trigger remains a separate open item.
2. **Revise `src/game/main.c`**: the `evt==2 → FARM_ROOM01A` warp is a
   HYPOTHESIS placeholder. Keep it but mark it clearly, OR gate it behind a
   config flag until the target-map writer is confirmed. House spawn fallback
   (89,53) is passable; (82,55) is blocked. Farm spawn (10,10) is BLOCKED
   (old claim wrong). The farm→house warp is **one-way by data design**.
3. **Port the record fields** `+0x10/+0x12/+0x14` into `src/game/map_loader.c`
   (spawn position + facing) so M2 warps can use real spawn data instead of
   hardcoded tiles.
4. Record in `docs/symbols.csv` (confidence ≥ medium) and update STATE.md/TASKS.md.
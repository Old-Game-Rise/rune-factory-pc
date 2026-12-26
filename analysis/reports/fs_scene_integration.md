# Asset-Loading Integration: FS Open Path → Scene Data (Task J3)

Static mapping of how the game loads asset files (graphics, scene maps, sound,
movie) from the cartridge filesystem into memory, and how the scene/state
machine drives that loading. Method: capstone raw-byte disassembly of
`extracted/arm9.bin` (base `0x02000000`) and `extracted/overlays/overlay_0.bin`
(base `0x022d0000`), cross-checked against `extracted/fs/manifest.json` and the
Task I6a FS function map. Verification script: `tools/verify_j3_asset_loading.py`
(**16/16 PASS**). No Ghidra this session (host load ~12, per J2); all addresses
are ROM/runtime addresses (file offset = addr − 0x02000000).

## 1. The FS library (recap from I6a, re-verified)

| Addr | Function | Role |
|---|---|---|
| `0x020b9714` | `FS_InitFile` | init FS_FILE struct (+0x8 arc=0, +0x10 stat=0xE, +0xC=0) |
| `0x020b9414` | `FS_OpenFileFast` | open by file_id (command 6); calls `FSi_SendCommand` |
| `0x020b9490` | `FS_OpenFileDirect` | open by raw sector args (command 7) |
| `0x020b93c4` | `FS_OpenFile` | path → id → OpenFileFast |
| `0x020b94e8` | `FS_ConvertPathToFileID` | path → file_id |
| `0x020b937c` | `FS_CloseFile` | close (command 8) |
| `0x020b9240` | `FS_Read` (trampoline) | `ldr ip,[pc,#4]; bx ip` → body `0x020b952c` |
| `0x020b952c` | `FS_Read` (body) | clamps size vs +0x24/+0x28, calls `FSi_SendCommand` + poll `0x020b92ac` |
| `0x020b8c04` | `FSi_SendCommand` | low-level card command |

FS_FILE struct fields used by the read path: `+0xC` stat, `+0x24` size,
`+0x28` end, `+0x2C` position (from `0x020b91d4` seek + `0x020b952c` read).

## 2. Game-side open wrapper `0x02012f58` (CONFIRMED)

A thin "open file by id" wrapper used by every asset loader:

```
0x02012f58  push {r4,r5,lr}; sub sp,#0xc
            r5 = r0 (FS_FILE*);  r4 = r1 (file_id source ptr)
            if (r5->stat & 0x10) FS_CloseFile(r5)        ; reopen-safe
            r0 = [pool 0x02012fc4] = 0x02122790          ; archive global
            [sp]   = *archive_global                     ; archive ptr
            [sp+4] = *r4                                ; file_id
            ldm r1,{r1,r2}                              ; r1=archive, r2=file_id
            bl FS_OpenFileFast(r0=file, r1=archive, r2=file_id)
            ; increments open-counter global 0x0212278c
```

- **22 callers** (verified): asset loaders for fonts, item names, maps, etc.
- Archive global `0x02122790` holds the cartridge "rom" archive pointer
  (cf. I6b trace: all title opens came from archive `0x022c76bc`-style BSS ptr).
- Close wrapper `0x02012f24` pairs with it.

## 3. Scene-data file loader `0x02018654` (CONFIRMED)

The generic "load a file's bytes into a caller buffer" helper, called **53×**
across arm9 (incl. 3× from the scene machine) and the overlay scene code:

```
0x02018654  push {r0-r3}; push {r4,r5,lr}; sub sp,#0x4c
            FS_InitFile(sp)                 ; sp = local FS_FILE
            wrapper_open(sp, sp+0x5c)       ; file_id = *(sp+0x5c)  [HYPOTHESIS: source]
            size = file->size − file->pos   ; via +0x24/+0x28
            alloc buffer (0x02011a5c)
            FS_Read(sp, buf, size)
            wrapper_close(sp)
            ; if caller has a dst ptr (+4): memcpy + 0x020527a0 post-process
```

The exact runtime source of the file_id (`*(sp+0x5c)`) is **HYPOTHESIS** — it
is a stack slot whose initializer differs per caller; several callers pass a
literal struct offset (e.g. `0x12de`) rather than a pointer, so the id is
resolved through the caller's frame. The chain InitFile→open→read→close is
CONFIRMED by disassembly.

## 4. Scene machine → asset loading (CONFIRMED link)

The J1 scene machine `FUN_02024824` (ROM `0x02024024`) calls the file loader
`0x02018654` at **3 sites** (`0x020240b0`, `0x02024114`, `0x0202425c`) inside
its steady-state handlers, alongside setup helpers `0x02018798` (screen-setup
ctor, J1 §4.3 `FUN_02018f98`) and `0x020185cc`. This is the static bridge from
scene transitions to cartridge asset loads.

## 5. Scene-state → file_id selection tables (CONFIRMED)

Asset file_ids are not hardcoded per load; they are selected from tables indexed
by scene state:

- **Seasonal object table `0x02108f3c`**: 9 valid file_ids
  (`obj_season01..04.NCLR` 4771–4774, `obj_weather01..05.NCLR` 4805–4809).
  Indexed at `0x02043868` (`ldr r1,[r1,r4,lsl #2]`) where `r4` = a season/
  weather byte read from the scene object (`[ctx+0xa000+0xf34]+5`). The chosen
  id is then loaded via `0x02018654`. **CONFIRMED** table + index pattern.
- **Map registry `0x020425f8..0x02042818`**: **136 contiguous u32 file_ids, all
  resolving to `.map` manifest files** (verified 136/136). Grouped:
  FARM(5), MHOUSE(2), F_MAP field(21), CITY(18), ROOM(32), DUNG(58); seasonal
  variants stored adjacently (e.g. FARM_01 SPRING/AUTUMN/WINTER).
  **Caveat**: no static reference to this table's base address exists anywhere
  in arm9, overlay_0, or arm7 (exhaustive u32 + raw-byte scan). It is therefore
  reached only via a runtime-computed base/index — its exact consumer is
  **HYPOTHESIS** (most likely the scene-map loader keyed by map/season id).

## 6. Overlay scene code uses the same chain (CONFIRMED)

`overlay_0.bin` (scene/UI code, loads to `0x022d0000`) calls into the arm9 FS
library directly: `FS_InitFile` ×7, wrapper `0x02012f58` ×1, `FS_Read` ×14,
`FS_OpenFileDirect` ×2, `FS_OpenFile` ×4. Its loader `0x022dfa48` mirrors the
arm9 pattern (InitFile → wrapper → Read → close) and loads object graphics
(e.g. `obj_wait01_256.NCLR`, file_id 4801, from struct `0x02352e08`). Overlay
asset path strings use a `.l` suffix (`char/jtMain.nce.l`, `msg/eng.bmg.l`) —
a lazy/compressed-load naming variant; **HYPOTHESIS** (no `.map`/`res/` strings
in the overlay).

## 7. Integration summary (the J3 answer)

```
scene machine (0x02024024)
  └─ steady handler ──bl──> file loader 0x02018654
                              ├─ FS_InitFile (0x020b9714)
                              ├─ wrapper open 0x02012f58 ──bl──> FS_OpenFileFast (0x020b9414)
                              │        (file_id from caller table, e.g. seasonal 0x02108f3c)
                              ├─ FS_Read 0x020b9240 → 0x020b952c → FSi_SendCommand
                              └─ wrapper close 0x02012f24 → FS_CloseFile
map registry 0x020425f8 (136 .map ids) ──[runtime index, HYPOTHESIS]──> scene map load
overlay_0 scene code ──bl──> same arm9 FS chain (object graphics, .l-suffixed paths)
```

Title-screen dynamic evidence (I6b) confirms the open half: 30 ×
`FS_OpenFileFast` + 1 × `FS_ConvertPathToFileID`, all from the BSS "rom"
archive, ids resolving uniquely to manifest paths. Scene-map loading itself was
not dynamically traced (requires a new-game/transition run); the static chain
above is the reconstruction.

## 8. CONFIRMED vs HYPOTHESIS

**CONFIRMED** (script-verified, 16/16):
- FS library function identities and the open/read/close call graph.
- Wrapper `0x02012f58` → `FS_OpenFileFast`, 22 callers, archive global `0x02122790`.
- `FS_Read` trampoline → body → `FSi_SendCommand`.
- File loader `0x02018654` chains InitFile→open→read→close; 53 callers.
- Scene machine calls the file loader (3 sites).
- Seasonal table `0x02108f3c` (9 ids) indexed by scene season/weather byte.
- Map registry `0x020425f8` = 136 valid `.map` file_ids.
- Overlay_0 uses the same FS chain.

**HYPOTHESIS**:
- Runtime source of the file_id inside `0x02018654` (`*(sp+0x5c)` frame slot).
- Consumer/indexing of the map registry `0x020425f8` (no static ref found).
- `.l`-suffix overlay path semantics (lazy/compressed load variant).
- Scene-map load is gated by a new-game/transition the title trace did not reach.

## 9. Follow-ups

- Dynamic trace of a **scene transition** (new game → first map load) to confirm
  the map-registry consumer and capture the scene-map file_id sequence.
- Ghidra decompile + caller xrefs for `0x02018654`, `0x02012f58`, and the
  seasonal-table indexer `0x02043868` (links J2 input → scene → assets).
- Resolve the `.l`-suffix path format against the ROM decompressor (I3 found no
  file-level compression, so `.l` likely denotes a load-time transform, not
  compression — verify).

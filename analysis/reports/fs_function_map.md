# FS Function Map (Task I6a)

Static mapping of the NitroSDK FS/CARD library functions inside `extracted/arm9.bin`
(runtime base `0x02000000`), verified by `tools/map_fs_functions.py` (capstone
disassembly + evidence checks; output in `fs_function_map_output.txt`, 11/11 PASS).

SDK source used for matching:
`docs/reference/raw/projects/fossil-fighters-decomp/libs/nitrosdk/src/fs/` and `.../src/card/`.

## Key insight (supersedes earlier Ghidra scans)

RF1 does **not** reference cart addresses `0x08xxxxxx` directly. The bootloader
copies the card header to DTCM at **`0x027ffe00`** (FNT field @ `0x027ffe40`,
FAT @ `0x027ffe48`, OVT @ `0x027ffe50/58`), matching `card_common.h` in the SDK
reference. Earlier Ghidra scans (`fs_open_candidates.md`, `fs_literal_scan.md`)
searched for `0x08xxxxxx` literals — wrong address space, conclusions void.

## Function map

| Runtime addr | SDK function | Evidence (verified by script) |
|---|---|---|
| `0x020b9714` | `FS_InitFile` | sets +0x8=0 (arc NULL), +0x10=0xE (INVALID), +0xC=0 (stat); matches fs_file.c |
| `0x020b8b7c` | `FS_FindArchive` | walks arc list, compares packed name via BL `0x020b911c` (FSi_GetPackedName), IRQ-protect via BL `0x020c3dcc`/`0x020c3de0` (OS_Disable/RestoreInterrupts) |
| `0x020b8c04` | `FSi_SendCommand` | sets command field +0x14=2, stat \|=1, IRQ-protect; called by all open/close/read paths |
| `0x020b937c` | `FS_CloseFile` | sends command=8, resets +0x8=0, +0x10=0xE, stat &= ~0x30 |
| `0x020b93c4` | `FS_OpenFile` (path-based) | calls FS_ConvertPathToFileID then FS_OpenFileFast with resulting id |
| `0x020b9414` | `FS_OpenFileFast` | command=6, stores file_id at +0x30/+0x34, stat \|=0x10, stat &= ~0x20 |
| `0x020b9490` | `FS_OpenFileDirect` | command=7, args at +0x30..+0x38, stat \|=0x10 |
| `0x020b94e8` | `FS_ConvertPathToFileID` | r0=out, r1=path; calls FS_InitFile + FSi_FindPath |
| `0x020b95b4` | `FSi_FindPath` | parses `/`(0x2f), `\`(0x5c), `:`(0x3a archive prefix); calls FS_FindArchive; literal-pool ref to BSS `current_dir_pos` @ `0x022c7694` |
| `0x020b97b0` | `FSi_InitRom` | boot-type check `*(u16*)0x027ffc40 == 2`; BSS globals `0x022c76a4..bc` |
| `0x020b9e80` / `0x020b9f94` | overlay-info loaders | call FS_InitFile + FS_OpenFileFast/Direct; use BSS globals initialized by FSi_InitRom; literal pool @ `0x020b9f88/8c` holds DTCM OVT addrs `0x027ffe50/58` |
| `0x020b4b60` | `CARDi_InitCommon` | copies 0x160 B from `0x027ffe00` (boot check `==2`), sets PXI fifo tag 0xb via BL `0x020c4444` |

## Caller chains (game side)

- Sound loader `FUN_0202fb34` (refs "/res/sound_data.sdat" via ptr table
  `0x202fc60`) → `FUN_02063108` → BL `FS_ConvertPathToFileID` @ `0x206312c`,
  `FS_InitFile` @ `0x2063140`, `FS_OpenFileFast` @ `0x2063150`.
- BL caller scan (correct mask `(w & 0x0F000000) == 0x0B000000`) for
  `FS_ConvertPathToFileID`: 2 callers — `0x0206312c` (sound chain) and
  `0x020b93d4` (inside `FS_OpenFile` wrapper, see above).
- overlay_0.bin contains `rom:/`-prefixed paths ("rom:/dwc/utility.bin",
  "sound/sound_data.sdat.l", "msg/lc_m.NFTR.l" etc. at overlay file offsets
  ~0x89250–0x896a0), confirming the "rom" archive name used by FSi_FindPath.

## I6b breakpoint targets

| Addr | Function | Registers at entry |
|---|---|---|
| `0x020b94e8` | `FS_ConvertPathToFileID` | r1 = path string (best for path sequence) |
| `0x020b93c4` | `FS_OpenFile` | r0 = FS_FILE*, path resolved internally |
| `0x020b9414` | `FS_OpenFileFast` | r2 = file_id low word (after `push {r0,r1,r2,r3}`, `[sp,#0xc]` = r2) |
| `0x020b95b4` | `FSi_FindPath` | r1 = path |

Map ids → paths via `extracted/fs/manifest.json` (files have `file_id`,
`name`, `directory`).

## Confidence

Medium-high for all rows (struct-field + literal-pool + call-graph matching
against vendored SDK source). Per rule 8, Ghidra renames require user approval;
symbols.csv entries are prefixed `maybe_`.
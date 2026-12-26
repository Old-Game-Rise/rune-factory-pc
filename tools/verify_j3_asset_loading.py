#!/usr/bin/env python3
"""Task J3: Verify the asset-loading integration chain (FS open path -> scene data).

Checks (all against extracted/arm9.bin, base 0x02000000; overlay_0 base 0x022d0000):
 1. FS library functions match I6a map (OpenFileFast/Read/InitFile/etc.).
 2. Game-side wrapper 0x02012f58 calls FS_OpenFileFast and has 22 callers.
 3. FS_Read trampoline 0x020b9240 -> 0x020b952c -> FSi_SendCommand.
 4. Scene-data file loader 0x02018654 chains InitFile -> wrapper -> Read.
 5. Scene machine (0x02024024) calls the file loader.
 6. Seasonal-asset table 0x02108f3c indexed by scene state selects file_ids.
 7. Map file_id registry 0x020425f8 (136 entries) resolves to .map manifest files.
 8. Overlay_0 uses the same FS chain (InitFile/wrapper/Read BLs into arm9).

Run from project root:
    python3 tools/verify_j3_asset_loading.py
"""
import struct
import json
import sys
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ARM9 = Path("extracted/arm9.bin")
OVL0 = Path("extracted/overlays/overlay_0.bin")
MANIFEST = Path("extracted/fs/manifest.json")

ARM9_BASE = 0x02000000
OVL0_BASE = 0x022D0000

# FS library addresses (from Task I6a, fs_function_map.md)
FS = {
    "FS_InitFile": 0x020B9714,
    "FS_FindArchive": 0x020B8B7C,
    "FSi_SendCommand": 0x020B8C04,
    "FS_CloseFile": 0x020B937C,
    "FS_OpenFile": 0x020B93C4,
    "FS_OpenFileFast": 0x020B9414,
    "FS_OpenFileDirect": 0x020B9490,
    "FS_ConvertPathToFileID": 0x020B94E8,
    "FSi_FindPath": 0x020B95B4,
}
# Game-side helpers
WRAPPER_OPEN = 0x02012F58      # open-by-id wrapper (calls FS_OpenFileFast)
WRAPPER_CLOSE = 0x02012F24     # close wrapper
FILE_LOADER = 0x02018654       # scene-data file loader (InitFile->wrapper->Read)
SCENE_MACHINE = 0x02024024     # scene/state machine (J1)
FS_READ_TRAMPOLINE = 0x020B9240
FS_READ_BODY = 0x020B952C
SEASON_TABLE = 0x02108F3C      # seasonal object file_id table
MAP_TABLE = 0x020425F8         # scene map file_id registry
MAP_TABLE_END = 0x02042818

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    return cond


def bl_targets(data, base, addr, max_insns=200, stop_at_bxlr=True):
    """Return set of BL target addresses within a function body.

    stop_at_bxlr=True halts at the first unconditional `bx lr` after the
    prologue (single-exit functions). Set False for functions with internal
    early returns (e.g. the file loader, which has several exit paths).
    """
    off = addr - base
    tgts = set()
    n = 0
    for ins in md.disasm(data[off:off + max_insns * 4], addr):
        if ins.mnemonic == "bl":
            w = struct.unpack("<I", ins.bytes)[0]
            imm = w & 0xFFFFFF
            if imm & 0x800000:
                imm -= 0x1000000
            tgts.add(ins.address + 8 + imm * 4)
        n += 1
        if n > max_insns:
            break
        if stop_at_bxlr and n >= 3 and ins.mnemonic == "bx" and ins.op_str == "lr":
            break
    return tgts


def count_bl_callers(data, base, target):
    """Count BL instructions across the binary targeting `target`."""
    callers = []
    for off in range(0, len(data) - 3, 4):
        w = struct.unpack_from("<I", data, off)[0]
        if (w & 0x0F000000) != 0x0B000000:
            continue
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        if base + off + 8 + imm * 4 == target:
            callers.append(base + off)
    return callers


def main():
    arm9 = ARM9.read_bytes()
    ovl0 = OVL0.read_bytes()
    manifest = json.loads(MANIFEST.read_text())
    by_id = {f["file_id"]: f for f in manifest["files"]}

    print("=" * 70)
    print("Task J3: Asset-loading integration verification")
    print("=" * 70)

    # 1. FS_OpenFileFast calls FSi_SendCommand with command=6
    t = bl_targets(arm9, ARM9_BASE, FS["FS_OpenFileFast"])
    check("FS_OpenFileFast calls FSi_SendCommand",
          FS["FSi_SendCommand"] in t,
          f"targets include {FS['FSi_SendCommand']:#x}")

    # 2. Wrapper 0x02012f58 calls FS_OpenFileFast + FS_CloseFile
    t = bl_targets(arm9, ARM9_BASE, WRAPPER_OPEN)
    check("Wrapper 0x02012f58 calls FS_OpenFileFast",
          FS["FS_OpenFileFast"] in t)
    check("Wrapper 0x02012f58 calls FS_CloseFile",
          FS["FS_CloseFile"] in t)
    n_callers = len(count_bl_callers(arm9, ARM9_BASE, WRAPPER_OPEN))
    check("Wrapper has 22 callers", n_callers == 22, f"found {n_callers}")

    # 3. FS_Read trampoline -> body -> SendCommand
    # trampoline 0x20b9240: ldr ip,[pc,#4]; bx ip
    # ldr ip,[pc,#4] reads mem[(pc+8)&~3 + 4] = trampoline+0xc
    lit = struct.unpack_from("<I", arm9, FS_READ_TRAMPOLINE - ARM9_BASE + 0xC)[0]
    check("FS_Read trampoline targets 0x020b952c",
          lit == FS_READ_BODY, f"literal={lit:#x}")
    t = bl_targets(arm9, ARM9_BASE, FS_READ_BODY)
    check("FS_Read body calls FSi_SendCommand",
          FS["FSi_SendCommand"] in t)

    # 4. File loader 0x02018654 chains InitFile -> wrapper -> Read
    # (multi-exit function: do not stop at the first bx lr)
    t = bl_targets(arm9, ARM9_BASE, FILE_LOADER, stop_at_bxlr=False)
    check("File loader calls FS_InitFile", FS["FS_InitFile"] in t)
    check("File loader calls wrapper 0x02012f58", WRAPPER_OPEN in t)
    check("File loader calls FS_Read", FS_READ_TRAMPOLINE in t)
    check("File loader calls close wrapper", WRAPPER_CLOSE in t)

    # 5. Scene machine calls the file loader
    sm_callers = count_bl_callers(arm9, ARM9_BASE, FILE_LOADER)
    in_sm = [c for c in sm_callers if SCENE_MACHINE <= c < SCENE_MACHINE + 0x800]
    check("Scene machine calls file loader", len(in_sm) > 0,
          f"{len(in_sm)} call site(s) inside scene machine")

    # 6. Seasonal table 0x02108f3c: first 9 entries are valid file_ids
    entries = struct.unpack_from("<9I", arm9, SEASON_TABLE - ARM9_BASE)
    valid = all(e in by_id for e in entries)
    check("Seasonal table 0x02108f3c holds 9 valid file_ids", valid,
          f"first={entries[0]} ({by_id.get(entries[0],{}).get('name','?')})")

    # 7. Map registry 0x020425f8: all entries resolve to .map files
    map_entries = []
    off = MAP_TABLE - ARM9_BASE
    while off < MAP_TABLE_END - ARM9_BASE:
        w = struct.unpack_from("<I", arm9, off)[0]
        map_entries.append(w)
        off += 4
    all_maps = all(w in by_id and by_id[w]["name"].endswith(".map")
                   for w in map_entries)
    check("Map registry 0x020425f8 all resolve to .map files",
          all_maps, f"{len(map_entries)} entries")

    # 8. Overlay_0 uses the same FS chain
    ovl_init = count_bl_callers(ovl0, OVL0_BASE, FS["FS_InitFile"])
    ovl_wrap = count_bl_callers(ovl0, OVL0_BASE, WRAPPER_OPEN)
    ovl_read = count_bl_callers(ovl0, OVL0_BASE, FS_READ_TRAMPOLINE)
    check("Overlay_0 calls FS_InitFile", len(ovl_init) > 0, f"{len(ovl_init)} sites")
    check("Overlay_0 calls wrapper 0x02012f58", len(ovl_wrap) > 0, f"{len(ovl_wrap)} sites")
    check("Overlay_0 calls FS_Read", len(ovl_read) > 0, f"{len(ovl_read)} sites")

    passed = sum(1 for _, p, _ in results if p)
    total = len(results)
    print()
    print(f"Result: {passed}/{total} checks PASS")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())

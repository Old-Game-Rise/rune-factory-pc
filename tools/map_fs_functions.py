#!/usr/bin/env python3
"""Task I6a: Map FS functions in arm9.bin to NitroSDK source functions.

Reproduces the function-mapping table established during the I6a analysis
session. Each mapping is verified by disassembling the function and checking
for specific evidence patterns: BL targets, immediate values, struct offsets,
and literal pool references to known data addresses.

SDK source reference:
    docs/reference/raw/projects/fossil-fighters-decomp/libs/nitrosdk/src/fs/
    docs/reference/raw/projects/fossil-fighters-decomp/libs/nitrosdk/src/card/

Run from project root:
    python3 tools/map_fs_functions.py
"""

from capstone import *
from pathlib import Path
import struct
import sys

BASE = 0x02000000
BIN_PATH = Path("extracted/arm9.bin")

# Known function addresses (from I6a analysis)
FUNC_ADDRS = {
    0x020b9714: "FS_InitFile",
    0x020b8b7c: "FS_FindArchive",
    0x020b8c04: "FSi_SendCommand",
    0x020b9414: "FS_OpenFileFast",
    0x020b9490: "FS_OpenFileDirect",
    0x020b94e8: "FS_ConvertPathToFileID",
    0x020b95b4: "FSi_FindPath",
    0x020b97b0: "FSi_InitRom",
    0x020b9e80: "overlay_info_loader_A",
    0x020b9f94: "overlay_info_loader_B",
    0x020b4b60: "CARDi_InitCommon",
}

# Known data addresses referenced by literal pools
DATA_ADDRS = {
    0x020b911c: "FSi_GetPackedName",
    0x020c3dcc: "OS_DisableInterrupts",
    0x020c3de0: "OS_RestoreInterrupts",
    0x022c7694: "BSS_current_dir_pos",
    0x027ffc40: "DTCM_boot_type",
    0x027ffe50: "DTCM_header_OVT_offset",
    0x027ffe58: "DTCM_header_OVT_size",
    0x027ffe00: "DTCM_header_copy",
    0x027ffa80: "DTCM_card_info",
}


def load_binary():
    """Load arm9.bin and return (data, capstone_disassembler)."""
    if not BIN_PATH.exists():
        print(f"ERROR: {BIN_PATH} not found. Run extraction first.", file=sys.stderr)
        sys.exit(1)
    data = BIN_PATH.read_bytes()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.detail = True
    return data, md


def disasm_func(data, md, addr, max_insns=150):
    """Disassemble function at addr. Returns list of (addr, mnemonic, op_str, raw_bytes).
    
    Stops at first unconditional 'bx lr' after at least 3 instructions, or max_insns.
    """
    off = addr - BASE
    if off < 0 or off + 4 > len(data):
        return []
    insns = []
    count = 0
    for ins in md.disasm(data[off:off + max_insns * 4], addr):
        insns.append((ins.address, ins.mnemonic, ins.op_str, ins.bytes))
        count += 1
        if count >= max_insns:
            break
        # Stop at function return (bx lr) after prologue
        if count >= 3 and ins.mnemonic == "bx" and ins.op_str == "lr":
            break
    return insns


def resolve_pc_literal(data, ins_addr, ins_bytes):
    """For a PC-relative LDR instruction, return the literal value at the target address.
    
    ARM LDR literal encoding: Rn field (bits 19:16) == 15 means PC-relative.
    Target address = ((ins_addr + 8) & ~3) + imm12
    """
    if len(ins_bytes) < 4:
        return None
    w = struct.unpack("<I", ins_bytes)[0]
    # Check if Rn == 15 (PC-relative)
    rn = (w >> 16) & 0xF
    if rn != 15:
        return None
    imm12 = w & 0xFFF
    literal_addr = ((ins_addr + 8) & ~3) + imm12
    off = literal_addr - BASE
    if off < 0 or off + 4 > len(data):
        return None
    return struct.unpack_from("<I", data, off)[0]


def find_bl_targets(insns):
    """Return dict of {target_addr: [call_site_addrs]} for all BL instructions."""
    targets = {}
    for addr, mnem, ops, raw in insns:
        if mnem != "bl":
            continue
        w = struct.unpack("<I", raw)[0]
        if (w & 0x0F000000) != 0x0B000000:
            continue
        # BL: offset is bits [23:0], signed 24-bit, multiplied by 4
        offset = w & 0xFFFFFF
        if offset & 0x800000:
            offset -= 0x1000000  # sign extend
        bl_target = addr + 8 + offset * 4
        if bl_target not in targets:
            targets[bl_target] = []
        targets[bl_target].append(addr)
    return targets


def find_literals(data, insns):
    """Return list of (literal_addr, value) for all PC-relative LDR instructions."""
    results = []
    for addr, mnem, ops, raw in insns:
        if mnem != "ldr":
            continue
        if "pc" not in ops:
            continue
        val = resolve_pc_literal(data, addr, raw)
        if val is not None:
            # Compute the literal pool address (where the value is stored)
            w = struct.unpack("<I", raw)[0]
            imm12 = w & 0xFFF
            lit_addr = ((addr + 8) & ~3) + imm12
            results.append((lit_addr, val))
    return results


def check_evidence(data, insns, func_name):
    """Check evidence patterns for a specific function. Returns (passed, details)."""
    details = []
    passed = True
    
    bl_targets = find_bl_targets(insns)
    literals = find_literals(data, insns)
    lit_vals = set(v for _, v in literals)
    
    # Build a set of all immediate values used in mov/cmp/str/orr/bic instructions
    imm_values = set()
    for addr, mnem, ops, raw in insns:
        if mnem in ("mov", "cmp", "orr", "bic", "ands", "movs"):
            # Extract immediate from op_str like "r1, #6" or "r0, #0xe"
            if "#" in ops:
                parts = ops.split("#")
                if len(parts) > 1:
                    imm_str = parts[-1].strip().split(",")[0].strip()
                    try:
                        imm_values.add(int(imm_str, 0))
                    except ValueError:
                        pass
    
    # Build a set of struct offsets used in str/ldr instructions
    struct_offsets = set()
    for addr, mnem, ops, raw in insns:
        if mnem in ("str", "ldr", "ldrb", "strb", "ldrh", "strh"):
            # Extract offset from op_str like "[r0, #8]" or "[r4, #0x30]"
            if "[" in ops and "#" in ops:
                import re
                m = re.search(r"\[r\d+,\s*#(0x[0-9a-fA-F]+|\d+)\]", ops)
                if m:
                    struct_offsets.add(int(m.group(1), 0))
    
    # Function-specific checks
    if func_name == "FS_InitFile":
        # Sets +0x8=0 (arc NULL), +0x10=0xE (INVALID), +0xC=0 (stat)
        checks = [
            (8 in struct_offsets, "+0x8 offset used (arc field)"),
            (0x10 in struct_offsets, "+0x10 offset used (status field)"),
            (0xC in struct_offsets, "+0xC offset used (stat field)"),
            (0xE in imm_values, "immediate 0xE (INVALID status)"),
        ]
    elif func_name == "FS_FindArchive":
        # Calls GetPackedName, IRQ protect/restore
        checks = [
            (0x020b911c in bl_targets, "calls FSi_GetPackedName (0x020b911c)"),
            (0x020c3dcc in bl_targets, "calls OS_DisableInterrupts (0x020c3dcc)"),
            (0x020c3de0 in bl_targets, "calls OS_RestoreInterrupts (0x020c3de0)"),
        ]
    elif func_name == "FSi_SendCommand":
        # Sets command type, IRQ protect
        checks = [
            (0x020c3dcc in bl_targets, "calls OS_DisableInterrupts"),
            (2 in imm_values, "immediate 2 (command type)"),
        ]
    elif func_name == "FS_OpenFileFast":
        # command=6, file_id at +0x30/+0x34, stat |=0x10
        checks = [
            (6 in imm_values, "immediate 6 (command=OPEN_FAST)"),
            (0x30 in struct_offsets, "+0x30 offset (file_id low)"),
            (0x34 in struct_offsets, "+0x34 offset (file_id high)"),
            (0x10 in imm_values, "immediate 0x10 (stat flag)"),
            (0x20 in imm_values, "immediate 0x20 (stat flag)"),
            (0x020b8c04 in bl_targets, "calls FSi_SendCommand"),
        ]
    elif func_name == "FS_OpenFileDirect":
        # command=7, args at +0x30..+0x38
        checks = [
            (7 in imm_values, "immediate 7 (command=OPEN_DIRECT)"),
            (0x30 in struct_offsets, "+0x30 offset"),
            (0x34 in struct_offsets, "+0x34 offset"),
            (0x38 in struct_offsets, "+0x38 offset"),
            (0x020b8c04 in bl_targets, "calls FSi_SendCommand"),
        ]
    elif func_name == "FS_ConvertPathToFileID":
        # Calls InitFile + FindPath
        checks = [
            (0x020b9714 in bl_targets, "calls FS_InitFile"),
            (0x020b95b4 in bl_targets, "calls FSi_FindPath"),
        ]
    elif func_name == "FSi_FindPath":
        # Parses / (0x2f), \ (0x5c), : (0x3a); uses BSS current_dir_pos
        checks = [
            (0x2f in imm_values, "immediate 0x2f (/ separator)"),
            (0x5c in imm_values, "immediate 0x5c (\\ separator)"),
            (0x3a in imm_values, "immediate 0x3a (: archive prefix)"),
            (0x020b8b7c in bl_targets, "calls FS_FindArchive"),
            (0x022c7694 in lit_vals, "references BSS current_dir_pos (0x022c7694)"),
        ]
    elif func_name == "FSi_InitRom":
        # Boot type check *(u16*)0x027ffc40 == 2
        checks = [
            (0x27ffc40 in lit_vals, "references DTCM boot_type (0x027ffc40)"),
            (2 in imm_values, "immediate 2 (boot type comparison)"),
        ]
    elif func_name in ("overlay_info_loader_A", "overlay_info_loader_B"):
        # Loads OVT from DTCM header; uses BSS globals initialized by FSi_InitRom
        checks = [
            (0x020b9714 in bl_targets, "calls FS_InitFile"),
            (0x020b9414 in bl_targets or 0x020b9490 in bl_targets,
             "calls FS_OpenFileFast or FS_OpenFileDirect"),
            # Note: DTCM OVT addresses (0x27ffe50/58) are in the literal pool
            # but the function uses BSS globals (0x22c76ac, 0x22c76b4) that
            # FSi_InitRom initializes. This is consistent with overlay info
            # being set up during ROM init.
        ]
    elif func_name == "CARDi_InitCommon":
        # Copies 0x160 B, sets PXI fifo tag 0xb, boot check
        checks = [
            (0x160 in imm_values, "immediate 0x160 (copy size)"),
            (0xb in imm_values, "immediate 0xb (PXI fifo tag)"),
            (2 in imm_values, "immediate 2 (boot type check)"),
            (0x027ffe00 in lit_vals, "references DTCM header copy (0x027ffe00)"),
        ]
    else:
        checks = []
    
    for cond, desc in checks:
        status = "PASS" if cond else "FAIL"
        if not cond:
            passed = False
        details.append(f"  [{status}] {desc}")
    
    return passed, details


def scan_bl_callers(data, target_addr, max_scan=None):
    """Scan entire binary for BL instructions targeting target_addr.
    
    Returns list of call site addresses.
    """
    if max_scan is None:
        max_scan = len(data)
    callers = []
    # Scan 4-byte aligned words
    for off in range(0, min(max_scan, len(data)) - 3, 4):
        w = struct.unpack_from("<I", data, off)[0]
        if (w & 0x0F000000) != 0x0B000000:
            continue
        addr = BASE + off
        offset = w & 0xFFFFFF
        if offset & 0x800000:
            offset -= 0x1000000
        bl_target = addr + 8 + offset * 4
        if bl_target == target_addr:
            callers.append(addr)
    return callers


def main():
    data, md = load_binary()
    
    print("=" * 70)
    print("Task I6a: FS Function Mapping Verification")
    print("=" * 70)
    print(f"Binary: {BIN_PATH} ({len(data):,} bytes)")
    print(f"Base address: {BASE:#010x}")
    print()
    
    # Verify each mapped function
    results = []
    for addr, name in sorted(FUNC_ADDRS.items()):
        insns = disasm_func(data, md, addr)
        if not insns:
            print(f"[FAIL] {name} @ {addr:#010x}: could not disassemble")
            results.append((addr, name, False, []))
            continue
        
        passed, details = check_evidence(data, insns, name)
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name} @ {addr:#010x} ({len(insns)} instructions)")
        for d in details:
            print(d)
        print()
        results.append((addr, name, passed, details))
    
    # Verify caller chain: FUN_02063108 calls FS functions
    print("=" * 70)
    print("Caller chain verification: FUN_02063108")
    print("=" * 70)
    caller_addr = 0x02063108
    insns = disasm_func(data, md, caller_addr, max_insns=50)
    bl_targets = find_bl_targets(insns)
    
    expected_calls = {
        0x020b94e8: "FS_ConvertPathToFileID",
        0x020b9714: "FS_InitFile",
        0x020b9414: "FS_OpenFileFast",
    }
    
    for target, name in expected_calls.items():
        if target in bl_targets:
            sites = [f"{s:#010x}" for s in bl_targets[target]]
            print(f"[PASS] {name} @ {target:#010x} called from {sites}")
        else:
            print(f"[FAIL] {name} @ {target:#010x} NOT called from FUN_02063108")
    print()
    
    # Scan for all callers of FS_ConvertPathToFileID
    print("=" * 70)
    print("BL caller scan: FS_ConvertPathToFileID (0x020b94e8)")
    print("=" * 70)
    callers = scan_bl_callers(data, 0x020b94e8)
    print(f"Found {len(callers)} callers:")
    for c in callers:
        print(f"  {c:#010x}")
    print()
    
    # Summary table
    print("=" * 70)
    print("Summary")
    print("=" * 70)
    print(f"{'Address':<14} {'Function':<30} {'Status':<8}")
    print("-" * 52)
    for addr, name, passed, _ in results:
        status = "PASS" if passed else "FAIL"
        print(f"{addr:#010x}  {name:<30} {status}")
    
    total = len(results)
    passed = sum(1 for _, _, p, _ in results if p)
    print()
    print(f"Result: {passed}/{total} functions verified")
    
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
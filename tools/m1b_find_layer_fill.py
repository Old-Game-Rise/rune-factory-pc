#!/usr/bin/env python3
"""Task M1b (path B): find the walkability-layer FILL function.

The layer struct {u16 width, u16 height, u32 *data} (captured at 0x021a0900,
data=0x022c9e04=BSS+0x84) is zeroed at map-init (0x203a754) and filled later.
This script hunts the filler two ways:

  1. Struct-fill pattern: strh [rB]; strh [rB,#2]; str [rB,#4]  (same base reg,
     within a few instructions) — writing width/height/data.
  2. References to the captured runtime addresses 0x022c9e04 (data buffer) and
     0x021a0900 (layer struct) as pool words / immediates.

Also scans overlay_0.bin (scene code, loads to 0x022d0000) for the same.

Usage: python3 tools/m1b_find_layer_fill.py
"""
from __future__ import annotations
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

TARGETS = {
    "extracted/arm9.bin": ("arm9", 0x02000000),
    "extracted/overlays/overlay_0.bin": ("overlay0", 0x022d0000),
}
DATA_BUF = 0x022c9e04
LAYER_STRUCT = 0x021a0900


def scan_struct_fill(data, base, md, label):
    """Linear-disassemble; track strh/str per base reg; flag the fill pattern."""
    last = {}  # base_reg -> (mnem, imm, addr)
    hits = []
    # disasm in 4KB chunks to bound memory; step 4 bytes (ARM)
    n = len(data)
    for chunk_start in range(0, n, 4096):
        chunk = data[chunk_start:chunk_start + 4096 + 4]
        for insn in md.disasm(chunk, base + chunk_start):
            m, ops = insn.mnemonic, insn.op_str
            addr = insn.address
            # normalize: strh rT, [rB, #imm]  /  str rT, [rB, #imm]
            if m in ("strh", "str") and "[r" in ops:
                # extract base reg and imm
                try:
                    if m == "strh":
                        # strh rT, [rB, #imm] or strh rT, [rB]
                        parts = ops.split(",")
                        mem = parts[-1].strip()
                        if mem.startswith("[r"):
                            inner = mem[1:-1]
                            if "," in inner:
                                rb, imm = inner.split(",")
                                rb = rb.strip()
                                imm = int(imm.strip().lstrip("#"), 0)
                            else:
                                rb = inner.strip()
                                imm = 0
                            key = rb
                            prev = last.get(key)
                            # pattern: strh[imm0] -> strh[imm2] -> str[imm4]
                            if prev and prev[0] == "strh" and prev[1] == 0 and imm == 2:
                                hits.append((addr, "strh0->strh2", prev[2]))
                            last[key] = (m, imm, addr)
                        # strh with imm2 after strh0 is handled above
                    else:  # str
                        parts = ops.split(",")
                        mem = parts[-1].strip()
                        if mem.startswith("[r"):
                            inner = mem[1:-1]
                            if "," in inner:
                                rb, imm = inner.split(",")
                                rb = rb.strip()
                                imm = int(imm.strip().lstrip("#"), 0)
                            else:
                                rb = inner.strip()
                                imm = 0
                            key = rb
                            prev = last.get(key)
                            # pattern completion: strh0 -> strh2 -> str4
                            if prev and prev[0] == "strh" and prev[1] == 2 and imm == 4:
                                hits.append((addr, "FILL strh0/strh2/str4", prev[2]))
                            last[key] = (m, imm, addr)
                except Exception:
                    pass
    return hits


def scan_addr_refs(data, base, label):
    """Find pool words / immediates equal to DATA_BUF or LAYER_STRUCT."""
    hits = []
    for name, val in (("data_buf", DATA_BUF), ("layer_struct", LAYER_STRUCT)):
        needle = struct.pack("<I", val)
        idx = 0
        while True:
            i = data.find(needle, idx)
            if i < 0:
                break
            hits.append((name, val, base + i))
            idx = i + 4
    return hits


def main():
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    for path, (label, base) in TARGETS.items():
        try:
            data = open(path, "rb").read()
        except FileNotFoundError:
            print(f"[skip] {path} not found")
            continue
        print(f"\n########## {label} ({path}, {len(data)} bytes) ##########")
        print("--- struct-fill pattern (strh0/strh2/str4) ---")
        hits = scan_struct_fill(data, base, md, label)
        if hits:
            for addr, kind, first in hits[:40]:
                print(f"  {addr:#010x}: {kind} (first strh0 @ {first:#010x})")
            print(f"  total: {len(hits)}")
        else:
            print("  (none)")
        print("--- address references (data_buf / layer_struct) ---")
        refs = scan_addr_refs(data, base, label)
        if refs:
            for name, val, addr in refs[:40]:
                print(f"  {addr:#010x}: ref to {name} ({val:#010x})")
        else:
            print("  (none)")


if __name__ == "__main__":
    main()

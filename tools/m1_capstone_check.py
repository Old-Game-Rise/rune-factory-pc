#!/usr/bin/env python3
"""Task M1: capstone verification of the collision-chain runtime addresses.

map_collision_re.md §13 claims (runtime addresses):
  writer  FUN_020828fc: stores ent[0]+=ent[0x18], ent[8]+=ent[0x20]
  gate    0x02082eb4: walkability gate, 5 probes
  resolver 0x020830b0: wall-slide resolver, vel +-0x5000
  bitmap  0x0203aed8: 2-bpp terrain walkability probe

This script disassembles around each runtime address with capstone and
checks whether the described instruction patterns are present. Ground-truth
method per .rules (L5 precedent: capstone when Ghidra boundaries misalign).

Usage: python3 tools/m1_capstone_check.py
"""
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ARM9 = "extracted/arm9.bin"
BASE = 0x02000000  # load address; file offset = runtime - BASE

# runtime address -> (label, window_before, window_after)
TARGETS = [
    (0x020828FC, "writer (ent[0]+=ent[0x18], ent[8]+=ent[0x20])", 0x40, 0x80),
    (0x02082EB4, "gate (5 probes)", 0x20, 0xC0),
    (0x020830B0, "resolver (vel +-0x5000)", 0x20, 0xC0),
    (0x0203AED8, "bitmap probe (2-bpp)", 0x20, 0xC0),
]


def main():
    data = open(ARM9, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md.detail = True

    for rt, label, before, after in TARGETS:
        off = rt - BASE
        print(f"\n=== {label} @ runtime 0x{rt:08x} (file 0x{off:08x}) ===")
        if off < 0 or off + after >= len(data):
            print("  out of range")
            continue
        start = rt - before
        code = data[off - before: off + after]
        hits = []
        for insn in md.disasm(code, start):
            t = f"0x{insn.address:08x}: {insn.mnemonic} {insn.op_str}"
            # Pattern checks per target
            if "020828fc" in label.lower() or rt == 0x020828FC:
                if ("0x18" in insn.op_str or "#0x18" in insn.op_str or
                        "0x20" in insn.op_str or "#0x20" in insn.op_str):
                    hits.append(t)
            if rt == 0x020830B0:
                if "0x5000" in insn.op_str or "#20480" in insn.op_str:
                    hits.append(t)
            if rt == 0x0203AED8:
                if "lsr" in insn.mnemonic or "asr" in insn.mnemonic:
                    hits.append(t)
            # print all for manual review (cap 25)
            if len(hits) < 25:
                pass
        # Print first 20 instructions for context + pattern hits
        print("  disasm (first 20):")
        for i, insn in enumerate(md.disasm(code, start)):
            if i >= 20:
                break
            print(f"    0x{insn.address:08x}: {insn.mnemonic} {insn.op_str}")
        if hits:
            print(f"  PATTERN HITS ({len(hits)}):")
            for h in hits[:10]:
                print(f"    {h}")
        else:
            print("  no pattern hits in window")


if __name__ == "__main__":
    main()
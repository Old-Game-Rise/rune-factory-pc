#!/usr/bin/env python3
"""Task M1: trace the collision chain from the CONFIRMED writer region.

Capstone verified (m1_capstone_check.py): the writer region ~0x020828bc..0x02082978
references ent+0x18/+0x20 (velocity) and ent+0x10f (blocked flag), matching
map_collision_re.md §13's writer description. The report's gate/resolver/bitmap
addresses are WRONG in this binary (they point to unrelated helpers).

This script:
  1. Finds all BL/BLX calls targeting the writer region (0x02082800..0x02082a00)
     -> callers of the writer (upstream chain).
  2. Finds all BL/BLX calls INSIDE the writer region -> callees (the gate/probe).
  3. For each callee, prints a short disasm snippet to identify it.

Usage: python3 tools/m1_trace_writer.py
"""
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ARM9 = "extracted/arm9.bin"
BASE = 0x02000000

WRITER_LO = 0x02082800
WRITER_HI = 0x02082a00


def main():
    data = open(ARM9, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    # Pass 1: scan whole binary for BL instructions; record target + source.
    callers = {}   # target -> [source addresses]
    callees = {}   # source (in writer region) -> target
    code = data
    addr = BASE
    while addr < BASE + len(code) - 4:
        off = addr - BASE
        w = struct.unpack_from("<I", code, off)[0] if False else int.from_bytes(code[off:off+4], "little")
        # BL: cond 101, bits 27-24 = 101 -> (w >> 24) & 0xF == 0xA or 0xB
        top = (w >> 24) & 0xF
        if top in (0xA, 0xB):  # BL or BLX
            imm24 = w & 0xFFFFFF
            if imm24 & 0x800000:
                imm24 -= 0x1000000
            target = addr + 8 + imm24 * 4
            if WRITER_LO <= target < WRITER_HI:
                callers.setdefault(target, []).append(addr)
            if WRITER_LO <= addr < WRITER_HI:
                callees.setdefault(addr, []).append(target)
        addr += 4

    print("=== Callers of writer region (0x%08x..0x%08x) ===" % (WRITER_LO, WRITER_HI))
    for t in sorted(callers):
        print(f"  target 0x{t:08x} called from: " +
              ", ".join(f"0x{s:08x}" for s in callers[t][:8]))

    print("\n=== Callees from writer region ===")
    for s in sorted(callees):
        targets = callees[s]
        # Identify each callee with a short disasm
        for t in targets:
            toff = t - BASE
            snippet = []
            if 0 <= toff < len(data) - 16:
                for i, insn in enumerate(md.disasm(data[toff:toff+24], t)):
                    if i >= 4:
                        break
                    snippet.append(f"{insn.mnemonic} {insn.op_str}")
            print(f"  0x{s:08x} -> 0x{t:08x}: {'; '.join(snippet)}")


if __name__ == "__main__":
    import struct
    main()
#!/usr/bin/env python3
"""Task C1: disassemble ARM9 startup code (entry region of arm9.bin).

Run from project root:  python3 tools/disasm_entry.py [start_off] [end_off]
Defaults: 0x800..0xb64 (entry -> BX LR before ModuleParams at 0xb64).
ARM mode, little-endian (capstone 5.x). Annotates LDR-literal pool values
with the u32 stored at the pool address. Read-only.
"""
import re
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs

LOAD = 0x02000000
start = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x800
end = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0xB64

with open("extracted/arm9.bin", "rb") as f:
    data = f.read()

md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)

count = 0
for insn in md.disasm(data[start:end], LOAD + start):
    line = "0x%08x: %-8s %s" % (insn.address, insn.mnemonic, insn.op_str)
    if insn.mnemonic == "ldr" and "[pc" in insn.op_str:
        m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", insn.op_str)
        if m:
            imm = int(m.group(1), 0)
            pool = (insn.address + 8 + imm) & ~3
            if 0 <= pool - LOAD < len(data) and pool % 4 == 0:
                v = struct.unpack_from("<I", data, pool - LOAD)[0]
                line += "   ; pool[0x%08x] = 0x%08x" % (pool, v)
    print(line)
    count += 1

print("\n(%d instructions disassembled)" % count)
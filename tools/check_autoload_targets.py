#!/usr/bin/env python3
"""Task C1: check what addresses the autoloaded blocks reference.

Run from project root:  python3 tools/check_autoload_targets.py
Block0 (file 0x11ae80..0x121d60, 0x6ee0 B) is copied to runtime 0x01ff8000.
Block1 (file 0x121d60..0x122da0, 0x1040 B) is copied to runtime 0x027e0000.
Checks:
  1. disassemble the IRQ-redirect target 0x01ff815c (= file 0x11afdc)
  2. block0 u32s inside [0x01ff8000, +0x6ee0) (self) and (0,0x8000) (ITCM)
  3. block1 u32s inside [0x027e0000, +0x4000) and [0x02000000,0x03000000)
Read-only.
"""
import struct

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs

with open("extracted/arm9.bin", "rb") as f:
    data = f.read()

B0_OFF, B0_SIZE = 0x11AE80, 0x6EE0
B1_OFF, B1_SIZE = 0x121D60, 0x1040
B0_DST = 0x01FF8000
B1_DST = 0x027E0000

print("== 1) disasm 0x01ff815c (file 0x11afdc), first insns ==")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
for insn in md.disasm(data[0x11AFDC:0x11AFDC + 96], 0x01FF815C):
    print("0x%08x: %-8s %s" % (insn.address, insn.mnemonic, insn.op_str))

print("\n== 2) block0 u32 scan (file 0x11ae80..0x121d60) ==")
self_hits, itcm_hits = 0, 0
ex_self, ex_itcm = [], []
for off in range(B0_OFF, B0_OFF + B0_SIZE - 3, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if B0_DST <= v < B0_DST + B0_SIZE:
        self_hits += 1
        if len(ex_self) < 6:
            ex_self.append((off, v))
    if 0 < v < 0x8000:
        itcm_hits += 1
        if len(ex_itcm) < 6:
            ex_itcm.append((off, v))
print("self-range [0x%08x,0x%08x): %d hits  %s"
      % (B0_DST, B0_DST + B0_SIZE, self_hits, [("0x%x" % o, "0x%08x" % v) for o, v in ex_self]))
print("ITCM-range (0,0x8000):        %d hits  %s"
      % (itcm_hits, [("0x%x" % o, "0x%08x" % v) for o, v in ex_itcm]))

print("\n== 3) block1 u32 scan (file 0x121d60..0x122da0) ==")
dtcm_hits, ram_hits = 0, 0
ex_dtcm, ex_ram = [], []
for off in range(B1_OFF, B1_OFF + B1_SIZE - 4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if B1_DST <= v < B1_DST + 0x4000:
        dtcm_hits += 1
        if len(ex_dtcm) < 6:
            ex_dtcm.append((off, v))
    if 0x02000000 <= v < 0x03000000:
        ram_hits += 1
        if len(ex_ram) < 6:
            ex_ram.append((off, v))
print("DTCM-range [0x027e0000,0x027e4000): %d hits  %s"
      % (dtcm_hits, [("0x%x" % o, "0x%08x" % v) for o, v in ex_dtcm]))
print("main-RAM [0x02000000,0x03000000):   %d hits  %s"
      % (ram_hits, [("0x%x" % o, "0x%08x" % v) for o, v in ex_ram]))
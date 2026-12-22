#!/usr/bin/env python3
"""Task H3: find which IRQ bits the game enables/disables/acks.

Scans arm9.bin for BL/BX/BLX calls to the IE/IF helper functions identified
by disassembly of the IRQ dispatcher region (0x020c05xx), and for each call
disassembles a short back-window to recover the r0 mask argument.

Helpers (runtime addr = 0x02000000 + file off):
  0x020c0508  ack:    IF = r0 (disable IME, write IF, re-enable), ret old IF
  0x020c053c  disable: IE &= ~r0
  0x020c0584  enable:  IE |= r0
  0x020c05bc  set:     IE = r0

ARM mode, little-endian (capstone). Read-only. Run from project root:
  python3 tools/scan_irq_enable.py
"""
import re
import struct

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs

LOAD = 0x02000000
HELPERS = {
    0x020c0508: "ack_IF",
    0x020c053c: "disable_IE",
    0x020c0584: "enable_IE",
    0x020c05bc: "set_IE",
}

with open("extracted/arm9.bin", "rb") as f:
    data = f.read()

md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)

# Pass 1: locate every branch whose target is a helper. Branch encodings:
#  BL  = cond 1011 imm24 ; BX/BLX reg = cond 0001 0010 imm16 0011 (BX rm)
hits = []  # (call_addr, target, kind)
for off in range(0, len(data) - 4, 4):
    w = struct.unpack_from("<I", data, off)[0]
    cond = (w >> 28) & 0xF
    if cond == 0xF:
        continue
    # BL: bits 27-24 = 1011
    if (w >> 24) & 0xF == 0xB:
        imm24 = w & 0x00FFFFFF
        if imm24 & 0x800000:
            imm24 -= 0x1000000
        target = (LOAD + off + 8) + (imm24 * 4)
        if target in HELPERS:
            hits.append((LOAD + off, target, "bl"))
    # BX rm (register): 0001 0000 1111 1111 1111 0001 Rm  -> can't resolve target statically
# (register-indirect BX cannot be resolved here; only direct BL targets)

print("Direct BL calls into IRQ helpers: %d" % len(hits))

def back_window_r0(call_addr, n=6):
    """Disassemble up to n insns before call_addr; return list of (addr, text)."""
    off = call_addr - LOAD
    start = max(0, off - n * 4)
    out = []
    for insn in md.disasm(data[start:off], LOAD + start):
        line = "%s %s" % (insn.mnemonic, insn.op_str)
        if insn.mnemonic == "ldr" and "[pc" in insn.op_str:
            m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", insn.op_str)
            if m:
                imm = int(m.group(1), 0)
                pool = (insn.address + 8 + imm) & ~3
                if 0 <= pool - LOAD < len(data) and pool % 4 == 0:
                    v = struct.unpack_from("<I", data, pool - LOAD)[0]
                    line += "  ; =0x%08x" % v
        out.append((insn.address, line))
    return out

for call_addr, target, kind in hits:
    name = HELPERS[target]
    print("\n%s  (call @ 0x%08x -> %s @ 0x%08x)" % (name, call_addr, name, target))
    for a, t in back_window_r0(call_addr, 6):
        print("    0x%08x: %s" % (a, t))
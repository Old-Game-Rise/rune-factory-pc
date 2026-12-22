#!/usr/bin/env python3
"""Task H3 (refined): for every direct BL into an IE/IF helper, recover the
r0 argument by walking backwards to the most recent r0-writing instruction.

Helpers: 0x020c0508 ack_IF, 0x020c053c disable_IE, 0x020c0584 enable_IE,
0x020c05bc set_IE. ARM mode. Read-only. Run from project root:
  python3 tools/scan_irq_enable2.py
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

hits = []
for off in range(0, len(data) - 4, 4):
    w = struct.unpack_from("<I", data, off)[0]
    if ((w >> 28) & 0xF) == 0xF:
        continue
    if (w >> 24) & 0xF == 0xB:  # BL
        imm24 = w & 0x00FFFFFF
        if imm24 & 0x800000:
            imm24 -= 0x1000000
        target = (LOAD + off + 8) + (imm24 * 4)
        if target in HELPERS:
            hits.append((LOAD + off, target))

def r0_writes_before(call_addr, limit=16):
    """Return list of (addr, text) for instructions that write r0, walking
    back from call_addr (most recent first), up to `limit` insns."""
    out = []
    addr = call_addr
    steps = 0
    seen = set()
    while steps < limit and addr - LOAD >= 0 and addr - LOAD - 4 >= 0:
        addr -= 4
        steps += 1
        if addr in seen:
            break
        seen.add(addr)
        chunk = data[addr - LOAD: addr - LOAD + 4]
        insns = list(md.disasm(chunk, addr))
        if not insns:
            continue
        ins = insns[0]
        # r0-writing forms: mov r0 / ldr r0 / adds r0 / pop {...r0...} / ldm
        txt = "%s %s" % (ins.mnemonic, ins.op_str)
        writes_r0 = False
        if ins.mnemonic in ("mov", "ldr", "adds", "add", "sub", "mvn", "orr", "and") and ins.op_str.startswith("r0,"):
            writes_r0 = True
        if ins.mnemonic in ("pop", "ldm", "ldmib", "ldmeq") and re.search(r"\{[^}]*\br0\b", ins.op_str):
            writes_r0 = True
        if writes_r0:
            if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
                m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", ins.op_str)
                if m:
                    imm = int(m.group(1), 0)
                    pool = (ins.address + 8 + imm) & ~3
                    if 0 <= pool - LOAD < len(data) and pool % 4 == 0:
                        v = struct.unpack_from("<I", data, pool - LOAD)[0]
                        txt += "  ; =0x%08x" % v
            out.append((ins.address, txt))
    return out

print("Direct BL calls into IRQ helpers: %d\n" % len(hits))
for call_addr, target in hits:
    name = HELPERS[target]
    rw = r0_writes_before(call_addr)
    arg = rw[0][1] if rw else "(r0 from caller/register)"
    print("0x%08x  %-10s  r0 <- %s" % (call_addr, name, arg))
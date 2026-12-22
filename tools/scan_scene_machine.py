#!/usr/bin/env python3
"""Task H4: scene/state machine evidence for arm9.bin.

Resolves:
1. Literal pools of the frame tick 0x02025080 and scene machine FUN_02024024
   (context globals / member offsets used by the two-phase state machines).
2. All direct BL calls into the frame tick and the scene machine (caller map).
3. STRB writes to context state bytes +0..+5 (state transitions).

ARM mode, read-only. Run from project root:
  python3 tools/scan_scene_machine.py
"""
import re
import struct

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs

LOAD = 0x02000000
FRAME_TICK = 0x02025080   # top-level state machine (+0/+1), called by main loop
SCENE_FN = 0x02024024     # 11-state scene machine (+4/+5), called by frame tick
TWIN_FN = 0x02024824      # structurally identical twin, no static caller

with open("extracted/arm9.bin", "rb") as f:
    data = f.read()

md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)


def u32(off):
    return struct.unpack_from("<I", data, off)[0]


# --- 1. literal pools ------------------------------------------------------
def dump_pool(start, end, label):
    print("== Literal pool %s 0x%08x..0x%08x ==" % (label, start, end))
    seen = set()
    for ins in md.disasm(data[start - LOAD:end - LOAD], start):
        if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
            m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", ins.op_str)
            if m:
                imm = int(m.group(1), 0)
                pool = (ins.address + 8 + imm) & ~3
                if pool in seen or not (0 <= pool - LOAD < len(data)):
                    continue
                seen.add(pool)
                v = u32(pool - LOAD)
                tag = "  <- ram" if 0x2000000 <= v < 0x2130000 else ""
                print("  insn 0x%08x -> pool 0x%08x = 0x%08x%s"
                      % (ins.address, pool, v, tag))


dump_pool(FRAME_TICK, 0x02025444, "frame tick")
dump_pool(SCENE_FN, 0x02024824, "scene machine")

# --- 2. callers ------------------------------------------------------------
def callers_of(target):
    out = []
    for off in range(0, len(data) - 4, 4):
        w = u32(off)
        if ((w >> 28) & 0xF) == 0xF:
            continue
        if ((w >> 24) & 0xF) == 0xB:  # BL
            imm24 = w & 0x00FFFFFF
            if imm24 & 0x800000:
                imm24 -= 0x1000000
            if (LOAD + off + 8) + imm24 * 4 == target:
                out.append(LOAD + off)
    return out


for name, fn in (("frame tick", FRAME_TICK), ("scene machine", SCENE_FN),
                 ("twin", TWIN_FN)):
    cs = callers_of(fn)
    print("\n== BL callers of %s %s: %d ==" % (name, hex(fn), len(cs)))
    for c in cs:
        print("  0x%08x" % c)

# --- 3. state-byte writes (+0..+5) ----------------------------------------
print("\n== STRB writes to [rN, #0..#5] (state bytes) ==")
for off in range(0, len(data) - 4, 4):
    insns = list(md.disasm(data[off:off + 4], LOAD + off))
    if not insns or insns[0].mnemonic != "strb":
        continue
    m = re.match(r"(r\d+), \[(r\d+), #([0-5])\]$", insns[0].op_str)
    if m:
        print("  0x%08x: %s %s" % (insns[0].address, insns[0].mnemonic,
                                    insns[0].op_str))
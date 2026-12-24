#!/usr/bin/env python3
"""Task J1: verify core control-flow facts against raw arm9.bin bytes.

Run from project root:  python3 tools/verify_j1_core.py
Read-only. Checks (each printed PASS/FAIL with the evidence value):
  1. address mapping anchors: boot stub prologue at file 0x800 (= ROM 0x02000800
     = REA 0x2000800); scene-machine BL at file 0x2538c decodes to ROM 0x02024024.
  2. ramp jump table at file 0x2406c: 12 ARM `B imm24` slots; slots 0/1/8 ->
     0x02024798 (shared default); others match the REA dossier dispatch table.
  3. steady dispatch table at file 0x24830: 12 ARM `B imm24` slots; slot 2 ->
     0x020250c4, slot 5 -> 0x02025060 (distinct blocks), slots 0/1 -> 0x02025324.
  4. main loop body file 0x1368..0x1378: ldr r0,[r4]; bl 0x02025080;
     ldr r0,[r4]; bl 0x020208bc; b 0x02001368.
  5. DAT_ pointer pool at file 0x24b2c..0x24b8c: key offsets resolved
     (0x12590/0x1258e ramp counters, 0x0211b3d4 context global, BSS pointers).
Expected values are hardcoded from the J1 REA session (evidence IDs in
analysis/reports/core_decompilation.md); a FAIL means the raw bytes disagree
with that session and the report must be re-checked.
"""
import struct
import sys

LOAD = 0x02000000          # arm9.bin file offset 0 == ROM/load 0x02000000
REA_DELTA = 0x800          # REA analysis address = ROM address + 0x800
data = open("extracted/arm9.bin", "rb").read()
fails = 0


def check(label, cond, detail):
    global fails
    print("%s  %s: %s" % ("PASS" if cond else "FAIL", label, detail))
    if not cond:
        fails += 1


def b_target(file_off):
    """Decode ARM B imm24 at file offset; return ROM-space target or None."""
    w = struct.unpack_from("<I", data, file_off)[0]
    if (w & 0x0FE00000) != 0x0A000000:
        return None
    imm = w & 0xFFFFFF
    if imm & 0x800000:
        imm -= 0x1000000
    return LOAD + file_off + 8 + imm * 4


# 1. anchors
w = struct.unpack_from("<I", data, 0x800)[0]
check("anchor boot stub", w == 0xE3A0C301,
      "file 0x800 = 0x%08x (expect 0xe3a0c301 'mov ip,#0x4000000')" % w)
w = struct.unpack_from("<I", data, 0x2538C)[0]
check("anchor frame-tick BL", (w & 0x0F000000) == 0x0B000000,
      "file 0x2538c = 0x%08x" % w)
imm = w & 0xFFFFFF
if imm & 0x800000:
    imm -= 0x1000000
tgt = LOAD + 0x2538C + 8 + imm * 4
check("anchor BL target", tgt == 0x02024024,
      "BL @0x0202538c -> ROM 0x%08x (REA 0x%08x)" % (tgt, tgt + REA_DELTA))

# 2. ramp jump table (ROM 0x0202406c, file 0x2406c)
ramp = [b_target(0x2406C + 4 * i) for i in range(12)]
expect_ramp = [0x02024798, 0x02024798, 0x0202409C, 0x02024180, 0x020242B8,
               0x020243F4, 0x02024100, 0x02024520, 0x02024798, 0x0202464C,
               0x02024660, 0x02024164]
check("ramp jump table", ramp == expect_ramp,
      " ".join("0x%08x" % t for t in ramp))

# 3. steady dispatch table (ROM 0x02024830, file 0x24830)
steady = [b_target(0x24830 + 4 * i) for i in range(12)]
# ROM-space targets (Ghidra listing shows REA-space = ROM + 0x800)
expect_steady = [0x02024B24, 0x02024B24, 0x02024860, 0x02024960, 0x02024A14,
                 0x02024A48, 0x020248C4, 0x02024A7C, 0x02024AB0, 0x02024AC4,
                 0x02024AF8, 0x02024928]
check("steady dispatch table", steady == expect_steady,
      " ".join("0x%08x" % t for t in steady))

# 4. main loop (file 0x1368..0x1378): 5 instructions
mw = [struct.unpack_from("<I", data, 0x1368 + 4 * i)[0] for i in range(5)]
# ldr r0,[r4]      = e5940000
# bl  #0x2025080   = eb00f6fc  (target 0x02025080)
# ldr r0,[r4]      = e5940000
# bl  #0x20208bc   = eb007cce? computed below
# b   #0x2001368   = eafffffd? computed below
def bl_target(w, at):
    imm = w & 0xFFFFFF
    if imm & 0x800000:
        imm -= 0x1000000
    return LOAD + at + 8 + imm * 4


def b_only(w, at):
    imm = w & 0xFFFFFF
    if imm & 0x800000:
        imm -= 0x1000000
    return LOAD + at + 8 + imm * 4


ok = (mw[0] == 0xE5940000 and mw[2] == 0xE5940000
      and bl_target(mw[1], 0x136C) == 0x02025080
      and bl_target(mw[3], 0x1374) == 0x020208BC
      and b_only(mw[4], 0x1378) == 0x02001368)
check("main loop body", ok,
      "words " + " ".join("0x%08x" % w for w in mw)
      + " -> bl 0x%08x, bl 0x%08x, b 0x%08x"
      % (bl_target(mw[1], 0x136C), bl_target(mw[3], 0x1374),
         b_only(mw[4], 0x1378)))

# 5. DAT_ pointer pool (file 0x24b2c..0x24b8c)
pool = {
    0x24B2C: ("DAT_0202532c", 0x00012590),
    0x24B30: ("DAT_02025330", 0x0001258E),
    0x24B34: ("DAT_02025334", 0x000012DE),
    0x24B38: ("DAT_02025338", 0x0000C51C),
    0x24B3C: ("DAT_0202533C", 0x0211B3F8),
    0x24B40: ("DAT_02025340", 0x0000E684),
    0x24B44: ("DAT_02025344", 0x0000AF38),
    0x24B48: ("DAT_02025348", 0x0210881C),
    0x24B4C: ("DAT_0202534C", 0x0211B410),
    0x24B50: ("DAT_02025350", 0x000101A4),
    0x24B54: ("DAT_02025354", 0x00011690),
    0x24B58: ("DAT_02025358", 0x0000EA94),
    0x24B5C: ("DAT_0202535C", 0x0000C32C),
    0x24B60: ("DAT_02025360", 0x000012F0),
    0x24B64: ("DAT_02025364", 0x0000118C),
    0x24B68: ("DAT_02025368", 0x000010F8),
    0x24B6C: ("DAT_0202536C", 0x00001060),
    0x24B70: ("DAT_02025370", 0x000012D4),
    0x24B74: ("DAT_02025374", 0x000011A8),
    0x24B78: ("DAT_02025378", 0x0000C394),
    0x24B7C: ("DAT_0202537C", 0x0211B3D4),
    0x24B80: ("DAT_02025380", 0x0001258A),
    0x24B84: ("DAT_02025384", 0x0211B3E0),
    0x24B88: ("DAT_02025388", 0x0211B3FC),
    0x24B8C: ("DAT_0202538C", 0x022C3940),
}
bad = []
for off, (name, expect) in pool.items():
    v = struct.unpack_from("<I", data, off)[0]
    if v != expect:
        bad.append("%s=0x%08x (expect 0x%08x)" % (name, v, expect))
check("DAT_ pointer pool", not bad,
      "all 25 match" if not bad else "; ".join(bad))

print("\n%s (%d checks failed)" % ("ALL PASS" if fails == 0 else "FAILURES",
                                    fails))
sys.exit(1 if fails else 0)
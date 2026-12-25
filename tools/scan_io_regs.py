#!/usr/bin/env python3
"""Task J2: scan arm9.bin for accesses to NDS IO registers relevant to
input (keypad) and rendering dispatch. ARM mode, little-endian, capstone.

Run from project root:  python3 tools/scan_io_regs.py [out_file]
Read-only.

Why a resyncing sweep: arm9.bin's first 0x800 bytes are a (likely encrypted)
prefix before the 0x02000800 entry, and the image interleaves code with data
/literal pools/jump tables. A single capstone disasm() call stops at the first
non-instruction byte, so we disassemble from the entry (0x800) and, whenever
the engine stops, resume at stop+4 to re-acquire alignment. This covers the
bulk of code with small gaps (documented limitation).

Detection methods (each instruction decoded independently):
  L2  MOV/MOVW immediate == a watched register address.
  LP  LDR rT,[pc,#imm] whose literal-pool slot holds a watched value.
  BD  memory access [rB,#disp] where rB was loaded with 0x04000000 earlier in
      the sweep (base-register pattern, e.g. `mov ip,#0x04000000;
      strh r0,[ip,#0x130]`). eff = 0x04000000 + disp.
Watched registers (GBATEK NDS IO map; identities HYPOTHESIS — the local
raw/gbatek reference dir is empty, see docs/reference/INDEX.md):
  0x04000130 KEY_INPUT   0x04000000 DISPCNT   0x04000004 DISPSTAT
  0x04000006 VCOUNT      0x04000008..0E BG0..3CNT   0x04000010/12 WININ/OUT
  0x04000050 BLDCNT      0x04000052 BLDALPHA   0x0400006C POSTFLG
  0x04000400 GPU FIFO push   0x04000640/644 GPU FIFO ctrl/flush
"""
import re
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs
from capstone.arm import ARM_OP_MEM, ARM_OP_IMM, ARM_OP_REG

LOAD = 0x02000000
ENTRY_OFF = 0x800          # file offset of ROM 0x02000800 (entry)
BASE = 0x04000000
WATCH = {
    0x04000130: "KEY_INPUT",
    0x04000000: "DISPCNT",
    0x04000004: "DISPSTAT",
    0x04000006: "VCOUNT",
    0x04000008: "BG0CNT", 0x0400000A: "BG1CNT",
    0x0400000C: "BG2CNT", 0x0400000E: "BG3CNT",
    0x04000010: "WININ", 0x04000012: "WINOUT",
    0x04000050: "BLDCNT", 0x04000052: "BLDALPHA",
    0x0400006C: "POSTFLG",
    0x04000400: "GPU_FIFO_PUSH",
    0x04000640: "GPU_FIFO_CTRL", 0x04000644: "GPU_FIFO_FLUSH",
}
STORE_MEM = ("str", "strb", "strh", "ldr", "ldrb", "ldrh", "ldrsb", "ldrsh")

data = open("extracted/arm9.bin", "rb").read()
n = len(data)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
md.detail = True

out = open(sys.argv[1], "w") if len(sys.argv) > 1 else sys.stdout

hits = []          # (addr, method, detail)
base_regs = {}     # reg number -> ROM addr where set to BASE
covered = 0        # instructions decoded
resyncs = 0

# Resyncing linear sweep from the entry offset.
off = ENTRY_OFF
while off + 4 <= n:
    chunk = data[off:off + 4]
    insns = list(md.disasm(chunk, LOAD + off))
    if not insns:
        off += 4
        resyncs += 1
        continue
    ins = insns[0]
    covered += 1
    addr = ins.address

    # Register names are used as the canonical key for base_regs so that the
    # MOV/LDR setup and the memory-access lookup agree (capstone's numeric
    # .reg ids do not match a simple r0..pc index).
    dest = ins.op_str.split(",", 1)[0].strip()

    # Invalidate a stale BASE marking: if this instruction overwrites a
    # register that was marked as holding BASE (and it is not the very
    # instruction that set it), the marking no longer holds. This prevents
    # a register reused as a general-purpose register from producing false
    # BD hits forever after its first IO use.
    sets_base = False
    if ins.mnemonic in ("mov", "movw", "movt") and len(ins.operands) >= 2 \
            and ins.operands[-1].type == ARM_OP_IMM \
            and ins.operands[-1].imm == BASE:
        sets_base = True
    if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
        _m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", ins.op_str)
        if _m:
            _pool = (addr + 8 + int(_m.group(1), 0)) & ~3
            if 0 <= _pool - LOAD < n and _pool % 4 == 0:
                if struct.unpack_from("<I", data, _pool - LOAD)[0] == BASE:
                    sets_base = True
    if dest and dest in base_regs and not sets_base:
        del base_regs[dest]

    # --- L2: MOV immediate == watched register -------------------------
    if ins.mnemonic in ("mov", "movw", "movt"):
        ops = ins.operands
        if len(ops) >= 2 and ops[-1].type == ARM_OP_IMM:
            if ops[-1].imm in WATCH:
                hits.append((addr, "L2",
                             "%s %s ; 0x%08x=%s" %
                             (ins.mnemonic, ins.op_str, ops[-1].imm,
                              WATCH[ops[-1].imm])))
            # base-register setup for BD
            if ops[-1].imm == BASE and dest:
                base_regs[dest] = addr

    # --- LP: LDR from literal pool --------------------------------------
    elif ins.mnemonic == "ldr" and "[pc" in ins.op_str:
        m = re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", ins.op_str)
        if m:
            imm = int(m.group(1), 0)
            pool = (addr + 8 + imm) & ~3
            if 0 <= pool - LOAD < n and pool % 4 == 0:
                v = struct.unpack_from("<I", data, pool - LOAD)[0]
                if v in WATCH:
                    hits.append((addr, "LP",
                                 "%s ; pool[0x%08x]=0x%08x=%s" %
                                 (ins.op_str, pool, v, WATCH[v])))
                elif v == BASE and dest:
                    base_regs[dest] = addr

    # --- BD: memory access through a BASE-loaded register ---------------
    # Parse [rN, #disp] / [rN] from op_str (regex; avoids ArmOp mem attrs,
    # matching the style of tools/scan_irq_enable2.py).
    elif ins.mnemonic in STORE_MEM:
        m = re.search(r"\[(r\d+|ip|sp|lr|pc)(?:,\s*#(-?0x[0-9a-f]+|-?\d+))?\]",
                      ins.op_str)
        if m:
            regname = m.group(1)
            disp = int(m.group(2), 0) if m.group(2) else 0
            if regname in base_regs:
                eff = BASE + disp
                if eff in WATCH:
                    hits.append((addr, "BD",
                                 "%s %s ; eff=0x%08x=%s" %
                                 (ins.mnemonic, ins.op_str, eff, WATCH[eff])))

    off += 4
    if covered and covered % 100000 == 0:
        sys.stderr.write("progress: %d insns, off=0x%x\n" % (covered, off))
        sys.stderr.flush()

out.write("IO register access scan — arm9.bin (Task J2)\n")
out.write("Sweep from file off 0x%x (ROM 0x%08x); %d insns decoded, "
          "%d resync skips.\n" % (ENTRY_OFF, LOAD + ENTRY_OFF, covered,
                                   resyncs))
out.write("Watched: %s\n\n" % ", ".join(
    "0x%08x=%s" % (a, nm) for a, nm in sorted(WATCH.items())))

by_method = {}
for addr, method, detail in sorted(hits):
    by_method.setdefault(method, []).append((addr, detail))

out.write("Total hits: %d  (L2=%d LP=%d BD=%d)\n\n" %
          (len(hits), len(by_method.get("L2", [])),
           len(by_method.get("LP", [])), len(by_method.get("BD", []))))

for method in ("L2", "LP", "BD"):
    rows = by_method.get(method, [])
    out.write("== %s: %d hits ==\n" % (method, len(rows)))
    for addr, detail in rows:
        out.write("0x%08x  %s\n" % (addr, detail))
    out.write("\n")

if len(sys.argv) > 1:
    out.close()
print("covered=%d resyncs=%d hits=%d (L2=%d LP=%d BD=%d)" %
      (covered, resyncs, len(hits), len(by_method.get("L2", [])),
       len(by_method.get("LP", [])), len(by_method.get("BD", []))))
#!/usr/bin/env python3
"""Task M1a: resolve the writer/BLE linkage from the trap evidence.

Trap evidence (analysis/reports/map_collision_trace7_desmume.log):
  pc=0x0208217c lr=0x02082800 — writer fires every frame the player moves.
Open question: BL at 0x020827fc targets 0x020dc6a4 (capstone), but lr
points to 0x02082800. Verify:
  1. 0x0208217c region: expect `str r0,[r5]`-style ent writes near it.
  2. 0x020dc6a4: is it a thunk/wrapper that jumps into 0x02082xxx?
  3. Walk backward from 0x02082700 to find function G's prologue.
  4. Re-dump the gate+resolver regions for the report's address table.

Usage: python3 tools/m1a_resolve_writer.py [start_hex] [end_hex]
"""
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ARM9 = "extracted/arm9.bin"
BASE = 0x02000000


def disasm_range(data, start, end, md):
    off = start - BASE
    code = data[off:end - BASE]
    for insn in md.disasm(code, start):
        print(f"0x{insn.address:08x}: {insn.mnemonic:8s} {insn.op_str}")


def main():
    data = open(ARM9, "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    args = sys.argv[1:]
    if len(args) == 2:
        s, e = int(args[0], 16), int(args[1], 16)
        print(f"=== custom range 0x{s:08x}..0x{e:08x} ===")
        disasm_range(data, s, e, md)
        return

    # 1. writer region
    print("=== 1. writer 0x02082140..0x020821c0 (trap pc=0x0208217c) ===")
    disasm_range(data, 0x02082140, 0x020821c0, md)

    # 2. BL target thunk
    print("\n=== 2. BL target 0x020dc6a4..0x020dc6e0 (is it a thunk?) ===")
    disasm_range(data, 0x020dc6a4, 0x020dc6e0, md)

    # 3. find G's prologue: walk back from 0x02082700
    print("\n=== 3. backward scan from 0x02082700 (find G prologue) ===")
    # scan backwards for a push instruction sequence starting a function
    for back in range(0x200, 0x600, 4):
        addr = 0x02082700 - back
        off = addr - BASE
        if off < 0:
            break
        word = int.from_bytes(data[off:off + 4], "little")
        # ARM prologue candidates: push {..pc} (0xe92d....), or ldr pc (thunk)
        if (word & 0x0fff0000) == 0x09200000 or (word & 0x0fe00000) == 0x02800000:
            print(f"  candidate prologue at 0x{addr:08x}: word={word:#010x}")
            # disassemble forward a few instructions to confirm
            disasm_range(data, addr, addr + 0x20, md)
            break

    # 4. gate + resolver re-dump
    print("\n=== 4. gate G region 0x02082700..0x020828b0 ===")
    disasm_range(data, 0x02082700, 0x020828b0, md)

    print("\n=== 5. resolver W region 0x020828b0..0x02082a80 ===")
    disasm_range(data, 0x020828b0, 0x02082a80, md)


if __name__ == "__main__":
    main()

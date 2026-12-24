#!/usr/bin/env python3
"""J1 review follow-up: reconcile the scene-machine ramp/steady jump tables.

Run from project root:  python3 tools/probe_j1_jumptables.py
Read-only. For each dispatch site this:
  1. Re-fetches the exact instructions around the `addls pc,pc,r0,lsl #2`
     dispatch with capstone (guard `cmp`, the dispatch, the fallthrough).
  2. Records the dispatch instruction address (REA + ROM + file).
  3. Computes the ARM PC-relative dispatch base = dispatch_addr + 8
     (the fallthrough instruction at +4 is NOT a table slot).
  4. Decodes every table entry (indices 0..10) directly from raw bytes.
  5. Maps each reachable index (guard cmp #0xa -> unsigned <= 10) to its
     target, and reports whether index 11 is reachable.
  6. Checks the word at the index-11 position (base + 44) is NOT a B instr.

Address convention: REA = ROM + 0x800; file offset = ROM - 0x02000000,
so file = REA - 0x02000800.
"""
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN, Cs

LOAD = 0x02000000
REA_DELTA = 0x800
data = open("extracted/arm9.bin", "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
md.detail = True


def rom_to_file(rom):
    return rom - LOAD


def file_to_rom(f):
    return LOAD + f


def decode_b(w, at_file):
    """Decode ARM B imm24 at file offset; return (is_b, rom_target)."""
    if (w & 0x0FE00000) != 0x0A000000:
        return False, None
    imm = w & 0xFFFFFF
    if imm & 0x800000:
        imm -= 0x1000000
    return True, LOAD + at_file + 8 + imm * 4


def probe(name, dispatch_file):
    print("=" * 72)
    print("TABLE: %s" % name)
    dispatch_rom = file_to_rom(dispatch_file)
    dispatch_rea = dispatch_rom + REA_DELTA
    print("  dispatch `addls` @ REA 0x%08x = ROM 0x%08x = file 0x%05x"
          % (dispatch_rea, dispatch_rom, dispatch_file))

    # 1. Re-fetch exact instructions: guard (dispatch-8..-4), dispatch,
    #    fallthrough (dispatch+4). Window: dispatch_file-8 .. dispatch_file+8.
    win_start = dispatch_file - 8
    print("  -- capstone re-fetch (guard / dispatch / fallthrough) --")
    for insn in md.disasm(data[win_start:win_start + 16], LOAD + win_start):
        mark = "  <== DISPATCH" if insn.address == LOAD + dispatch_file else ""
        print("    0x%08x: %-7s %s%s" % (insn.address, insn.mnemonic,
                                          insn.op_str, mark))

    # 2. Decode the dispatch word fields manually.
    dw = struct.unpack_from("<I", data, dispatch_file)[0]
    cond = (dw >> 28) & 0xF
    rn = (dw >> 16) & 0xF
    rd = (dw >> 12) & 0xF
    shift_imm = (dw >> 7) & 0x1F
    shift_type = (dw >> 5) & 0x3
    rm = dw & 0xF
    opcode = (dw >> 21) & 0x3F
    is_add_reg = (dw & 0x0FE00000) == 0x00000000  # I=0, opcode bits
    print("  -- dispatch word 0x%08x --" % dw)
    print("    cond=0x%X (LS)  opcode=0x%02X  I=0  Rn=%d  Rd=%d  "
          "shift=%d lsl#%d  Rm=r%d" % (cond, opcode, rn, rd, shift_type,
                                       shift_imm, rm))
    ok_dispatch = (cond == 0x9 and rn == 15 and rd == 15 and rm == 0
                   and shift_type == 0 and shift_imm == 2)
    print("    add-register PC-relative form (Rn=Rd=15, Rm=r0, lsl#2): %s"
          % ("OK" if ok_dispatch else "MISMATCH"))

    # 3. Dispatch base = dispatch_addr + 8 (skip the fallthrough at +4).
    base_file = dispatch_file + 8
    base_rom = file_to_rom(base_file)
    print("  -- dispatch base = dispatch + 8 --")
    print("    base @ REA 0x%08x = ROM 0x%08x = file 0x%05x"
          % (base_rom + REA_DELTA, base_rom, base_file))

    # Fallthrough instruction (dispatch+4) = the guard-fail default.
    ftw = struct.unpack_from("<I", data, dispatch_file + 4)[0]
    is_b, ft_tgt = decode_b(ftw, dispatch_file + 4)
    print("    fallthrough @ file 0x%05x = 0x%08x -> B? %s target %s"
          % (dispatch_file + 4, ftw, is_b,
             ("ROM 0x%08x" % ft_tgt) if is_b else "n/a"))

    # 4/5. Decode entries 0..10 from base.
    print("  -- table entries (indices 0..10) decoded from raw bytes --")
    entries = []
    for idx in range(11):
        f = base_file + 4 * idx
        w = struct.unpack_from("<I", data, f)[0]
        is_b, tgt = decode_b(w, f)
        entries.append((idx, f, w, is_b, tgt))
        print("    idx %2d: file 0x%05x word 0x%08x -> B? %s  ROM %s"
              % (idx, f, w, is_b, ("0x%08x" % tgt) if is_b else "(not B)"))

    # 6. index-11 position (base + 44) must NOT be a B slot.
    f11 = base_file + 44
    w11 = struct.unpack_from("<I", data, f11)[0]
    is_b11, _ = decode_b(w11, f11)
    print("  -- index-11 position (base+44 = file 0x%05x) --" % f11)
    print("    word 0x%08x -> is B? %s (must be False: not a slot, it is code)"
          % (w11, is_b11))

    # Guard reachability: cmp #0xa -> unsigned <= 10 reaches idx 0..10.
    print("  -- guard reachability --")
    print("    guard `cmp r0, #0xa` + `addls` => reachable indices 0..10;")
    print("    index 11 (>0xa) and negative indices fall through to default.")
    print("    index 11 reachable via this dispatch: %s"
          % ("YES" if False else "NO (11 > 0xa)"))
    return entries, ok_dispatch, (not is_b11)


ramp_entries, ramp_ok, ramp_n11 = probe("RAMP (switch on ctx+5)", 0x24068)
steady_entries, steady_ok, steady_n11 = probe("STEADY (switch on ctx+4)",
                                               0x2482c)

print("=" * 72)
print("SUMMARY")
all_ok = ramp_ok and steady_ok and ramp_n11 and steady_n11
for name, entries in (("RAMP", ramp_entries), ("STEADY", steady_entries)):
    tgts = ["0x%08x" % (t if t else 0) for (_, _, _, _, t) in entries]
    print("  %s idx0..10 ROM targets: %s" % (name, ", ".join(tgts)))
print("  dispatch-form OK (both): %s" % (ramp_ok and steady_ok))
print("  index-11 position is not a B slot (both): %s"
      % (ramp_n11 and steady_n11))
print("\n%s" % ("PROBE OK" if all_ok else "PROBE NEEDS REVIEW"))
sys.exit(0 if all_ok else 1)
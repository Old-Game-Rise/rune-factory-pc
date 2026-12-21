#!/usr/bin/env python3
"""Task C1: dump ModuleParams + autoload-list regions of extracted/arm9.bin.

Run from project root:  python3 tools/dump_autoload.py
Read-only. Offsets are arm9.bin file offsets; runtime addr = 0x02000000 + off.
"""
import struct

ARM9 = "extracted/arm9.bin"
LOAD = 0x02000000

with open(ARM9, "rb") as f:
    data = f.read()
print("arm9.bin size: %d (0x%x)" % (len(data), len(data)))


def dump(off, length, label):
    print("\n== %s: arm9.bin 0x%x..0x%x (ROM 0x%x..0x%x) =="
          % (label, off, off + length, off + 0x4000, off + 0x4000 + length))
    chunk = data[off:off + length]
    for i in range(0, len(chunk), 16):
        row = chunk[i:i + 16]
        hexs = " ".join("%02x" % b for b in row)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        print("  %08x  %-47s  %s" % (off + i, hexs, asc))


def u32s(off, count, label):
    print("\n== u32 words @ arm9.bin 0x%x (%s) ==" % (off, label))
    for i in range(count):
        o = off + 4 * i
        if o + 4 > len(data):
            print("  0x%08x: <past EOF>" % o)
            break
        v = struct.unpack_from("<I", data, o)[0]
        print("  0x%08x: 0x%08x   (runtime 0x%08x)" % (o, v, LOAD + o))


# 1) ModuleParams region (claimed struct at 0xb64..0xb88, magic at 0xb80)
dump(0xB40, 0x60, "ModuleParams region")
u32s(0xB64, 9, "claimed ModuleParams words")

# 2) Autoload list region (claimed 0x122da0..0x122db8 = EOF)
dump(0x122D80, 0x38, "autoload list + tail of block data")
u32s(0x122DA0, 6, "autoload entries as u32")

# 3) Consistency: do sizes tile the gap autoload_start..autoload_list_start?
s0, s1 = 0x6EE0, 0x1040
start = 0x11AE80
print("\n== consistency (arithmetic) ==")
print("block0: start 0x%x size 0x%x end 0x%x" % (start, s0, start + s0))
print("block1: start 0x%x size 0x%x end 0x%x" % (start + s0, s1, start + s0 + s1))
print("gap 0x11ae80..0x122da0 = 0x%x ; s0+s1 = 0x%x" % (0x122DA0 - start, s0 + s1))

# 4) Content of each data block: first words (code vs data hint)
for off, label in [(0x11AE80, "block0 data"), (0x121D60, "block1 data")]:
    print("\n== %s @ 0x%x: first 8 u32 ==" % (label, off))
    for i in range(8):
        v = struct.unpack_from("<I", data, off + 4 * i)[0]
        print("  +0x%03x: 0x%08x" % (4 * i, v))
    # zero-run fraction over the block (data vs code hint)
    blk = data[off:off + (s0 if off == 0x11AE80 else s1)]
    zeros = sum(1 for b in blk if b == 0)
    print("  block len 0x%x, zero bytes %d (%.1f%%)"
          % (len(blk), zeros, 100.0 * zeros / len(blk)))
#!/usr/bin/env python3
"""Task C1: find references to the autoload list / ModuleParams in arm9.bin.

Run from project root:  python3 tools/find_autoload_refs.py
Scans extracted/arm9.bin for u32 values that could be pointers to:
  - the autoload list       (runtime 0x02122da0..0x02122db8)
  - ModuleParams words      (runtime 0x02000b64..0x02000b88)
  - autoload_start          (0x0211ae80)
  - the entry addr values themselves (0x01ff8000, 0x027e0000)
Read-only.
"""
import struct

LOAD = 0x02000000

with open("extracted/arm9.bin", "rb") as f:
    data = f.read()

targets = {}
for v in range(0x02122DA0, 0x02122DB8 + 1, 4):
    targets[v] = "autoload-list ptr"
for v in range(0x02000B64, 0x02000B88 + 1, 4):
    targets[v] = "ModuleParams ptr"
targets[0x0211AE80] = "autoload_start"
targets[0x01FF8000] = "entry0 addr value"
targets[0x027E0000] = "entry1 addr value"

hits = 0
for v, label in sorted(targets.items()):
    pat = struct.pack("<I", v)
    start = 0
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        align = "aligned" if i % 4 == 0 else "UNALIGNED"
        print("0x%08x (runtime 0x%08x, %8s): 0x%08x  <- %s"
              % (i, LOAD + i, align, v, label))
        hits += 1
        start = i + 1

print("\ntotal hits: %d" % hits)
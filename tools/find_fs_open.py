"""Task I6a: find candidate FS file-open functions by scanning for FAT/FNT
card-address constants.

The NitroFS FAT lives at ROM offset 0x1ef800 (cart address 0x081ef800) and the
FNT at 0x1dba00 (0x081dba00). A file-open routine must reference one of these
(directly as an immediate/literal, or via a computed card base). This script
scans arm9.bin and overlay_0.bin for the LE u32 encodings of these constants
and maps file offsets to load addresses.

Read-only. Run from project root:
    python3 tools/find_fs_open.py
"""
import struct
from pathlib import Path

# (ROM offset of binary, load address, name)
BINARIES = [
    (0x4000, 0x02000000, "arm9.bin"),
    (0x127000, 0x022D0000, "overlay_0.bin"),
]

CONSTS = {
    0x081EF800: "FAT card addr (0x08000000+0x1ef800)",
    0x1EF800: "FAT ROM offset",
    0x081DBA00: "FNT card addr (0x08000000+0x1dba00)",
    0x1DBA00: "FNT ROM offset",
    0x0000A368: "FAT size (0xa368)",
    0x00013DEE: "FNT size (0x13dee)",
    0x08000000: "card base",
}

# Scan for contiguous tables of card-range u32 pointers (0x08000000..0x08200000),
# which would indicate a precomputed file-address table (FAT copy or resource table).
def find_card_tables(data, load_addr):
    import array
    n = len(data) // 4
    words = array.array("I")
    words.frombytes(data[: n * 4])  # host is x86 (LE), matches ROM byte order
    runs = []
    run_start = None
    run_len = 0
    for i, w in enumerate(words):
        if 0x08000000 <= w < 0x08200000:
            if run_start is None:
                run_start = i
            run_len += 1
        else:
            if run_len >= 64:
                runs.append((run_start, run_len))
            run_start = None
            run_len = 0
    if run_len >= 64:
        runs.append((run_start, run_len))
    for start, length in runs:
        print(f"  card-ptr table: {length} consecutive u32 in card range, "
              f"file off {start * 4:#x} -> addr {load_addr + start * 4:#x}")
        # print first 8 entries
        for j in range(min(8, length)):
            print(f"    [{start + j}] = {words[start + j]:#010x}")

for rom_off, load_addr, name in BINARIES:
    path = Path("extracted/overlays") / name if name.startswith("overlay") else Path("extracted") / name
    data = path.read_bytes()
    print(f"== {name} ({len(data):,} bytes, ROM {rom_off:#x}, load {load_addr:#x}) ==")
    for val, label in CONSTS.items():
        pat = struct.pack("<I", val)
        hits = []
        pos = data.find(pat)
        while pos != -1:
            hits.append(pos)
            pos = data.find(pat, pos + 1)
        for h in hits:
            print(f"  {val:#010x} ({label}): file off {h:#x} -> addr {load_addr + h:#x}")
        if not hits:
            print(f"  {val:#010x} {label}: no hits")
    find_card_tables(data, load_addr)
    print()
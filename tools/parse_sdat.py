#!/usr/bin/env python3
"""Parse the SDAT archive structure (Task L8).

Reads extracted/fs/res/sound_data.sdat per GBATEK "SDAT" spec and prints
block layout, SYMB name lists, INFO list counts, FAT file table, and STRM
info entries. Read-only; no extraction.

Usage: python3 tools/parse_sdat.py [path/to/sound_data.sdat]
"""
import struct
import sys

SDAT = sys.argv[1] if len(sys.argv) > 1 else "extracted/fs/res/sound_data.sdat"

data = open(SDAT, "rb").read()
assert data[:4] == b"SDAT", "not an SDAT file"
bo, ver, total, hsize, nblocks = struct.unpack_from("<HHIII", data, 4)
assert bo == 0xFEFF, f"unexpected byte order {bo:#x}"
sym_off, sym_sz, info_off, info_sz, fat_off, fat_sz, file_off, file_sz = \
    struct.unpack_from("<IIIIIIII", data, 0x10)
print(f"version={ver:#x} total={total} (file {len(data)}) hdr={hsize:#x} blocks={nblocks}")
print(f"SYMB {sym_off:#x}+{sym_sz}  INFO {info_off:#x}+{info_sz}  "
      f"FAT {fat_off:#x}+{fat_sz}  FILE {file_off:#x}+{file_sz}")

# --- SYMB block ---
assert data[sym_off:sym_off+4] == b"SYMB"
n_symb_lists = struct.unpack_from("<I", data, sym_off + 4)[0]
lists = {}
names = ["SSEQ", "SSAR", "BANK", "SWAR", "Player", "Group", "Player2", "STRM"]
for i, nm in enumerate(names):
    off = struct.unpack_from("<I", data, sym_off + 8 + i * 4)[0]
    lists[nm] = sym_off + off
    print(f"SYMB list {nm:8s} -> {sym_off+off:#x}" if off else f"SYMB list {nm:8s} -> absent")

def symb_list(name):
    off = lists[name]
    if not off:
        return []
    n = struct.unpack_from("<I", data, off)[0]
    out = []
    for i in range(n):
        no = struct.unpack_from("<I", data, off + 4 + i * 4)[0]
        s = data[sym_off + no:data.index(b"\0", sym_off + no)]
        out.append(s.decode("ascii", "replace"))
    return out

for nm in names:
    if lists[nm]:
        items = symb_list(nm)
        print(f"{nm}: {len(items)} items: {items[:12]}{'...' if len(items) > 12 else ''}")

# --- INFO block ---
assert data[info_off:info_off+4] == b"INFO"
print(f"\nINFO block at {info_off:#x}, size {info_sz}")
info_lists = {}
for i, nm in enumerate(names):
    off = struct.unpack_from("<I", data, info_off + 8 + i * 4)[0]
    info_lists[nm] = info_off + off
    if off:
        n = struct.unpack_from("<I", data, info_off + off)[0]
        print(f"INFO list {nm:8s} -> {info_off+off:#x}  ({n} entries)")

# STRM info entries
if info_lists["STRM"]:
    o = info_lists["STRM"]
    n = struct.unpack_from("<I", data, o)[0]
    print(f"\nSTRM info entries: {n}")
    for i in range(min(n, 8)):
        rec = struct.unpack_from("<I", data, o + 4 + i * 4)[0]
        # STRM info entry: u16 fileID, u16 unknown, u8 vol, u8 pri, u8 ply, 5 reserved
        fid, unk, vol, pri, ply = struct.unpack_from("<HBHBB", data, rec)
        print(f"  [{i}] rec={rec:#x} FAT fileID={fid} vol={vol} pri={pri} ply={ply}")

# --- FAT block ---
assert data[fat_off:fat_off+4] == b"FAT "
nfiles = struct.unpack_from("<I", data, fat_off + 8)[0]
print(f"\nFAT: {nfiles} files")
# sample first/last entries
for i in [0, 1, nfiles // 2, nfiles - 1]:
    off, size, zero = struct.unpack_from("<III", data, fat_off + 12 + i * 12)
    print(f"  FAT[{i}] offset={off:#x} size={size}")
# find files whose offsets look like streams (large)
entries = []
for i in range(nfiles):
    off, size, zero = struct.unpack_from("<III", data, fat_off + 12 + i * 12)
    entries.append((size, off, i))
big = sorted(entries, reverse=True)[:8]
print("largest FAT entries (size, offset, idx):", [(f"{s}", hex(o), i) for s, o, i in big])
# how many entries have nonzero offset (i.e. point into FILE block)
nonzero = [e for e in entries if e[1] != 0]
print(f"FAT entries with nonzero offset: {len(nonzero)} / {nfiles}")
# STRM fileIDs -> FAT entries
if info_lists["STRM"]:
    o = info_lists["STRM"]
    n = struct.unpack_from("<I", data, o)[0]
    print(f"\nSTRM files via FAT (first 8 of {n}):")
    for i in range(min(n, 8)):
        fid = struct.unpack_from("<H", data, o + 4 + i * 4)[0]
        e = entries[fid]
        print(f"  [{i}] fileID={fid} size={e[0]} offset={e[1]:#x}")
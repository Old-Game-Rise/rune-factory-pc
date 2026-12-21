"""Task C4 (step 1): parse the NitroROM FNT + FAT from the Rune Factory ROM.

Layout source: docs/reference/notes/nitrofs-fnt-fat.md (GBATEK NitroROM/NARC).
Read-only; prints validation info. Run from project root:
    python3 tools/parse_nitrofs.py
"""
import struct
from pathlib import Path

ROM = Path("roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds")

FNT_OFF_FIELD = 0x40   # header field: FNT offset
FNT_SIZE_FIELD = 0x44  # header field: FNT size
FAT_OFF_FIELD = 0x48
FAT_SIZE_FIELD = 0x4C

data = ROM.read_bytes()

fnt_off, fnt_size = struct.unpack_from("<II", data, FNT_OFF_FIELD)
fat_off, fat_size = struct.unpack_from("<II", data, FAT_OFF_FIELD)
print(f"FNT @ {fnt_off:#x} size {fnt_size} ({fnt_size:#x})")
print(f"FAT @ {fat_off:#x} size {fat_size} ({fat_size:#x})")
assert fnt_off + fnt_size <= len(data), "FNT out of ROM range"
assert fat_off + fat_size <= len(data), "FAT out of ROM range"

# --- FAT ---
n_ids = fat_size // 8
assert fat_size % 8 == 0, "FAT size not multiple of 8"
fat = {}
for i in range(n_ids):
    start, end = struct.unpack_from("<II", data, fat_off + i * 8)
    if start or end:
        fat[i] = (start, end)
print(f"FAT entries: {n_ids} ids scanned, {len(fat)} used (max id {max(fat)})")
bad = [(i, s, e) for i, (s, e) in fat.items() if e < s or s < 0x8000 or e > len(data)]
print(f"FAT entries failing sanity (end<start, start<0x8000, end>romlen): {len(bad)}")
for i, s, e in bad[:5]:
    print(f"  id {i}: {s:#x}..{e:#x}")
total_fat_bytes = sum(e - s for s, e in fat.values())
print(f"Total bytes referenced by FAT: {total_fat_bytes:,}")

# --- FNT main table ---
# GBATEK says main table entries are 6 bytes, but this ROM uses 8-byte entries
# (verified 2026-12-21: entry 0 has sub_off/first_file/total_dirs in 8 bytes).
num_dirs = struct.unpack_from("<H", data, fnt_off + 0x06)[0]
main_size = num_dirs * 8
print(f"Root dir count: {num_dirs} -> main table {main_size} bytes")
assert fnt_off + main_size <= fnt_off + fnt_size

dirs = {}  # dir_id -> dict(offset, first_file_id, parent)
for i in range(num_dirs):
    off = fnt_off + i * 8
    sub_off, first_file = struct.unpack_from("<IH", data, off)
    if i == 0:
        parent = None
    else:
        parent = struct.unpack_from("<H", data, off + 6)[0]
    dirs[0xF000 + i] = {"sub_off": sub_off, "first_file_id": first_file, "parent": parent}

# --- FNT sub-tables (recursive walk) ---
files = []      # (file_id, name, dir_id)
sub_entries = []  # (dir_id, name, sub_dir_id)

def walk(dir_id, depth, seen):
    if dir_id in seen:
        print(f"  [warn] cycle at dir {dir_id:#x}; stopping branch")
        return
    seen.add(dir_id)
    d = dirs[dir_id]
    pos = fnt_off + d["sub_off"]
    end_guard = fnt_off + fnt_size
    file_id = d["first_file_id"]
    while pos < end_guard:
        typ_len = data[pos]
        if typ_len == 0x00:
            break
        elif typ_len & 0x80:
            length = typ_len & 0x7F
            name = data[pos + 1:pos + 1 + length].decode("ascii", errors="replace")
            sub_dir_id = struct.unpack_from("<H", data, pos + 1 + length)[0]
            sub_entries.append((dir_id, name, sub_dir_id))
            pos += 1 + length + 2
            walk(sub_dir_id, depth + 1, seen)
        elif 0x01 <= typ_len <= 0x7F:
            length = typ_len
            name = data[pos + 1:pos + 1 + length].decode("ascii", errors="replace")
            files.append((file_id, name, dir_id))
            file_id += 1
            pos += 1 + length
        else:
            print(f"  [warn] unexpected type byte {typ_len:#x} at {pos:#x}")
            break
    seen.discard(dir_id)

walk(0xF000, 0, set())

print(f"\nDirectories walked: {len(sub_entries) + 1} (root + {len(sub_entries)} sub-dirs)")
print(f"Files found in FNT: {len(files)}")

# name charset check
bad_names = [(fid, n) for fid, n, d in files if not all(0x20 <= ord(c) <= 0x7E for c in n)]
print(f"Files with names outside 0x20..0x7E: {len(bad_names)}")
for fid, n in bad_names[:5]:
    print(f"  id {fid}: {n!r}")

# FNT file ids vs FAT ids
fnt_ids = {fid for fid, n, d in files}
fat_ids = set(fat)
print(f"\nFNT file ids: {len(fnt_ids)} (min {min(fnt_ids) if fnt_ids else '-'}, max {max(fnt_ids) if fnt_ids else '-'})")
print(f"FAT ids used: {len(fat_ids)} (min {min(fat_ids)}, max {max(fat_ids)})")
missing_fat = fnt_ids - fat_ids
extra_fat = fat_ids - fnt_ids
print(f"FNT ids with no FAT entry: {len(missing_fat)} {sorted(missing_fat)[:10]}")
print(f"FAT ids not in FNT: {len(extra_fat)} {sorted(extra_fat)[:10]}")

# FAT range sizes vs plausibility: print first 10 files with FAT info
print("\nFirst 15 files (id, dir, name, FAT start..end, size):")
dir_names = {0xF000: "/"}
for did, name, sid in sub_entries:
    dir_names[sid] = name
for fid, name, did in files[:15]:
    if fid in fat:
        s, e = fat[fid]
        print(f"  {fid:5d}  {dir_names.get(did, '?'):12s} {name:28s} {s:#010x}..{e:#010x}  {e - s:,}")
    else:
        print(f"  {fid:5d}  {dir_names.get(did, '?'):12s} {name:28s} (no FAT entry)")

# last few
print("\nLast 5 files:")
for fid, name, did in files[-5:]:
    if fid in fat:
        s, e = fat[fid]
        print(f"  {fid:5d}  {dir_names.get(did, '?'):12s} {name:28s} {s:#010x}..{e:#010x}  {e - s:,}")

# directory tree summary
print("\nDirectory tree (sub-dirs):")
for did, name, sid in sub_entries:
    parent = dirs[did]["parent"]
    pname = dir_names.get(parent, "?") if parent else "(root)"
    print(f"  {name}  (parent {pname}, id {sid:#x})")
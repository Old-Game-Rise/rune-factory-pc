"""Task C4 (step 2): extract NitroROM filesystem files to extracted/fs/.

Parses FNT + FAT from ROM, creates directory tree, extracts each file.
Read-only w.r.t. roms/; creates new files only in extracted/fs/.

Run from project root: python3 tools/extract_fs.py
"""
import hashlib
import json
import struct
from pathlib import Path

ROM = Path("roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds")
OUT = Path("extracted/fs")

FNT_OFF_FIELD = 0x40
FNT_SIZE_FIELD = 0x44
FAT_OFF_FIELD = 0x48
FAT_SIZE_FIELD = 0x4C

EXPECTED_ROM_SHA256 = "5593da44b5843f24790ec1dcbf6d15ba530e5c6b99d78735885ccbd270468ec6"

if not ROM.is_file():
    raise SystemExit(f"ROM not found: {ROM}")

data = ROM.read_bytes()
rom_sha = hashlib.sha256(data).hexdigest()
if rom_sha != EXPECTED_ROM_SHA256:
    raise SystemExit(f"ROM sha256 mismatch: expected {EXPECTED_ROM_SHA256}, got {rom_sha}")

fnt_off, fnt_size = struct.unpack_from("<II", data, FNT_OFF_FIELD)
fat_off, fat_size = struct.unpack_from("<II", data, FAT_OFF_FIELD)

print(f"FNT @ {fnt_off:#x} size {fnt_size}")
print(f"FAT @ {fat_off:#x} size {fat_size}")

# --- Parse FAT ---
n_ids = fat_size // 8
assert fat_size % 8 == 0
fat = {}
for i in range(n_ids):
    start, end = struct.unpack_from("<II", data, fat_off + i * 8)
    if start or end:
        fat[i] = (start, end)
print(f"FAT: {len(fat)} used entries (ids {min(fat)}..{max(fat)})")

# --- Parse FNT main table (8-byte entries, verified 2026-12-21) ---
num_dirs = struct.unpack_from("<H", data, fnt_off + 0x06)[0]
dirs = {}
for i in range(num_dirs):
    off = fnt_off + i * 8
    sub_off, first_file = struct.unpack_from("<IH", data, off)
    parent = None if i == 0 else struct.unpack_from("<H", data, off + 6)[0]
    dirs[0xF000 + i] = {"sub_off": sub_off, "first_file_id": first_file, "parent": parent}

# --- Walk FNT sub-tables ---
files = []  # (file_id, name, dir_id)
sub_entries = []  # (dir_id, name, sub_dir_id)

def walk(dir_id, seen):
    if dir_id in seen:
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
            walk(sub_dir_id, seen)
        elif 0x01 <= typ_len <= 0x7F:
            length = typ_len
            name = data[pos + 1:pos + 1 + length].decode("ascii", errors="replace")
            files.append((file_id, name, dir_id))
            file_id += 1
            pos += 1 + length
        else:
            break
    seen.discard(dir_id)

walk(0xF000, set())
print(f"FNT: {len(files)} files, {len(sub_entries)} sub-dirs")

# --- Build directory map ---
dir_names = {0xF000: ""}  # root = empty string
for did, name, sid in sub_entries:
    dir_names[sid] = name

# --- Extract files ---
OUT.mkdir(parents=True, exist_ok=True)

manifest = {
    "rom": str(ROM),
    "rom_sha256": rom_sha,
    "fnt_offset": hex(fnt_off),
    "fnt_size": fnt_size,
    "fat_offset": hex(fat_off),
    "fat_size": fat_size,
    "directories": [],
    "files": [],
}

# Record directories
for did in sorted(dirs):
    if did == 0xF000:
        continue
    d = dirs[did]
    manifest["directories"].append({
        "dir_id": hex(did),
        "name": dir_names.get(did, "?"),
        "parent": hex(d["parent"]) if d["parent"] else None,
        "sub_table_offset": hex(fnt_off + d["sub_off"]),
    })

# Extract each file
extracted_count = 0
total_bytes = 0
for fid, name, did in files:
    if fid not in fat:
        print(f"  [warn] file id {fid} ({name}) has no FAT entry; skipping")
        continue
    fat_start, fat_end = fat[fid]
    size = fat_end - fat_start
    if size <= 0:
        print(f"  [warn] file id {fid} ({name}) has invalid FAT range; skipping")
        continue
    
    blob = data[fat_start:fat_start + size]
    if len(blob) != size:
        raise SystemExit(f"Short read for file id {fid} ({name})")
    
    # Build path: extracted/fs/<dirname>/<filename>
    dirname = dir_names.get(did, "")
    if dirname:
        dest_dir = OUT / dirname
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / name
    else:
        dest = OUT / name
    
    dest.write_bytes(blob)
    sha = hashlib.sha256(blob).hexdigest()
    
    manifest["files"].append({
        "file_id": fid,
        "name": name,
        "directory": dirname if dirname else "/",
        "rom_offset": hex(fat_start),
        "size": size,
        "sha256": sha,
    })
    
    extracted_count += 1
    total_bytes += size
    
    if extracted_count % 500 == 0:
        print(f"  Extracted {extracted_count} files...")

manifest_path = OUT / "manifest.json"
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

print(f"\nExtraction complete:")
print(f"  Files: {extracted_count}")
print(f"  Total bytes: {total_bytes:,}")
print(f"  Manifest: {manifest_path}")
print("Task C4 complete.")
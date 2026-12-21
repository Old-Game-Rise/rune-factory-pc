"""Task C3: extract individual ARM9 overlay binaries from the ROM.

Sources (verified 2026-12-20, see docs/STATE.md and
analysis/reports/overlay_table.md):
  - ARM9 overlay table (OVT) @ ROM 0x126e00, size 0x40: 2 entries of
    8 u32 (id, ram_address, ram_size, bss_size, static_init_start,
    static_init_end, file_id, reserved) -- GBATEK OVT layout.
  - FAT @ ROM 0x1ef800: u32 (start, end) pairs per file id (GBATEK FAT).

Output: extracted/overlays/overlay_<id>.bin + extracted/overlays/manifest.json
Read-only w.r.t. roms/ and extracted/arm9.bin, arm7.bin,
binary_manifest.json (only creates new files).

Run from project root: python3 tools/extract_overlays.py
"""
import hashlib
import json
import struct
from pathlib import Path

ROM = Path("roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds")
OUT = Path("extracted/overlays")

EXPECTED_ROM_SHA256 = "5593da44b5843f24790ec1dcbf6d15ba530e5c6b99d78735885ccbd270468ec6"

OVT_OFFSET = 0x126E00
OVT_SIZE = 0x40
FAT_OFFSET = 0x1EF800
ARM9_LOAD = 0x02000000

if not ROM.is_file():
    raise SystemExit(f"ROM not found: {ROM}")

data = ROM.read_bytes()
rom_sha = hashlib.sha256(data).hexdigest()
if rom_sha != EXPECTED_ROM_SHA256:
    raise SystemExit(
        f"ROM sha256 mismatch: expected {EXPECTED_ROM_SHA256}, got {rom_sha}"
    )

# --- Parse OVT ---
if len(data) < OVT_OFFSET + OVT_SIZE:
    raise SystemExit("ROM too small for overlay table")
num_entries = OVT_SIZE // 32
if OVT_SIZE % 32 != 0:
    raise SystemExit(f"OVT size {OVT_SIZE:#x} not a multiple of 32")

entries = []
for i in range(num_entries):
    (ov_id, ram_addr, ram_size, bss_size,
     init_start, init_end, file_id, reserved) = struct.unpack_from(
        "<8I", data, OVT_OFFSET + i * 32)
    entries.append({
        "id": ov_id,
        "ram_address": ram_addr,
        "ram_size": ram_size,
        "bss_size": bss_size,
        "static_init_start": init_start,
        "static_init_end": init_end,
        "file_id": file_id,
        "reserved": reserved,
    })

# --- Parse FAT ---
# FAT size unknown from the header; parse conservatively until end-of-ROM or
# a zero start, and stop on a self-inconsistent pair. We only consume the
# entries referenced by the OVT, so scan generously and validate.
fat_pairs = {}
pos = FAT_OFFSET
fat_end = min(FAT_OFFSET + 0x2000, len(data))  # generous window; validated below
while pos + 8 <= fat_end:
    start, end = struct.unpack_from("<II", data, pos)
    if start == 0:
        break
    if end < start:
        print(f"  [warn] invalid FAT pair at {pos:#x}: start={start:#x} end={end:#x}; stopping")
        break
    fat_pairs[len(fat_pairs)] = (start, end)
    pos += 8

# --- Cross-check and extract ---
OUT.mkdir(parents=True, exist_ok=True)

manifest = {
    "rom": str(ROM),
    "rom_sha256": rom_sha,
    "ovt_offset": hex(OVT_OFFSET),
    "ovt_size": hex(OVT_SIZE),
    "fat_offset": hex(FAT_OFFSET),
    "overlays": [],
}

for e in entries:
    fid = e["file_id"]
    if fid not in fat_pairs:
        raise SystemExit(f"OVT file_id {fid} not present in FAT")
    fat_start, fat_end_addr = fat_pairs[fid]
    fat_size = fat_end_addr - fat_start
    ram_size = e["ram_size"]

    if fat_size != ram_size:
        raise SystemExit(
            f"Overlay id {e['id']}: FAT size {fat_size:#x} != OVT ram_size {ram_size:#x}"
        )
    if fat_start >= len(data):
        raise SystemExit(f"Overlay id {e['id']}: FAT start {fat_start:#x} out of range")

    blob = data[fat_start:fat_start + fat_size]
    if len(blob) != fat_size:
        raise SystemExit(f"Overlay id {e['id']}: short read")

    name = f"overlay_{fid}.bin"
    dest = OUT / name
    dest.write_bytes(blob)
    sha = hashlib.sha256(blob).hexdigest()

    record = {
        "overlay_id": e["id"],
        "file": name,
        "rom_offset": hex(fat_start),
        "rom_size": fat_size,
        "sha256": sha,
        "ram_address": hex(e["ram_address"]),
        "ram_size": hex(ram_size),
        "bss_size": hex(e["bss_size"]),
        "static_init_start": hex(e["static_init_start"]),
        "static_init_end": hex(e["static_init_end"]),
    }
    manifest["overlays"].append(record)

    print(f"Overlay id={e['id']} file_id={fid}:")
    print(f"  ROM   {fat_start:#010x}..{fat_end_addr:#010x} ({fat_size:,} bytes)")
    print(f"  RAM   {e['ram_address']:#010x} +{ram_size:#x} (bss +{e['bss_size']:#x})")
    print(f"  init  {e['static_init_start']:#010x}..{e['static_init_end']:#010x}")
    print(f"  SHA-256 {sha}")
    print(f"  -> {dest}")

manifest_path = OUT / "manifest.json"
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
print(f"\nManifest: {manifest_path}")
print("Task C3 complete.")
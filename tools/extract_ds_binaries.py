import hashlib
import json
import struct
from pathlib import Path

ROM = Path("roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds")
OUT = Path("extracted")

EXPECTED_SHA256 = "5593da44b5843f24790ec1dcbf6d15ba530e5c6b99d78735885ccbd270468ec6"

def sha256(data):
    return hashlib.sha256(data).hexdigest()

if not ROM.is_file():
    raise SystemExit(f"ROM not found: {ROM}")

data = ROM.read_bytes()

if len(data) < 0x160:
    raise SystemExit("File is too small to contain a valid Nintendo DS header.")

rom_hash = sha256(data)

if rom_hash != EXPECTED_SHA256:
    raise SystemExit(
        "ROM SHA-256 does not match the expected file.\n"
        f"Expected: {EXPECTED_SHA256}\n"
        f"Actual:   {rom_hash}\n"
        "No files were extracted."
    )

title = data[0:12].decode("ascii", errors="replace").rstrip("\0")
game_code = data[0x0C:0x10].decode("ascii", errors="replace")
maker_code = data[0x10:0x12].decode("ascii", errors="replace")
unit_code = data[0x12]
version = data[0x1E]

def read_binary_header(offset):
    return struct.unpack_from("<4I", data, offset)

arm9_offset, arm9_entry, arm9_load, arm9_size = read_binary_header(0x20)
arm7_offset, arm7_entry, arm7_load, arm7_size = read_binary_header(0x30)

binaries = {
    "arm9.bin": (arm9_offset, arm9_entry, arm9_load, arm9_size),
    "arm7.bin": (arm7_offset, arm7_entry, arm7_load, arm7_size),
}

for name, (offset, entry, load, size) in binaries.items():
    if size == 0 or offset + size > len(data):
        raise SystemExit(f"Invalid {name} range: offset={offset:#x}, size={size:#x}")

OUT.mkdir(parents=True, exist_ok=True)

manifest = {
    "rom": str(ROM),
    "rom_size": len(data),
    "rom_sha256": rom_hash,
    "title": title,
    "game_code": game_code,
    "maker_code": maker_code,
    "unit_code": unit_code,
    "version": version,
    "binaries": {}
}

for name, (offset, entry, load, size) in binaries.items():
    binary = data[offset:offset + size]
    destination = OUT / name
    destination.write_bytes(binary)

    manifest["binaries"][name] = {
        "rom_offset": hex(offset),
        "entry_address": hex(entry),
        "load_address": hex(load),
        "size_bytes": size,
        "sha256": sha256(binary)
    }

    print(f"\n{name}")
    print(f"  ROM offset:  {offset:#010x}")
    print(f"  Entry:       {entry:#010x}")
    print(f"  Load:        {load:#010x}")
    print(f"  Size:        {size:,} bytes")
    print(f"  SHA-256:     {sha256(binary)}")

manifest_path = OUT / "binary_manifest.json"
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

print("\nROM")
print(f"  Title:       {title}")
print(f"  Game code:   {game_code}")
print(f"  Maker code:  {maker_code}")
print(f"  Revision:    {version}")
print(f"  Size:        {len(data):,} bytes")
print(f"  SHA-256:     {rom_hash}")

print(f"\nExtraction complete. Manifest: {manifest_path}")

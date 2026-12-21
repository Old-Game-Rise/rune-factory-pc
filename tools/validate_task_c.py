"""Validate all Task C findings (C1-C4) against the ROM and extracted files.

Re-reads the ROM independently and checks every recorded claim:
  C1: autoload list layout + sequential source consumption arithmetic
  C2: OVT entries + FAT cross-check (ram_size == FAT range size)
  C3: overlay_0.bin / overlay_1.bin bytes + hashes vs ROM regions
  C4: every file in extracted/fs/manifest.json vs ROM bytes (sha256 + size)

Read-only. Run from project root: python3 tools/validate_task_c.py
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROM = Path("roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds")
EXPECTED_ROM_SHA256 = "5593da44b5843f24790ec1dcbf6d15ba530e5c6b99d78735885ccbd270468ec6"

failures = []
checks = 0

def check(name, cond, detail=""):
    global checks
    checks += 1
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}  {detail}")
        failures.append(name)

data = ROM.read_bytes()
rom_sha = hashlib.sha256(data).hexdigest()
print(f"ROM sha256: {rom_sha}")
check("ROM sha256 matches recorded value", rom_sha == EXPECTED_ROM_SHA256)

# ---------- C1: autoload ----------
print("\n[C1] autoload list / ModuleParams")
# ModuleParams struct @ arm9.bin 0xb64 (ROM 0x4b64), 9 u32
mp_rom = 0x4000 + 0xb64
words = struct.unpack_from("<9I", data, mp_rom)
(autoload_list_start, autoload_list_end, autoload_start,
 static_bss_start, static_bss_end, compressed_static_end,
 sdk_version, nitro_be, nitro_le) = words
check("ModuleParams magic words", (nitro_be, nitro_le) == (0xdec00621, 0x2106c0de),
      f"got {nitro_be:#x}/{nitro_le:#x}")
check("autoload_list_start == 0x02122da0", autoload_list_start == 0x02122da0,
      f"got {autoload_list_start:#x}")
check("autoload_list_end == 0x02122db8 (arm9.bin EOF)", autoload_list_end == 0x02122db8,
      f"got {autoload_list_end:#x}")
check("autoload_start == 0x0211ae80", autoload_start == 0x0211ae80,
      f"got {autoload_start:#x}")
check("compressed_static_end == 0 (arm9 not compressed)", compressed_static_end == 0,
      f"got {compressed_static_end:#x}")

# Autoload list: 2 entries of (dest, size, bss).
# NOTE: the list lives in arm9.bin's file image, so its ROM offset is
# arm9 load (0x4000) + file offset 0x122da0 = 0x126da0.
# (Reading raw ROM 0x122da0 instead gives ARM code bytes, not the list.)
al_rom = 0x4000 + 0x122da0
al = struct.unpack_from("<6I", data, al_rom)
b0_dest, b0_size, b0_bss, b1_dest, b1_size, b1_bss = al
check("block0 dest == 0x01ff8000", b0_dest == 0x01ff8000, f"got {b0_dest:#x}")
check("block0 size == 0x6ee0", b0_size == 0x6ee0, f"got {b0_size:#x}")
check("block0 bss == 0", b0_bss == 0, f"got {b0_bss:#x}")
check("block1 dest == 0x027e0000", b1_dest == 0x027e0000, f"got {b1_dest:#x}")
check("block1 size == 0x1040", b1_size == 0x1040, f"got {b1_size:#x}")
check("block1 bss == 0x20", b1_bss == 0x20, f"got {b1_bss:#x}")
# Sequential consumption: autoload_start + b0_size + b1_size == list start
check("sequential source consumption arithmetic",
      autoload_start + b0_size + b1_size == autoload_list_start,
      f"{autoload_start:#x}+{b0_size:#x}+{b1_size:#x} = {autoload_start + b0_size + b1_size:#x} != {autoload_list_start:#x}")
# block0 file range 0x11ae80..0x121d60, block1 0x121d60..0x122da0
check("block0 file end == block1 file start",
      0x11ae80 + b0_size == 0x121d60, f"got {0x11ae80 + b0_size:#x}")
# IRQ handler: runtime 0x01ff815c -> file 0x11ae80 + (0x01ff815c - 0x01ff8000) = 0x11afdc
irq_file = 0x11ae80 + (0x01ff815c - 0x01ff8000)
check("IRQ handler file offset 0x11afdc is inside block0",
      0x11ae80 <= irq_file < 0x11ae80 + b0_size, f"got {irq_file:#x}")
# DTCM IRQ slot: 0x027e0000 + 0x3FFC = 0x027e3ffc
check("DTCM IRQ slot arithmetic", 0x027e0000 + 0x3ffc == 0x027e3ffc)

# ---------- C2: OVT + FAT ----------
print("\n[C2] overlay table + FAT")
ovt_off, ovt_size = struct.unpack_from("<II", data, 0x50)
fat_off, fat_size = struct.unpack_from("<II", data, 0x48)
check("OVT offset/size", (ovt_off, ovt_size) == (0x126e00, 0x40),
      f"got {ovt_off:#x}/{ovt_size:#x}")
check("FAT offset/size", (fat_off, fat_size) == (0x1ef800, 0xa368),
      f"got {fat_off:#x}/{fat_size:#x}")
# ARM7 OVT absent
arm7_ovt_off, arm7_ovt_size = struct.unpack_from("<II", data, 0x58)
check("ARM7 overlay table absent", (arm7_ovt_off, arm7_ovt_size) == (0, 0))

ovt = []
for i in range(ovt_size // 32):
    e = struct.unpack_from("<8I", data, ovt_off + i * 32)
    ovt.append(e)
check("OVT has 2 entries", len(ovt) == 2, f"got {len(ovt)}")
for i, e in enumerate(ovt):
    (oid, ram_addr, ram_size, bss_size, init_s, init_e, fid, res) = e
    fs, fe = struct.unpack_from("<II", data, fat_off + fid * 8)
    check(f"OVT[{i}] id == {i}", oid == i, f"got {oid}")
    check(f"OVT[{i}] reserved == 0", res == 0, f"got {res:#x}")
    check(f"OVT[{i}] ram_size == FAT[{fid}] range size",
          ram_size == fe - fs, f"ram_size={ram_size:#x} fat={fe - fs:#x}")
    check(f"OVT[{i}] FAT range valid (>=0x8000, <=romlen)",
          fs >= 0x8000 and fe <= len(data) and fe >= fs)

# ---------- C3: overlay binaries ----------
print("\n[C3] extracted overlay binaries")
for i, e in enumerate(ovt):
    (oid, ram_addr, ram_size, bss_size, init_s, init_e, fid, res) = e
    fs, fe = struct.unpack_from("<II", data, fat_off + fid * 8)
    p = Path(f"extracted/overlays/overlay_{fid}.bin")
    check(f"overlay_{fid}.bin exists", p.is_file())
    if p.is_file():
        blob = p.read_bytes()
        check(f"overlay_{fid}.bin size == FAT range", len(blob) == fe - fs,
              f"file={len(blob)} fat={fe - fs}")
        check(f"overlay_{fid}.bin sha256 == ROM region",
              hashlib.sha256(blob).hexdigest() == hashlib.sha256(data[fs:fe]).hexdigest())

# ---------- C4: filesystem ----------
print("\n[C4] extracted filesystem")
mf = json.loads(Path("extracted/fs/manifest.json").read_text())
check("manifest rom sha matches", mf["rom_sha256"] == rom_sha)
check("manifest file count == 5227", len(mf["files"]) == 5227, f"got {len(mf['files'])}")
check("manifest dir count == 3", len(mf["directories"]) == 3, f"got {len(mf['directories'])}")

bad = 0
total_bytes = 0
for f in mf["files"]:
    p = Path("extracted/fs") / f["directory"] / f["name"] if f["directory"] != "/" else Path("extracted/fs") / f["name"]
    if not p.is_file():
        bad += 1
        print(f"    missing: {p}")
        continue
    blob = p.read_bytes()
    if len(blob) != f["size"]:
        bad += 1
        print(f"    size mismatch: {p} ({len(blob)} vs {f['size']})")
        continue
    if hashlib.sha256(blob).hexdigest() != f["sha256"]:
        bad += 1
        print(f"    hash mismatch: {p}")
        continue
    # cross-check against ROM via FAT
    fid = f["file_id"]
    fs, fe = struct.unpack_from("<II", data, fat_off + fid * 8)
    if fe - fs != f["size"] or hashlib.sha256(data[fs:fe]).hexdigest() != f["sha256"]:
        bad += 1
        print(f"    ROM mismatch: id {fid} {f['name']}")
        continue
    total_bytes += f["size"]

check("all 5227 files present, sizes+hashes match ROM", bad == 0, f"{bad} bad")
check("total extracted bytes == 109,272,715", total_bytes == 109272715, f"got {total_bytes:,}")

# FAT ids 0/1 must NOT be in fs manifest (they are overlays)
fs_ids = {f["file_id"] for f in mf["files"]}
check("FAT ids 0/1 not in fs manifest", 0 not in fs_ids and 1 not in fs_ids)

print(f"\n{'=' * 50}")
print(f"Checks run: {checks}, failures: {len(failures)}")
if failures:
    print("FAILED:", failures)
    sys.exit(1)
print("ALL TASK C CHECKS PASSED")
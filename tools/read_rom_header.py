#!/usr/bin/env python3
"""Read NDS ROM header fields and gather decompression evidence for arm9.bin.

Read-only: prints evidence, writes nothing. Run from the project root:

    python3 tools/read_rom_header.py

Header field offsets read here (project convention, user-specified 2026-12-19):
    0x40/0x44  FNT offset / size
    0x48/0x4C  FAT offset / size
    0x50/0x54  ARM9 overlay table offset / size
    0x58/0x5C  ARM7 overlay table offset / size

Also re-reads the ARM9/ARM7 module headers at 0x20/0x30 (as used by
tools/extract_ds_binaries.py) and probes the regions those offsets point to.

Decompression check (user-specified 2026-12-19, replaces the earlier
name-substring search which was invalid — struct field names are not stored
as text): scan extracted/arm9.bin for the 8-byte ModuleParams tail magic
    21 06 C0 DE  DE C0 06 21
and read the 9-word (36-byte) ModuleParams struct that ENDS at the magic.
Field labels follow the NitroSDK ModuleParams order (user-specified
2026-12-20); individual values remain HYPOTHESIS until cross-checked.

Also parses (user-specified 2026-12-20):
  [7] the autoload list at arm9.bin offsets 0x122da0..0x122db8 (2 entries of
      3 u32: address, size, bss_size), with sequential file-offset assignment
      starting at 0x11ae80;
  [8] the ARM9 overlay table (2 entries of 8 u32: id, ram_address, ram_size,
      bss_size, static_init_start, static_init_end, file_id, reserved —
      GBATEK OVT layout) cross-checked against FAT entries by file_id.
"""
import hashlib
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROM = ROOT / "roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds"
ARM9 = ROOT / "extracted/arm9.bin"
ARM7 = ROOT / "extracted/arm7.bin"

# User-specified header field map (offset-field, size-field).
FIELD_MAP = [
    ("FNT", 0x40, 0x44),
    ("FAT", 0x48, 0x4C),
    ("ARM9 overlay table", 0x50, 0x54),
    ("ARM7 overlay table", 0x58, 0x5C),
]


def u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


def strings(data: bytes, base: int, min_len: int = 4) -> list[str]:
    """Printable ASCII runs >= min_len within data[base:base+span]."""
    out = []
    run = bytearray()
    for i, b in enumerate(data):
        if 32 <= b < 127:
            run.append(b)
        else:
            if len(run) >= min_len:
                out.append((base + i - len(run), run.decode("ascii")))
            run = bytearray()
    if len(run) >= min_len:
        out.append((base + i - len(run), run.decode("ascii")))
    return out


def hexdump(data: bytes, base: int, span: int) -> str:
    lines = []
    for off in range(0, span, 16):
        chunk = data[off:off + 16]
        hexpart = " ".join(f"{b:02x}" for b in chunk)
        ascpart = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"  {base + off:08x}  {hexpart:<47}  |{ascpart}|")
    return "\n".join(lines)


def main() -> None:
    data = ROM.read_bytes()
    arm9 = ARM9.read_bytes()
    arm7 = ARM7.read_bytes()
    print(f"ROM : {ROM.name}")
    print(f"size: {len(data):,} bytes")
    print(f"sha256(ROM)      = {hashlib.sha256(data).hexdigest()}")
    print(f"arm9.bin: {len(arm9):,} bytes, sha256={hashlib.sha256(arm9).hexdigest()}")
    print(f"arm7.bin: {len(arm7):,} bytes, sha256={hashlib.sha256(arm7).hexdigest()}")

    # [1] Full header region dump for reference.
    print("\n[1] Header region 0x0000-0x017F (hexdump)")
    print(hexdump(data, 0, 0x180))

    # [2] Header fields: known metadata + module headers + user-specified pairs.
    print("\n[2] Header fields (little-endian u32 unless noted)")
    print(f"  title      @0x00: {data[0:12]!r}")
    print(f"  game code  @0x0C: {data[0x0C:0x10]!r}")
    print(f"  maker      @0x10: {data[0x10:0x12]!r}")
    print(f"  unit code  @0x12: {data[0x12]:#04x}")
    print(f"  version    @0x1E: {data[0x1E]:#04x}")
    for label, off_off, blob in [("ARM9", 0x20, arm9), ("ARM7", 0x30, arm7)]:
        o, e, l, s = struct.unpack_from("<4I", data, off_off)
        print(f"  {label} module header @{off_off:#04x}: offset={o:#x} entry={e:#x} "
              f"load={l:#x} size={s:,}")
        # Faithfulness: extracted file must be a byte-exact copy of that ROM region.
        slice_hash = hashlib.sha256(data[o:o + s]).hexdigest()
        file_hash = hashlib.sha256(blob).hexdigest()
        print(f"    sha256(ROM[{o:#x}:+{s:,}]) = {slice_hash}")
        print(f"    sha256(extracted {label.lower()}.bin) = {file_hash}")
        print(f"    faithful extraction: {slice_hash == file_hash}")
        end = o + s
        print(f"    ROM region span: {o:#x}..{end:#x} (end inclusive {end - 1:#x})")

    print("\n  User-specified header pairs:")
    for name, off_f, size_f in FIELD_MAP:
        o = u32(data, off_f)
        s = u32(data, size_f)
        ok = "in-range" if (s != 0 and o + s <= len(data)) else "OUT OF RANGE / zero size"
        print(f"  {name:<20} offset @{off_f:#04x} = {o:#010x}   size @{size_f:#04x} = {s:#010x} ({s:,})  [{ok}]")

    # [3] Probe each region the pairs point to.
    print("\n[3] Region probes (first 48 bytes + strings)")
    for name, off_f, size_f in FIELD_MAP:
        o = u32(data, off_f)
        s = u32(data, size_f)
        if s == 0 or o + s > len(data):
            print(f"  {name}: skipped (invalid range)")
            continue
        print(f"  --- {name} @ {o:#x} .. {o + s:#x} ---")
        print(hexdump(data[o:o + 48], o, 48))
        found = strings(data[o:o + 256], o)
        if found:
            print("  strings (first 256 bytes):")
            for a, t in found[:8]:
                print(f"    {a:#010x}: {t!r}")
        else:
            print("  strings (first 256 bytes): none")

    # [4] The 0x1db9c0 claim: is it FNT or overlay data?
    print("\n[4] Region around 0x1db9c0 (the 'overlay data' claim)")
    print(hexdump(data[0x1db9c0:0x1db9c0 + 64], 0x1db9c0, 64))
    fnt_o = u32(data, 0x40)
    fnt_s = u32(data, 0x44)
    if fnt_s and fnt_o <= 0x1db9c0 < fnt_o + fnt_s:
        print(f"  => 0x1db9c0 IS inside the FNT range ({fnt_o:#x}..{fnt_o + fnt_s:#x})")
    else:
        print(f"  => 0x1db9c0 is NOT inside the FNT range ({fnt_o:#x}..{fnt_o + fnt_s:#x})")
    print("  strings near 0x1db9c0:")
    for a, t in strings(data[0x1db9c0:0x1db9c0 + 512], 0x1db9c0):
        print(f"    {a:#010x}: {t!r}")

    # [5] Decompression evidence for arm9.bin.
    print("\n[5] arm9.bin decompression evidence")
    hdr_o, hdr_e, hdr_l, hdr_s = struct.unpack_from("<4I", data, 0x20)
    print(f"  header ARM9: offset={hdr_o:#x} size={hdr_s:,} entry={hdr_e:#x} load={hdr_l:#x}")
    print(f"  arm9.bin size: {len(arm9):,}  (header says {hdr_s:,})")
    # Faithfulness: ROM slice vs extracted file.
    slice_hash = hashlib.sha256(data[hdr_o:hdr_o + hdr_s]).hexdigest()
    print(f"  sha256(ROM[0x{hdr_o:x}:+size]) = {slice_hash}")
    print(f"  sha256(arm9.bin)              = {hashlib.sha256(arm9).hexdigest()}")
    print(f"  faithful extraction: {slice_hash == hashlib.sha256(arm9).hexdigest()}")
    # Vector table check: ARM vectors are typically branch instructions (0xEA......).
    print("  first 32 bytes of arm9.bin:")
    print(hexdump(arm9, 0, 32))
    words = struct.unpack_from("<8I", arm9, 0)
    branch_like = sum(1 for w in words if (w >> 24) == 0xEA)
    print(f"  vector-table words with 0xEA (branch) high byte: {branch_like}/8")
    # Entry point inside the binary.
    entry_off = hdr_e - hdr_l  # 0x2000800 - 0x02000000 = 0x800
    print(f"  entry point {hdr_e:#x} -> binary offset {entry_off:#x}")
    print(f"  word @0x{entry_off:x}: {struct.unpack_from('<I', arm9, entry_off)[0]:#010x}")
    # Decompression check: ModuleParams tail magic + 9-word struct (user-specified).
    print("  ModuleParams magic scan (21 06 C0 DE DE C0 06 21):")
    magic = bytes.fromhex("2106c0dedec00621")
    idx = 0
    while True:
        i = arm9.find(magic, idx)
        if i < 0:
            break
        print(f"    magic @ arm9.bin offset {i:#x} (ROM offset {hdr_o + i:#x})")
        idx = i + 1
    # Parse the struct instance: 9 words ending at the magic; skip hits that are
    # not a plausible struct (e.g. address tables that merely contain the magic).
    load = hdr_l
    parsed = False
    idx = 0
    while True:
        i = arm9.find(magic, idx)
        if i < 0:
            break
        idx = i + 1
        start = i + 8 - 36
        if start < 0:
            continue
        words = struct.unpack_from("<9I", arm9, start)
        w7, w8 = words[7], words[8]
        if w7 != 0xDEC00621 or w8 != 0x2106C0DE:
            print(f"    @ {i:#x}: magic bytes present but struct tail words differ "
                  f"({w7:#010x}, {w8:#010x}) — not the ModuleParams instance")
            continue
        # Plausibility: words 0/1 must look like runtime addresses near the
        # module's own load region (0x02000000..0x02400000 for ARM9).
        if not (0x02000000 <= words[0] <= 0x02400000 and 0x02000000 <= words[1] <= 0x02400000):
            print(f"    @ {i:#x}: tail words match but words[0..1] are not plausible "
                  f"ARM9 runtime addresses ({words[0]:#010x}, {words[1]:#010x}) — skipped")
            continue
        parsed = True
        print(f"    ModuleParams struct @ arm9.bin {start:#x}..{i + 8:#x} "
              f"(ROM {hdr_o + start:#x}..{hdr_o + i + 8:#x}), 9 words:")
        # NitroSDK ModuleParams order (user-specified 2026-12-20); values are
        # HYPOTHESIS labels until cross-checked against runtime evidence.
        names = [
            "autoload_list_start",
            "autoload_list_end",
            "autoload_start",
            "static_bss_start",
            "static_bss_end",
            "compressed_static_end",
            "sdk_version",
            "nitro_code_be",
            "nitro_code_le",
        ]
        for k, (w, nm) in enumerate(zip(words, names)):
            extra = ""
            if k < 7 and 0x02000000 <= w <= 0x02400000:
                extra = f"  -> file offset {w - load:#x}"
                if w - load > len(arm9):
                    extra += " (OUT OF FILE — runtime/other-segment address)"
            print(f"      [{k}] {nm:<44} = {w:#010x} ({w:,}){extra}")
        print("    bytes following the struct (SDK identifier strings):")
        tail = arm9[i + 8:i + 8 + 160]
        for a, t in strings(tail, i + 8):
            print(f"      {a:#010x}: {t!r}")
        break
    if not parsed:
        print("    ERROR: no plausible ModuleParams struct found")

    # [6] Deeper probes: entry-region code, vector-table runs, byte diversity, name search.
    print("\n[6] Deeper arm9.bin / ROM probes")
    print("  arm9.bin first 0x80 bytes:")
    print(hexdump(arm9, 0, 0x80))
    print("  arm9.bin around entry (0x800..0x840):")
    print(hexdump(arm9[0x800:0x840], 0x800, 0x40))

    # Longest run of consecutive 0xEA-high-byte words (ARM branch) in first 0x4000 bytes.
    best_len = best_off = 0
    cur_len = 0
    cur_off = 0
    limit = min(0x4000, len(arm9)) - 3
    for off in range(0, limit, 4):
        w = struct.unpack_from("<I", arm9, off)[0]
        if (w >> 24) == 0xEA:
            if cur_len == 0:
                cur_off = off
            cur_len += 1
            if cur_len > best_len:
                best_len, best_off = cur_len, cur_off
        else:
            cur_len = 0
    print(f"  longest run of 0xEA (branch) words in first 0x4000 bytes: {best_len} at {best_off:#x}")

    # Byte diversity: compressed/random data has high diversity; sparse headers do not.
    def diversity(blob: bytes) -> int:
        return len(set(blob))
    print(f"  distinct byte values: first 0x800 = {diversity(arm9[:0x800])}, "
          f"0x800..0x1000 = {diversity(arm9[0x800:0x1000])}, whole file = {diversity(arm9)}")

    # [7] Autoload list (user-specified 2026-12-20): entries of 3 u32
    # (address, size, bss_size) at arm9.bin offsets 0x122da0..0x122db8.
    # These offsets equal the ModuleParams words autoload_list_start/end minus
    # the ARM9 load address (0x02000000). Blocks are laid out sequentially in
    # the file starting at 0x11ae80 (= autoload_start - load); assign and print
    # each block's file offset and check it against the address-derived one.
    print("\n[7] Autoload list @ arm9.bin 0x122da0..0x122db8")
    list_off = 0x122DA0
    list_end = 0x122DB8
    seq_off = 0x11AE80  # expected first block file offset (autoload_start - load)
    n_entries = (list_end - list_off) // 12
    print(f"  range: {list_off:#x}..{list_end:#x} -> {n_entries} entries of 12 bytes")
    for n in range(n_entries):
        off = list_off + n * 12
        addr, size, bss = struct.unpack_from("<3I", arm9, off)
        derived = addr - hdr_l
        print(f"  entry {n} @{off:#x}: address={addr:#010x} size={size:#x} ({size:,}) "
              f"bss_size={bss:#x} ({bss:,})")
        print(f"    file offset (address - load {hdr_l:#x}) = {derived:#x}; "
              f"sequential assignment from {seq_off:#x} = {seq_off:#x}; "
              f"match={derived == seq_off}")
        seq_off += size

    # [8] ARM9 overlay table (GBATEK OVT layout): 8 u32 per entry — id,
    # ram_address, ram_size, bss_size, static_init_start, static_init_end,
    # file_id, reserved. Cross-check ram_size against the FAT entry (start/end
    # u32 pair indexed by file_id) for the same file id.
    print("\n[8] ARM9 overlay table @ ROM 0x126e00 (size 0x40) + FAT cross-check")
    ovt_o = u32(data, 0x50)
    ovt_s = u32(data, 0x54)
    fat_o = u32(data, 0x48)
    fat_s = u32(data, 0x4C)
    print(f"  OVT offset={ovt_o:#x} size={ovt_s:#x}; FAT offset={fat_o:#x} size={fat_s:#x}")
    if ovt_s and ovt_s % 32 == 0:
        n_ov = ovt_s // 32
    else:
        n_ov = 0
        print(f"  WARNING: OVT size {ovt_s:#x} is not a multiple of 32 — entry count unknown")
    for n in range(n_ov):
        off = ovt_o + n * 32
        fid, ram, ram_size, bss, ini_s, ini_e, file_id, reserved = struct.unpack_from("<8I", data, off)
        print(f"  entry {n} @{off:#x}: id={fid} ram_address={ram:#010x} ram_size={ram_size:#x} "
              f"({ram_size:,}) bss_size={bss:#x} ({bss:,}) init={ini_s:#x}..{ini_e:#x} "
              f"file_id={file_id} reserved={reserved:#x}")
        fat_ent = fat_o + file_id * 8
        if fat_ent + 8 <= fat_o + fat_s:
            f_start, f_end = struct.unpack_from("<2I", data, fat_ent)
            f_size = f_end - f_start
            print(f"    FAT[{file_id}] @{fat_ent:#x}: start={f_start:#x} end={f_end:#x} "
                  f"size={f_size:#x} ({f_size:,})  sizes match: {f_size == ram_size}")
        else:
            print(f"    FAT[{file_id}]: entry @{fat_ent:#x} outside FAT range — cannot cross-check")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

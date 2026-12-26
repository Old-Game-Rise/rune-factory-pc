#!/usr/bin/env python3
"""Task J5: probe extracted FS assets for header/structure verification.

Reads the first files of each standard Nintendo format found in extracted/fs/
and prints raw header dumps + key fields, to be checked against the GBATEK
2D/3D video format specs before writing converters.

Run from repo root:
    python3 tools/probe_j5_formats.py
"""
import os
import struct
import collections

ROOT = "extracted/fs"

FORMATS = {
    "NCGR": b"RGCN",   # 5247434e
    "NCLR": b"RLCN",   # 524c434e
    "NSCR": b"RCSN",   # 5243534e
    "NANR": b"RNAN",   # 524e414e
    "NCER": b"RECN",   # 5245434e
    "NSBMD": b"MDL0",  # 424d4430
    "NSBCA": b"BCA0",  # 42434130
    "NSBMA": b"BMA0",  # 424d4130
    "NSBTP": b"BTP0",  # 42545030
    "NSBVA": b"BVA0",  # 42564130
    "NSBTA": b"BTA0",  # 42544130
    "NFTR": b"NFTR",   # 5254464e
    "SDAT": b"SDAT",   # 53444154
    "VX":   b"SDXV",   # 56584453 (VXDS reversed?)
}


def hexdump(data, offset=0, length=64):
    out = []
    for i in range(0, min(length, len(data)), 16):
        chunk = data[i:i + 16]
        hexpart = " ".join(f"{b:02x}" for b in chunk)
        ascpart = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        out.append(f"  {offset + i:08x}  {hexpart:<47}  {ascpart}")
    return "\n".join(out)


def parse_common_header(data):
    """Parse 16-byte standard Nintendo chunked header."""
    if len(data) < 16:
        return None
    magic = data[0:4]
    byte_order = struct.unpack_from("<H", data, 4)[0]
    version = struct.unpack_from("<H", data, 6)[0]
    filesize = struct.unpack_from("<I", data, 8)[0]
    header_size = struct.unpack_from("<H", data, 12)[0]
    num_chunks = struct.unpack_from("<H", data, 14)[0]
    return {
        "magic": magic,
        "byte_order": byte_order,
        "version": version,
        "filesize": filesize,
        "header_size": header_size,
        "num_chunks": num_chunks,
    }


def parse_nclr(data):
    """Parse NCLR (Nitro Color Resource) - palette."""
    hdr = parse_common_header(data)
    if not hdr:
        return None
    info = {"header": hdr}
    # After header at offset 0x10, should be TTLP chunk
    if len(data) >= 0x10 + 8:
        ttlp_magic = data[0x10:0x14]
        ttlp_size = struct.unpack_from("<I", data, 0x14)[0]
        info["ttlp_magic"] = ttlp_magic
        info["ttlp_size"] = ttlp_size
        if len(data) >= 0x10 + 0x20:
            color_depth = struct.unpack_from("<I", data, 0x18)[0]
            palette_size = struct.unpack_from("<I", data, 0x20)[0]
            palette_offset = struct.unpack_from("<I", data, 0x24)[0]
            info["color_depth"] = color_depth
            info["palette_size"] = palette_size
            info["palette_offset"] = palette_offset
    return info


def parse_ncgr(data):
    """Parse NCGR (Nitro Character Graphics) - tiles."""
    hdr = parse_common_header(data)
    if not hdr:
        return None
    info = {"header": hdr}
    # After header at offset 0x10, should be RAHC chunk
    if len(data) >= 0x10 + 0x20:
        rahc_magic = data[0x10:0x14]
        rahc_size = struct.unpack_from("<I", data, 0x14)[0]
        tile_data_kb = struct.unpack_from("<H", data, 0x18)[0]
        color_depth = struct.unpack_from("<I", data, 0x1C)[0]
        tile_data_size = struct.unpack_from("<I", data, 0x28)[0]
        tile_data_offset = struct.unpack_from("<I", data, 0x2C)[0]
        info["rahc_magic"] = rahc_magic
        info["rahc_size"] = rahc_size
        info["tile_data_kb"] = tile_data_kb
        info["color_depth"] = color_depth
        info["tile_data_size"] = tile_data_size
        info["tile_data_offset"] = tile_data_offset
    return info


def parse_nsbmd(data):
    """Parse NSBMD (3D Model) header."""
    if len(data) < 0x20:
        return None
    magic = data[0:4]
    version = struct.unpack_from("<H", data, 4)[0]
    filesize = struct.unpack_from("<I", data, 8)[0]
    # Model info starts at 0x10
    if len(data) >= 0x30:
        model_data_size = struct.unpack_from("<I", data, 0x10)[0]
        # Bounding box at 0x14
        bbox_min = struct.unpack_from("<fff", data, 0x14)
        bbox_max = struct.unpack_from("<fff", data, 0x20)
        return {
            "magic": magic,
            "version": version,
            "filesize": filesize,
            "model_data_size": model_data_size,
            "bbox_min": bbox_min,
            "bbox_max": bbox_max,
        }
    return {"magic": magic, "version": version, "filesize": filesize}


def main():
    print("=" * 80)
    print("Task J5: Asset Format Probe")
    print("=" * 80)
    print()

    # Collect one example of each format
    examples = {}
    for dp, _dn, fn in os.walk(ROOT):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                with open(p, "rb") as fh:
                    head = fh.read(64)
            except Exception:
                continue
            magic = head[0:4]
            for fmt_name, fmt_magic in FORMATS.items():
                if magic == fmt_magic and fmt_name not in examples:
                    examples[fmt_name] = p
        if len(examples) == len(FORMATS):
            break

    print(f"Found {len(examples)}/{len(FORMATS)} formats")
    print()

    for fmt_name, path in sorted(examples.items()):
        print(f"## {fmt_name} — {path}")
        try:
            with open(path, "rb") as fh:
                data = fh.read(512)  # First 512 bytes
        except Exception as e:
            print(f"  ERROR: {e}")
            print()
            continue

        print(f"  File size: {os.path.getsize(path)} bytes")
        print(f"  Hex dump (first 64 bytes):")
        print(hexdump(data, 0, 64))

        # Format-specific parsing
        if fmt_name in ("NCLR", "NCGR", "NSCR", "NANR", "NCER"):
            hdr = parse_common_header(data)
            if hdr:
                print(f"  Common header:")
                print(f"    magic: {hdr['magic'].hex()} ({hdr['magic'].decode('ascii', errors='replace')})")
                print(f"    byte_order: 0x{hdr['byte_order']:04x} ({'LE' if hdr['byte_order'] == 0xfeff else 'BE'})")
                print(f"    version: 0x{hdr['version']:04x}")
                print(f"    filesize: {hdr['filesize']}")
                print(f"    header_size: 0x{hdr['header_size']:04x}")
                print(f"    num_chunks: {hdr['num_chunks']}")

            if fmt_name == "NCLR":
                nclr = parse_nclr(data)
                if nclr and "color_depth" in nclr:
                    print(f"  NCLR palette:")
                    print(f"    TTLP magic: {nclr['ttlp_magic'].decode('ascii', errors='replace')}")
                    print(f"    TTLP size: 0x{nclr['ttlp_size']:x}")
                    print(f"    color_depth: {nclr['color_depth']} (3=4bpp, 4=8bpp)")
                    print(f"    palette_size: {nclr['palette_size']} bytes")
                    print(f"    palette_offset: {nclr['palette_offset']}")

            if fmt_name == "NCGR":
                ncgr = parse_ncgr(data)
                if ncgr and "tile_data_size" in ncgr:
                    print(f"  NCGR tiles:")
                    print(f"    RAHC magic: {ncgr['rahc_magic'].decode('ascii', errors='replace')}")
                    print(f"    RAHC size: 0x{ncgr['rahc_size']:x}")
                    print(f"    tile_data_kb: {ncgr['tile_data_kb']}")
                    print(f"    color_depth: {ncgr['color_depth']} (3=4bpp, 4=8bpp)")
                    print(f"    tile_data_size: 0x{ncgr['tile_data_size']:x} bytes")
                    print(f"    tile_data_offset: 0x{ncgr['tile_data_offset']:x}")

        elif fmt_name == "NSBMD":
            nsbmd = parse_nsbmd(data)
            if nsbmd:
                print(f"  NSBMD model:")
                print(f"    magic: {nsbmd['magic'].hex()}")
                print(f"    version: {nsbmd['version']}")
                print(f"    filesize: {nsbmd['filesize']}")
                if "model_data_size" in nsbmd:
                    print(f"    model_data_size: {nsbmd['model_data_size']}")
                    print(f"    bbox_min: {nsbmd['bbox_min']}")
                    print(f"    bbox_max: {nsbmd['bbox_max']}")

        else:
            # Generic: just show first 4 bytes as magic
            if len(data) >= 4:
                print(f"  Magic: {data[0:4].hex()} ({data[0:4].decode('ascii', errors='replace')})")

        print()

    print("=" * 80)
    print("Probe complete.")
    print("=" * 80)


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Task J5: Convert Nintendo DS 2D asset formats to portable JSON.

Converts NCGR (tiles), NCLR (palettes), NSCR (BG maps), NANR (animations),
NCER (cells) from extracted/fs/ to JSON under converted/.

All format layouts verified against GBATEK (docs/reference/raw/gbatek/) and
actual ROM bytes (see analysis/reports/asset_converters.md).

NSBMD/NSBCA/NSBMA/NSBTA/NSBTP/NSBVA 3D formats are NOT converted here —
they require full vertex/mesh/animation parsing (follow-up task).

Run from repo root:
    python3 tools/convert_nitro_assets.py [--input extracted/fs] [--output converted]
"""
import os
import sys
import struct
import json
import argparse
from pathlib import Path


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


# ---------------------------------------------------------------------------
# NCLR — Nitro Color Resource (palette)
# GBATEK dsfiles2dvideo.md "Nitro Color Palette"
# ---------------------------------------------------------------------------

def parse_nclr(data):
    if len(data) < 0x28 or data[0:4] != b"RLCN":
        return None
    # Header: filesize(8) header_size(0xC) num_chunks(0xE)
    # Chunk TTLP at 0x10: id(4) size(4) color_depth(8) zero(0xC)
    #   palette_size(0x10) palette_offset(0x14, from TTLP+8, always 0x10)
    if data[0x10:0x14] != b"TTLP":
        return None
    color_depth = struct.unpack_from("<I", data, 0x18)[0]
    palette_size = struct.unpack_from("<I", data, 0x20)[0]
    palette_offset = struct.unpack_from("<I", data, 0x24)[0]
    # Palette data starts at TTLP+8+palette_offset = 0x18 + palette_offset
    pal_start = 0x18 + palette_offset
    pal_end = min(pal_start + palette_size, len(data))
    colors = []
    for i in range(pal_start, pal_end, 2):
        c16 = struct.unpack_from("<H", data, i)[0]
        r = (c16 >> 0) & 0x1F
        g = (c16 >> 5) & 0x1F
        b = (c16 >> 10) & 0x1F
        colors.append([(r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)])
    return {
        "format": "NCLR",
        "color_depth": color_depth,  # 3=4bpp, 4=8bpp
        "num_colors": len(colors),
        "colors": colors,  # [r,g,b] 0-255
    }


# ---------------------------------------------------------------------------
# NCGR — Nitro Character Graphics (tiles)
# GBATEK dsfiles2dvideo.md "Nitro Character Tiles"
# ---------------------------------------------------------------------------

def decode_tile_4bpp(b):
    """Decode one 8x8 4bpp tile (32 bytes, planar) to 64 pixel indices.

    Layout (verified against 10th_logo.NCGR): plane0 = bytes 0..15 (rows 0-7,
    2 bytes/row), plane1 = bytes 16..31. Bit 7 = leftmost pixel.
    """
    px = []
    for r in range(8):
        for c in range(8):
            b0 = b[r * 2 + c // 4]
            b1 = b[16 + r * 2 + c // 4]
            bit = 7 - (c % 4)
            px.append(((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1))
    return px


def decode_tile_8bpp(b):
    """Decode one 8x8 8bpp tile (64 bytes, direct) to 64 pixel indices."""
    return list(b[:64])


def parse_ncgr(data):
    if len(data) < 0x30 or data[0:4] != b"RGCN":
        return None
    if data[0x10:0x14] != b"RAHC":
        return None
    color_depth = struct.unpack_from("<I", data, 0x1C)[0]
    tile_data_size = struct.unpack_from("<I", data, 0x28)[0]
    tile_data_offset = struct.unpack_from("<I", data, 0x2C)[0]
    # Tile data at RAHC+8+tile_data_offset = 0x18 + tile_data_offset
    td_start = 0x18 + tile_data_offset
    td = data[td_start:td_start + tile_data_size]
    bytes_per_tile = 32 if color_depth == 3 else 64
    num_tiles = len(td) // bytes_per_tile
    decoder = decode_tile_4bpp if color_depth == 3 else decode_tile_8bpp
    tiles = [decoder(td[i * bytes_per_tile:(i + 1) * bytes_per_tile])
             for i in range(num_tiles)]
    return {
        "format": "NCGR",
        "color_depth": color_depth,
        "num_tiles": num_tiles,
        "tiles": tiles,  # list of 64-element pixel-index lists
    }


# ---------------------------------------------------------------------------
# NSCR — Nitro Screen Resource (BG map)
# GBATEK dsfiles2dvideo.md "Nitro BG Maps Screens"
# ---------------------------------------------------------------------------

def parse_nscr(data):
    if len(data) < 0x30 or data[0:4] != b"RCSN":
        return None
    if data[0x10:0x14] != b"NRCS":
        return None
    width = struct.unpack_from("<H", data, 0x18)[0]
    height = struct.unpack_from("<H", data, 0x1A)[0]
    screen_data_size = struct.unpack_from("<I", data, 0x20)[0]
    # Screen data at NRCS+0x14, but NRCS starts at file offset 0x10
    # So actual map data is at file offset 0x10 + 0x14 = 0x24
    sd_start = 0x24
    sd_end = min(sd_start + screen_data_size, len(data))
    entries = []
    for i in range(sd_start, sd_end, 2):
        entries.append(struct.unpack_from("<H", data, i)[0])
    tiles_wide = width // 8
    tiles_high = height // 8
    grid = []
    for y in range(tiles_high):
        row = []
        for x in range(tiles_wide):
            idx = y * tiles_wide + x
            row.append(entries[idx] if idx < len(entries) else 0)
        grid.append(row)
    return {
        "format": "NSCR",
        "width": width,
        "height": height,
        "tiles_wide": tiles_wide,
        "tiles_high": tiles_high,
        "grid": grid,  # 16-bit BG map entries (palette+tile+attributes)
    }


# ---------------------------------------------------------------------------
# NANR — Nitro Animation Resource
# GBATEK dsfiles2dvideo.md "Nitro OBJ Animations"
# ---------------------------------------------------------------------------

def parse_nanr(data):
    if len(data) < 0x30 or data[0:4] != b"RNAN":
        return None
    if data[0x10:0x14] != b"KNBA":
        return None
    num_anim_blocks = struct.unpack_from("<H", data, 0x18)[0]
    num_frame_blocks = struct.unpack_from("<H", data, 0x1A)[0]
    anim_off = struct.unpack_from("<I", data, 0x1C)[0]   # from KNBA+8
    frame_off = struct.unpack_from("<I", data, 0x20)[0]
    frame_data_off = struct.unpack_from("<I", data, 0x24)[0]
    knba_base = 0x10 + 8  # KNBA chunk start + 8
    # Animation blocks: 16 bytes each
    anim_blocks = []
    ab_start = knba_base + anim_off
    for i in range(num_anim_blocks):
        off = ab_start + i * 16
        if off + 16 > len(data):
            break
        num_frames = struct.unpack_from("<I", data, off)[0]
        unk1 = struct.unpack_from("<H", data, off + 4)[0]
        unk2 = struct.unpack_from("<H", data, off + 6)[0]
        unk3 = struct.unpack_from("<I", data, off + 8)[0]
        first_frame_off = struct.unpack_from("<I", data, off + 12)[0]
        anim_blocks.append({
            "num_frames": num_frames,
            "first_frame_offset": first_frame_off,
        })
    # Frame blocks: 8 bytes each
    frame_blocks = []
    fb_start = knba_base + frame_off
    for i in range(num_frame_blocks):
        off = fb_start + i * 8
        if off + 8 > len(data):
            break
        data_off = struct.unpack_from("<I", data, off)[0]
        width = struct.unpack_from("<H", data, off + 4)[0]
        frame_blocks.append({
            "data_offset": data_off,
            "width": width,
        })
    return {
        "format": "NANR",
        "num_anim_blocks": num_anim_blocks,
        "num_frame_blocks": num_frame_blocks,
        "anim_blocks": anim_blocks,
        "frame_blocks": frame_blocks,
    }


# ---------------------------------------------------------------------------
# NCER — Nitro Cell Resource (metatiles)
# GBATEK dsfiles2dvideo.md "Nitro OBJ Metatile Cells"
# ---------------------------------------------------------------------------

def parse_ncer(data):
    if len(data) < 0x30 or data[0:4] != b"RECN":
        return None
    if data[0x10:0x14] != b"KBEC":
        return None
    num_metatiles = struct.unpack_from("<H", data, 0x18)[0]
    entry_size_flag = struct.unpack_from("<H", data, 0x1A)[0]
    metatile_off = struct.unpack_from("<I", data, 0x1C)[0]
    entry_size = 16 if entry_size_flag == 1 else 8
    kbec_base = 0x10 + 8
    metatiles = []
    mt_start = kbec_base + metatile_off
    for i in range(num_metatiles):
        off = mt_start + i * entry_size
        if off + entry_size > len(data):
            break
        num_objs = struct.unpack_from("<H", data, off)[0]
        unk = struct.unpack_from("<H", data, off + 2)[0]
        obj_data_off = struct.unpack_from("<I", data, off + 4)[0]
        metatiles.append({
            "num_objs": num_objs,
            "obj_data_offset": obj_data_off,
        })
    return {
        "format": "NCER",
        "num_metatiles": num_metatiles,
        "entry_size": entry_size,
        "metatiles": metatiles,
    }


# ---------------------------------------------------------------------------
# Conversion driver
# ---------------------------------------------------------------------------

PARSERS = {
    b"RLCN": ("nclr", parse_nclr, ".json"),
    b"RGCN": ("ncgr", parse_ncgr, "_tiles.json"),
    b"RCSN": ("nscr", parse_nscr, "_map.json"),
    b"RNAN": ("nanr", parse_nanr, "_anim.json"),
    b"RECN": ("ncer", parse_ncer, "_cells.json"),
}


def convert_file(input_path, output_dir):
    data = read_file(input_path)
    if len(data) < 4:
        return None
    magic = data[0:4]
    if magic not in PARSERS:
        return None
    _name, parser, suffix = PARSERS[magic]
    result = parser(data)
    if result is None:
        return None
    out = os.path.join(output_dir, Path(input_path).stem + suffix)
    os.makedirs(output_dir, exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, separators=(",", ":"))
    return out


def main():
    ap = argparse.ArgumentParser(description="Convert NDS 2D assets to JSON")
    ap.add_argument("--input", default="extracted/fs")
    ap.add_argument("--output", default="converted")
    ap.add_argument("--format", default="all",
                    choices=["all"] + [v[0] for v in PARSERS.values()])
    args = ap.parse_args()

    input_dir = Path(args.input)
    output_dir = Path(args.output)
    if not input_dir.exists():
        print(f"Error: {input_dir} does not exist")
        sys.exit(1)

    target_magics = None
    if args.format != "all":
        target_magics = {m for m, (n, _p, _s) in PARSERS.items() if n == args.format}

    converted = skipped = errors = 0
    for root, _dirs, files in os.walk(input_dir):
        for filename in files:
            input_path = Path(root) / filename
            try:
                with open(input_path, "rb") as f:
                    magic = f.read(4)
            except OSError:
                skipped += 1
                continue
            if target_magics and magic not in target_magics:
                skipped += 1
                continue
            try:
                if convert_file(str(input_path), str(output_dir)):
                    converted += 1
                else:
                    skipped += 1
            except Exception as e:
                errors += 1
                print(f"Error {input_path}: {e}", file=sys.stderr)

    print(f"Done! converted={converted} skipped={skipped} errors={errors}")


if __name__ == "__main__":
    main()
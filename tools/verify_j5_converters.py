#!/usr/bin/env python3
"""Task J5 verification: check converted assets against source ROM bytes.

Re-parses a sample of source files independently and compares against the
JSON output from tools/convert_nitro_assets.py. Verifies:
- NCLR: palette color count + spot-check RGB values
- NCGR: tile count + 4bpp/8bpp decode correctness on known tiles
- NSCR: grid dimensions + entry values
- NANR/NCER: block/metatile counts

Run from repo root:
    python3 tools/verify_j5_converters.py
"""
import json
import os
import struct
import sys

CONVERTED = "converted"
SRC = "extracted/fs"

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  PASS: {name}")
    else:
        FAIL += 1
        print(f"  FAIL: {name} {detail}")


def verify_nclr(src_path, json_path):
    """Verify NCLR palette conversion."""
    data = open(src_path, "rb").read()
    out = json.load(open(json_path))
    
    # Re-parse palette from source
    if data[0:4] != b"RLCN":
        check("NCLR magic", False, f"got {data[0:4]}")
        return
    
    palette_offset = struct.unpack_from("<I", data, 0x24)[0]
    palette_size = struct.unpack_from("<I", data, 0x20)[0]
    pal_start = 0x18 + palette_offset
    
    # Count colors in source
    src_colors = []
    for i in range(pal_start, min(pal_start + palette_size, len(data)), 2):
        c16 = struct.unpack_from("<H", data, i)[0]
        r = (c16 >> 0) & 0x1F
        g = (c16 >> 5) & 0x1F
        b = (c16 >> 10) & 0x1F
        src_colors.append([(r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)])
    
    check("NCLR color count", out["num_colors"] == len(src_colors),
          f"json={out['num_colors']} src={len(src_colors)}")
    
    # Spot-check first 3 colors
    for i in range(min(3, len(src_colors))):
        check(f"NCLR color[{i}]", out["colors"][i] == src_colors[i],
              f"json={out['colors'][i]} src={src_colors[i]}")


def verify_ncgr_4bpp(src_path, json_path):
    """Verify NCGR 4bpp tile conversion."""
    data = open(src_path, "rb").read()
    out = json.load(open(json_path))
    
    if data[0:4] != b"RGCN":
        check("NCGR magic", False, f"got {data[0:4]}")
        return
    
    color_depth = struct.unpack_from("<I", data, 0x1C)[0]
    if color_depth != 3:
        check("NCGR 4bpp only", False, f"depth={color_depth}")
        return
    
    tile_data_size = struct.unpack_from("<I", data, 0x28)[0]
    tile_data_offset = struct.unpack_from("<I", data, 0x2C)[0]
    td_start = 0x18 + tile_data_offset
    td = data[td_start:td_start + tile_data_size]
    
    num_tiles = len(td) // 32
    check("NCGR tile count", out["num_tiles"] == num_tiles,
          f"json={out['num_tiles']} src={num_tiles}")
    
    # Decode tile 0 and tile 1 independently
    def decode_tile(b):
        px = []
        for r in range(8):
            for c in range(8):
                b0 = b[r * 2 + c // 4]
                b1 = b[16 + r * 2 + c // 4]
                bit = 7 - (c % 4)
                px.append(((b0 >> bit) & 1) | (((b1 >> bit) & 1) << 1))
        return px
    
    for tile_idx in [0, 1, num_tiles // 2]:
        if tile_idx * 32 + 32 > len(td):
            continue
        src_tile = decode_tile(td[tile_idx * 32:(tile_idx + 1) * 32])
        check(f"NCGR tile[{tile_idx}]", out["tiles"][tile_idx] == src_tile,
              f"mismatch at tile {tile_idx}")


def verify_ncgr_8bpp(src_path, json_path):
    """Verify NCGR 8bpp tile conversion."""
    data = open(src_path, "rb").read()
    out = json.load(open(json_path))
    
    if data[0:4] != b"RGCN":
        check("NCGR magic", False, f"got {data[0:4]}")
        return
    
    color_depth = struct.unpack_from("<I", data, 0x1C)[0]
    if color_depth != 4:
        check("NCGR 8bpp only", False, f"depth={color_depth}")
        return
    
    tile_data_size = struct.unpack_from("<I", data, 0x28)[0]
    tile_data_offset = struct.unpack_from("<I", data, 0x2C)[0]
    td_start = 0x18 + tile_data_offset
    td = data[td_start:td_start + tile_data_size]
    
    num_tiles = len(td) // 64
    check("NCGR 8bpp tile count", out["num_tiles"] == num_tiles,
          f"json={out['num_tiles']} src={num_tiles}")
    
    # Check tile 0
    if num_tiles > 0:
        src_tile = list(td[:64])
        check("NCGR 8bpp tile[0]", out["tiles"][0] == src_tile)


def verify_nscr(src_path, json_path):
    """Verify NSCR BG map conversion."""
    data = open(src_path, "rb").read()
    out = json.load(open(json_path))
    
    if data[0:4] != b"RCSN":
        check("NSCR magic", False, f"got {data[0:4]}")
        return
    
    width = struct.unpack_from("<H", data, 0x18)[0]
    height = struct.unpack_from("<H", data, 0x1A)[0]
    screen_data_size = struct.unpack_from("<I", data, 0x20)[0]
    
    check("NSCR width", out["width"] == width, f"json={out['width']} src={width}")
    check("NSCR height", out["height"] == height, f"json={out['height']} src={height}")
    
    # Check grid dimensions
    tiles_wide = width // 8
    tiles_high = height // 8
    check("NSCR grid wide", out["tiles_wide"] == tiles_wide)
    check("NSCR grid high", out["tiles_high"] == tiles_high)
    check("NSCR grid rows", len(out["grid"]) == tiles_high)
    check("NSCR grid cols", len(out["grid"][0]) == tiles_wide)
    
    # Spot-check first few entries
    # Screen data is at NRCS+0x14; NRCS chunk starts at file offset 0x10,
    # so map data begins at file offset 0x24 (GBATEK dsfiles2dvideo.md).
    # (0x14 was the pre-K2-fix bug — converter reads 0x24.)
    sd_start = 0x24
    for i in range(min(8, screen_data_size // 2)):
        src_val = struct.unpack_from("<H", data, sd_start + i * 2)[0]
        y, x = divmod(i, tiles_wide)
        if y < len(out["grid"]) and x < len(out["grid"][y]):
            check(f"NSCR entry[{y}][{x}]", out["grid"][y][x] == src_val,
                  f"json={out['grid'][y][x]} src={src_val}")


def verify_nanr(src_path, json_path):
    """Verify NANR animation conversion."""
    data = open(src_path, "rb").read()
    out = json.load(open(json_path))
    
    if data[0:4] != b"RNAN":
        check("NANR magic", False, f"got {data[0:4]}")
        return
    
    num_anim = struct.unpack_from("<H", data, 0x18)[0]
    num_frame = struct.unpack_from("<H", data, 0x1A)[0]
    
    check("NANR anim block count", out["num_anim_blocks"] == num_anim,
          f"json={out['num_anim_blocks']} src={num_anim}")
    check("NANR frame block count", out["num_frame_blocks"] == num_frame,
          f"json={out['num_frame_blocks']} src={num_frame}")


def verify_ncer(src_path, json_path):
    """Verify NCER cell conversion."""
    data = open(src_path, "rb").read()
    out = json.load(open(json_path))
    
    if data[0:4] != b"RECN":
        check("NCER magic", False, f"got {data[0:4]}")
        return
    
    num_metatiles = struct.unpack_from("<H", data, 0x18)[0]
    entry_size_flag = struct.unpack_from("<H", data, 0x1A)[0]
    entry_size = 16 if entry_size_flag == 1 else 8
    
    check("NCER metatile count", out["num_metatiles"] == num_metatiles,
          f"json={out['num_metatiles']} src={num_metatiles}")
    check("NCER entry size", out["entry_size"] == entry_size,
          f"json={out['entry_size']} src={entry_size}")


def main():
    print("Task J5: Verifying converted assets")
    print("=" * 60)
    
    # Test NCLR
    print("\n## NCLR (palette)")
    verify_nclr(f"{SRC}/res/10th_logo.NCLR", f"{CONVERTED}/10th_logo.json")
    
    # Test NCGR 4bpp
    print("\n## NCGR (4bpp tiles)")
    verify_ncgr_4bpp(f"{SRC}/res/10th_logo.NCGR", f"{CONVERTED}/10th_logo_tiles.json")
    
    # Test NCGR 8bpp
    print("\n## NCGR (8bpp tiles)")
    verify_ncgr_8bpp(f"{SRC}/res/ed_bg.NCGR", f"{CONVERTED}/ed_bg_tiles.json")
    
    # Test NSCR
    print("\n## NSCR (BG map)")
    verify_nscr(f"{SRC}/res/10th_logo.NSCR", f"{CONVERTED}/10th_logo_map.json")
    
    # Test NANR
    print("\n## NANR (animation)")
    verify_nanr(f"{SRC}/res/a_jeff_01.NANR", f"{CONVERTED}/a_jeff_01_anim.json")
    
    # Test NCER
    print("\n## NCER (cells)")
    verify_ncer(f"{SRC}/res/a_jeff_01.NCER", f"{CONVERTED}/a_jeff_01_cells.json")
    
    print("\n" + "=" * 60)
    print(f"Results: {PASS} PASS, {FAIL} FAIL")
    
    if FAIL > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
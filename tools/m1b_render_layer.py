#!/usr/bin/env python3
"""Task M1b: render a captured walkability layer (2-bpp) as ASCII.

Decodes the runtime dump format confirmed by the DeSmuME trace:
  layer struct {u16 width, u16 height, u32 *data}
  data indexed: byte = data[z*(width>>2) + (x>>2)]
  2-bit value per tile: (byte >> ((3-(x&3))*2)) & 3
  value 0 = walkable ('.'), nonzero = blocked ('#')

Input: the DATA+xxxxxx hex lines from analysis/reports/map_walkability_layer.log
(or a raw hex file). Width/height passed on the command line.

Usage: python3 tools/m1b_render_layer.py --width 128 --height 64 \
           analysis/reports/map_walkability_layer.log
"""
from __future__ import annotations
import argparse
import re
import sys


def parse_hex_lines(path):
    blob = bytearray()
    maxoff = -1
    with open(path) as f:
        for line in f:
            m = re.search(r"DATA\+([0-9a-f]{6}): ([0-9a-f]+)", line)
            if m:
                off = int(m.group(1), 16)
                hx = m.group(2)
                # pad to even, align to offset
                if off != len(blob):
                    # gap: zero-fill (shouldn't happen for a clean dump)
                    blob.extend(b"\x00" * (off - len(blob)))
                blob.extend(bytes.fromhex(hx))
    return bytes(blob)


def render(blob, width, height):
    cols = width >> 2
    # build tile grid: width x height
    grid = []
    for z in range(height):
        row = []
        for x in range(width):
            byte_off = z * cols + (x >> 2)
            if byte_off >= len(blob):
                row.append("?")
                continue
            b = blob[byte_off]
            val = (b >> ((3 - (x & 3)) * 2)) & 3
            row.append("." if val == 0 else "#")
        grid.append(row)
    return grid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logfile")
    ap.add_argument("--width", type=int, required=True)
    ap.add_argument("--height", type=int, required=True)
    ap.add_argument("--downsample", type=int, default=1,
                    help="print every Nth tile-row/col to fit terminal")
    args = ap.parse_args()

    blob = parse_hex_lines(args.logfile)
    print(f"blob: {len(blob)} bytes (expected {args.height} * {args.width>>2} "
          f"= {args.height * (args.width >> 2)})")
    grid = render(blob, args.width, args.height)

    # value histogram
    from collections import Counter
    vals = Counter()
    cols = args.width >> 2
    for z in range(args.height):
        for x in range(args.width):
            off = z * cols + (x >> 2)
            if off < len(blob):
                vals[(blob[off] >> ((3 - (x & 3)) * 2)) & 3] += 1
    total = sum(vals.values())
    print("tile-value histogram (0=walkable):")
    for v in sorted(vals):
        print(f"  value {v}: {vals[v]} tiles ({100*vals[v]/total:.1f}%)")

    ds = max(1, args.downsample)
    print(f"\nASCII map ('.'=walkable, '#'=blocked), downsample x{ds}:")
    # header ruler
    print("     " + "".join(
        str((x // ds) % 10) if (x % ds == 0) else " "
        for x in range(0, args.width, 1)))
    for z in range(0, args.height, ds):
        label = f"{z:4d} " if z % (ds * 5) == 0 else "     "
        line = "".join(grid[z][x] for x in range(0, args.width, ds))
        print(label + line)


if __name__ == "__main__":
    main()

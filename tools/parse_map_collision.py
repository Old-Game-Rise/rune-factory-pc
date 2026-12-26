#!/usr/bin/env python3
"""Parse collision/object AABB records out of Rune Factory 1 .map files.

Reverse-engineered from Ghidra analysis of arm9.bin (Task L4).

Evidence (see analysis/reports/map_collision_re.md):
  - FUN_02043290 (Ghidra 0x02043290) is the hit-test called from the map-state
    steady handler FUN_02021788. It walks a record array with stride 0x18:
        rec = base + i * 0x18
        x = u16 @ rec+0x06
        y = u16 @ rec+0x08
        w = u16 @ rec+0x0a
        h = u16 @ rec+0x0c
        flag = u8 @ rec+0x15   (-1 -> skipped, 0 -> registered, else -> active)
    and tests the cursor point against [x, x+w) x [y, y+h).
  - The record array begins at file offset 0x36 in every .map file that has one,
    with byte0 == record index (wrapping at 256) acting as a self-validating
    marker. byte1 is 0xff for the first records then 0x00,0x01,... (a type/layer
    tag; HYPOTHESIS).
  - All observed w/h are multiples of 8 -> 8-pixel tile granularity, so these
    are pixel-space AABBs, not tile indices.

Usage:
    python3 tools/parse_map_collision.py [path ...]
    python3 tools/parse_map_collision.py --all        # every .map in fs/res
    python3 tools/parse_map_collision.py --json out.json --all

Exit status 0 on success. Read-only: never modifies roms/ or extracted/.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import struct
import sys

MAP_DIR = "extracted/fs/res"
RECORD_OFFSET = 0x36
RECORD_STRIDE = 0x18
# Bounds used only to reject a mis-aligned scan (not format limits).
MAX_COORD = 4096
MAX_EXTENT = 512


def parse_records(data: bytes) -> list[dict]:
    """Return the collision/object AABB record array, or [] if absent."""
    records: list[dict] = []
    for i in range(256):
        off = RECORD_OFFSET + i * RECORD_STRIDE
        if off + RECORD_STRIDE > len(data):
            break
        # Self-validating marker: byte 0 holds the record index (u8 wrapping).
        if data[off] != i % 256:
            break
        x, y, w, h = struct.unpack_from("<HHHH", data, off + 6)
        if x > MAX_COORD or y > MAX_COORD or w > MAX_EXTENT or h > MAX_EXTENT:
            break
        records.append(
            {
                "index": i,
                "type": data[off + 1],
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "flag": data[off + 0x15],
                "offset": off,
            }
        )
    return records


def scan_all(directory: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for path in sorted(glob.glob(os.path.join(directory, "*.map"))):
        with open(path, "rb") as fh:
            data = fh.read()
        recs = parse_records(data)
        if recs:
            out[os.path.basename(path)] = recs
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", help="specific .map files")
    ap.add_argument("--all", action="store_true", help=f"scan every .map in {MAP_DIR}")
    ap.add_argument("--json", metavar="OUT", help="write results as JSON")
    args = ap.parse_args()

    if args.all:
        results = scan_all(MAP_DIR)
    elif args.paths:
        results = {}
        for path in args.paths:
            with open(path, "rb") as fh:
                results[os.path.basename(path)] = parse_records(fh.read())
    else:
        ap.print_help()
        return 2

    if args.json:
        with open(args.json, "w") as fh:
            json.dump(results, fh, indent=1)
        print(f"wrote {args.json}: {len(results)} maps")

    total = sum(len(v) for v in results.values())
    print(f"maps with records: {len(results)}   records: {total}")
    for name, recs in list(results.items())[:10]:
        print(f"  {name}: {len(recs)} records")
        for r in recs[:6]:
            print(f"    [{r['index']:3d}] type={r['type']:3d} "
                  f"x={r['x']:5d} y={r['y']:5d} w={r['w']:4d} h={r['h']:4d} "
                  f"flag={r['flag']:#04x}")
        if len(recs) > 6:
            print(f"    ... {len(recs) - 6} more")
    return 0


if __name__ == "__main__":
    sys.exit(main())
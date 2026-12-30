#!/usr/bin/env python3
"""Task M1b (path B): locate the walkability layer in ANY .map file by its
data signature, without assuming a fixed offset.

Layer signature: {u16 width, u16 height} header followed by raw 2-bpp data
that has a LOW distinct-byte count (mostly 0x55 walls / 0x00 floor / few edge
values) — unlike the high-entropy graphics bulk.

Scans each map for plausible (w,h) headers whose following data has few
distinct byte values, then reports offset + dims. Run on several maps to find
the offset pattern (fixed? header-pointer? record-count-dependent?).

Usage: python3 tools/m1b_locate_layer_any.py [map ...]   (default: samples)
"""
from __future__ import annotations
import glob
import os
import struct
import sys

SAMPLES = [
    "extracted/fs/res/FARM_ROOM01A.map",   # known: layer @ 0x80 (128x64)
    "extracted/fs/res/FARM_01_SPRING.map",
    "extracted/fs/res/CITY_01_SPRING.map",
    "extracted/fs/res/DUNG_A01.map",
    "extracted/fs/res/MHOUSE_01.map",
]


def distinct_count(window):
    return len(set(window))


def scan(path, max_check=0x40000):
    data = open(path, "rb").read()
    n = len(data)
    hits = []
    limit = min(n - 8, max_check)
    for off in range(0x40, limit, 2):
        w, h = struct.unpack_from("<HH", data, off)
        if not (8 <= w <= 1024 and 8 <= h <= 1024):
            continue
        cols = w >> 2
        size = cols * h
        if size < 64 or off + 4 + size > n:
            continue
        # sample the data: first 512 bytes + a middle chunk
        s1 = data[off + 4: off + 4 + 512]
        if distinct_count(s1) > 24:
            continue
        # also check a middle slice
        mid = off + 4 + size // 2
        s2 = data[mid: mid + 256]
        if distinct_count(s2) > 24:
            continue
        hits.append((off, w, h, size, distinct_count(s1)))
    return hits


def main():
    paths = sys.argv[1:] or SAMPLES
    for path in paths:
        if not os.path.exists(path):
            print(f"[skip] {path}")
            continue
        print(f"\n=== {os.path.basename(path)} ({os.path.getsize(path)} B) ===")
        hits = scan(path)
        if not hits:
            print("  (no 2-bpp layer signature found in first 0x40000)")
        for off, w, h, size, dc in hits[:10]:
            print(f"  layer @ 0x{off:06x}: w={w} h={h} data={size}B "
                  f"distinct(512B)={dc}")


if __name__ == "__main__":
    main()

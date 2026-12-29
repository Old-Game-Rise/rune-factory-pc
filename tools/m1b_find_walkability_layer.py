#!/usr/bin/env python3
"""Task M1b: locate the 2-bpp walkability layer in .map files.

The walkability probe (0x0203a6d8) reads a layer struct {u16 width, u16 height,
u32 *data} and indexes data[z*(width>>2) + (x>>2)], extracting 2 bits per tile
((3-(x&3))*2). A walkability map is mostly-walkable (value 0) with scattered
blocked tiles -> the data region should be LOW entropy (mostly 0x00 bytes).

This script scans .map files for:
  1. Long runs of 0x00 bytes (candidate sparse layer data).
  2. u16 (width,height) header pairs followed by such data, with plausible
     tile dimensions.
Reports candidates for manual verification against visible terrain.

Usage: python3 tools/m1b_find_walkability_layer.py [path ...]
       (default: extracted/fs/res/FARM_01_SPRING.map)
"""
from __future__ import annotations
import struct
import sys
from collections import Counter

DEFAULT = "extracted/fs/res/FARM_01_SPRING.map"


def zero_runs(data: bytes, min_run: int = 64):
    """Yield (offset, length) of runs of >= min_run zero bytes."""
    runs = []
    i = 0
    n = len(data)
    while i < n:
        if data[i] == 0:
            j = i
            while j < n and data[j] == 0:
                j += 1
            if j - i >= min_run:
                runs.append((i, j - i))
            i = j
        else:
            i += 1
    return runs


def entropy(window: bytes) -> float:
    if not window:
        return 0.0
    c = Counter(window)
    n = len(window)
    import math
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def plausible_grid_headers(data: bytes):
    """Find u16 (w,h) pairs where w,h are plausible tile dims and the following
    bytes look like a sparse 2-bpp layer."""
    cands = []
    n = len(data)
    for off in range(0, min(n - 8, 0x20000), 2):
        w, h = struct.unpack_from("<HH", data, off)
        if not (8 <= w <= 1024 and 8 <= h <= 1024):
            continue
        # data would start at off+8 (after u16 w, u16 h, u32 pad/ptr? or off+6)
        # try data at off+8 (struct {u16,u16,u32} = 8 bytes) and off+6
        for dstart in (off + 8, off + 6):
            if dstart + 64 > n:
                continue
            sample = data[dstart:dstart + 256]
            zfrac = sample.count(0) / len(sample)
            if zfrac > 0.5:  # mostly zeros = sparse layer candidate
                cands.append((off, w, h, dstart, zfrac, entropy(sample)))
    return cands


def main():
    paths = sys.argv[1:] or [DEFAULT]
    for path in paths:
        data = open(path, "rb").read()
        print(f"\n=== {path} ({len(data)} bytes) ===")
        runs = zero_runs(data, 64)
        print(f"zero-runs >=64B: {len(runs)}; longest: "
              f"{max((r[1] for r in runs), default=0)}")
        # show the 10 longest runs
        for off, ln in sorted(runs, key=lambda r: -r[1])[:10]:
            print(f"  run @ 0x{off:06x} len {ln} (entropy before: "
                  f"{entropy(data[max(0,off-32):off]):.2f})")
        print("--- plausible (w,h) grid headers with sparse following data ---")
        cands = plausible_grid_headers(data)
        for off, w, h, dstart, zfrac, ent in cands[:15]:
            print(f"  hdr@0x{off:06x} w={w} h={h} data@0x{dstart:06x} "
                  f"zero-frac={zfrac:.2f} ent={ent:.2f}")
        if not cands:
            print("  (none found)")


if __name__ == "__main__":
    main()

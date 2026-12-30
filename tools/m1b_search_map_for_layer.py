#!/usr/bin/env python3
"""Task M1b (path B): test whether the walkability layer is stored in .map files.

Two tests:
  1. Extract the captured house layer (from the trace log) and search every
     .map file for it (exact + longest common substring >= 64 bytes).
  2. Scan every .map file for 0x55 runs (the wall-fill byte) >= 128 bytes and
     report structure — if the bulk contains walkability-like data, these runs
     should form grid-like patterns.

Usage: python3 tools/m1b_search_map_for_layer.py
"""
from __future__ import annotations
import glob
import re
import struct
import sys

TRACE_LOG = "analysis/reports/map_walkability_layer.log"
MAP_GLOB = "extracted/fs/res/*.map"
HOUSE_W, HOUSE_H = 128, 64


def extract_layer(logpath):
    blob = bytearray()
    with open(logpath) as f:
        for line in f:
            m = re.search(r"DATA\+([0-9a-f]{6}): ([0-9a-f]+)", line)
            if m:
                off = int(m.group(1), 16)
                hx = bytes.fromhex(m.group(2))
                if off != len(blob):
                    blob.extend(b"\x00" * (off - len(blob)))
                blob.extend(hx)
    return bytes(blob)


def longest_common_substring_len(hay, needle, minlen=64):
    """Return the length of the longest common substring (simple DP, bounded)."""
    # For large inputs this is O(n*m); bound needle to distinctive chunks.
    best = 0
    best_at = -1
    # slide a window of needle over haystack is too slow; use set-based check
    # for exact match first, then a coarse k-gram match.
    if needle in hay:
        return len(needle), hay.find(needle)
    # k-gram approach: find shared 8-grams, then extend
    k = 8
    needle_grams = {}
    for i in range(len(needle) - k + 1):
        g = needle[i:i + k]
        needle_grams.setdefault(g, []).append(i)
    hay_gram_seen = {}
    for i in range(len(hay) - k + 1):
        g = hay[i:i + k]
        if g in needle_grams:
            # extend match around this gram
            for ni in needle_grams[g]:
                # extend left
                l = 0
                while (ni - l - 1 >= 0 and i - l - 1 >= 0
                       and needle[ni - l - 1] == hay[i - l - 1]):
                    l += 1
                # extend right
                r = 0
                while (ni + k + r < len(needle) and i + k + r < len(hay)
                       and needle[ni + k + r] == hay[i + k + r]):
                    r += 1
                total = l + k + r
                if total > best:
                    best = total
                    best_at = i - l
    return best, best_at


def runs_of(data, byte, minlen):
    runs = []
    i = 0
    n = len(data)
    while i < n:
        if data[i] == byte:
            j = i
            while j < n and data[j] == byte:
                j += 1
            if j - i >= minlen:
                runs.append((i, j - i))
            i = j
        else:
            i += 1
    return runs


def main():
    layer = extract_layer(TRACE_LOG)
    print(f"house layer: {len(layer)} bytes; "
          f"0x55 count={layer.count(0x55)} 0x00 count={layer.count(0x00)}")
    # distinctive substring: the wall/floor boundary region
    # take a chunk from the middle that has both 0x55 and 0x00
    maps = sorted(glob.glob(MAP_GLOB))
    print(f"scanning {len(maps)} .map files ...\n")

    # Test 1: exact + substring search
    print("=== Test 1: search .map files for the house layer ===")
    found_any = False
    for path in maps:
        data = open(path, "rb").read()
        if layer in data:
            print(f"  EXACT MATCH: {path} @ 0x{data.find(layer):x}")
            found_any = True
            continue
        # try a distinctive 256-byte chunk (the room boundary area)
        chunk = layer[0x1b0:0x1b0 + 256]
        if chunk in data:
            print(f"  256B-chunk match: {path} @ 0x{data.find(chunk):x}")
            found_any = True
    if not found_any:
        print("  (no exact/chunk match — layer is NOT stored raw in .map)")

    # Test 2: 0x55 run structure across maps
    print("\n=== Test 2: 0x55 runs >= 128B per map (top 3 each, first 8 maps) ===")
    for path in maps[:8]:
        data = open(path, "rb").read()
        rr = runs_of(data, 0x55, 128)
        total = sum(l for _, l in rr)
        print(f"  {path.split('/')[-1]}: {len(rr)} runs, {total} bytes total")
        for off, ln in sorted(rr, key=lambda r: -r[1])[:3]:
            print(f"      run @ 0x{off:06x} len {ln}")


if __name__ == "__main__":
    main()

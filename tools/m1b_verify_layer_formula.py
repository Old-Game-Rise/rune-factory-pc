#!/usr/bin/env python3
"""Task M1b (path B): VERIFY the walkability-layer offset formula across all
.map files.

Formula (found 2026-12-30): layer_header_offset = u32@0x04 ("field_04") + 0x10.
At layer_header_offset: {u16 width, u16 height}, then raw 2-bpp data of
(width>>2)*height bytes.

For each of the 172 maps: compute the offset, read w/h, sanity-check dims and
data (low distinct-byte count = 2-bpp walkability-like), and report.

Usage: python3 tools/m1b_verify_layer_formula.py [--all]
"""
from __future__ import annotations
import glob
import os
import struct
import sys


def check(path):
    data = open(path, "rb").read()
    if len(data) < 0x10:
        return None
    field04 = struct.unpack_from("<I", data, 0x04)[0]
    layer_off = field04 + 0x10
    if layer_off + 4 > len(data):
        return ("oob", layer_off, 0, 0, 0)
    w, h = struct.unpack_from("<HH", data, layer_off)
    cols = w >> 2
    size = cols * h
    if not (8 <= w <= 1024 and 8 <= h <= 1024):
        return ("bad_dims", layer_off, w, h, size)
    if layer_off + 4 + size > len(data):
        return ("data_oob", layer_off, w, h, size)
    # sample data: first 256B + middle 256B; low distinct = 2-bpp-like
    s1 = data[layer_off + 4: layer_off + 4 + 256]
    mid = layer_off + 4 + size // 2
    s2 = data[mid: mid + 256]
    d1, d2 = len(set(s1)), len(set(s2))
    if d1 > 30 or d2 > 30:
        return ("high_entropy", layer_off, w, h, size)
    return ("ok", layer_off, w, h, size)


def main():
    maps = sorted(glob.glob("extracted/fs/res/*.map"))
    results = {}
    for path in maps:
        r = check(path)
        results[os.path.basename(path)] = r
    # summarize
    ok = [k for k, v in results.items() if v and v[0] == "ok"]
    bad = {k: v for k, v in results.items() if not v or v[0] != "ok"}
    print(f"TOTAL: {len(maps)} maps; OK: {len(ok)}; PROBLEM: {len(bad)}")
    print("\n--- OK maps (first 25) ---")
    for k in ok[:25]:
        v = results[k]
        print(f"  {k:32} layer@0x{v[1]:06x} w={v[2]} h={v[3]} data={v[4]}B")
    if bad:
        print("\n--- PROBLEM maps ---")
        for k, v in bad.items():
            if v is None:
                print(f"  {k:32} (tiny/unreadable)")
            else:
                print(f"  {k:32} status={v[0]} layer@0x{v[1]:x} "
                      f"w={v[2]} h={v[3]} data={v[4]}B")
    # dimension distribution
    print("\n--- width/height distribution (OK maps) ---")
    from collections import Counter
    ws = Counter(results[k][2] for k in ok)
    hs = Counter(results[k][3] for k in ok)
    print("  widths :", dict(sorted(ws.items())))
    print("  heights:", dict(sorted(hs.items())))


if __name__ == "__main__":
    main()

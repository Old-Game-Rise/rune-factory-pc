#!/usr/bin/env python3
"""Task M1: seasonal-variant diff to isolate structural (collision) vs graphic
data in .map files.

For each area with SPRING/WINTER/SUMMER/AUTUMN variants:
  1. Compare file sizes.
  2. Byte-level diff: find regions that are IDENTICAL across all variants
     (structural: geometry, collision, warps, records) vs regions that DIFFER
     (graphics: tile IDs, palettes, decorations).
  3. Report identical-region spans (offset, length) — candidates for the
     walkability/collision layer.

Usage: python3 tools/diff_map_seasons.py [--area CITY_01] [--all]
"""
import os
import sys
import glob
import argparse
from collections import defaultdict

MAP_DIR = "extracted/fs/res"
SEASONS = ["SPRING", "SUMMER", "AUTUMN", "WINTER"]


def load(path):
    with open(path, "rb") as f:
        return f.read()


def diff_bytes(a, b):
    """Return (diff_spans, same_spans) as (start, end-exclusive) tuples."""
    n = min(len(a), len(b))
    diff_spans = []
    same_spans = []
    i = 0
    while i < n:
        if a[i] == b[i]:
            j = i
            while j < n and a[j] == b[j]:
                j += 1
            same_spans.append((i, j))
            i = j
        else:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            diff_spans.append((i, j))
            i = j
    return diff_spans, same_spans


def merge_spans(spans, min_gap=16):
    """Merge spans that are close together (gap < min_gap)."""
    if not spans:
        return []
    spans = sorted(spans)
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s - merged[-1][1] < min_gap:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", help="single area prefix, e.g. CITY_01")
    ap.add_argument("--all", action="store_true", help="all areas with variants")
    ap.add_argument("--min-span", type=int, default=64,
                    help="minimum identical-span length to report (default 64)")
    args = ap.parse_args()

    # Group .map files by area (strip season suffix).
    areas = defaultdict(dict)
    for path in sorted(glob.glob(os.path.join(MAP_DIR, "*.map"))):
        name = os.path.basename(path)[:-4]  # strip .map
        season = None
        base = name
        for s in SEASONS:
            if name.endswith("_" + s):
                season = s
                base = name[: -(len(s) + 1)]
                break
        if season:
            areas[base][season] = path

    targets = []
    if args.area:
        if args.area in areas:
            targets.append(args.area)
        else:
            print(f"area {args.area} not found; available: {sorted(areas)}")
            return 1
    else:
        targets = sorted(areas)

    for area in targets:
        variants = areas[area]
        if len(variants) < 2:
            continue
        print(f"\n=== {area} ({len(variants)} seasons: {sorted(variants)}) ===")
        sizes = {s: os.path.getsize(p) for s, p in variants.items()}
        print("  sizes:", {s: f"{v:,}" for s, v in sizes.items()})

        # Use SPRING as reference; compare against each other season.
        ref_season = "SPRING" if "SPRING" in variants else sorted(variants)[0]
        ref = load(variants[ref_season])
        for season, path in sorted(variants.items()):
            if season == ref_season:
                continue
            data = load(path)
            if len(data) != len(ref):
                print(f"  {season}: size differs ({len(data):,} vs {len(ref):,}) "
                      f"— skipping byte diff")
                continue
            diff, same = diff_bytes(ref, data)
            diff_total = sum(e - s for s, e in diff)
            same_total = sum(e - s for s, e in same)
            print(f"  {season} vs {ref_season}: identical {same_total:,} B "
                  f"({100*same_total/len(ref):.1f}%), differing {diff_total:,} B")
            # Merge identical spans and report the large ones (structural).
            merged = merge_spans(same, min_gap=32)
            big = [(s, e) for s, e in merged if e - s >= args.min_span]
            if big:
                print(f"    large identical spans (>= {args.min_span} B): "
                      f"{len(big)}")
                for s, e in big[:20]:
                    print(f"      0x{s:06x}..0x{e:06x}  ({e-s:,} B)")
                if len(big) > 20:
                    print(f"      ... ({len(big)-20} more)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
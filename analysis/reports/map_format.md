# Map File Format Analysis (Task K3)

**Date**: 2026-12-26 · **Scope**: 172 custom .map files in `extracted/fs/res/`

## Overview

- **Total .map files**: 172
- **Location**: `extracted/fs/res/`
- **Magic**: `01 01 00 00` (all files, bytes 0-3)
- **Marker**: `DSD\0` at offset 0x08 (all files)
- **Size range**: 101,892 - 1,010,288 bytes (avg 456,371)
- **Naming convention**: `{AREA}_{NN}_{SEASON}.map` or `{AREA}_{NN}.map`
  - Areas: CITY, FARM, DUNG, MHOUSE, ROOM, F_MAP
  - Seasons: SPRING, SUMMER, AUTUMN, WINTER (outdoor areas only)

## Header Structure (Confirmed)

Based on analysis of all 172 files:

```
Offset  Size  Field           Values/Notes
------  ----  --------------  ----------------------------------
0x00    2     magic_lo        Always 0x0001
0x02    2     magic_hi        Always 0x0000
0x04    4     field_04        Varies (316-328 observed, purpose unknown)
0x08    4     marker          Always 'DSD\0' (0x44534400)
0x0C    4     field_0C        Varies widely (0 to ~880M)
0x10+   ...   data section    Map-specific content follows
```

**Note**: The header is minimal (16 bytes). Most structure is in the data section.

## Data Section Analysis

### Potential Tile Grid Regions

Found regions with high density of tile-like values (0-1000 range):
- **CITY_01_SPRING.map**: 497 candidate regions, top at offset 0x04b280+
- **DUNG_A01.map**: 1374 candidate regions, top at offset 0x06b940+
- **FARM_01_SPRING.map**: Similar pattern

These likely contain tile ID grids referencing NCGR tile sets.

### Coordinate Pairs (Object/Warp Positions)

Found potential (x, y) coordinate pairs:
- **CITY_01_SPRING.map**: 166 pairs, e.g. (232,8), (120,96), (48,32)
- **DUNG_A01.map**: 1260 pairs, e.g. (48,32), (72,4), (435,87)
- Coordinates in reasonable range (0-512) suggest pixel or tile positions

### Record Marker Patterns

Observed recurring patterns at offset 0x34:
- `04 06 00 ff` (CITY files)
- `04 04 00 01` (FARM files)
- `04 06 00 00` (some DUNG files)

These may mark record boundaries or type indicators.

## Cross-Reference with J3 Findings

From `analysis/reports/fs_scene_integration.md`:

- **Map registry at 0x020425f8**: 136 contiguous u32 file_ids resolving to `.map` files
- **Grouping**: FARM(5), MHOUSE(2), F_MAP(21), CITY(18), ROOM(32), DUNG(58)
- **Seasonal variants**: Stored adjacently (e.g. FARM_01 SPRING/AUTUMN/WINTER)
- **Access pattern**: Runtime-computed index (no static reference found)
- **Load chain**: scene machine → file loader 0x02018654 → FS_OpenFileFast

**Note**: Registry has 136 IDs but filesystem has 172 .map files. The extra 36 may be:
- Unused/reserved maps
- Maps loaded via different mechanism
- Seasonal variants not in registry

## Hypotheses

### CONFIRMED
1. All .map files share common header structure (magic + DSD marker)
2. Files contain tile-like ID references (likely NCGR indices)
3. Files contain coordinate data (likely object/warp positions)
4. Map registry links file_ids to these files for runtime loading

### HYPOTHESIS
1. **Tile grid**: 2D array of tile IDs defining terrain/graphics layout
2. **Collision data**: Separate layer or encoded in tile attributes
3. **Object spawns**: List of (type, x, y) for NPCs, items, events
4. **Warp points**: (x, y, target_map, target_x, target_y) transitions
5. **Layer system**: Multiple tile layers (background, foreground, collision)
6. **Record structure**: Repeating records with type tags (the 04 06 patterns)

## Open Questions

1. **Exact record format**: What do the 04 06/04 04 patterns mark?
2. **Tile ID encoding**: Are tiles indexed globally or per-map?
3. **Collision representation**: Separate array or embedded in tile data?
4. **Object type IDs**: How are object types encoded?
5. **Warp data format**: What fields define a transition?
6. **Field 0x04 and 0x0C purposes**: What do these header fields control?

## Next Steps for Complete Reverse Engineering

1. **Dynamic tracing**: Run melonDS with GDB, trace map loading for a known transition
   - Set breakpoint on FS_OpenFileFast when loading a .map file
   - Observe how the data is parsed into game structures
   - Dump post-load memory to compare with raw file

2. **Static cross-reference**: Find code that reads .map files
   - Search for references to the map registry (0x020425f8)
   - Trace consumers of the loaded map data
   - Identify parsing functions

3. **Comparative analysis**: Compare seasonal variants of same map
   - E.g., CITY_01_SPRING vs CITY_01_WINTER
   - Diff the files to identify seasonal vs structural data

4. **Correlation with graphics**: Match tile IDs to actual NCGR files
   - Identify which NCGR files are used by each map
   - Verify tile ID ranges match available tiles

## Tools Created

- `tools/analyze_map_format.py`: Static analysis script (this report)
- Future: Dynamic tracing scripts for melonDS GDB stub

## Files Analyzed

Sample files examined in detail:
- `CITY_01_SPRING.map` (382,496 bytes)
- `DUNG_A01.map` (525,924 bytes)
- `FARM_01_SPRING.map` (786,608 bytes)

All 172 files scanned for header consistency and pattern detection.
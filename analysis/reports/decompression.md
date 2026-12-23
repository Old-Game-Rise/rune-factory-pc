# Compression Analysis (Task I3)

## Summary

**Status**: Cannot complete as specified — no standard compression detected in filesystem files.

## Findings

### 1. ROM-Level Compression (arm9.bin)

- **arm9.bin is NOT compressed**: ModuleParams word 5 (`compressed_static_end`) = 0
- Function `FUN_02000950` at `0x02000950` is a "range copy/decompress helper" that no-ops when input size is 0
- This function is called during startup with `compressed_static_end = 0`, so it doesn't decompress arm9.bin
- **Evidence**: `analysis/reports/arm9_entry.md`, `docs/STATE.md` ModuleParams section

### 2. Filesystem File Compression

Task I1 identified 6 "compression candidates" with leading bytes 0x10/0x11/0x30:

| File | Size | Lead | Bytes 1-3 | Assessment |
|------|------|------|-----------|------------|
| `dwc/utility.bin` | 898240 | 0x10 | 0 | Not compressed — structured data |
| `res/rfItemHelp.bin` | 54140 | 0x10 | 42 | Not compressed — structured data |
| `res/rfRecipeAccessory02.bin` | 376 | 0x11 | 0 | Not compressed — structured data |
| `res/rfRecipeAccessory03.bin` | 382 | 0x10 | 0 | Not compressed — structured data |
| `res/rfRecipeSmith03.bin` | 438 | 0x11 | 0 | Not compressed — structured data |
| `res/rfTxtSchedule.bin` | 2624 | 0x10 | 0 | Not compressed — structured data |

**Analysis**: These files do NOT contain compressed data. The leading 0x10/0x11 bytes appear to be format version or type identifiers, not compression headers. The bytes following are structured data (offsets, indices, counts), not compressed streams.

**Example** (`rfItemHelp.bin` first 32 bytes):
```
10 2a 00 00 1a 00 00 00 1a 00 00 00 08 00 00 00 4c 2a 00 00 18 00 00 00 1b 00 00 00 1d 00 00 00
```
These are 4-byte little-endian fields (10768, 26, 26, 8, 10828, 24, 27, 29), not compressed data.

### 3. InflateDec (SWI 0x30) References

Task I7 found 6 references to InflateDec (SWI 0x30) in overlay_0.bin. However:
- Raw byte scanning found patterns `30 df` (Thumb SWI 0x30) in 6 locations
- These appear to be **data values**, not actual SWI instructions (false positives from 2-byte alignment scanning)
- No actual InflateDec function calls were identified in the disassembly

**Conclusion**: The game does not appear to use BIOS InflateDec for filesystem files.

### 4. Standard Compression Formats

Checked for common compression signatures:
- **Zlib/Inflate**: No files start with 0x78 (zlib header)
- **Gzip**: No files start with 0x1f 0x8b
- **YAZ/LZSS**: No standard YAZ headers found
- **High entropy**: All "candidates" have low entropy and structured content

## Why Task I3 Cannot Be Completed

The task requires:
1. ✅ Identify decompression function — Found `FUN_02000950` (ROM-level, but no-ops for arm9)
2. ❌ Decompress ≥10 files — **No compressed files exist in the filesystem**
3. ❌ Write `tools/decompress.py` — No compression to decompress

**Root cause**: The Rune Factory filesystem does not use file-level compression. Files are stored in custom binary formats (0x10/0x11 headers indicate format type, not compression).

## Recommendations

1. **Skip Task I3** — No compression to reverse-engineer
2. **Proceed to Task I4** — Decode the text format in `txt/` (these files are not compressed)
3. **Document filesystem format** — The 0x10/0x11 headers indicate a custom binary format; reverse-engineer the structure directly

## Alternative Interpretation

If the task intended ROM-level compression (for arm9/overlay loading), that is:
- **Already resolved**: arm9.bin is not compressed (`compressed_static_end = 0`)
- **No decompression needed**: Files are extracted as-is from the ROM

## Evidence Trail

- `analysis/reports/fs_survey.md` — Task I1 compression candidates (all assessed as not compressed)
- `analysis/reports/bios_calls.md` — Task I7 InflateDec references (false positives)
- `analysis/reports/arm9_entry.md` — FUN_02000950 analysis (ROM decompressor, no-ops)
- `docs/STATE.md` — ModuleParams confirms arm9 not compressed

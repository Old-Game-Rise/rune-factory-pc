# ARM9 Overlay Table (OVT) — Report

Task C2. Parsed 2026-12-20, re-verified 2026-12-21.

## Source

- ROM: `roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds`
  (sha256 `5593da44b5843f24790ec1dcbf6d15ba530e5c6b99d78735885ccbd270468ec6`)
- Header fields: OVT offset/size @ 0x50/0x54 = `0x126e00` / `0x40` (64 bytes);
  FAT offset/size @ 0x48/0x4C = `0x1ef800` / `0xa368`.
- Parser: `tools/read_rom_header.py` section `[8]` (run from project root:
  `python3 tools/read_rom_header.py`). Read-only.
- ARM7 overlay table (header @ 0x58/0x5C) = offset 0 / size 0 → absent.

## Layout (GBATEK OVT)

Table @ ROM `0x126e00..0x126e40` — 2 entries of 8 little-endian u32:

`(id, ram_address, ram_size, bss_size, static_init_start, static_init_end, file_id, reserved)`

The OVT sits in the gap between the end of arm9.bin (`0x4000 + 0x122db8 = 0x126db8`)
and overlay 0 data (`0x127000`).

## Entries

| # | @ ROM     | id | ram_address | ram_size | bss_size | init range | file_id | reserved |
|---|-----------|----|-------------|----------|----------|------------|---------|----------|
| 0 | 0x126e00 | 0  | 0x022d0000  | 0x8bce0 (572,640)  | 0x83e20 (540,192) | 0x2356bcc..0x2356be8 | 0 | 0x0 |
| 1 | 0x126e20 | 1  | 0x02400000  | 0x20 (32)          | 0x0               | 0x2400000..0x2400004 | 1 | 0x0 |

### FAT cross-check

FAT @ `0x1ef800` is a table of (start, end) u32 pairs indexed by file id
(GBATEK FAT layout):

| file_id | FAT @      | start    | end      | size | ram_size match |
|---------|------------|----------|----------|------|----------------|
| 0       | 0x1ef800   | 0x127000 | 0x1b2ce0 | 0x8bce0 | YES (exact) |
| 1       | 0x1ef808   | 0x1b2e00 | 0x1b2e20 | 0x20   | YES (exact) |

Both overlays' `ram_size` equals their FAT range size exactly — evidence the
layout reading is correct.

## Verification status

- OVT fields, entry count, and FAT cross-check: VERIFIED against actual ROM
  bytes via `tools/read_rom_header.py` (output recorded 2026-12-20, re-run
  2026-12-21 — identical).
- GBATEK field labels (`ram_address`, `static_init_*`, etc.): HYPOTHESIS
  (label mapping from spec; the values themselves are ground truth).
- `init` ranges are runtime addresses outside arm9.bin's file span — they
  likely point at init data in the filesystem; unverified.

## Next

Task C3 (extract individual overlay binaries) can use the FAT ranges:
`ROM[0x127000..0x1b2ce0]` → overlay 0, `ROM[0x1b2e00..0x1b2e20]` → overlay 1.
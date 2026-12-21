# Notes: NitroROM File System (FNT + FAT) — for Rune Factory ROM

Source: `docs/reference/raw/gbatek/dscartridgenitroromandnitroarcfilesystems.md`
(section "File Allocation Table" + "File Name Table"). Condensed notes only.

## Header pointers (little-endian u32, @ 0x40..0x4C in cart header)

| Field | offset | size |
|-------|--------|------|
| FNT   | 0x40   | 0x44 |
| FAT   | 0x48   | 0x4C |

FAT: pairs of u32 (start, end=Start+Len) per File ID, IDs 0..61439.
start=0 => unused. For NitroROM, addresses are absolute cart-rom offsets
(>= 0x8000, past Secure Area). Directories need no FAT entries.

## FNT layout

FNT = Main Table (size = [FNT+0x06]*8), then Sub-Tables.

Main Table entries (6 bytes each, up to 4096, Directory IDs F000h+):

| offset | size | meaning |
|--------|------|---------|
| +0x0   | 4    | offset to Sub-table (relative to FNT base) |
| +0x4   | 2    | ID of first file in Sub-table (files numbered sequentially from here) |
| +0x6 (entry 0 only) | 2 | total number of directories |
| +0x6 (entries 1+)   | 2 | parent directory ID |

Root = entry 0 (ID F000h). Sub-directory entry in a sub-table references
Main Table entry ID F001h..FFFFh at FNT+(ID & 0xFFF)*8.

Sub-tables (end at Type/Length = 00h):

| byte | meaning |
|------|---------|
| 0x01..0x7F | File entry, name length = value |
| 0x81..0xFF | Sub-directory entry, name length = value & 0x7F; followed by 2-byte directory ID |
| 0x00 | end of sub-table |
| 0x80 | reserved |

Name bytes: ASCII 0x20..0x7E, no NUL terminator.

## ROM facts (verified 2026-12-21, see STATE.md)

- FNT @ 0x1dba00, size 0x13dee (81,390). FAT @ 0x1ef800, size 0xa368 (41,832)
  => FAT holds 41,832/8 = 5,229 u32 pairs (file ids 0..5228).
- First FNT names (from earlier probe): `utility.bin`, `00_brushing.nsbca`,
  `00_jump.nsbca`, `00_ride.nsbca`; `dwc` directory-like fragment near 0x1dba22.
- HYPOTHESIS: this is a plain NitroROM filesystem (no NARC wrapper at FNT base);
  confirm by parsing before trusting.
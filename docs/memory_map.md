# Rune Factory (ARFE) ARM9 Memory Map — Task C5

Compiled 2026-12-21 from verified Task C findings (C1-C4) + GBATEK NDS9 memory
map. All addresses/ranges below are ground-truth values read from the ROM or
the extracted binaries; GBATEK-derived labels are marked HYPOTHESIS where the
label mapping itself is unverified.

Sources: `docs/reference/notes/memory-map-tcm.md`, `analysis/reports/autoload_table.md`,
`analysis/reports/overlay_table.md`, `docs/symbols.csv`. Validation: `tools/validate_task_c.py` (40/40 PASS, 2026-12-21).

## Runtime memory layout (ARM9, NDS9)

| Region | Base | Size | Contents in this game | Evidence |
|--------|------|------|-----------------------|----------|
| ITCM mirror window | 0x00000000..0x01FFFFFF | 32MB (firmware-sized) | autoload block0: hot ARM code, 0x6ee0 B @ 0x01ff8000 | autoload list entry 0 (VERIFIED); ITCM-residence via 280 self-references (MEDIUM) |
| Main RAM (ARM9 code) | 0x02000000 | 4MB | arm9.bin load address; entry 0x02000800; ModuleParams @ 0x02000b64 | ROM header + startup disasm (VERIFIED) |
| Main RAM (autoload src) | 0x0211ae80..0x02122db8 | 0x7f38 | autoload source blocks + list (tail of arm9.bin) | ModuleParams[2] + list (VERIFIED) |
| Main RAM (overlay 0) | 0x022d0000 | 0x8bce0 (572,640) + bss 0x83e20 | overlay 0 image; FAT[0] @ ROM 0x127000..0x1b2ce0 | OVT entry 0 + FAT cross-check (VERIFIED) |
| Main RAM (overlay 1) | 0x02400000 | 0x20 (32) + bss 0 | overlay 1 image (32 zero bytes); FAT[1] @ ROM 0x1b2e00..0x1b2e20 | OVT entry 1 + FAT cross-check (VERIFIED) |
| DTCM (game base) | 0x027e0000 | 16KB window | autoload block1: data 0x1040 B + bss 0x20; stack; IRQ slot @ 0x027e3ffc | autoload list entry 1 + startup disasm (VERIFIED); moved from GBATEK default 0x027C0000 (HYPOTHESIS on "moveable" label) |
| ARM7 | 0x02380000 | 166,336 B | arm7.bin (separate CPU; not covered by this map) | ROM header (VERIFIED) |

## Overlay detail (from OVT @ ROM 0x126e00, 2 entries)

| id | ram_address | ram_size | bss_size | static init range | file_id | ROM data range |
|----|-------------|----------|----------|-------------------|---------|----------------|
| 0 | 0x022d0000 | 0x8bce0 | 0x83e20 | 0x02356bcc..0x02356be8 | 0 | 0x127000..0x1b2ce0 |
| 1 | 0x02400000 | 0x20 | 0 | 0x02400000..0x02400004 | 1 | 0x1b2e00..0x1b2e20 |

- `ram_size` == FAT range size for both (exact match, VERIFIED).
- Static-init ranges are runtime addresses outside arm9.bin's file span; they
  likely point at init data inside the filesystem (overlay 0's init range
  0x02356bcc falls inside overlay 0's own RAM span 0x022d0000+0x8bce0 =
  0x02356ce0 — HYPOTHESIS: init data is embedded in the overlay image itself).
- Overlay 1 is 32 zero bytes (all-zero init block) — content verified.
- ARM7 overlay table: absent (header 0x58/0x5C = 0/0, VERIFIED).

## Autoload destinations (Task C1, VERIFIED)

| block | file range (arm9.bin) | dest | size | bss | role |
|-------|----------------------|------|------|-----|------|
| 0 | 0x11ae80..0x121d60 | 0x01ff8000 (ITCM window) | 0x6ee0 | 0 | ARM code |
| 1 | 0x121d60..0x122da0 | 0x027e0000 (DTCM) | 0x1040 | 0x20 | data + stack + IRQ slot |

Source consumed sequentially from 0x0211ae80; 0x11ae80 + 0x6ee0 + 0x1040 =
0x122da0 = list start (arithmetic VERIFIED by `tools/validate_task_c.py`).
IRQ handler 0x01ff815c (file 0x11afdc, inside block0) installed at
0x027e3ffc = DTCM+0x3FFC (GBATEK IRQ redirect slot).

## Filesystem footprint (Task C4)

- 5,227 files (ids 2..5228) in dirs `dwc/`, `res/`, `txt/`; 109,272,715 bytes
  total; FAT ids 0/1 are the two overlays (excluded from `extracted/fs/`).
- FAT spans ROM 0x127000..0x06ab9b04 (file data) — the bulk of the 115MB ROM.
- Manifest: `extracted/fs/manifest.json` (per-file offset/size/sha256).

## Unresolved / HYPOTHESIS

- ITCM mirror window interpretation (0x01ff8000 inside 0x00000000..0x01FFFFFF)
  is MEDIUM confidence: self-references confirm runtime residence but the
  firmware's 32MB ITCM sizing is a GBATEK generalization, not read from this ROM.
- DTCM base 0x027e0000 vs GBATEK default 0x027C0000: the game's actual base is
  ground truth; "moveable DTCM" is the GBATEK label.
- Overlay static-init ranges: purpose unverified (see above).
- Leading 0x800 bytes of arm9.bin: anomalous/probably encrypted (low priority,
  see STATE.md "Secure Area note").
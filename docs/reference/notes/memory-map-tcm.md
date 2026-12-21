# NDS ARM9 TCM + Memory Map (condensed)

Sources (read 2026-12-20 for Task C1):
- `raw/gbatek/dsmemorymaps.md` — section "NDS9 Memory Map"
- `raw/gbatek/dsmemorycontrolcacheandtcm.md` — sections "Tightly Coupled Memory (TCM)", "Protection Unit (PU)"

## NDS9 memory map (relevant rows)

| Region        | Address     | Size        | Notes                      |
|---------------|-------------|-------------|----------------------------|
| ITCM          | 0x00000000  | 32K         | fixed, not moveable        |
| DTCM          | 0xxxx000h   | 16K         | base moveable              |
| Main memory   | 0x02000000  | 4MB         |                            |
| Shared WRAM   | 0x03000000  | 0/16/32K    | allocatable ARM9 or ARM7   |
| ARM9 I/O      | 0x04000000  |             |                            |
| Palettes      | 0x05000000  | 2K          |                            |
| VRAM          | 0x06000000  | up to 656K  | engine A/B split           |
| OAM           | 0x07000000  | 2K          |                            |
| ARM9 BIOS     | 0xFFFF0000  | 32K (3K used) | exception vectors live here |

## TCM facts (GBATEK)

- ITCM: 32K @ 0x00000000, fixed. Firmware sizes it to 32MB, producing ITCM
  mirrors at 0x00000000..0x01FFFFFF; the PU can lock/unlock that region,
  which "allows to move ITCM anywhere within the lower 32MB of memory".
- DTCM: 16K, base moveable, **default base 0x027C0000**.
- ARM9 exception vectors @ 0xFFFF0000; **the IRQ handler redirects to
  [DTCM+3FFCh]** (i.e. the last word of the 16K DTCM window).
- Cache: data 4K / instruction 8K, 4-way, 32-byte lines.

## PU recommended/default regions (condensed)

| # | Name          | Address   | Size  | Cache/WBuf | Code | Data |
|---|---------------|-----------|-------|------------|------|------|
| 0 | I/O and VRAM  | 0x04000000 | 64MB | -          | R/W  | R/W  |
| 1 | Main Memory   | 0x02000000 | 4MB  | On/On      | R/W  | R/W  |
| 2 | ARM7-dedicated| 0x027C0000 | 256KB| -          | -    | -    |
| 3 | GBA Slot      | 0x08000000 | 128MB| -          | -    | R/W  |
| 4 | DTCM          | 0x027C0000 | 16KB | -          | -    | R/W  |
| 5 | ITCM          | 0x01000000 | 32KB | -          | R/W  | R/W  |
| 6 | BIOS          | 0xFFFF0000 | 32KB | On/-       | R    | R    |
| 7 | Shared Work   | 0x027FF000 | 4KB  | -          | -    | R/W  |

## Applied in Task C1 (RF1 arm9.bin)

- Autoload block0 (code, 0x6ee0 B) dest 0x01ff8000 is inside the ITCM mirror
  window 0x00000000..0x01FFFFFF -> ITCM-resident hot code.
- Autoload block1 (data, 0x1040 B + 0x20 BSS) dest 0x027e0000 is the game's
  DTCM base (moved from GBATEK default 0x027C0000): startup zeroes 16K there,
  sets SP inside it, and writes the IRQ handler to 0x027e3ffc = DTCM+0x3FFC.
- Detail + evidence: `analysis/reports/autoload_table.md`.
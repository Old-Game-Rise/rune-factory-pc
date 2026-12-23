# Notes: NitroSDK Function Reference Manual (US Version) — online source

Source: https://twlsdk.randommeaninglesscharacters.com/docs/nitro/NitroSDK/
(title page `main.html`: "NITRO-SDK Function Reference Manual (US Version)",
"Supports NITRO-SDK Release 4.0", doc no. NTR-06-0023-001-C, ©2003-2006
Nintendo). Condensed notes only. NOT mirrored locally — fetch pages on
demand from the URL above (project rule exception applies; nothing else
may be fetched from the web).

## What it is

Complete official NitroSDK API reference: one page per function with C
specification (`#include` header, prototype), arguments, return values,
description, and see-also links. Plus module overviews, header-file
descriptions, and compile-target descriptions.

## Structure (observed 2026-12-22)

- `index.html` — frameset (shows "browser compatible with frames required"
  without frames; fetch the pages below directly instead)
- `contents.html` — TOC: links to every module's "Full List" page
- `categories.html` — module category buttons (OS/GX/MI/FX/.../STD + demos)
- `<mod>/<mod>.html` — module Full List: all function names grouped by
  category, linking to detail pages
- Detail pages live in topic subdirectories relative to the module's Full
  List page (e.g. `os/os.html` links `init/OS_Init.html` =
  `os/init/OS_Init.html`; flat modules like `snd/` link `SND_Init.html` =
  `snd/SND_Init.html`). Resolve hrefs against the Full List page URL.
- `information/headerfiles.html`, `information/compiletarget.html` —
  SDK header file + compile-target (NITRO_FINALROM / NITRO_DEBUG /
  NITRO_RELEASE) descriptions

## Modules (function detail pages, unique total 1,639)

| module | pages | module | pages |
|--------|-------|--------|-------|
| gx (2D/3D) | 428 | os | 258 |
| fx (fixed/matrix/vec) | 128 | wm (Wi-Fi) | 106 |
| fs (filesystem) | 94 | snd (sound/ARM7) | 77 |
| mb (multi-boot) | 65 | card | 63 |
| spi (TP/MIC/PM) | 60 | mi (memory/DMA/uncompress) | 56 |
| ctrdg (game pak) | 46 | wbt (Bluetooth) | 44 |
| math | 42 | rtc | 35 |
| prc (pattern recognition) | 31 | env (resource sets) | 18 |
| tools (PC ROM tools) | 18 | std (charstring/unicode) | 17 |
| svc (supervisor calls) | 15 | cp (divider/sqrt) | 13 |
| vib | 9 | wvr | 4 |
| ext | 4 | cht (PictoChat) | 3 |
| romfiles | 3 | pad | 2 |

(MTX/VEC/NVRAM/MIC/PM/TP have no separate module dirs in this manual;
their functions live under fx/spi.)

## Access notes (tested 2026-12-22)

- `curl` (and the agent fetch tool) reach the site fine.
- python `urllib` gets **403 Forbidden** — Cloudflare fingerprints the
  python TLS client. Use `curl -sSf -L <url>` or the fetch tool.
- The site occasionally resets/times out under sustained rapid requests;
  retry individual pages rather than hammering.
- Pages are windows-1252 encoded; some use uppercase `</HTML>`.

## Relevance to this project

- **Task G3 (library symbol table)**: authoritative SDK function names +
  prototypes for mapping library code in arm9/arm7/overlay_0; complements
  `raw/projects/fossil-fighters-decomp/libs/nitrosdk/` (same SDK 4.0 era).
- **Tasks H1-H3 (entry/main loop)**: `OS_Init` detail page documents the
  full ARM9/ARM7 init sequence (arena, PXI, locks, IRQ tables, threads,
  VAlarm, CTRDG/CARD/PM init) and `NitroStartUp`/`NitroStaticInit` roles —
  checklist for recognizing startup code at 0x02000800.
- **Extraction (priority 1)**: `mi` (MI_CompressHuffman / DMA / WRAM swap)
  and `svc` (SVC_UncompressLZ / RL / HuffmanFromDevice) document the SDK
  decompression entry points; `fs` + `overlay/` (FS_LoadOverlay,
  FS_AttachOverlayTable, ...) document overlay/filesystem access —
  cross-checks for `tools/parse_nitrofs.py` findings
  (notes/nitrofs-fnt-fat.md).
- **G1/G2 (SDK/compiler)**: compile-target page explains SDK_ASSERT /
  OS_Panic behavior per build type (RF1 contains the assert format string
  found in Task G1); headerfiles page documents `nitro/code32.h`,
  `nitro/dtcm_begin.h` etc. (TCM section placement — cf. memory_map.md).
- **ARM7**: `snd` module documents the ARM7 sound command protocol
  (SND_*Command functions) — context for arm7.bin analysis.

## Caveats

- Manual covers **NitroSDK 4.0**; RF1 build stamp is 2007-07-10 and
  ModuleParams sdk_version word 0x03027532 is hypothesized 3.2-era (G1).
  Functions/behavior may differ slightly from the version RF1 links.
  Treat manual signatures as reference, not ground truth for RF1.
- US version; RF1 is a European release (localization differences
  possible in later SDK revisions).
- Domain says "twlsdk" (TWL = DSi codename) but content is the DS
  NitroSDK manual (module set matches DS, incl. ARM7 SND).
- Nintendo confidential — do not commit page contents or redistribute;
  cite URL + section in notes/reports only.

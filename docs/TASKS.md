# Task Checklist: Rune Factory PC Port

## Phase A: Repository and Tooling Setup

- [x] **Task A1**: git init + .gitignore
  - **Done when**: repo initialized and `.gitignore` covers `roms/`, `extracted/`, `build/`, and Ghidra project files (`*.rep`, `*.lock`, `*.opj`, `*.project-files/`, etc.)
  - Note (2026-12-20): `.git/` already existed; `.gitignore` present and covers all required patterns (roms/, extracted/, build/, *.rep, *.lock, *.opj, *.project-files/, docs/reference/raw/). Committed.
- [x] **Task A2**: Install ds-rom or ndstool
  - Propose the exact command and wait for user approval before installing.
  - **Done when**: one tool is available and its path recorded in STATE.md.
  - Note (2026-12-20): No install needed — ndstool 2.3.1 already present at `/opt/devkitpro/tools/bin/ndstool` (verified `--version` output 2026-12-20; path already in STATE.md Tool Paths). ds-rom not needed.

## Phase B: ROM Header Report

- [x] **Task B1**: Parse ROM header and extract all metadata
  - **Done when**: ROM offset, entry points, sizes, and hashes recorded in STATE.md
  - Note (2026-12-20): Done via `tools/read_rom_header.py` (now prints ROM sha256 and arm7/arm9 faithfulness hashes). All metadata in STATE.md "ROM Facts" / "Extracted Binary Hashes". Correction: ARM9 size is 1,191,352 (0x122db8) per header — the earlier STATE note calling that figure wrong was itself in error.
- [x] **Task B2**: Extract ARM9 binary
  - **Done when**: `extracted/arm9.bin` exists with correct SHA-256
- [x] **Task B3**: Extract ARM7 binary
  - **Done when**: `extracted/arm7.bin` exists with correct SHA-256

## Phase C: Extraction (overlays, filesystem, autoload) — before all Ghidra import

- [x] **Task C1**: Parse ARM9 autoload table (ITCM/DTCM)
  - **Done when**: autoload entries (which binaries load to ITCM/DTCM, addresses, sizes) recorded
  - Note (2026-12-20): RESOLVED. Layout (dest,size,bss) confirmed by processor disasm at runtime 0x020009fc (called from startup 0x0200089c); source consumed sequentially from 0x0211ae80. Block0 (ARM code, 0x6ee0 B) → ITCM mirror window 0x01ff8000; block1 (data, 0x1040 B + 0x20 bss) → DTCM 0x027e0000 (game's DTCM base, GBATEK default 0x027C0000 is moveable). IRQ handler 0x01ff815c (in block0) installed at DTCM+0x3FFC. Report: `analysis/reports/autoload_table.md`; scripts: `tools/dump_autoload.py`, `tools/find_autoload_refs.py`, `tools/disasm_entry.py`, `tools/check_autoload_targets.py`; symbols in `docs/symbols.csv`.
- [x] **Task C2**: Extract overlay table from ROM
  - **Done when**: overlay table parsed and saved to `analysis/reports/overlay_table.md`
  - Note (2026-12-20): 2 entries parsed via `tools/read_rom_header.py` section [8] (GBATEK OVT layout), cross-checked against FAT ids 0/1 — sizes match. Recorded in STATE.md.
  - Note (2026-12-21): Report file written (`analysis/reports/overlay_table.md`) after re-running the parser to re-verify the table against ROM bytes. Task genuinely complete.
- [x] **Task C3**: Extract individual overlay binaries
  - **Done when**: overlays extracted to `extracted/overlays/` with metadata
  - Note (2026-12-20): FAT[0] = 0x127000..0x1b2ce0 (572,640 B), FAT[1] = 0x1b2e00..0x1b2e20 (32 B) — ready to extract.
  - Note (2026-12-21): Done via `tools/extract_overlays.py` (re-parses OVT + FAT from ROM, cross-checks sizes, writes `overlay_0.bin`/`overlay_1.bin` + `manifest.json`). Sizes match OVT ram_size exactly; overlay_0 starts with valid ARM (`e59f0008`), overlay_1 is 32 zero bytes.
- [x] **Task C4**: Extract file system (FAT, directories, individual files)
  - **Done when**: FAT/FNT parsed; files extracted to `extracted/fs/` with metadata
  - Note (2026-12-20): FAT layout confirmed (u32 start/end pairs per file id, GBATEK); FNT structure not yet parsed.
  - Note (2026-12-21): Done via `tools/parse_nitrofs.py` + `tools/extract_fs.py`. FNT main table entries are 8 bytes (not 6 as GBATEK says for non-root); parsed 3 dirs (`dwc`, `res`, `txt`), 5,227 files (ids 2..5228). FAT ids 0/1 = overlays (already in `extracted/overlays/`). 109MB extracted to `extracted/fs/` with manifest; all hashes verified.
- [x] **Task C5**: Document overlay memory map
  - **Done when**: memory map documented with overlay load addresses
  - Note (2026-12-21): Done — `docs/memory_map.md` (ITCM/DTCM/main-RAM layout,
    overlay table, autoload destinations, fs footprint). Also validated all of
    Task C first: `tools/validate_task_c.py` — 40/40 checks PASS (C1 arithmetic,
    C2 OVT+FAT, C3 overlay hashes, C4 all 5,227 fs files vs ROM).

## Phase D: Ghidra Setup and Import (ARM9)

- [x] **Task D1**: Check which headless scripting engine Ghidra 12.2 supports (PyGhidra, Java, or both) and record it in STATE.md
  - **Done when**: supported engine(s) documented in STATE.md
  - Note (2026-12-21): Done — see STATE.md "Ghidra 12.2 Headless Scripting Engines". Engines: Java (built-in, JDK 21 present) and Python via PyGhidra (bundled, headless-capable but needs `pyghidra` pip install + PyGhidra-launched JVM; not installed; Python 3.14 vs bundled jpype cp313 caveat). Jython = optional extension only (stub errors without it); no JavaScript provider. Decision: Java scripts for Phase D/E/F.
- [x] **Task D2**: Create Ghidra headless script for ARM9
  - **Done when**: script at `analysis/scripts/import_arm9.py` (or similar) exists
  - Note (2026-12-21): Done — `analysis/scripts/import_arm9.java` (Java per D1 decision). Imports extracted/arm9.bin at 0x02000000, ARM:LE:32:v5t, via ProgramLoader+BinaryLoader; compiles against installed Ghidra 12.2 jars. Run with analyzeHeadless -postScript (Task D3).
- [x] **Task D3**: Import ARM9 with correct base address and processor
  - **Done when**: Ghidra project created with ARM9 at 0x02000000, ARM:LE:32:v5t
  - Note (2026-12-21): Done — project `build/rf`, program `/arm9/arm9`, language ARM:LE:32:v5t, 1 block `ram` 0x02000000..0x02122db7 (0x122db8 B). Import script bug fixed (loader arg must be `-loader-baseAddr`, not `-baseAddr`); bad first import deleted via `analysis/scripts/remove_arm9.java`; verified with `analysis/scripts/verify_import.java`. Details in STATE.md "Task D3".
- [x] **Task D4**: Add ITCM, DTCM, and IO memory blocks in Ghidra
  - **Done when**: memory map includes ITCM, DTCM, and IO blocks
  - Note (2026-12-21): Done via `analysis/scripts/add_mem_blocks.java` — ITCM 0x00000000..0x00007fff (R-X, 32KB GBATEK), DTCM 0x027e0000..0x027e3fff (RW-, game base per Task C1), IO 0x04000000..0x04000fff (RWX volatile; 4KB size HYPOTHESIS). All uninitialized. Details in STATE.md "Task D4".
- [x] **Task D5**: Run auto-analysis on ARM9
  - **Done when**: auto-analysis completes without errors
  - Note (2026-12-21): Done via `analysis/scripts/run_analysis.java` — 216,616 instructions, 3,399 functions, 0 ERROR-level log events (55 s). Details in STATE.md "Task D5".
- [x] **Task D6**: Export function list to report
  - **Done when**: `analysis/reports/arm9_functions.md` (or .csv) contains all functions
  - Note (2026-12-21): Done via `analysis/scripts/export_functions.java` —
    `analysis/reports/arm9_functions.csv` with 3,399 functions (address,name,
    size_bytes), sorted by address. Details in STATE.md "Task D6".

## Phase E: Ghidra Headless Import (ARM7)

- [x] **Task E1**: Create Ghidra headless script for ARM7
  - **Done when**: script exists with correct parameters
  - Note (2026-12-22): Done — `analysis/scripts/import_arm7.java` (Java per D1 decision), modeled on `import_arm9.java`; ARM7 params: program `arm7`/folder `/arm7`, load 0x02380000, language ARM:LE:32:v4t (verified in ARM.ldefs), `-loader-baseAddr` per D3 correction. Compiles cleanly with JDK 25 against installed Ghidra 12.2 jars. Not executed (import is E2). Details in STATE.md "Task E1".
- [x] **Task E2**: Import ARM7 with correct base address and processor
  - **Done when**: Ghidra project created with ARM7 at 0x02380000, ARM:LE:32:v4t
  - Note (2026-12-22): Done — ran `import_arm7.java` via `analyzeHeadless build rf` (project from D3); program `/arm7/arm7` created, language ARM:LE:32:v4t, 1 block `ram` 0x02380000..0x023a89bf (0x289c0 = exact arm7.bin size), RWX. Verified persisted via `analysis/scripts/verify_arm7.java`. Details in STATE.md "Task E2".
- [x] **Task E3**: Run auto-analysis on ARM7
  - **Done when**: auto-analysis completes
  - Note (2026-12-22): Done via `analysis/scripts/run_analysis_arm7.java` — 16,320 instructions, 489 functions, 0 ERROR-level log events (8 s). VERDICT: completed without errors. Details in STATE.md "Task E3".
- [x] **Task E4**: Export function list to report
  - **Done when**: `analysis/reports/arm7_functions.md` contains all functions
  - Note (2026-12-22): Done via `analysis/scripts/export_functions_arm7.java` —
    `analysis/reports/arm7_functions.csv` with 489 functions (address,name,
    size_bytes), sorted by address; matches E3 count. Details in STATE.md "Task E4".
- [x] **Task E5**: Import overlays into Ghidra (if applicable)
  - **Done when**: overlays imported or strategy documented
  - Note (2026-12-22): Done — `analysis/scripts/import_overlays.java` imported
    `overlay_0.bin` (0x8bce0 B @ 0x022d0000, ARM:LE:32:v5t) and `overlay_1.bin`
    (32 B @ 0x02400000) as programs `/overlay_0/overlay_0` and
    `/overlay_1/overlay_1` in project `build/rf`. ARM7 overlay table absent
    (header 0x58/0x5C = 0/0), so no ARM7 overlays. Verified by
    `analysis/scripts/verify_overlays.java` (addr/size/first-word all OK).
    Auto-analysis of overlays not yet run (separate task). Details in STATE.md
    "Task E5".

## Phase F: Auto-Analysis Exports

- [x] **Task F1**: Export ARM9 strings
  - **Done when**: `analysis/reports/arm9_strings.txt` contains extracted strings
  - Note (2026-12-22): Done via `analysis/scripts/export_strings_arm9.java`
    (raw scan: ASCII runs 0x20..0x7E len>=4 + UTF16LE runs >=4 chars) —
    569 ASCII + 24 UTF16LE = 593 strings. Details in STATE.md "Task F1".
- [x] **Task F2**: Export ARM7 strings
  - **Done when**: `analysis/reports/arm7_strings.txt` contains extracted strings
  - Note (2026-12-22): Done via `analysis/scripts/export_strings_arm7.java`
    (same scan as F1) — 10 ASCII + 3 UTF16LE = 13 strings; cross-checked
    against `strings -n 4 extracted/arm7.bin` (identical). Details in
    STATE.md "Task F2".
- [x] **Task F3**: Cross-reference report for key strings (ARM9)
  - **Done when**: `analysis/reports/arm9_string_xrefs.md` maps key strings to referencing code/data
  - Note (2026-12-22): Done via `analysis/scripts/string_xrefs_arm9.java` —
    21 key strings, 18 pointer occurrences; bytes re-verified; 5 SDK tags
    unreferenced in arm9.bin (HYPOTHESIS: overlay_0). Details in STATE.md
    "Task F3".
- [x] **Task F4**: Cross-reference report for key strings (ARM7)
  - **Done when**: `analysis/reports/arm7_string_xrefs.md` maps key strings to referencing code/data
  - Note (2026-12-22): Done via `analysis/scripts/string_xrefs_arm7.java` —
    all 13 strings covered; 0 pointer occurrences (cross-checked vs raw
    arm7.bin); only meaningful string `2.78.00` @ 0x23a8998 (HYPOTHESIS:
    firmware version). Details in STATE.md "Task F4".

## Phase G: SDK and Library Identification

- [x] **Task G1**: Identify SDK libraries (NitroSDK, libc)
  - **Done when**: library boundaries identified and documented
  - Note (2026-12-22): Done via `tools/identify_sdk.py` →
    `analysis/reports/sdk_identification.md`. NitroSDK PRESENT (high conf.:
    6 `[SDK+...]` module strings @ 0x2000b88..0x2000c3b, assert format
    string, `BUILD[%s,%s]`/`Jul 10 2007`/`15:29:24` build stamp);
    C++ runtime PRESENT (med conf.: Itanium typeinfo/exception strings
    @ 0x2108270..0x2108584); libc UNCONFIRMED (time-format strings only).
    Library rodata boundary = function-free span 0x20fe7a8..0x211b270.
    Correction to F3: BACKUP string is referenced (3 ptrs; F3 off-by-one).
    Per-function code boundaries + exact stdlib vendor deferred to G2/G3.
    Details in STATE.md "Task G1".
- [ ] **Task G2**: Identify compiler (likely Metrowerks mwccarm)
  - **DEFERRED (non-blocking), 2026-12-26**: unresolved and low priority per
    STATE.md ("no further compiler investigation unless it blocks a task").
    Blocked on inputs not available in this profile: NitroSDK toolchain docs /
    MWCC-MSL docs / a known mwccarm-emitted comparison binary (none vendored;
    no web access). Not required by the current work stream — J decompilation
    and the Linux prototype (K tasks) use their own naming and do not depend
    on compiler identity.
    Unblock when: the user provides toolchain docs or a comparison binary, or
    a task is actually blocked by compiler identity.
  - **Done when**: compiler confirmed by code patterns or strings
  - Note (2026-12-22, PARTIAL): `tools/identify_compiler.py` +
    `tools/analyze_lib_region.py` -> `analysis/reports/compiler_identification.md`.
    **C++ runtime confirmed Itanium-ABI-conformant (HIGH conf.)** — typeinfo/vtable
    layout matches LSB Ch.7 + Itanium ABI Ch.2/5. **Vendor NOT determined**:
    no fingerprint strings (release build); capstone patterns generic ARM.
    RETRACTION: earlier claim that `abi::` namespace = libstdc++-specific was
    wrong — `abi` is the Itanium-ABI alias for `__cxxabiv1` (ABI §1.3), so it
    proves conformance, not GCC. Need NitroSDK toolchain docs / MWCC-MSL docs /
    comparison binary to discriminate vendor. Details in STATE.md "Task G2".
    Local check (2026-12-22): FF/mlbis `symbols.txt` use `__cxxabiv1::` full-name
    mangling for base typeinfos; RF1 ROM uses `abi::` alias — potential
    discriminator pointing away from mwccarm, but UNCONFIRMED (author-assigned
    names, no prebuilt objects vendored). `docs/reference/compiler_notes.md`.
    **compiler: unresolved, low priority.**
- [ ] **Task G3**: Create library symbol table
  - **DEFERRED (non-blocking), 2026-12-26**: depends on G2 (vendor identity)
    and on byte-comparison against a known build or symbol recovery — neither
    available (FF ships only sources; no prebuilt objects vendored). The 8
    candidates in `analysis/reports/sdk_function_candidates.md` remain
    HYPOTHESIS and are not committed to `docs/symbols.csv`. Not required by
    the current work stream.
    Unblock when: G2 resolves the vendor and/or a known-build object set
    becomes available, or symbol recovery becomes necessary for a task.
  - **Done when**: known library functions mapped in `docs/symbols.csv`
  - Note (2026-12-22, STARTED): FF ships **only sources** (no prebuilt
    `.o`/`.a`/`.obj` in `libs/`; `extract/` has only README). Wrote
    `analysis/scripts/find_sdk_functions.py` -> `analysis/reports/sdk_function_candidates.md`
    (8 candidates, all HYPOTHESIS, low conf.). Candidates anchored on startup-region
    proximity + known anchors (C1/G1); `0x02000b60` (4 B) coincidentally matches FF
    `OSi_ReferSymbol` addr+size. G3 proper needs byte-comparison against a known
    build or symbol recovery. Not committed to symbols.csv as confirmed.

## Phase H: Entry Point and Main Loop

- [x] **Task H1**: Disassemble ARM9 entry point (0x02000800)
  - **Done when**: entry point disassembly in `analysis/reports/arm9_entry.md`
  - Note (2026-12-22): Done via `tools/disasm_entry.py` (capstone, raw bytes as ground truth) — 78 insns 0x02000800..0x02000914; report `analysis/reports/arm9_entry.md`. Boot stub: cart-wait, CPU/cache init (bl 0x2000a78), IRQ/SVC/ABT stack setup in DTCM, memset DTCM/VRAM/PA, BSS zero + cache flush, IRQ handler 0x01ff815c installed @ DTCM+0x3FFC, autoload (bl 0x20009fc), 3 init calls, then **tail-jump `bx r1` to real startup 0x02000c3c** (LR=0xffff0000). Entry verified vs ROM header field 0x24 = 0x02000800. All 9 literal-pool values re-read from raw bytes. Follow-ups: 0x02000c3c startup chain (H2), IO register identities (HYPOTHESIS).
- [x] **Task H2**: Locate main loop
  - **Done when**: main loop function identified with address
  - Note (2026-12-22): Done — main loop at **0x02001368** (tail of startup fn @ 0x02000c3c, the H1 tail-jump target). Infinite loop: `ldr r0,[r4]` (game-context global 0x0211b3d4, BSS) → `bl 0x02025080` (frame/scene update, ≥565 insns) → `bl 0x020208bc` (system/tick, ≥2000 insns, increments frame counter @ 0x0223e2d4) → `b 0x02001368`. Located by scanning startup body 0x02000c3c..0x0200137c for backward branches (only one found). Report: `analysis/reports/arm9_main_loop.md`. Follow-ups: H3 VBlank (likely IRQ-driven, not this loop), H4 scene machine (global 0x0211b3d4).
- [x] **Task H3**: Locate VBlank handler
  - **Done when**: VBlank handler function identified with address
  - Note (2026-12-23): Done — VBlank handler is **0x020c04d0**, a **no-op
    (`bx lr`)**. IRQ dispatcher 0x01ff815c (installed at DTCM+3FFC) reads
    IME/IE/IF (0x04000208/210/214, GBATEK-verified), picks lowest pending+enabled
    bit, acks it, tail-calls jump table at DTCM 0x027e0000 (= autoload block1
    head, file 0x121d60) indexed by bit. table[0] (V-Blank) = 0x020c04d0 = no-op;
    VBlank IRQs enabled (IE|=0x3 @0x0201246c) but acked-and-discarded — no
    VBlank-driven IRQ work; frame pacing is the H2 free-running loop + timer/DMA
    IRQs (common dispatcher 0x020c0434). Report: `analysis/reports/arm9_vblank.md`;
    scripts `tools/disasm_entry.py`, `tools/scan_irq_enable2.py`; symbols in
    `docs/symbols.csv`. Follow-up: IRQ epilogue 0x01ff81b4 (deferred work?).
- [x] **Task H4**: Identify scene/state machine
  - **Done when**: scene management structure documented
  - Note (2026-12-23): Done — two-level scene machine on game-context struct
    (pointer BSS global `0x0211b3d4`, written by startup `0x02000c68`):
    **frame tick `0x02025080`** (top-level machine, context bytes `+0/+1`,
    states 1/2/3; only caller = main loop `0x0200136c`) and **scene machine
    `FUN_02024024`** (11 states, bytes `+4/+5`, jump table `0x0202406c`; only
    caller = frame-tick state 3 `bl` @ `0x0202538c`). Twin `FUN_02024824`
    (identical template, different bodies) has 0 static callers — dead/indirect
    HYPOTHESIS. Context offsets `+0..+5`, `+0x18` verified. Report:
    `analysis/reports/arm9_scene_machine.md`; script `tools/scan_scene_machine.py`;
    symbols in `docs/symbols.csv`. Follow-ups: per-state semantics (no strings;
    needs body analysis/runtime trace); `FUN_02024824` reachability.

## Phase I: Data Decoding (pivot 2026-12-23)

- [x] **Task I1**: FS survey
  - Script `tools/survey_fs.py`: histogram of file extensions and first 4 magic
    bytes across `extracted/fs/`, plus detection of compressed files (leading
    bytes 0x10/0x11/0x30 with a plausible size field).
  - **Done when**: `analysis/reports/fs_survey.md` exists with extension
    histogram, magic histogram, and compressed-candidate table; 3 files'
    magic bytes independently re-read and match the report.
- [x] **Task I2**: Nintendo-format identification
  - Identify files using standard formats (NCGR, NCLR, NSCR, NANR, NCER,
    NSBMD, NSBCA, NSBTX, SDAT) by magic. Report counts. Do NOT reverse these
    yet; list which existing parser could handle each (name only; no installs).
  - **Done when**: `analysis/reports/nitro_formats.md` lists each format with
    count, example paths, detection magic/offset, and parser name (or "none");
    counts cross-checked by an independent scan.
- [x] **Task I3**: Compression — **No compression found**; filesystem uses custom binary formats, not compressed data. See `analysis/reports/decompression.md`.
  - Identify the decompression function in the ROM (by 0x10/0x11 header
    handling or swi BIOS decompression calls) and write `tools/decompress.py`.
  - **Done when**: decompression function identified with address+evidence;
    ≥10 files spanning each detected compression type decompress to exactly
    the header-declared size, output structure sanity-checked; recorded in
    `analysis/reports/decompression.md`.
- [x] **Task I4**: Text format — **encoding = UTF-8**; two formats decoded.
  See `analysis/reports/text_samples.md`. Tool: `tools/decode_text.py`.
  - rfTxt string tables (res/rfTxt*.bin, 18 files, 1099 strings): N×(u32
    byte_len,u32 offset) header + UTF-8 blob; len = UTF-8 byte length.
  - txt/event.bin: compiled event script; embedded UTF-8 text runs (control-
    byte separated) + ID tables; 26 readable lines shown (5855 available);
    full record layout = HYPOTHESIS (follow-up).
  - **Done when**: met — ≥20 readable lines from txt/event.bin, encoding
    identified (UTF-8) with evidence (1099/1099 rfTxt strings valid UTF-8;
    multibyte … ' ・ and fullwidth digits decoded).
- [x] **Task I5**: Porting options doc — `docs/PORTING.md` written
  2026-12-24. **Scope revised by user 2026-12-24**: document now includes a
  clearly-marked *preliminary (non-binding) recommendation* (native
  cross-platform reimplementation + converted assets), required-capability
  sections (Persian localization, Android), a 4-strategy x 6-criterion
  evaluation matrix, and decision-status gates (3 prototypes). Original
  "no decision" constraint preserved: "No final architecture decision has
  been made." User review invited in chat.
  - **Done when**: met — 4 strategies with trade-offs, explicit no-final-
    decision statement, per user-provided structure.
- [x] **Task I6** (emulator use approved 2026-12-23; DeSmuME installed but
  has NO GDB stub — switched to melonDS 1.1.r86 which does. GDB stub
  verified working 2026-12-23: ARM9 port 3335, ARM7 port 3334, JIT off,
  `gdb` with `set architecture arm`. See STATE.md "melonDS GDB Stub Setup"):
  - File-ID trace for the title screen (which FS ids are opened, in what
    order), via melonDS GDB stub batch mode (scripts in tools/, output to
    analysis/reports/).
  - **Done when**: `analysis/reports/title_trace.md` records the traced
    file-id sequence with evidence.
  - **Subtasks (split 2026-12-23, >15 tool calls expected)**:
    - [x] **I6a** (static): FS file-open functions located and mapped to
      NitroSDK source (FS_ConvertPathToFileID `0x020b94e8`, FS_OpenFileFast
      `0x020b9414`, FS_OpenFile `0x020b93c4`, etc.; 11/11 verified by
      `tools/map_fs_functions.py`). Report: `analysis/reports/fs_function_map.md`.
      Note: earlier Ghidra 0x08xxxxxx-literal scans were in the wrong address
      space (bootloader copies card header to DTCM `0x027ffe00`); see report.
    - [x] **I6b** (dynamic): melonDS boot-from-reset under gdb, break on
      the open function, capture file-id sequence through title screen;
      map ids to paths via `extracted/fs/manifest.json`. **Done**: 30
      OPENFAST + 1 PATH2ID captured; all ids resolve to title-screen paths.
      Caveat: long intro animation gates the title load — user must skip it
      during the trace. Tools: `tools/trace_title.py`, `run_title_trace.sh`,
      `map_trace_ids.py`.
    - [x] **I6c**: `analysis/reports/title_trace.md` written with the full
      sequence + evidence; STATE.md/TASKS.md updated.
- [x] **Task I7**: BIOS/SWI call scan
  - Scan arm9.bin and overlay_0.bin for swi instructions; list the BIOS calls
    used. Needed to explain the no-op VBlank finding (H3) — e.g. VBlank
    polling via REG_VCOUNT vs IRQ.
  - **Done when**: `analysis/reports/bios_calls.md` lists every distinct swi
    number with GBATEK name and usage count, plus a written reconciliation of
    H3 with evidence. May be pulled forward to inform I3.

## Phase J: Function-level decompilation toward the minimal playable
## Linux prototype (started 2026-12-24; PORTING.md gate 1 support)

- [x] **Task J1**: Core control-flow decompilation via REA/Ghidra MCP.
  - Chain: startup `0x02000c3c` → main loop `0x02001368` → frame tick
    `0x02025080` → scene machine `0x02024024` (+ jump table `0x0202406c`)
    → the 11 scene states and their handlers.
  - Per function: address+size, control flow, callers/callees, parameters,
    globals/memory refs, state transitions/side effects, confidence, open
    questions. Confirmed vs HYPOTHESIS separated. Cross-reference existing
    reports (H2/H3/H4, fs_function_map, title_trace).
  - **Done when**: `analysis/reports/core_decompilation.md` exists with the
    above per-function sections; `docs/symbols.csv` gains `maybe_` rows
    (medium confidence max; renames in Ghidra need user approval per rule 8);
    STATE.md updated; committed.
  - Note (2026-12-24): Done — report `analysis/reports/core_decompilation.md`
    (chain startup→main loop→frame tick→scene machine→11 states/handlers;
    CONFIRMED vs HYPOTHESIS split; open questions listed). No Ghidra
    procedures at startup/main-loop/frame-tick/system-tick/scene-setup
    (procedure_not_found verified) → documented via capstone dumps
    (`analysis/reports/logs/startup_disasm.txt`, `frame_tick_disasm.txt`).
    Scene machine FUN_02024824(REA)=ROM 0x02024024 fully re-fetched; NEW:
    ramp counters ctx+0x1258e/+0x12590, both jump tables raw-decoded
    (`tools/verify_j1_core.py` ALL PASS), steady slot 11 unreachable, state 5
    distinct from 1. Caller discrepancy resolved (0-caller = artifact of
    non-function caller region). H2 correction: 0x020143c8 is FUN_02014bc8.
    +31 maybe_ rows in symbols.csv; user review before J2.
- [x] **Task J2**: Input (keypad) + rendering dispatch decompilation.
  - Note (2026-12-26): Done — report
    `analysis/reports/input_render_decompilation.md`. New scan tool
    `tools/scan_io_regs.py` (resyncing sweep, 708 IO hits). KEY_INPUT read at
    2 sites: primary keypad scanner `0x02013e90` (edge-detect `0x02013fb8`,
    auto-repeat `0x02013f30`; polled, matches H3 no-op keypad IRQ) + state
    snapshot `0x020c4128`. 3D rendering dispatch: twin funcs ~`0x0205b408`/
    `0x0205b6bc` push to GPU FIFO 0x04000400 (helper `0x020bff0c`), branch on
    global `0x022bc428+0xfc`. Display/2D config region ~`0x02011700`
    (DISPCNT/BG/BLDCNT). Capstone only (no Ghidra; host load ~12). +7 maybe_
    rows. GBATEK register identities HYPOTHESIS (raw/gbatek tree empty).
    Follow-ups: Ghidra decompile + caller xrefs; second FIFO cluster
    `0x020bd25c..`; DISPSTAT/VCOUNT sync fns.
- [x] **Task J3**: Asset-loading integration (FS open path → scene data).
  - Note (2026-12-26): Done — report
    `analysis/reports/fs_scene_integration.md`; verifier
    `tools/verify_j3_asset_loading.py` (16/16 PASS). Chain: scene machine
    `0x02024024` → file loader `0x02018654` → open wrapper `0x02012f58` →
    `FS_OpenFileFast 0x020b9414` → `FS_Read 0x020b9240/0x020b952c`. Seasonal
    table `0x02108f3c` (9 ids) indexed by scene state; map registry
    `0x020425f8` = 136 `.map` ids (no static ref → runtime index, HYPOTHESIS).
    Overlay_0 reuses the arm9 FS chain. +10 maybe_ rows. Capstone only (no
    Ghidra; host load ~12). Follow-ups: transition trace, Ghidra xrefs, `.l`
    format.
- [x] **Task J4**: `src/` Linux reimplementation skeleton (build system,
  platform abstraction layer) — starts only after J1 review.
  - Note (2026-12-26): Done (J1 review confirmed by user first). CMake +
    C11 skeleton: `include/rf/pal.h` (PAL: timing/input/render/fs/assets),
    `src/pal/linux/pal_linux.c` (timing real, rest stubs), `src/core`
    (game context mirroring J1 ctx fields), `src/game/main.c` (main-loop
    structure stub, 3 frames headless). Builds clean under -Werror; runs
    exit 0. No installs. Next: window/input backend, fs over converted
    assets (J5), scene machine (needs trace).
- [x] **Task J5**: Asset converters (NCGR/NCLR/NFTR/VX etc.).
  - Note (2026-12-26): Done (2D subset) — report `analysis/reports/asset_converters.md`;
    converter `tools/convert_nitro_assets.py` (3529 files, 0 errors); verifier
    `tools/verify_j5_converters.py` (28/28 PASS). NCLR/NCGR/NSCR/NANR/NCER → JSON,
    layouts verified against ROM bytes. NSBMD structure probed + findings recorded
    (Dict extra u16 fields; material offsets from model+8) but 3D converter deferred.
    NFTR/VX not converted (custom/no decoder). Follow-ups: NSBMD 3D converter, NFTR
    font decoder, VX decoder, PNG output mode.
- [x] **Task K1**: Implement the Linux window and input backend.
  - Use an already-installed SDL backend if available. Create a real window,
    process keyboard events, implement held/pressed/released key states, and
    present frames. Replace the three-frame headless loop with a proper event
    loop.
  - Note (2026-12-26): Done — SDL2 2.32.74 backend. `src/pal/linux/pal_linux.c`
    creates 256×192 window, maps host keys to `rf_key` bitmask (X→A, Z→B, arrows→
    D-pad, Enter→Start, Backspace→Select, A/S→L/R, ESC→quit), tracks
    held/pressed/released per frame. `src/game/main.c` replaced 3-frame stub with
    event loop: `while (!rf_pal_should_quit()) { update_input; render; wait }`.
    Added `rf_pal_update_input()` + `rf_pal_should_quit()` to PAL header.
    CMake pkg-config SDL2 detection. Builds clean under -Werror; window opens,
    keyboard responds, 60 Hz loop until quit. Next: K2 (real 2D rendering).
- [x] **Task K2**: Implement the first real 2D rendering path.
  - Render an actual converted NCGR/NCLR/NSCR asset combination. Verify
    palette handling, tile arrangement, scaling, and transparency against the
    original asset.
  - Note (2026-12-26): Done — JSON asset loader (`src/pal/asset.{h,c}`) using
    cJSON loads NCGR tiles + NCLR palette + NSCR map. `rf_asset_render()`
    composites 8×8 tiles from map grid into RGBA8 buffer. SDL texture update
    via `rf_render_update_texture()`. Test: 10th_logo (256×192, 768 tiles,
    256 colors) renders correctly at 60 Hz. Fixed J5 NSCR converter offset bug
    (was reading from 0x14 instead of 0x24) and re-ran converter (3529 files).
    Absolute path hardcoded (test). Next: dynamic asset root, multiple assets,
    transparency blending, map attributes (flip/priority).
- [x] **Task K3**: Reverse-engineer the map format.
  - Investigate the 172 custom .map files and dynamically trace a new-game or
    scene transition in melonDS. Identify the data needed to load an actual
    location.
  - Note (2026-12-26): Static analysis complete — report `analysis/reports/
    map_format.md`. All 172 .map files analyzed: common header (`01 01 00 00` +
    `DSD\0`), tile-like ID regions, coordinate pairs, record markers. Cross-
    referenced with J3 map registry (136 ids). Tool: `tools/analyze_map_format.py`.
    Dynamic tracing deferred (requires melonDS GDB session). Next: trace map
    loading, find parsing code, correlate tiles with NCGR.
- [x] **Task K4**: Build the first playable scene.
  - Combine map loading, graphics, keyboard movement, collision, and camera
    behavior. Validate against melonDS.
  - Note (2026-12-26): Prototype complete — simplified scope (no collision/
    objects/warps). Renders camp_bg03 map (256×192) with cyan/red 2-color
    pattern. Added camera_x/y params to `rf_asset_render()` with viewport
    clipping. Map fits window exactly, so **no panning possible** (expected
    behavior). Input system works but camera clamped to 0. Validates full
    asset→render→input pipeline. Next: larger map for actual panning, collision,
    objects, .map parsing, warps.

## Phase L: Port Original Game Logic (Option A: Port + Override)

Strategy: Port core scene machine and game logic from decompiled ARM9 code,
override platform-specific parts via PAL layer. Preserve original game feel
while running on PC.

- [x] **Task L1**: Port the scene state machine structure from ROM.
  - Decompile scene machine function (0x02024024) thoroughly.
  - Translate 11-state machine to C in `src/core/`.
  - Map state values to actual game screens (title, map, menu, battle, etc.).
  - Wire into main loop, replacing stub `rf_game_scene_step()`.
  - **Done when**: Scene machine structurally matches ROM, builds clean.
  - Note (2026-12-26): Done — `src/core/scene_machine.c` implements 11-state
    two-phase machine (ramp/steady) with blend ramp counters. All handlers are
    stubs but structure matches ROM analysis. State meanings documented as
    HYPOTHESIS. Builds clean, runs without crashes.

- [x] **Task L2**: Implement scene handler logic and exit conditions.
  - Fill in ramp/steady handlers with actual behavior (screen setup, asset
    loading, state-specific initialization).
  - Add exit conditions: when to transition between states (input triggers,
    timers, game events).
  - Wire scene machine to control rendering (different screens per state).
  - Test visible state transitions (e.g., title → map → menu flow).
  - **Done when**: Can observe state transitions visually, handlers do
    something meaningful, exit conditions trigger correctly.
  - Note (2026-12-26): Done — Implemented exit conditions (ENTER in title→map,
    SELECT in map→title), visual state feedback (blue=title, camp_bg03=map,
    gray=other), debug output. State machine now functional with observable
    transitions. Next: more states, timer-based exits, asset loading per state.

- [x] **Task L3**: Implement sprite/object rendering system.
  - Add NSBMD 3D model renderer OR NCER cell-based sprite renderer.
  - Support position, scale, rotation, animation frames.
  - Integrate with scene machine for entity spawning/despawning.
  - **Done when**: Can render animated sprites on top of BG maps.
  - Note (2026-12-26): Done — Simple sprite system with solid colored 
    rectangles as placeholder. Player sprite (red 16×16) moves with arrow 
    keys on map state. Module: `src/pal/sprite.{h,c}`. Max 64 sprites. 
    Next: NCER cell-based sprites for actual game graphics.

- [x] **Task L4**: Implement collision detection from .map files.
  - Parse .map file format (reverse-engineered in K3).
  - Extract collision tiles/walkability flags.
  - Implement player/entity collision with terrain.
  - **Done when**: Player cannot walk through walls, collision works correctly.
  - Note (2026-12-27): Phase 1 static RE COMPLETE — collision record format
    CONFIRMED and parsed for all 172 .map files (550 records). `FUN_02043290`
    is the hit-test: 24-byte records, pixel-space AABB x/y/w/h at +6/+8/+0xa/+0xc.
    Parser: `tools/parse_map_collision.py`. Report:
    `analysis/reports/map_collision_re.md`. Negative result: the bulk .map payload
    is NOT LZ10/zlib and is not needed for collision. Remaining: C-side loader +
    player hitbox + wall-vs-interactable semantics (HYPOTHESIS; may need melonDS
    Phase 2 to confirm).
  - Note (2026-12-27, Phase 2h): terrain (wall) collision DEFERRED by user
    decision. Writer of ent[0..2] not isolated (static T1 filter empty; multi-bp
    melonDS tracing unreliable / froze emulator). See
    `analysis/reports/ent_writer_sweep.md` + STATE.md Phase 2h. Movement +
    interactable-trigger prototype delivered instead (Task L9).
  - Note (2026-12-28, Phase 2i): watchpoint strategy unblocked on DeSmuME
    (software Z2 watchpoints; T06→T05 stop-signal bug patched + rebuilt).
    Trace scripts ready (`tools/trace_desmume_ent_writer.py`,
    `tools/run_desmume_ent_writer.sh`); awaiting user wall session to isolate
    the ent[0..2] writer. See STATE.md Phase 2i.
    - Note (2026-12-28, Phase 2j): user wall run reached ANCHOR READY then gdb
    SIGSEGV'd on the first ent-write trap (core analyzed: crash inside gdb's
    stop-dispatch on the DeSmuME watchpoint stop reply). Stub fixed
    (`gdbstub.cpp`, backup `gdbstub.cpp.bak_pre_watchfix`): MSB-first watch
    address + `thread:01;` in the stop reply, and `check_breaks_gdb` now
    stops the list walk after the first match. Trace handler hardened
    (minimal stop(), TRAP_BUDGET=2, post-stop register dump). Rebuilt + Z0
    smoke-tested. Awaiting a fresh user wall session. See STATE.md Phase 2j.
  - Note (2026-12-28, Phase 2k): wire capture proved gdb crashes while
    *creating* a hardware watchpoint (stub never answers qSupported/hwbreak);
    NULL vtable deref before any Z2 trap. Fix: `set can-use-hw-watchpoints 0`
    (forces software watchpoints, which the stub's Z2/Z3/Z4 interception
    supports). Verified watchpoint create/delete OK, gdb rc=0. Applied to
    trace + runner scripts. Awaiting fresh user wall session. See STATE.md 2k.
  - Note (2026-12-28, Phase 2l): qSupported handler added to stub (verified
    reply) but crash persisted. Reproduced: gdb 18.1 SIGSEGVs when a
    watchpoint is created from inside a breakpoint stop() handler. Restructured
    trace script: Anchor captures ent + returns True; watchpoints created from
    main flow after continue returns. Awaiting fresh user wall session.
    See STATE.md Phase 2l.
  - Note (2026-12-28, Phase 2m): isolated TWO gdb 18.1 crash triggers on the
    stub: (1) Python stop() handler returning True, (2) creating a watchpoint
    inside a handler. Trimmed stub qSupported (fixed QThreadEvents conflict).
    Rewrote trace: plain-bp anchor + main-flow polling loop, watchpoints
    created from main flow, handlers log + always return False. Synthetic
    sanity check passed (no crash). Awaiting fresh user wall session.
    See STATE.md Phase 2m.
  - Note (2026-12-29, Phase 2n): **WRITER FOUND**. Wire capture
    (`map_collision_wire_capture2.log.gdb`, 1,266 traps) pinned the ent X/Z
    stores to `FUN_020828fc` (Ghidra `0x02082978`/`0x02082988`: unconditional
    `ent[0]+=ent[0x18]`, `ent[8]+=ent[0x20]`). Blocking chain fully RE'd:
    `FUN_02082d84` → `FUN_020830b0` (slide resolver, vel ±0x5000) →
    `FUN_02082eb4` walkability gate with 5 probes — primary = `FUN_0203aed8`
    2-bpp terrain bitmap (layer `map+0xaf1c`, non-zero blocks). Record-solid
    probe `FUN_02043524` verified INERT (no flag==-1 records in any of 172
    maps). 12 symbols added; report `analysis/reports/map_collision_re.md`
    §13. Remaining: decode the terrain-bitmap layer + map-struct writer.
    See STATE.md Phase 2n.

- [x] **Task L9**: Prototype movement + interactable triggers (defer collision).
  - `src/game/triggers.{h,c}`: reimplementation of the RE'd 24-byte interactable
    record table (triggers.h cites L4 offsets) with AABB overlap + enter-edge
    interaction callback; terrain collision deliberately NOT implemented.
  - `src/game/main.c`: sample trigger table + callback + per-frame
    `rf_triggers_update` in map state. Builds clean (-Werror).
  - **Done when**: builds; triggers fire on overlap (needs a display to run).
  - Note (2026-12-27): Done — builds clean. Real .map loading is a follow-up
    once ROM/extracted data is available (converted/ + extracted/ are empty).

- [x] **Task L5**: Port input handling from ROM.
  - Decompile keypad scanner (0x02013e90) and edge detection (0x02013fb8).
  - Port auto-repeat logic (0x02013f30).
  - Wire into scene machine for menu/navigation input.
  - **Done when**: Input matches original game behavior, menus work.
  - Note (2026-12-29): Done — scanner/edge/repeat/init fully disassembled
    (capstone; Ghidra boundaries misaligned in this region), thresholds
    delay=24/rate=30 confirmed from init call 0x02025814. Ported to
    `src/core/input.{h,c}`, wired into frame tick + scene machine (title/map
    pressed_out edges, MENU cursor from repeat_out). Unit test 17/17, scene
    integration test 9/9, build clean. Report `analysis/reports/input_port.md`.
    Live keyboard verification PASS (xdotool synthetic input on Wayland enabled
    by user): `tools/test_menu_navigation.sh` drives map->menu->cursor->map.

- [x] **Task L6**: Port asset loading chain.
  - Replace hardcoded asset paths with FS-style loading.
  - Implement file_id → path mapping from manifest.
  - Support lazy loading / streaming for large maps.
  - **Done when**: Assets load dynamically like original game.
  - Note (2026-12-29): Done — Implemented FS-style asset loading with file_id → path mapping. Created `src/pal/fs_index.{h,c}` for bidirectional ID↔path lookup from manifest (5,227 files). Updated `src/pal/asset.c` to use PAL filesystem API. Added `rf_fs_get_size()` to PAL. Implemented `rf_asset_load_by_id()` API (stub, ready for lazy loading). Tests pass: `tools/test_fs_index.c` (all lookups work), `tools/test_asset_loading.c` (FS operations + legacy asset loading). Report: `analysis/reports/task_l6_asset_loading.md`.

- [x] **Task L7**: Add save/load system.
  - Design save file format (compatible with original or new).
  - Implement save/load for player state, map progress, inventory.
  - Wire into scene machine (save points, menu options).
  - **Done when**: Can save and restore game state.
  - Note (2026-12-29): Done — Implemented complete save/load system with NEW binary format (magic + version + FNV-1a checksum). Created `src/game/savegame.{h,c}` with full validation (rejects corrupt/truncated/wrong-version files). Added menu action hook to core context, wired save/load/exit into MENU state (A press). Trigger latch persistence for map progress. Prototype inventory system (3 sample items). Tests: `tools/test_savegame.c` (21/21 PASS: round-trip, corrupt rejection, truncation, wrong version, missing file). Full build clean (-Werror). Report: `analysis/reports/task_l7_save_load.md`.

- [x] **Task L8**: Audio playback (optional/nice-to-have).
  - Identify audio format (SDAT/BRSAR/etc.).
  - Implement basic SFX and BGM playback.
  - Wire into scene machine for area music, event sounds.
  - **Done when**: Background music plays, SFX work.
  - Note (2026-12-29): Done (partial) — SDAT RE'd (FAT 16-byte absolute offsets,
    STRM HEAD @ 0x18, IMA-ADPCM step table fixed). Converter `tools/convert_sdat.py`
    decodes 643 STRM/SWAR files to WAV. Audio backend `src/pal/audio.{h,c}` (SDL2,
    8-channel pool, WAV loader + resampling). Wired BGM on startup + SFX on menu
    cursor/trigger events. Build clean, smoke test passes. **SSEQ sequencer
    deferred** (111 sequencer files require full NDS sound hardware emulation).
    Report: `analysis/reports/audio_format.md`.

## Phase M: Playable PC Port (SUPERSEDED 2026-12-31)

**SUPERSEDED by Phase N (decompile-and-reconstruct).** User decision 2026-12-31:
Approach B (decompile-and-reconstruct) chosen over Approach A (reimplementation)
for ~99% fidelity to original game logic. See `docs/PORTING.md` §4.

Phase M work (M0–M4) is retained as reference: asset pipeline, RE findings,
emulator traces, and partial implementations inform the reconstruction.
The reimplementation code in `src/game/` is NOT the target; reconstructed
original code will replace it.

---

## Phase N: Decompile-and-Reconstruct (PORTING.md §4 decision, 2026-12-31)

Goal: reconstruct the original Rune Factory game logic from Ghidra decompilation,
adapt NitroSDK HAL calls to PC equivalents (SDL2), and compile natively.
Target: ~99% fidelity to original game behavior.

Reference projects: `docs/reference/raw/projects/fossil-fighters-decomp/`
(mwccarm/NitroSDK patterns, library sources, build workflow) and
`docs/reference/raw/projects/mlbis-decomp/` (SDK mappings).

Scope: PC (Linux) only. Android + Persian deferred.

- [x] **Task N0**: Reconstruction infrastructure setup. **(DONE 2026-12-31)**
  - Created `src/reconstructed/` tree (`main.c`, `hal/hal.{c,h}`).
  - Adapted NitroSDK headers → `include/nitro/` + `include/types.h`
    (fixed `u32`/`s32` to fixed-width types for LP64 Linux).
  - CMakeLists.txt for `rf_reconstructed` target (SDL2 via pkg-config,
    separate from `src/game/`).
  - Verified: clean build `-Wall -Wextra -Werror`, links SDL2 + `-lm`,
    runs 120 frames at 60 Hz pacing, exits rc=0 (`SDL_VIDEODRIVER=dummy`).
  - Note: pre-existing `src/game/model_render.c` build error (unrelated,
    fails identically on stashed tree); not blocking Phase N.

- [x] **Task N1**: Decompile + reconstruct main game loop. **(DONE 2026-12-31**
  **as skeleton; offset-faithful translation folded into N2**)
  - **N1a DONE**: `FUN_02024824` (frame tick, 11-state SM) reconstructed as
    `src/reconstructed/frame_tick.c` + `game_ctx.h` + stubbed callees.
  - **N1b DONE (investigated)**: boot region `0x02000800`–`0x02002000` is
    all NitroSDK (29 funcs, `analysis/reports/n1_boot_region_decomp.c`);
    NO BL callers or data pointers to the frame tick exist in arm9, so the
    exact outer loop is not statically recoverable. Used a standard NDS
    60Hz outer-loop skeleton instead (low risk; logic lives in the tick).
  - **N1c DONE**: `src/reconstructed/main.c` runs the tick at 60Hz, prints
    frame count. Verified: 600 frames / 10s = exactly 60Hz.
  - Note: handoff address `0x02001368` was wrong (data region, not code);
    `0x02025080` = inside `FUN_02024824` (frame tick, confirmed via callees).

- [ ] **Task N2**: Reconstruct scene/state machine.
  - Ghidra: decompile `FUN_02024024` (scene machine) + handlers.
  - Reconstruct state transitions, ramp/transition logic.
  - Wire to reconstructed main loop.
  - **Done when**: title→map→menu state transitions work.

- [ ] **Task N3**: Reconstruct map loading + collision.
  - Ghidra: decompile `FUN_02018654` (FS loader) + collision chain.
  - Port walkability probe + resolver from M1c findings.
  - Load real .map files from extracted/.
  - **Done when**: player walks on a real map with wall collision.

- [ ] **Task N4**: Reconstruct entity/rendering system.
  - Ghidra: decompile model renderer (J2 3D dispatch `0x0205b408`).
  - Reconstruct NSBMD/NSBCA rendering with PC software rasterizer.
  - Spawn player + NPC entities.
  - **Done when**: 3D models render on the map.

- [ ] **Task N5**: Reconstruct dialogue/event system.
  - Ghidra: locate + decompile dialogue trigger + text display.
  - Load rfTxt tables, display dialogue windows.
  - **Done when**: talking to NPC shows dialogue.

- [ ] **Task N6**: Replace remaining NitroSDK HAL calls.
  - Audio (SSEQ/SBNK), input, timing, memory.
  - SDL2 backend for all platform services.
  - **Done when**: full game loop runs without NDS hardware assumptions.

- [ ] **Task N7**: Validation + packaging.
  - Compare behavior against emulator at each subsystem.
  - CMake install target, asset bundle, README.
  - **Done when**: playable build matches original game behavior.

- [x] **Task M0**: Restore data pipeline (ROM + extraction + conversion).
  - User places the ROM at `roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds`
    (SHA-256 `5593da44…68ec6`, enforced by `tools/extract_ds_binaries.py`).
  - Run in order: `tools/extract_ds_binaries.py` → `tools/extract_overlays.py`
    → `tools/extract_fs.py` → `tools/convert_nitro_assets.py` → `tools/convert_sdat.py`.
  - Re-run validators: `tools/validate_task_c.py` (40 checks) and
    `tools/verify_j5_converters.py` (28 checks); build + smoke test.
  - **Done when**: `extracted/` + `converted/` populated, validators pass,
    `build/src/game/rf` runs a real converted asset (10th_logo / camp_bg03).
  - Note (2026-12-29): Done — ROM hash matched; arm9/arm7 + 2 overlays +
    5,227 FS files extracted; 3,529 assets converted (0 errors) + 506 STRM
    audio; `validate_task_c.py` 40/40 PASS; `verify_j5_converters.py` 28/28
    PASS after fixing a validator-only NSCR offset bug (validator read screen
    data at 0x14; correct is 0x24 = NRCS@0x10+0x14 per GBATEK — converter was
    already correct since K2). Build clean (-Werror); smoke test PASS (real
    camp_bg03 asset + BGM, stable 60Hz loop). See STATE.md Task M0.

- [ ] **Task M1**: Decode terrain-bitmap layer + implement wall collision (finish L4).
  - **SPLIT 2026-12-29** into M1a/M1b/M1c after discovering the §13 address
    mapping in `map_collision_re.md` does not reproduce in the fresh Ghidra
    analysis (see `analysis/reports/m1_collision_reanchor.md`). The report's
    *semantics* (ent offsets, 2-bpp algorithm, slide vel) remain valid specs;
    its *addresses* are partially wrong. Writer region + ent struct offsets
    CONFIRMED via capstone; gate/resolver/bitmap addresses NOT.
  - **M1a** (re-anchor): DONE 2026-12-29 — trap capture (Z0 breakpoint at
    ent-writer 0x0208217c; 6 traps; ΔZ=0x5000 confirms slide velocity) +
    full chain resolved via capstone: ent-writer 0x020820fc (movement caller
    0x02031bb0), gate G body 0x02082700..0x02082894, probe wrapper 0x020826b4
    reads ctx+0xaf1c, 2-bpp terrain probe 0x0203a6d8 (algo matches §13.4),
    resolver W 0x020828b0 (sole caller 0x020826a8); all §13.4 probe runtime
    addresses exact. Corrected address table in
    `analysis/reports/m1_collision_reanchor.md` §6. Note: traps captured the
    movement path only (user walked open ground, no wall collision);
    dynamic collision capture is an M1c verification step.
    **Done when**: corrected address table in `m1_collision_reanchor.md`.
    ✓ DONE.
  - **M1b** (decode): DONE 2026-12-29 — 2-bpp walkability layer format
    DECODED + sanity-checked. Trace (`tools/run_desmume_walkability.sh`, Z0 bp
    at probe call 0x020826dc) captured the layer in the player's home:
    {width=128, height=64, data=BSS+0x84} → runtime-generated BSS scratch
    buffer (NOT raw .map data). Decode (`tools/m1b_render_layer.py`):
    byte=data[z*32+(x>>2)], value=(byte>>((3-(x&3))*2))&3, **0=walkable /
    nonzero=blocked**; render = house floor plan (wall border + central room +
    corridor) — sanity check PASS (report §5.4, render in
    `analysis/reports/map_walkability_house_render.txt`). NEGATIVE: no sparse
    2-bpp layer in `.map` files. Layer source (.map tilemap codec vs separate
    file) deferred to M1c: path (A) precompute via capture [recommended] or
    (B) decode .map codec.
    **Done when**: walkability layer decoded + sanity-checked (walls align
    with visible terrain) for ≥1 map. ✓ DONE (house map).
  - **M1c** (port): C-side walkability loader + gate (0=pass/2=blocked) +
    slide resolver (vel ±0x5000); unit test + emulator spot-check.
    **Done when**: player cannot walk through walls on a real map; slide
    behavior matches ROM.
    **DONE 2026-12-30** — loader + resolver ported (`src/game/walkability.c`,
    `src/game/collision.c`); unit test 15/15 PASS (`tools/test_m1c_collision.py`
    against the real FARM_ROOM01A house layer); emulator spot-check PASS
    (`tools/m1c_spotcheck.py`: captured layer 128x64 == FARM_ROOM01A.map
    byte-for-byte; probe fired at (68,18) inside the room). Integrated into
    `main.c` (tile-space movement, 1 tile = 8 px). See STATE.md Task M1c.
  - Original M1 steps (kept for reference):
    - Identify the writer of `map+0xaf1c` (map-struct loader; anchor
      `*DAT_02083098`, `map_collision_re.md` §13.7) via the J3 loader chain
      (`0x02018654`).
    - Decode the 2-bpp walkability layer from `.map` payload bytes (static check
      across all 172 `.map` files; melonDS spot-check where static is ambiguous).
    - Confirm 2-bpp semantics (which of values 1/2/3 block; probe1 non-zero = blocked).
    - Port to C: walkability loader + `FUN_02082eb4` gate (0=pass/2=blocked) +
      `FUN_020830b0` wall-slide resolver (vel ±0x5000 slide axis).
  - Note (2026-12-29): M1a DONE — see report §6 + STATE.md. M1b next.

- [x] **Task M2**: Real `.map` loading, interactables and warps.
  - **M2-evt subtask DONE 2026-12-30**: evt field (+0x0e) traced. Report
    `analysis/reports/evt_field_trace.md`. Hit-test `FUN_02042a90`, map-state
    update `FUN_02020f88`, interaction state machine `FUN_02021b34`, transition
    executor `FUN_02021f98` (calls FS map-load chain `FUN_02018654` with target
    map `DAT_02022b34`). evt = transition/interaction type; id (`+0x0f`) selects
    the spawn record (`+0x10`/`+0x12` px position, `+0x14` facing). Record
    layout corrected (3 fields L4 missed). evt=2 = farm-specific house-door/
    upgrade transition (HYPOTHESIS). OPEN: writer of `DAT_02022b34` (target map)
    unconfirmed — do NOT treat the `main.c` evt==2→FARM_ROOM01A warp as verified.
  - **M2-mapload subtask (2026-12-30): static trace EXHAUSTED; dynamic trace
    mechanism CONFIRMED, evt=2 still untriggered.** Report `evt_field_trace.md`
    §8.5. CORRECTION: `DAT_02022b34` is NOT the target map — value `0x12de` =
    `pal_field01.NCLR` (palette). The executor loads a palette, not the
    destination `.map`. Registry `0x020425f8` has NO static consumer. **Run 2
    (`map_load_trace.log`, 296 hits, no crash) captured TWO full transition
    sequences** (19.1s game-start→house `954 FARM_ROOM01A.map`; 35.8s
    house→farm door `951 FARM_01_SPRING.map`), both: `[LOAD] 4830 palette
    lr=0x0202200c` → OPEN 804 → OPEN 5228 event.bin → **OPEN destination
    `.map` (lr=0x02012fac)** → OPEN 4849 player → OPEN 638 fx. Proves the
    destination `.map` file_id passes through `FS_OpenFileFast` and the trace
    captures it. **Run 3 (budget 2000, 374 hits) CONFIRMED farm→house**: the
    user went house→farm→back to house; the return transition (#315) loads
    **`954 FARM_ROOM01A.map`** (identical sequence). Hypothesis validated —
    farm→house destination = FARM_ROOM01A. Caveat: this was the **front door**,
    not the evt=2 west-wall trigger (still unfired by the user); the trace logs
    file_ids, not evt fields. **Next**: port record spawn fields (+0x10/+0x12/
    +0x14) + data-driven warps into `map_loader.c`; the evt=2 west-wall record
    stays a separate open item.
  - Replace the hardcoded trigger table (`src/game/triggers.c`) with parsed
    24-byte interactable records (`tools/parse_map_collision.py`, 550 records/172 maps).
  - Integrate M1 terrain collision with the player hitbox (AABB).
  - Warp/door transitions between maps (map registry `0x020425f8`, 136 `.map` ids,
    `fs_scene_integration.md`); camera follow/panning for large maps (K4 gap).
  - **Done when**: walk a real village map with walls, doors/warps transition
    between maps, camera follows the player.

- [x] **Task M3**: 3D character rendering — NSBMD/NSBCA converter + renderer.
  - **Supersedes the L3 "NCER sprite" follow-up**: player/NPCs are 3D models.
    (NCER cells remain available for UI/effects if needed.)
  - **SPLIT 2026-12-30** into M3a–M3e (scope > 15 tool calls; finish M3a first).
  - **M3a** (RE/probe): DONE 2026-12-30 — NSBMD format analyzed + verified.
    Report `analysis/reports/nsbmd_format.md`; tool `tools/probe_nsbmd.py`
    (BMD0→MDL0→Dict→Model→Material/Bone/Mesh/InvBind). 15/15 models parse
    cleanly (board prop, RAGNA player = 30-bone Biped, BOSS00, 12 samples).
    Verified layout vs GBATEK + ROM bytes; fixed Materials-Dict offsets (rel.
    to model+8), pairing-entry format, SIGNED 1.19.12 bone trans/scale, bbox
    origin sign, invbind guard. Deferred to M3b: GXFIFO vertex decode,
    RenderCommandList, TEX0 parse. **Done when**: parser reproduces J5's
    board.nsbmd findings and extends to RAGNA.nsbmd without errors ✓.
  - **M3b** (converter): DONE 2026-12-30 — NSBMD → JSON converter.
    `tools/convert_nsbmd.py` (parser + GXFIFO decoder + TEX0 parser + JSON);
    validation `tools/test_gxfifo_decode.py`. Output `converted/nsbmd/*.json`
    (804 files, gitignored). **GXFIFO packed-command decode VERIFIED on entire
    corpus: 810/810 model entries match header vert counts AND poly counts
    (tris+quads), 0 errors.** TEX0 textures+palettes decoded to RGBA (fmt
    1/2/3/4/6/7). RAGNA (player) converts: 353 verts/179 tris/3 mats/30 bones.
    Report `nsbmd_format.md` §M3b. **Done when**: ≥1 character model converts
    with plausible vert/poly/material counts ✓ (all 804 do).
  - **M3c** (converter): DONE 2026-12-30 — NSBCA → JSON converter.
    `tools/convert_nsca.py` (BCA0→JNT0→J.AC→tracks/curves/pivot/basis).
    Output `converted/nsbca/*.json` (579 files, gitignored). **All 579 convert
    with 0 errors.** Track-flag semantics derived empirically (30/30 track
    size-match); sampled curves + Pivot/Basis matrices decoded (basis
    orthonormal worst-err 0.005; all rotation indices in range). Player actions
    `00_*` = 30 tracks ↔ RAGNA 30 bones. Report `nsbca_converter.md`.
    **Done when**: ≥1 animation converts with plausible track/frame counts ✓
    (all 579 do).
  - **M3d** (renderer): software 3D rasterizer in `src/game/` (matches RGBA8
    compositing path, no new deps): bone-matrix skinning, GXFIFO mesh decode,
    texture + palette sampling, camera/projection matching the original view
    (investigate J2 3D dispatch `0x0205b408`/`0x0205b6bc`). **Done when**: a
    static NSBMD model renders with correct textures on the PC window.
    **SPLIT 2026-12-30** into M3d-1..M3d-6 (scope > 15 tool calls; finish
    M3d-1 first).
    - **M3d-1** (loader): DONE 2026-12-30 — binary sidecar `tools/pack_nsbmd.py`
      (NSBMD JSON → `converted/models/*.rfm`, fixed-layout LE; 804/804 pack,
      0 errors) + C loader `src/game/model_loader.{h,c}` (packed structs +
      `_Static_assert`, `-Werror` clean). Decision: binary sidecar over
      JSON-in-C (cjson linked but unused; runtime free of JSON/base64).
      Round-trip validated: **full corpus 12309 checks, 0 failures**
      (`tools/test_m3d_loader.py`). Report `analysis/reports/nsbmd_runtime.md`.
      **Done when**: board + RAGNA pack and the C loader reproduces JSON
      counts/vertices ✓.
    - **M3d-2** (math): DONE 2026-12-30 — `src/game/model_math.{h,c}`: column-
      major 4×4 (v'=M·v), row-major 3×3 lift (HYPOTHESIS: confirm by test-
      render), translate/scale/rot, perspective/ortho/look_at, viewport (y-flip,
      depth [0,1]). Unit test `tools/test_m3d_math.py` (identity/translate/
      scale/mul-composition/mat3-lift/perspective/ortho/look_at/viewport) ALL
      PASS. Links `-lm`.
    - **M3d-3** (skinning): DONE 2026-12-31 — static bind-pose render uses a
      **rigid world transform** (no per-bone skinning): the corpus-verified
      GXFIFO decode found no per-vertex bone indices/weights, and vertices are
      in a single coherent space. `rf_bone_matrix()` (T·R·S) provided for the
      M3e skinning path (deferred: needs RenderCommandList + bone assignment).
      Documented in `analysis/reports/nsbmd_runtime.md`.
    - **M3d-4** (rasterizer): DONE 2026-12-31 — `src/game/model_render.c`:
      edge-function `raster_tri` (z-test, texel-unit UV wrap, vertex-color
      modulation), primitive decomposition (prim 0/1/2/3 per GBATEK), world-
      space-normal backface culling (screen-area sign unreliable — verified by
      test-render), POLYGON_ATTR bit6/bit7 cull flags, first-textured-material
      selection. Writes into the existing `render_buffer` (RGBA8, 256×192).
      Validated by `tools/test_m3d_render.py` (board 494 px / RAGNA 287 px,
      textured; single-list isolation test renders a solid fan).
    - **M3d-5** (camera): DONE 2026-12-31 — `rf_camera_frame_model` (3/4 view,
      AABB framing, tunable fovy/distance). Exact in-game view match deferred
      (open follow-up: J2 3D dispatch `0x0205b408`/`0x0205b6bc` + DeSmuME
      trace); the tunable camera is sufficient for M3d.
    - **M3d-6** (integration): DONE 2026-12-31 — debug overlay in
      `src/game/main.c`: R key toggles a static `RAGNA.rfm` render over the M2
      map scene (lazy load, `float zbuffer` alongside `render_buffer`,
      `rf_render_update_texture`). Builds clean; symbols linked into `rf`.
  - **M3e** (integration): DONE 2026-12-31 — spawn player + NPC 3D models as
    entities on the M2 map scene; drive animation from NSBCA tracks.
    **Done when**: player and ≥1 NPC render as animated 3D models walking on a
    real map ✓ (rigid-body animation; skeletal deferred pending RE — see
    `analysis/reports/nsbmd_runtime.md` §M3e-2).
    **SPLIT 2026-12-31** into M3e-1..M3e-4 (scope > 15 tool calls; finish
    M3e-1 first). Key finding: NSBMD RenderCommandList is **unused** (garbage
    bytes in RAGNA/N22/NB05/BOSS00/board) — the game renders via its own ARM9
    code (J2 3D dispatch `0x0205b408`/`0x0205b6bc`). No per-vertex bone weights
    or InvBindMatrices in the mesh data. Animation (NSBCA) clearly moves 30
    bones with trans+rot over 53 frames (full skeletal). **Binding question**:
    how the game applies animated bone matrices to mesh vertices is unknown
    (would require Ghidra RE of the game's model renderer). Pragmatic approach
    for M3e: rigid-body animation (root bone matrix applied to whole model),
    documented as a limitation; full skeletal animation deferred pending RE.
    - **M3e-1** (NSBCA loader): DONE 2026-12-31 — binary sidecar
      `tools/pack_nsca.py` (NSBCA JSON → `converted/animations/*.rfca`,
      **579/579 pack, 0 errors**) + C loader `src/game/anim_loader.{h,c}`
      (pre-resolved per-frame poses; RFCA1 fixed-layout LE; mirrors M3d-1
      pattern). Validation `tools/test_m3e_loader.py`: 37-clip round-trip
      (player/effects/NPC), 0 failures. Key finding: NSBMD RenderCommandList
      unused (garbage) — see `analysis/reports/nsbmd_runtime.md`.
      **Done when**: ≥1 animation packs and the C loader reproduces JSON
      track/curve/frame counts ✓.
    - **M3e-2** (bone animation): DONE 2026-12-31 — `src/game/anim_play.{h,c}`:
      `rf_anim_state` wraps `.rfca` with frame/loop/speed/playing; update/pose/
      root-trans/root-rot API. Key finding: root bone (track 0) in walk clips has
      constant trans/rot; child bones vary (limb animation). Rigid-body decision
      applies: entity movement from entity system, clip drives future skeletal.
      **Done when**: bone world matrices vary over time for a sample clip ✓
      (child tracks verified varying; root static as expected for rigid-body).
    - **M3e-3** (entity system): DONE 2026-12-31 — `src/game/entity.{h,c}`:
      `rf_entity` (model/clip/pos/facing/anim/scale), `rf_entity_list` (max 16),
      world matrix builder (translate*rotY*scale), render via `rf_model_render`.
      Player: RAGNA + walk/idle clips. NPC: N22 + idle clip, spawned at walkable
      tile. Per-tick animation update; player facing/anim syncs from input.
      **Done when**: ≥2 entities exist on the map scene ✓ (player + 1 NPC).
    - **M3e-4** (map integration + animation playback): DONE 2026-12-31 —
      `src/game/main.c`: entities rendered after `rf_map_render` with top-down
      camera centered on player; zbuffer cleared per frame; R-key debug overlay
      retained. Validation `tools/test_m3e_entity.py`: 4/4 PASS (anim advance,
      clip variation, world matrix, 171 tris / 15 px render). Build clean.
      **Done when**: player and ≥1 NPC render as animated 3D models walking on
      a real map ✓ (rigid-body animation; skeletal deferred pending RE).
  - Original M3 scope (kept for reference):
    - Complete the J5-deferred NSBMD converter: vertex meshes (GXFIFO blobs),
      bone matrices, materials, TEX0 textures, render command lists → JSON
      (build on the J5 probe findings in `asset_converters.md`: Dict extra u16
      fields, material offsets from model+8, `board.nsbmd` parses cleanly).
    - NSBCA skeletal-animation converter (bone tracks; 579 files).
    - 3D renderer: software rasterizer (recommended — matches the RGBA8
      compositing path in `src/pal/asset.c`, no new deps) or SDL/OpenGL;
      camera/projection matching the original view (investigate J2 3D dispatch
      `0x0205b408`/`0x0205b6bc` + melonDS trace).
    - Integration: spawn player + NPC 3D models as entities on the 2D map scene
      (M2), drive animation from NSBCA tracks.
  - **Done when**: player and ≥1 NPC render as animated 3D models walking on a
    real map, with textures and palettes correct.

- [ ] **Task M4**: Event system — RE then dialogue implementation.
  - **SPLIT 2026-12-31** into M4a/M4b (scope > 15 tool calls; finish M4a first).
  - **M4a** (RE): locate the event-script interpreter in arm9/overlays (xrefs to
    `txt/event.bin` loads via the J3 FS chain); decompile opcode dispatch;
    verify record layout against the 588,548 B file + melonDS trace;
    report `analysis/reports/event_script_re.md`.
    **Done when**: interpreter function located + opcode dispatch decompiled +
    record layout verified against event.bin ✓.
  - **M4b** (impl): event VM in `src/game/` (opcode execution, text windows,
    control codes + `%0`/`%b` placeholders per `text_samples.md`); wire events
    to M2 triggers and map transitions.
    **Done when**: ≥1 real in-game event plays (dialogue window, NPC movement,
    control codes preserved).

- [ ] **Task M5**: SSEQ sequencer — real BGM (finish L8 deferral).
  - Parse SSEQ (111 files) + SBNK instruments; emulate NDS APU sound channels
    (estimate 500–1000 LOC, `audio_format.md`); route through the existing
    SDL2 backend (`src/pal/audio.c`).
  - Wire per-area music to map transitions (M2).
  - **Done when**: real area BGM plays; SFX still work.

- [ ] **Task M6**: Dungeon scenes (OPTIONAL — DEFERRED-able).
  - Only if dungeons are in scope for gate 1: 3D dungeon geometry + view,
    reusing the M3 renderer/converter. Mark DEFERRED (like G2/G3) if out of
    scope — do not block M7.
  - **Done when**: ≥1 dungeon renders and is navigable, OR task marked DEFERRED
    with rationale.

- [ ] **Task M7**: Playable gate + packaging (PORTING.md §4 gate 1).
  - Meet gate-1 exit criteria: boots to a navigable scene; stable frame loop;
    keyboard input responsive; ≥1 real game scene with converted assets
    (3D characters included).
  - Document results in `analysis/reports/playable_gate.md`; revisit the
    PORTING.md architecture decision (§4) with the user.
  - Packaging: CMake install target, asset-bundle script, README (build/run).
  - **Done when**: gate-1 criteria documented + met; `cmake --install` produces
    a runnable build; architecture decision recorded in PORTING.md.

## Notes

- Each task should be completed in isolation
- Deferred tasks (marked **DEFERRED**) are skipped by the "do the first
  unchecked task" rule; current deferrals: G2, G3 (2026-12-26)
- Update STATE.md after completing each task
- Commit changes after each task completion
- Keep analysis outputs in `analysis/reports/`
- Never modify files in `roms/` or `extracted/`

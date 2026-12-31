# State: Rune Factory PC Port

## Phase Status

- **Phase A (repo + tooling)**: COMPLETE 2026-12-20. `.gitignore` covers roms/, extracted/, build/, Ghidra files, docs/reference/raw/. ndstool 2.3.1 at `/opt/devkitpro/tools/bin/ndstool` (re-verified via `--version`); ds-rom not needed. First commit made.

## ROM Facts

- **File**: `roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds`
- **SHA-256**: `5593da44b5843f24790ec1dcbf6d15ba530e5c6b99d78735885ccbd270468ec6`
- **Size**: 120,698,368 bytes (115 MB)

- **Title**: RUNEFACTORY
- **Game Code**: ARFE
- **Maker Code**: E9
- **Version**: 0

### Binary Layout (from ROM header)

- **ARM9**: offset 0x4000, load 0x02000000, entry 0x02000800, size 1,191,352 bytes (0x122db8) per ROM header field 0x2C; `extracted/arm9.bin` is that exact length (script check 2026-12-20). Note: an earlier STATE entry claimed 1,191,096 and called 1,191,352 "wrong" — re-verified 2026-12-20: header says 1,191,352 and arm9.bin matches it byte-exactly.
- **ARM7**: offset 0x1b3000, load 0x02380000, entry 0x02380000, size 166,336 bytes (0x289c0)

### Extracted Binary Hashes (Task B1, verified 2026-12-20 via `python3 tools/read_rom_header.py`)

- `extracted/arm9.bin`: 1,191,352 bytes, sha256 `b4c3ad2c129d900a9367ac2e98d9dd508c99cbb9abe7a5ba0a3f739c94b974e5` — equals sha256(ROM[0x4000 : +1,191,352]); faithful copy.
- `extracted/arm7.bin`: 166,336 bytes, sha256 `50437f370148d003e5ccee09587222cee2651191969e5064d1567074c7996161` — equals sha256(ROM[0x1b3000 : +166,336]); faithful copy.

### ROM Header Table Offsets

Read via `python3 tools/read_rom_header.py` (read-only). Little-endian u32 fields:

| Region             | offset @ | size @ | value (offset) | value (size)      |
|--------------------|----------|--------|----------------|-------------------|
| FNT                | 0x40     | 0x44   | 0x1dba00       | 0x13dee (81,390)  |
| FAT                | 0x48     | 0x4C   | 0x1ef800       | 0xa368 (41,832)   |
| ARM9 overlay table | 0x50     | 0x54   | 0x126e00       | 0x40 (64)         |
| ARM7 overlay table | 0x58     | 0x5C   | 0x000000       | 0x00 (absent)     |

- **FNT** (file name table) @ 0x1dba00..0x1ef7ee — verified name strings: `utility.bin`, `00_brushing.nsbca`, `00_jump.nsbca`, `00_ride.nsbca`, plus fragments `dwc…`/`res` near 0x1dba22.
  - **Correction (2026-12-19)**: the file names near 0x1db9c0 belong to the **FNT**, not overlays. 0x1db9c0 is 0xFF padding immediately after ARM7 (ARM7 ends 0x1b3000+0x289c0 = 0x1db9c0); the FNT begins 0x40 bytes later at 0x1dba00.
- **FAT** @ 0x1ef800..0x1f9b68 — a table of little-endian u32 values; entry structure not yet parsed.
- **ARM9 overlay table** @ 0x126e00 (size 0x40) — just PAST the end of arm9.bin (ARM9 spans 0x4000..0x126db8 = 0x4000 + 0x122db8; corrected 2026-12-20 — the earlier "0x1271b8 / within the tail" was wrong); sits in the gap before overlay0 data @ 0x127000. Parsed 2026-12-20, see below.
- **ARM7 overlay table** — offset/size = 0 → absent/unused.

### ModuleParams (arm9.bin, parsed 2026-12-20 via `tools/read_rom_header.py`)

Struct @ arm9.bin 0xb64..0xb88 (ROM 0x4b64..0x4b88), 9 u32 words ending at the
magic `21 06 C0 DE DE C0 06 21`. Labels follow NitroSDK ModuleParams order
(user-specified); values are HYPOTHESIS until runtime-verified:

| # | label | value | note |
|---|-------|-------|------|
| 0 | autoload_list_start | 0x02122da0 | -> file offset 0x122da0 |
| 1 | autoload_list_end | 0x02122db8 | -> file offset 0x122db8 (= EOF) |
| 2 | autoload_start | 0x0211ae80 | -> file offset 0x11ae80 |
| 3 | static_bss_start | 0x0211ae80 | equals autoload_start |
| 4 | static_bss_end | 0x022c9d80 | outside arm9.bin (runtime/other segment) |
| 5 | compressed_static_end | **0x00000000** | see conclusion below |
| 6 | sdk_version | 0x03027532 | HYPOTHESIS: NitroSDK 3.2-era |
| 7 | nitro_code_be | 0xdec00621 | magic lo word |
| 8 | nitro_code_le | 0x2106c0de | magic hi word |

**Conclusion: arm9.bin is NOT compressed** — `compressed_static_end` (word 5)
is 0. Evidence: the value read at arm9.bin 0xb78 (ROM 0x4b78) via
`python3 tools/read_rom_header.py` 2026-12-20. (Caveat: the label mapping
itself is user-supplied HYPOTHESIS; the zero value is ground truth.)

Strings after the struct: `[SDK+NINTENDO:BACKUP]`, `[SDK+Actimagine:VX]`,
`[SDK+NINTENDO:DWC1.2...]`, `[SDK+UBIQUITOUS:CPS]`, `[SDK+NINTENDO:WiFi1.0...]`
— library identifiers present, SDK version identification stays open (Phase G).

### Autoload list (arm9.bin 0x122da0..0x122db8, parsed 2026-12-20; RESOLVED by Task C1 2026-12-20)

2 entries of 3 u32 `(dest_addr, size, bss_size)` — layout CONFIRMED by
disassembly of the processor at runtime 0x020009fc (report:
`analysis/reports/autoload_table.md`; symbols in `docs/symbols.csv`):

| # | file offset | dest addr | size | bss_size | dest region |
|---|-------------|-----------|------|----------|-------------|
| 0 | 0x122da0 | 0x01ff8000 | 0x6ee0 (28,384) | 0 | ITCM mirror window (lower 32MB per GBATEK) — ARM **code** |
| 1 | 0x122dac | 0x027e0000 | 0x1040 (4,160) | 0x20 (32) | game's **DTCM** base (GBATEK default 0x027C0000, moveable) — data + stack + IRQ slot |

Source bytes are consumed **sequentially** from ModuleParams[2] = 0x0211ae80
(file 0x11ae80): block0 @ 0x11ae80..0x121d60, block1 @ 0x121d60..0x122da0
(0x11ae80 + 0x6ee0 + 0x1040 = 0x122da0 = list start, verified). The dest
addresses are runtime destinations, NOT file offsets — this resolves the
earlier "addr - load" puzzle (the list is not encrypted). Startup (0x800)
zeroes 16KB at 0x027e0000, sets SP inside it, and writes IRQ handler
0x01ff815c (inside block0) to 0x027e3ffc = DTCM+0x3FFC (GBATEK IRQ redirect
slot). Block0 has 280 self-referencing u32s in [0x01ff8000,0x01fffee0);
block1 has 21 in [0x027e0000,0x027e4000) — both destinations confirmed by
the code's own references. Task C1 complete.

### ARM9 overlay table + FAT cross-check (parsed 2026-12-20)

OVT @ 0x126e00, 2 entries of 8 u32 (id, ram_address, ram_size, bss_size,
static_init_start, static_init_end, file_id, reserved — GBATEK OVT layout).
FAT @ 0x1ef800: pairs of u32 (start, end) per file id (GBATEK FAT layout).

| id | ram_address | ram_size | bss_size | init range | file_id | FAT start..end | FAT size | match |
|----|-------------|----------|----------|------------|---------|----------------|----------|-------|
| 0 | 0x022d0000 | 0x8bce0 (572,640) | 0x83e20 (540,192) | 0x2356bcc..0x2356be8 | 0 | 0x127000..0x1b2ce0 | 0x8bce0 | YES |
| 1 | 0x02400000 | 0x20 (32) | 0 | 0x2400000..0x2400004 | 1 | 0x1b2e00..0x1b2e20 | 0x20 | YES |

Both overlays' ram_size matches their FAT entry size exactly (script output
2026-12-20). Overlay binary extraction (Task C3) can use FAT[0]/FAT[1] ranges.
Full report: `analysis/reports/overlay_table.md` (written 2026-12-21; parser
re-run same day — output identical).

### Overlay binaries extracted (Task C3, 2026-12-21, `python3 tools/extract_overlays.py`)

- `extracted/overlays/overlay_0.bin`: 572,640 B from ROM 0x127000..0x1b2ce0 (FAT[0]); sha256 `84f5e974433183b60e0f48ad106e92c5ca08679f403ee4aba9971e3f576d7d8f`. Loads to 0x022d0000 (+0x8bce0, bss +0x83e20). First word `0xe59f0008` (LDR PC) — valid ARM code at offset 0 (sanity check).
- `extracted/overlays/overlay_1.bin`: 32 B from ROM 0x1b2e00..0x1b2e20 (FAT[1]); sha256 `66687aadf862bd776c8fc18b8e9f8e20089714856ee233b3902a591d0d5f2925`. Loads to 0x02400000 (+0x20). Content is 32 zero bytes (all-zero init block, consistent with init range 0x02400000..0x02400004).
- Sizes verified == OVT ram_size == FAT range size for both; manifest at `extracted/overlays/manifest.json`.
- **`.nsbca`** is a **3D animation format, not audio** (user correction 2026-12-19; names such as `00_jump.nsbca`, `00_ride.nsbca`, `00_hirou1.nsbca` corroborate animation content).

## Tool Paths

- **Ghidra**: `/home/gigabyte/Applications/ghidra_12.2_PUBLIC/`
  - Headless: `/home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless`
- **ndstool**: `/opt/devkitpro/tools/bin/ndstool` (v2.3.1; not in PATH — use full path; verified against ROM with `-i`)
- **ds-rom**: Not found in PATH (may need installation)
- **read_rom_header.py**: `tools/read_rom_header.py` — reads header table offsets + arm9.bin decompression evidence (read-only; run from project root)
- **melonDS**: `/usr/bin/melonDS` (v1.1.r86.g068ef39, Qt GUI). GDB stub built in; enable via Config → Emu Settings → Devtools → "Enable GDB stub". Config: `~/.config/melonDS/melonDS.toml` (`[Instance0.Gdb]`). JIT must be OFF for the stub to work (`[JIT] Enable = false`). Verified working 2026-12-23.
- **gdb**: `/usr/bin/gdb` (v18.1-2.1, Arch `gdb` package — full multiarch build, supports `arm`/`armv5t`; no separate `gdb-multiarch` or `arm-none-eabi-gdb` installed). Use `set architecture arm` before `target remote`.
- **rsp_client.py**: `tools/rsp_client.py` — raw RSP client (query/read/reg/cont). NOTE: melonDS resets raw-socket connections; use `gdb` as the client instead.

### melonDS GDB Stub Setup (verified 2026-12-23)

- **Ports** (from `~/.config/melonDS/melonDS.toml`): ARM9 = **3335** (changed from default 3333 — see caveat), ARM7 = **3334**.
- **Working connection** (verified — read 8 words at 0x02000000, matched `extracted/arm9.bin` first bytes `e7ffdeff...`, clean detach, game kept running):
  ```
  gdb --batch -ex 'set architecture arm' -ex 'set pagination off' \
      -ex 'target remote localhost:3335' -ex 'x/8xw 0x02000000' -ex 'detach'
  ```
- **Caveats (hard-won)**:
  1. The default ARM9 port 3333 got into a bad state after raw-socket protocol probes (connection reset on every new connection). Fix per NSMB Central wiki: change the port, restart melonDS. ARM9 now on 3335.
  2. melonDS's stub resets non-gdb clients (raw Python RSP, x86-only gdb without `set architecture arm`). Always use `gdb` with `set architecture arm`.
  3. While gdb is attached, melonDS **pauses** the game — this is expected, not a freeze. `detach` resumes it.
  4. Do NOT send raw 0x03 / half-formed packets — this halts the CPU and can freeze the emulator (happened twice on 2026-12-23).
  5. **Bulk memory reads FREEZE the stub** (verified 2026-12-23): small reads (`x/4xw`, a few words) work fine, but `dump binary memory` — even 64 KB — hangs the GDB stub (`Remote replied unexpectedly to 'vMustReplyEmpty': timeout`, then `Cannot access memory`). The frozen stub spam-logs `[GDB] receiving from stream 0`, which filled `/tmp` to 100% (7.7 GB log) and cascaded into a `No space left on device` Ghidra failure. **Implication for I6**: a full-RAM diff (dump 4 MB) is NOT feasible with this melonDS build; only small targeted reads are safe. Cleanup: `rm /tmp/melonds_launch*.log`.
- **Reference**: https://bookstack.nsmbcentral.net/books/new-super-mario-bros/page/using-gdb-with-ghidra-and-melonds (user-granted web access exception)

### Ghidra 12.2 Headless Scripting Engines (Task D1, verified 2026-12-21)

Inspected the install at `/home/gigabyte/Applications/ghidra_12.2_PUBLIC/` (no
headless run performed; evidence is filesystem/source-based):

1. **Java** (`.java`) — supported out of the box by `analyzeHeadless
   -preScript/-postScript`. The class `ghidra.app.script.JavaScriptProvider`
   is misleadingly named: `getExtension()` returns `.java`, description
   "Java" (Base-src.zip). Requires **JDK 21** (`docs/ChangeHistory.md`:
   "Ghidra now requires JDK 21 to run", GP-4122); system has OpenJDK
   21.0.13.1 — OK.
2. **Python via PyGhidra** (`.py`, native CPython 3) — bundled feature
   `Ghidra/Features/PyGhidra`; `PyGhidraScriptProvider` has priority 1000
   ("Enforce high priority so PyGhidra is the default Python provider") and
   is headless-capable: `getScriptInstance()` uses `PyGhidraHeadlessScript`
   when `SystemUtilities.isInHeadlessMode()` (PyGhidraScriptProvider.java:77).
   **But** the JVM must be started from a PyGhidra Python environment —
   otherwise "Ghidra was not started with PyGhidra. Python is not available"
   (same file, line 74). So headless PyGhidra = a Python driver script using
   the `pyghidra` package (`HeadlessPyGhidraLauncher`, per
   `Ghidra/Features/PyGhidra/pypkg/README.md`), not bare `analyzeHeadless`.
   - Package NOT installed on this machine: `import pyghidra` fails; no venv
     in `~/.config/ghidra/ghidra_12.2_PUBLIC/`.
   - Bundled offline wheels: `Ghidra/Features/PyGhidra/pypkg/dist/` contains
     `pyghidra-3.2.0` + `jpype1-1.5.2` wheels for **cp39–cp313** and an sdist.
     Install (no network): `python3 -m pip install --no-index -f
     <install>/Ghidra/Features/PyGhidra/pypkg/dist pyghidra`
     (`docs/GettingStarted.md` "PyGhidra Mode").
   - System Python is **3.14.10** (only version present); GettingStarted.md
     claims 3.9–3.15 support, but bundled jpype wheels stop at cp313 —
     HYPOTHESIS: 3.14 would need an sdist build (needs C toolchain) or a
     newer jpype; unverified. Installing anything requires user approval
     (.rules rule 6).
3. **Jython** (`.py`) — NOT bundled. Optional extension zip only:
   `Extensions/Ghidra/ghidra_12.2_PUBLIC_20261016_Jython.zip`. Without it,
   `JythonStubScriptProvider` throws "you must install the Jython Ghidra
   extension". With PyGhidra at priority 1000, Jython is not the default
   `.py` provider anyway. Not recommended.
4. **JavaScript** — no provider exists in this install (full class scan of
   all Ghidra jars found only the providers above; no `.js` provider).
   JS scripting is gone in 12.2.

**Decision for Phases D/E/F**: use **Java** scripts with `analyzeHeadless`
(zero-dependency, works immediately with the installed JDK 21). PyGhidra is
the fallback if a Python-driven workflow is preferred later — it needs a
one-time pip install (user approval) and the Python 3.14/jpype caveat above.

### Task D2 (2026-12-21): ARM9 import script

`analysis/scripts/import_arm9.java` — Ghidra 12.2 Java script (GhidraScript).
Imports `extracted/arm9.bin` as raw binary at 0x02000000, language
ARM:LE:32:v5t (verified present in `Ghidra/Processors/ARM/data/languages/ARM.ldefs`),
via `ProgramLoader.builder()` + `BinaryLoader`; saves the program into the
project (folder `/arm9`, file `arm9`) and refuses to clobber an existing
program. Compiles cleanly against the installed Ghidra 12.2 jars (javac 25).
ITCM/DTCM/IO blocks (D4), auto-analysis (D5), function export (D6) are
separate tasks and intentionally not in this script.

**Correction (Task D3)**: the original script passed loader arg `-baseAddr`,
which ProgramLoader silently skipped ("Skipping unsupported -baseAddr
argument") and the program loaded at 0x00000000. Loader option command-line
args are built with `Loader.createArg()` which prepends `COMMAND_LINE_ARG_PREFIX
= "-loader"` (Base-src.zip, `ghidra/app/util/opinion/Loader.java:50,282`), so
the matchable name is `-loader-baseAddr` (also `-loader-length`,
`-loader-fileOffset`, `-loader-blockName`). Script fixed; bad 0x0-loaded
program deleted via `analysis/scripts/remove_arm9.java` before re-import.

### Task D3 (2026-12-21): ARM9 imported at 0x02000000, ARM:LE:32:v5t

Command (from project root):
`/home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless build rf -scriptPath analysis/scripts -postScript import_arm9.java extracted/arm9.bin`

Result (verified by `analysis/scripts/verify_import.java`):
- Project `build/rf` created; program at `/arm9/arm9`.
- Language `ARM:LE:32:v5t`, compiler spec `default`.
- 1 memory block `ram`: start 0x02000000, end 0x02122db7, size 0x122db8
  (1,191,352 B = exact arm9.bin size), RWX.
- No ITCM/DTCM/IO blocks yet (Task D4). No auto-analysis yet (Task D5).
- Note: analyzeHeadless requires `-scriptPath` for scripts outside Ghidra's
  script dirs, and `-import` must not be used with a bare `-postScript` here
  (it consumed `-postScript` as the import path).

### Task D4 (2026-12-21): ITCM/DTCM/IO memory blocks added

`analysis/scripts/add_mem_blocks.java` — adds three blocks to `/arm9/arm9`
(idempotent: skips existing names; runs inside a `program.startTransaction`):

| Block | Range | Perm | Evidence |
|-------|-------|------|----------|
| ITCM | 0x00000000..0x00007fff (32KB) | R-X | GBATEK NDS9 map: ITCM 32KB @ 0x00000000, fixed not moveable (`docs/reference/notes/memory-map-tcm.md`) |
| DTCM | 0x027e0000..0x027e3fff (16KB) | RW- | Game's actual DTCM base, Task C1 VERIFIED (startup zeroes it, SP inside, IRQ slot 0x027e3ffc); GBATEK default 0x027c0000 NOT used |
| IO | 0x04000000..0x04000fff (4KB) | RWX, volatile | GBATEK ARM9 I/O ports @ 0x04000000; **4KB size is HYPOTHESIS** (PU region 0 is 64MB; expand later if needed) |

All three uninitialized (no file backing; runtime contents). Verified via
script output: 4 blocks total (ITCM, ram, DTCM, IO). Ghidra 12.2 API notes:
`Memory.createUninitializedBlock(name, start, size, overlay)` (not
`createBlock` — that takes an existing MemoryBlock template); headless scripts
must wrap DB writes in `int id = program.startTransaction(...)` /
`program.endTransaction(id, true)`. Overlapping blocks are rejected by
`MemoryMapDB.checkRange` — DTCM at the game base avoids all conflicts.
Next: D5 (auto-analysis), D6 (function export).

### Task D5 (2026-12-21): Auto-analysis completed without errors

`analysis/scripts/run_analysis.java` — runs auto-analysis on `/arm9/arm9`
same path as analyzeHeadless's own analysis (`HeadlessAnalyzer.analyzeProgram`):
`AutoAnalysisManager.getAnalysisManager(program)` -> `initializeOptions()` ->
`reAnalyzeAll(null)` -> `startAnalysis(TaskMonitor.DUMMY)`, inside a
transaction. Error capture: a log4j 2.26 `Appender` on the root logger
collects ERROR+ events during analysis (analyzer failures go through
`Msg.showError` -> log4j, not `MessageLog`; `Msg` in 12.2 has no listener
API). log4j-core 2.26.1 is on the script classpath (Generic/lib).

Result (2026-12-21, 55 s total analysis time):
- Instructions disassembled: **216,616**
- Functions created: **3,399**
- ERROR-level log events: **0** -> VERDICT: auto-analysis completed
  without errors. Task times: Decompiler Switch Analysis 35.6 s (dominant),
  Stack 3.8 s, Disassemble 3.4 s, Subroutine References 1.4 s, Reference
  1.3 s, Create Function 1.0 s, rest <1 s each.
- Note: analysis ran on the whole program memory (ram + ITCM/DTCM/IO blocks;
  TCM/IO blocks are uninitialized so contribute no code).

### Task D Validation (2026-12-21, `analysis/scripts/validate_task_d.java`)

Re-checked D2-D5 against the live project: **14 PASS, 0 FAIL — Task D
validated.** Checks: D2 import script exists; D3 program/language/ram block
(0x02000000..0x02122db7, size == arm9.bin length); D4 ITCM/DTCM/IO blocks
with correct ranges+perms; D5 instruction count 216,616 and function count
3,399 (match recorded D5 values).

**Bug found and fixed during validation**: the original D4/D5 scripts called
`program.endTransaction(id, true)` but never `program.save(...)`, so the
block/analysis changes were committed to the in-memory DB but NOT persisted
to the project file — a fresh analyzeHeadless run saw the pre-D4/D5 state.
Fixed both scripts to call `program.save(comment, monitor)` after the
transaction (pattern from Ghidra's own `CallAnotherScriptForAllPrograms.java`);
D4 and D5 were re-run and the changes now persist (validation confirms).

**Finding (entry point)**: entry 0x02000800 is defined as **data**, not code,
after auto-analysis (bytes there are valid ARM `0xe3a0c301`/`0xe58cc208`, but
no entry point was registered by the raw-binary import, so auto-analysis did
not disassemble it; the ram block start 0x02000000..0x02001000 is also
undefined/data). The 216,616 instructions/3,399 functions come from function
-start searches elsewhere in the binary. Entry-point disassembly is **Phase
H1**, not a D5 done-when criterion; recorded here as a follow-up. Scripts:
`analysis/scripts/diag_entry.java`, `diag_start.java` (diagnostics).

### Task D6 (2026-12-21): Function list exported

`analysis/scripts/export_functions.java` — exports all functions of
`/arm9/arm9` to `analysis/reports/arm9_functions.csv` (columns
`address,name,size_bytes`, sorted by address; includes thunks via
`getFunctions(true)`). Result: **3,399 functions** (3,400 CSV lines incl.
header). 5 largest: FUN_02031978 (10,780 B), FUN_020862fc (8,956 B),
FUN_020ca4d8 (8,500 B), FUN_0206b258 (7,796 B), FUN_020ecaf8 (6,628 B).
Function names are Ghidra auto-generated `FUN_<addr>` (unknown per .rules
rule 8 — renaming needs confidence >= medium + approval). Note: `Function
.getBody()` returns `AddressSetView`; use `getNumAddresses()` for body size
(not `getLength()`, which is on `AddressRange`).

### Task E1 (2026-12-22): ARM7 import script created

`analysis/scripts/import_arm7.java` — Ghidra 12.2 Java script, modeled on
`import_arm9.java` (Task D2/D3) with ARM7 parameters: program `arm7` in
project folder `/arm7`, load address 0x02380000, language ARM:LE:32:v4t
(id verified present in `Ghidra/Processors/ARM/data/languages/ARM.ldefs`,
line 388: "Generic ARM/Thumb v4 little endian (T-variant)"). Imports
`extracted/arm7.bin` (166,336 B, sha256 `50437f37...161`, STATE.md "Extracted
Binary Hashes") via `ProgramLoader.builder()` + `BinaryLoader` with
`-loader-baseAddr` (D3-corrected option name). Refuses to clobber an existing
program; warns if first block != 0x02380000 or size != file length. Does NOT
run analysis (E3) or export functions (E4). Compiles cleanly against the
installed Ghidra 12.2 jars with JDK 25 (`/usr/lib/jvm/java-25-openjdk/bin/javac`;
classpath = Framework + Ghidra/Framework + Ghidra/Features jars —
`ProgramLoader`/`GhidraScript` live in `Ghidra/Features/Base/lib/Base.jar`,
NOT in Framework). Executed as Task E2 (see below).

### Task E2 (2026-12-22): ARM7 imported at 0x02380000, ARM:LE:32:v4t

Command (from project root; project `build/rf` already existed from D3):
`/home/gigabyte/Applications/ghidra_12.2_PUBLIC/support/analyzeHeadless build rf -scriptPath analysis/scripts -postScript import_arm7.java extracted/arm7.bin`

Result (verified by `analysis/scripts/verify_arm7.java`, modeled on D3's
`verify_import.java`):
- Program `/arm7/arm7` created and persisted in project `build/rf`.
- Language `ARM:LE:32:v4t`, compiler spec `default`.
- 1 memory block `ram`: start 0x02380000, end 0x023a89bf, size 0x289c0
  (166,336 B = exact arm7.bin size), RWX.
- `-loader-baseAddr` applied successfully (old: null, new: 0x2380000).
- No ITCM/DTCM/IO blocks (those are ARM9-side, Task D4). No auto-analysis yet
  (Task E3). No function export yet (Task E4).

### Task E3 (2026-12-22): ARM7 auto-analysis completed without errors

`analysis/scripts/run_analysis_arm7.java` — modeled on `run_analysis.java`
(Task D5): AutoAnalysisManager -> initializeOptions -> reAnalyzeAll ->
startAnalysis inside a transaction, log4j ERROR-level capture, and
`program.save(...)` after the transaction (D-Validation persistence lesson).

Result (2026-12-22, 8 s analysis time):
- Instructions disassembled: **16,320**
- Functions created: **489**
- ERROR-level log events: **0** -> VERDICT: auto-analysis completed
  without errors. Language ARM:LE:32:v4t on `/arm7/arm7`.
- Note: unlike arm9 (D4), no ITCM/DTCM/IO blocks were added for arm7 — the
  ARM7 has no separate TCM map in this project; analysis ran on the single
  `ram` block (0x02380000..0x023a89bf). If ARM7-side TCM/IO blocks are ever
  needed, that is a new decision, not part of E3.

### Task E4 (2026-12-22): ARM7 function list exported

`analysis/scripts/export_functions_arm7.java` — modeled on `export_functions.java`
(Task D6): exports all functions of `/arm7/arm7` (incl. thunks) to
`analysis/reports/arm7_functions.csv` (columns `address,name,size_bytes`,
sorted by address). Result: **489 functions** (490 CSV lines incl. header) —
matches the E3 function count exactly. 5 largest: FUN_02388b88 (2,504 B),
FUN_023949e4 (1,484 B), FUN_02393fc4 (1,308 B), FUN_023a7158 (1,200 B),
FUN_0239346c (1,004 B). Names are Ghidra auto-generated `FUN_<addr>` (unknown
per .rules rule 8 — renaming needs confidence >= medium + approval).

### Task E5 (2026-12-22): Overlays imported into Ghidra

`analysis/scripts/import_overlays.java` — modeled on `import_arm7.java`/`import_arm9.java`
(same `-loader-baseAddr` detail, D3 correction). Imported both extracted overlay
binaries into project `build/rf` as separate raw-binary programs:

| program | file | load addr | size | language | project path |
|---------|------|-----------|------|----------|--------------|
| overlay_0 | `extracted/overlays/overlay_0.bin` | 0x022d0000 | 0x8bce0 (572,640) | ARM:LE:32:v5t | `/overlay_0/overlay_0` |
| overlay_1 | `extracted/overlays/overlay_1.bin` | 0x02400000 | 0x20 (32) | ARM:LE:32:v5t | `/overlay_1/overlay_1` |

Addresses/sizes are the OVT `ram_address`/`ram_size` values (verified 2026-12-20,
see "ARM9 overlay table" above); load addresses do not overlap arm9/arm7 spans.
ARM7 overlay table is absent (header 0x58/0x5C = 0/0), so no ARM7 overlays exist.
Verified by `analysis/scripts/verify_overlays.java`: language, block start/end,
size, and overlay_0 first word `0xe59f0008` (matches Task C3) — all OK.
Auto-analysis of the overlay programs is not yet run (separate task, if desired).

### Task E Validation (2026-12-22, `analysis/scripts/validate_task_e.java`)

All 25 checks PASS — Task E validated. Re-verified against the live project:
E1 import script exists; E2 `/arm7/arm7` language ARM:LE:32:v4t, block `ram`
0x02380000..0x023a89bf (0x289c0 == extracted/arm7.bin length); E3 counts
16,320 instructions / 489 functions match STATE.md; E4 `arm7_functions.csv`
490 lines, header + well-formed addresses; E5 both overlay programs
(`/overlay_0/overlay_0` 0x8bce0 @ 0x022d0000, `/overlay_1/overlay_1` 0x20 @
0x02400000, ARM:LE:32:v5t, sizes == extracted/overlays/*.bin). Note: first
run had 1 FAIL — the validator's own address-length check was too strict
(assumed 11 chars; CSV uses unpadded lowercase hex); fixed, re-run 25/25 PASS.

### Task F1 (2026-12-22): ARM9 strings exported

`analysis/scripts/export_strings_arm9.java` — Java GhidraScript (per D1
decision), run via `analyzeHeadless build rf -scriptPath analysis/scripts
-postScript export_strings_arm9.java`. Raw scan of all memory blocks of
`/arm9/arm9`: maximal runs of printable bytes 0x20..0x7E (len >= 4) tagged
ASCII, plus (printable,0x00) pair runs (>= 4 chars) tagged UTF16LE. ITCM/
DTCM/IO blocks are uninitialized and unreadable (WARN logged, skipped by
design — they contribute nothing anyway).

Result: **569 ASCII + 24 UTF16LE = 593 strings** written to
`analysis/reports/arm9_strings.txt` (597 lines incl. 4 header comments).
Format: `0x<addr>\t<encoding>\t<string>`. Spot-checked real strings present
(e.g. 0x20fea08 "INFINITY", 0x2107ee4 "Assertion (%s) failed in \"%s\",
function \"%s\", line %d", 0x21083c0 "exception"); low-address entries are
code-byte noise inherent to a raw scan (not filtered — export is raw).

### Task F2 (2026-12-22): ARM7 strings exported

`analysis/scripts/export_strings_arm7.java` — same raw scan as F1 (ASCII
runs 0x20..0x7E len>=4 + UTF16LE runs >=4 chars) applied to `/arm7/arm7`
(single `ram` block 0x02380000..0x023a89bf).

Result: **10 ASCII + 3 UTF16LE = 13 strings** written to
`analysis/reports/arm7_strings.txt`. Low count is plausible: the ARM7 image
is mostly code/BIOS glue. Cross-checked with `strings -n 4
extracted/arm7.bin`: identical 10 ASCII strings, same content/order. Notable
find: `2.78.00` at 0x23a8998 (near end of ram block) — HYPOTHESIS: firmware/
SDK version string; relevant to Phase G (SDK identification).

### Task F3 (2026-12-22): ARM9 key string xref report

`analysis/scripts/string_xrefs_arm9.java` — for 21 key strings selected from
`arm9_strings.txt` (SDK module tags, `/res/sound_data.sdat`, libc messages,
build stamps, `- SOUND TEST -`): re-verifies string bytes at each address,
scans all readable memory for 4-byte LE words equal to the string address
(literal-pool/table pointers), reports containing function + up to 4 preceding
instructions per occurrence, and lists Ghidra's recorded references.

Result: `analysis/reports/arm9_string_xrefs.md` — 18 pointer occurrences.
Notable: `exception` loaded by code at 0x200bfcc (`ldr r0,[0x200bfd4]`);
`/res/sound_data.sdat` -> 0x202fc60; `Jul 10 2007`/`15:29:24` -> adjacent
words 0x20763e8/ec (HYPOTHESIS: `__DATE__`/`__TIME__` struct); 5 of 6
`[SDK+...]` tags have NO pointer in arm9.bin (HYPOTHESIS: referenced from
overlay_0 or offset table — follow-up: scan overlay_0 for the same pointers).

Bug found during run: first version compared signed bytes in the word scan
(missed all pointers with bytes >= 0x80) and dropped the leading `!` from the
0x2000b87 SDK string; both fixed, re-run verified against raw `arm9.bin`
(python regex check of pointer bytes).

### Task F4 (2026-12-22): ARM7 string xref report

`analysis/scripts/string_xrefs_arm7.java` — covers all 13 strings from
`arm7_strings.txt` (F2): byte re-verification (ASCII + UTF16LE aware),
4-byte LE pointer scan, containing function + preceding instructions,
Ghidra references. Result: `analysis/reports/arm7_string_xrefs.md`.

Result: **0 pointer occurrences** for all 13 strings — independently
confirmed by python regex scan of extracted/arm7.bin (zero hits), so real.
Only meaningful string: `2.78.00` @ 0x23a8998 (HYPOTHESIS: firmware version).
The two `AVPT` strings have Ghidra READ refs (0x238cef4, 0x238d258) without
stored pointers — HYPOTHESIS: analyzer artifacts / computed access; revisit
in Phase G/H. Implication: ARM7 code doesn't reference strings via absolute
pointers (consistent with firmware/glue role).

### Task F Validation (2026-12-22, `python3 tools/validate_task_f.py`)

All 29 checks PASS — Phase F validated. Re-checked against ground truth:
F1 `arm9_strings.txt` well-formed, counts 569 ASCII + 24 UTF16LE match
STATE.md, all 593 strings byte-match `extracted/arm9.bin` at
(addr − 0x02000000); F2 same vs `extracted/arm7.bin` (10 + 3), ASCII set
identical to `strings -n 4`; F3 report 21 sections, all bytes-verified,
every pointer count re-derived independently from arm9.bin (match), all
section addresses present in the strings export; F4 same vs arm7.bin
(13 sections, 0 occurrences confirmed). All 4 Phase F scripts exist.
Note: first validator run had 1 FAIL — its own range guard demanded 64
bytes of tail slack and flagged `2.78.00` @ 0x23a8998 (40 B from end of
arm7.bin); guard fixed to exact string length, re-run 29/29 PASS.

### Task G1 (2026-12-22): SDK/library identification

Report: `analysis/reports/sdk_identification.md`. Script:
`tools/identify_sdk.py` (re-run: `python3 tools/identify_sdk.py`).
Byte-searches `extracted/arm9.bin`/`arm7.bin` for SDK/runtime markers,
scans for LE pointer refs, derives the function-gap boundary from
`analysis/reports/arm9_functions.csv` (D6). All addresses runtime
(arm9 base 0x02000000).

- **NitroSDK: PRESENT (high confidence).** 6 `[SDK+VENDOR:MODULE]`
  strings at `0x2000b88`..`0x2000c3b` (startup data region, adjacent to
  the autoload pointers `0x0211ae80`/`0x02122da0`/`0x02122db8` — C1).
  Modules: `NINTENDO:BACKUP`, `Actimagine:VX`, `NINTENDO:DWC`
  v1.2.30000.060622.1851, `UBIQUITOUS:CPS`, `NINTENDO:WiFi`
  v1.0.30000.0603161109, `UBIQUITOUS:SSL`. Plus assert format string
  `Assertion (%s) failed in "%s", function "%s", line %d` @ 0x2107ee4
  (helper at 0x2001644 forwards it to a formatter) and `BUILD[%s,%s]` +
  `Jul 10 2007` + `15:29:24` build stamp @ 0x210fd48..0x210fd64
  (runtime/SDK region build date **2007-07-10 15:29:24**).
- **C++ runtime: PRESENT (medium confidence).** Itanium-ABI typeinfo +
  exception-hierarchy strings (`St9exception`, `St12length_error`,
  `St11logic_error`, `St13bad_exception`, `St9type_info`,
  `N3abi17__class_type_infoE`, `N3abi20__si_class_type_infoE`,
  `!std::exception!!...`) @ 0x2108270..0x2108584; `vector.h` assert
  strings @ 0x210eefc..0x210ef78. Which standard library (MSL vs
  libstdc++ vs SDK's own) is a G2/compiler question.
- **libc: UNCONFIRMED.** Time-format strings (`%m/%d/%y`, `%I:%M:%S %p`,
  `%a %b %e %T %Y`, `AM|PM`) @ 0x2107f34..0x2107f68 are consistent with a
  C library but not separable from SDK code without symbols.
- **Library rodata boundary:** function-free span `0x20fe7a8`..`0x211b270`
  (~114 KiB; no function starts in that range per D6) holds the runtime
  tables. Per-function library-vs-game code boundaries are NOT determinable
  from a stripped static binary — deferred to symbol recovery (G3).
- **Correction to F3:** `[SDK+NINTENDO:BACKUP]` IS referenced — 3 LE
  pointers at `0x20b524c`/`0x20b5354`/`0x20b5558`. F3 reported 0 because
  it scanned for `0x2000b87`; F1's string extraction had included a leading
  `!` data byte at 0xb87, the real `[SDK+` string starts at `0x2000b88`.
  4 of 6 module strings (DWC, CPS, WiFi, SSL) have 0 refs in arm9
  (HYPOTHESIS: used by overlay_0; scan overlay_0 @ 0x022d0000).
- **arm7:** `2.78.00` @ `0x23a8998` near end of image, after a `{u16,u16,u32}`
  table whose pointers target DTCM (`0x027eeed4` etc.) and word `0x027e0000`
  (game DTCM base — C1). HYPOTHESIS: firmware/SDK version stamp.

### Task G2 (2026-12-22): Compiler identification

Report: `analysis/reports/compiler_identification.md`. Scripts:
`tools/identify_compiler.py` (string scan + capstone code patterns),
`tools/analyze_lib_region.py` (library-region typeinfo/RTTI structure).
Re-run: `python3 tools/identify_compiler.py && python3 tools/analyze_lib_region.py`.

- **C++ runtime: Itanium C++ ABI conformant (HIGH confidence).** Typeinfo
  structures in the library region (`0x20fe7a8..0x211b270`, G1 function
  gap) at `0x2108508`/`0x21082d8` follow the Itanium/LSB layout: typeinfo
  `{basevtable, name}` at +0x00/+0x04, vtable `{offset_to_top, typeinfo,
  virtfuncs}`. Matches `docs/reference/raw/lsb-cxx-classes/7-1-1-class-
  representation.md` Fig 7-3/7-4 and Itanium ABI Ch.2/5.
- **RETRACTION of earlier G2 claim**: I previously said the `abi::` namespace
  (`N3abi17__class_type_infoE`, `N3abi20__si_class_type_infoE`) proves
  libstdc++/GCC. **Wrong.** Per Itanium ABI §1.3
  (`docs/reference/raw/itanium-cxx-abi/chapter-1-introduction.md`), `abi`
  is the ABI-defined *namespace alias* for `__cxxabiv1`, and the spec says
  users "will use the alias." Any Itanium-conforming runtime using the alias
  emits these names. So the `abi::` strings prove Itanium conformance, NOT
  GCC. (The libstdc++ doc in `raw/libstdcxx-typeinfo/` shows the real
  libstdc++ classes live in `__cxxabiv1::`, e.g.
  `__cxxabiv1::__class_type_info`.)
- **Vendor: UNRESOLVED, LOW PRIORITY (HYPOTHESIS).** No vendor fingerprint
  strings in arm9/arm7/overlay_0 (release build). Capstone code patterns
  (entry/startup/assert/formatter) are generic ARM, not compiler-specific.
  Exception-handling tables (.ARM.extab/.ARM.exidx) not present in flat
  binaries.
- **Reference decomp projects** (`docs/reference/raw/projects/`, read-only):
  `fossil-fighters-decomp` (Fossil Fighters USA, 2009, mwccarm 2.0) +
  `mlbis-decomp` (Mario & Luigi BIS, 2009, mwccarm). INDEX.md: both "built
  with the same toolchain family as RF1 (mwccarm + NitroSDK)". **No prebuilt
  objects/asm/map/binaries are vendored** (`find` for `*.o *.a *.map *.asm
  *.dcd *.bin *.nds` = empty; `extract/` has only README) — so no real
  mwccarm-emitted typeinfo NTBS strings can be byte-inspected directly.
- **Local check** — `abi::` vs `__cxxabiv1::` mangling is **NOT a discriminator**:
  - FF `config/usa/arm9/symbols.txt` L6365-6371, L12998-13000 and mlbis
    `config/arm9/symbols.txt` L2193-2195 list base typeinfos with
    **`__cxxabiv1::` full-name mangling** (`_ZTIN10__cxxabiv117__class_type_infoE`
    etc.). RF1 ROM uses the **`abi::` alias** (`N3abi17__class_type_infoE` @
    `0x2108568`, `N3abi20__si_class_type_infoE` @ `0x2108584`); `__cxxabiv1`
    full name absent.
  - **Caveat**: FF/mlbis `symbols.txt` names are *author-assigned* (via
    `rtti_names.py --apply` / hand-naming), **not** byte-extracted ROM NTBS.
    No prebuilt ROM objects vendored to confirm what mwccarm emits. So this
    comparison does NOT discriminate the compiler.
  - **HYPOTHESIS**: GCC mangles typeinfo with the real namespace `__cxxabiv1`;
    RF1's `abi::` form suggests a vendor runtime that declares `namespace abi`.
    Unverified.
  - Notes: `docs/reference/compiler_notes.md`,
    `docs/reference/notes/mwccarm-typeinfo-evidence.md`,
    `docs/reference/notes/cxx-typeinfo-abi.md`.
- **External claims (UNVERIFIED, for lookup)** recorded in
  `docs/reference/compiler_notes.md`: PowerPoint-era MWCC non-Itanium RTTI
  layout (GameCube/Wii, applicability to mwccarm unknown); CodeWarrior 3.2
  manual limits vendor-independent C++ ABI to Mac OS Mach-O; Nintendo picked
  CodeWarrior as DS toolchain 2004; NitroSDK 4.1 (2007-07-10) vs RF1 build
  stamp (likely coincidence — ModuleParams SDK word suggests 3.2).
- **Status**: compiler **unresolved, low priority**. No further compiler
  investigation unless it blocks a task.

## Extraction Status

### Extracted
- ✅ `extracted/arm9.bin` (1.2 MB; faithful copy of ROM region — see verification below)
- ✅ `extracted/arm7.bin` (162 KB)
- ✅ `extracted/binary_manifest.json`

### arm9.bin Decompression Verification (2026-12-19, `python3 tools/read_rom_header.py`)

Evidence (offsets/values read), not just a conclusion:

- **Faithful extraction**: sha256(ROM[0x4000 : +1,191,352]) == sha256(extracted/arm9.bin) == `b4c3ad2c…c94b974e5`. The file is a byte-exact copy of the ROM region; extraction did not alter it. Same check passes for arm7.bin (see Extracted Binary Hashes above).
- **Entry region is valid ARM code**: at binary offset 0x800 (entry 0x02000800 − load 0x02000000) the words are valid ARM-mode instructions — `0xe3a0c301`, `0xe58cc208`, `0xeb000097` (BL), `0xe59f00f0` (LDR literal). A compressed image would not present a normal function prologue here.
- **Anomaly — leading 0x800 bytes (Secure Area note, updated 2026-12-20)**: the first 12 bytes are `0xE7FFDEFF` (repeated `ff de ff e7` pattern), the rest is high entropy (all 256 byte values present) and probably still encrypted; the real code starts at 0x800 (entry 0x02000800 - load 0x02000000) where valid ARM code was verified. The earlier "encryObj check" is dropped. Decryption of the leading region is a late, low-priority task.
- **Named fields not found**: `compressed_static_end`, `static_end`, `nitro`, `NITRO`, `NitroSDK` each return 0 hits in both the ROM and arm9.bin. The "NitroSDK module params" / "compressed_static_end" fields do not exist under those names; SDK identification stays open (Phase G).

Qualified conclusion: arm9.bin is a faithful, unmodified copy and its entry-point code is real (decompressed) ARM, but the leading 0x800-byte region is anomalous and unexplained — do not treat the binary as fully clean until that is resolved.

### Not Yet Extracted
- ❌ ARM9 entry point disassembly (Phase H)

### Task C Validation (2026-12-21, `python3 tools/validate_task_c.py`)

All 40 checks PASS: C1 autoload list/ModuleParams arithmetic, C2 OVT+FAT
cross-check, C3 overlay binary hashes vs ROM, C4 all 5,227 fs files
(sizes+sha256 vs ROM). Note: the autoload list lives at ROM 0x126da0
(arm9.bin file offset 0x122da0 + load 0x4000), not raw ROM 0x122da0 —
the validation script initially read the wrong offset and was corrected.

### Memory Map Documented (Task C5, 2026-12-21)

`docs/memory_map.md` — full ARM9 runtime memory map: ITCM window (block0),
main RAM (arm9 + overlays 0/1), DTCM (block1 + IRQ slot), overlay detail
table, filesystem footprint. All values ground-truth from ROM/extracted
binaries; GBATEK labels marked HYPOTHESIS where unverified.

## Known Unknowns

1. ~~**Overlay structure**: ARM9 overlay table @ 0x126e00 parsed 2026-12-20 (2 entries, see above); individual overlay binaries not yet extracted~~ **RESOLVED**: table parsed (C2), binaries extracted (C3, `extracted/overlays/`), and both imported into Ghidra (E5, programs `/overlay_0/overlay_0` @ 0x022d0000 and `/overlay_1/overlay_1` @ 0x02400000)
- **File system**: FAT @ 0x1ef800 — start/end u32 pairs per file id verified for ids 0/1; FNT @ 0x1dba00 entry structure not yet parsed

### File System Extracted (Task C4, 2026-12-21, `python3 tools/extract_fs.py`)

FNT parsed as NitroROM filesystem (GBATEK layout, but main table entries are
8 bytes not 6 — verified against ROM bytes). 3 directories (`dwc`, `res`,
`txt`), 5,227 files (ids 2..5228). FAT ids 0/1 are overlay files (already in
`extracted/overlays/`). Total 109,272,715 bytes extracted to `extracted/fs/`
with directory tree preserved. All sha256 hashes verified against manifest.
Manifest: `extracted/fs/manifest.json`. Parser: `tools/parse_nitrofs.py`;
extractor: `tools/extract_fs.py`. Notes: `docs/reference/notes/nitrofs-fnt-fat.md`.
3. ~~**Entry point**: ARM9 entry is 0x02000800 (from header), but not yet disassembled~~ **RESOLVED 2026-12-22 (Task H1)**: full boot-stub disassembly 0x02000800..0x02000914 in `analysis/reports/arm9_entry.md` — cart-wait, cache/CPU init, IRQ/SVC/ABT stack setup in DTCM, BSS zero, IRQ handler install @ DTCM+0x3FFC, autoload, then tail-jump to real startup @ 0x02000c3c
3b. ~~**Main loop**: not yet located~~ **RESOLVED 2026-12-22 (Task H2)**: main loop at **0x02001368** (tail of startup fn @ 0x02000c3c) — infinite loop calling per-frame update `0x02025080` (scene/frame tick) and `0x020208bc` (system/tick, increments frame counter @ 0x0223e2d4) with game-context global `0x0211b3d4` (BSS, 423 refs). Report: `analysis/reports/arm9_main_loop.md`
4. **Libraries**: PARTIALLY RESOLVED (Task G1, `analysis/reports/sdk_identification.md`): NitroSDK PRESENT (high conf., 6 `[SDK+...]` module strings + assert + build stamp 2007-07-10); C++ runtime PRESENT (med conf., Itanium typeinfo/exception strings); libc UNCONFIRMED. ModuleParams sdk_version word 0x03027532 still HYPOTHESIS NitroSDK 3.2-era. Per-function boundaries + exact stdlib vendor deferred (G2/G3).
5. **Compiler**: Likely Metrowerks CodeWarrior mwccarm, not confirmed
6. **Data formats**: Map, sprite, model, script, save, and text formats undocumented
7. **arm9.bin leading bytes**: first 0x800 bytes — first 12 bytes 0xE7FFDEFF, rest high entropy, probably encrypted; real code at 0x800; decryption is late low-priority (see Secure Area note)
8. ~~Autoload list address fields~~ **RESOLVED 2026-12-20 (Task C1)**: they are runtime copy destinations — block0 (code) → ITCM mirror window 0x01ff8000, block1 (data/stack/IRQ slot) → DTCM 0x027e0000; processor at 0x020009fc; see `analysis/reports/autoload_table.md`

### Task H3 (2026-12-23): VBlank handler located

Report: `analysis/reports/arm9_vblank.md`. Scripts: `tools/disasm_entry.py`
(region dumps), `tools/scan_irq_enable2.py` (IE/IF helper call scan).

- **IRQ entry**: startup writes `0x01ff815c` to `0x027e3ffc` = DTCM+3FFCh
  (GBATEK "NDS9 IRQ Handler" slot). Dispatcher (block0, file `0x11afdc`) reads
  **IME `0x04000208` / IE `0x04000210` / IF `0x04000214`** (GBATEK
  `dsinterrupts.md` — identities VERIFIED), picks the **lowest** pending+enabled
  bit, acks only that bit, and tail-calls **jump table at DTCM `0x027e0000`**
  (= head of autoload block1, file `0x121d60`), indexed by bit number.
- **VBlank handler = `0x020c04d0`, a NO-OP (`bx lr`, word `0xe12fff1e`).**
  table[0] (bit 0 = LCD V-Blank) = `0x020c04d0`; same stub is the default for
  bits 1, 2, 7, 12-21. VBlank IRQs are acknowledged and discarded — no
  VBlank-driven IRQ work. Consistent with H2's free-running main loop.
- Timers (bits 3-6) and DMA (bits 8-11) have real thunk handlers -> common
  dispatcher `0x020c0434` (callback arrays `0x022c7798/a0/9c`, re-arm via
  DTCM+3FF8). Keypad/IPC/game-card/geometry-FIFO IRQs also enabled.
- Game **does** enable IE bits 0+1 (`IE |= 0x3` @ `0x0201246c`, init fn
  `0x020123dc`), but the handler is a no-op, so effect is nil.
- Post-handler epilogue `0x01ff81b4` (shared, walks DTCM list `0x027e1040`,
  SVC context save/restore) — follow-up, not the VBlank handler.
- Symbols added to `docs/symbols.csv`: irq_jump_table, maybe_vblank_handler,
  maybe_irq_common_dispatch, maybe_irq_enable/disable/set/ack, maybe_irq_epilogue.

### Task H4 (2026-12-23): Scene/state machine identified

Report: `analysis/reports/arm9_scene_machine.md`. Script:
`tools/scan_scene_machine.py` (literal pools, caller map, state-byte writes).

- **Two-level scene machine** on one game-context struct (pointer in BSS
  global `0x0211b3d4`, written by startup `0x02000c68`, reloaded each frame by
  the main loop):
  1. **Frame tick `0x02025080`** — top-level state machine on context bytes
     `+0` (cur) / `+1` (next), states 1/2/3. Only caller = main loop
     `0x0200136c` (exhaustive BL scan). State 1 = intro/load sub-machine
     (`+2/+3`), state 2 = ready-check + setup (`0x02072488`/`0x02024b90`),
     state 3 = tail-calls the scene machine (`bl 0x02024024` @ `0x0202538c`).
  2. **Scene machine `FUN_02024024`** — 11-state machine on context bytes
     `+4` (cur) / `+5` (next), jump table `0x0202406c` (states 0/1/8 share a
     default). Two-phase (enter/transition then per-state update), same
     template as H2's frame functions. Only caller = frame tick state 3.
- **Twin `FUN_02024824`**: structurally identical 11-state machine with
  different per-state bodies; **0 static callers** in arm9.bin + both overlays
  (Ghidra ReferenceManager + independent raw scans). Dead code or indirect —
  HYPOTHESIS.
- Context offsets verified: `+0..+5` state bytes, `+0x18` transition flag,
  `+0x1c/+0x20/+0x24` scene-init fields; subsystem blocks `+0xa000..`,
  `+0x12000..`; camera/viewport u16s `+0xaf00`/`+0xbf00`.
- Scene-related BSS globals written by startup and consumed by the machine:
  `0x0211b3dc/d8/e0/e4/f0/f4/f8/fc`, `0x0211b400/04/08/0c/10/14`,
  `0x0223e2dc/e0`, `0x022c3940`, `0x02108810/1c/20`, `0x0223c198`.
- State semantics (town/dungeon/etc.) HYPOTHESIS — no strings in the machine;
  needs per-state body analysis or runtime trace. Follow-up.

### Task I1 (2026-12-23): FS survey

Report: `analysis/reports/fs_survey.md`. Script: `tools/survey_fs.py`
(read-only walk of `extracted/fs/`; run from repo root).

- **5228 files**: res/ 5225, dwc/ 1 (`utility.bin`), txt/ 1 (`event.bin`),
  root `manifest.json` 1.
- Extensions are overwhelmingly standard Nintendo formats: NCGR 1058,
  NANR 991, NCER 991, NSBMD 804, NSBCA 579, NCLR 367, NSCR 122, NSBMA 35,
  NSBTX 27, NSBVA 22, NSBTA 10, NFTR 2; plus 172 .map, 45 .bin, 1 .sdat,
  1 .vx, 1 .json.
- Magic bytes agree 1:1 with extensions for all standard formats (RGCN,
  RNAN/RNCA-anr, RERC, BMD0, BCA0, RLCN, RSCS/RCNS, BMA0, BTP0, BVA0, BTA0,
  RTFN); .map files start `01 01 00 00` (custom, all 172 identical).
- **Compression candidates** (leading 0x10/0x11/0x30, per task spec): 6
  files — `dwc/utility.bin`, `res/rfItemHelp.bin`,
  `res/rfRecipeAccessory02/03.bin`, `res/rfRecipeSmith03.bin`,
  `res/rfTxtSchedule.bin`. Only `rfItemHelp.bin` has a plausible size field
  (bytes 1-3 LE = 0x2a = 42 < 54140); the other 5 have size field 0, so
  they are likely NOT YAZ-style despite the lead byte. HYPOTHESIS pending
  Task I3 (verify against the ROM decompressor).
- Verification: magic bytes of 5 files (`10th_logo.NCGR`, `BOSS00.nsbmd`,
  `dwc/utility.bin`, `rfItemHelp.bin`, `txt/event.bin`) independently
  re-read with `od` and match the report.

### Task I2 (2026-12-23): Nintendo-format identification

Report: `analysis/reports/nitro_formats.md`. Script:
`tools/identify_nitro_formats.py` (magic-byte scan + extension cross-check).

- **5009 files classified** by 4-byte magic at offset 0x00 into 13 standard
  Nintendo formats: NCGR 1058, NANR 991, NCER 991, NSBMD 804, NSBCA 579,
  NCLR 367, NSCR 122, NSBMA 35, NSBTX 0, NSBTA 10, NSBTP 27, NSBVA 22,
  NFTR 2, SDAT 1.
- **219 unclassified**: 172 `.map` (custom, all start `01 01 00 00`),
  45 `.bin` (custom data, see I1), 1 `.json` (manifest), 1 `.vx` (custom,
  `VXD5` magic).
- **Cross-check**: extension-based counts match magic-based classification
  exactly (e.g. .ncgr 1058 = NCGR 1058, .nsbmd 804 = NSBMD 804, etc.).
- Parser hints listed per format (DeSmuME, NitroTools, format-specific
  parsers); no installations performed. Verify before use.

### Task I7 (2026-12-23): BIOS/SWI call scan

Report: `analysis/reports/bios_calls.md`. Script:
`tools/scan_bios_calls.py` (scans arm9.bin + overlay_0.bin for ARM/Thumb SWI).

- **534 SWI instructions** across 147 distinct numbers: arm9.bin 153 calls
  (94 distinct), overlay_0.bin 381 calls (102 distinct).
- **Standard BIOS calls** (0x00-0x3F): BgAffineSet 13, Sqrt 7, DipSwitchSwi 6,
  DispCntSet 5, ObjAttrSet 4, ObjAffineSet 4, ObjSizeSet 4, Stop 4, SoftReset 4,
  plus many others (see report for full list).
- **Custom/user SWIs** (0x40-0xFF): 113 distinct numbers, 381 total calls.
  Frequent: 0x46 (24), 0x45 (21), 0x44 (20), 0x41 (17).
- **Decompression SWI**: `InflateDec` (0x30) found 6 times — relevant for
  Task I3 (identify decompression function).
- **H3 reconciliation**: No IntrWait/IntrWaitBYpc SWIs found; only `Stop` (4
  calls, CPU stop mode). Consistent with H3's no-op VBlank handler — game does
  not block on interrupts via BIOS; frame timing likely via REG_VCOUNT polling
  or free-running main loop (H2).

### Task I3 (2026-12-23): Compression analysis

Report: `analysis/reports/decompression.md`. Script:
`tools/find_inflate_calls.py` (raw SWI scan, found false positives).

- **arm9.bin is NOT compressed** (confirmed: ModuleParams word 5 = 0).
- Function `FUN_02000950` at `0x02000950` is a ROM-level decompressor/copy
  helper, but it no-ops for arm9.bin (input size = 0).
- **Filesystem files are NOT compressed**: The 6 "compression candidates" from
  I1 (leading 0x10/0x11) are custom binary formats, not compressed data.
  Evidence: structured 4-byte fields (offsets/counts), low entropy, no standard
  compression signatures (zlib/gzip/YAZ).
- **InflateDec (SWI 0x30) references**: 6 raw byte matches in overlay_0.bin,
  but these are data values, not actual SWI instructions (false positives).
- **Conclusion**: No file-level compression exists in the Rune Factory filesystem.
  Task I3 cannot decompress ≥10 files because no compressed files exist.
  Recommend skipping I3 and proceeding to I4 (text format decoding).

### Task I6a (2026-12-24): FS function map (static)

Report: `analysis/reports/fs_function_map.md` (+ raw output
`fs_function_map_output.txt`). Script: `tools/map_fs_functions.py`
(capstone disasm + evidence checks; **11/11 PASS**). symbols.csv rows added
with `maybe_` prefix (medium confidence; Ghidra renames need user approval).

- **Key insight**: RF1 never references cart `0x08xxxxxx` addresses — the
  bootloader copies the card header to DTCM **`0x027ffe00`** (FNT @ +0x40,
  FAT @ +0x48, OVT @ +0x50/58), matching `card_common.h` in the SDK reference.
  Earlier Ghidra scans (`fs_open_candidates.md`, `fs_literal_scan.md`) searched
  the wrong address space; their conclusions are void (annotated in-place).
- **Mapped functions** (runtime addr = 0x02000000 + arm9.bin offset):
  - `0x020b9714` FS_InitFile, `0x020b8b7c` FS_FindArchive,
    `0x020b8c04` FSi_SendCommand, `0x020b937c` FS_CloseFile,
    `0x020b93c4` FS_OpenFile (path-based), `0x020b9414` FS_OpenFileFast,
    `0x020b9490` FS_OpenFileDirect, `0x020b94e8` FS_ConvertPathToFileID,
    `0x020b95b4` FSi_FindPath, `0x020b97b0` FSi_InitRom,
    `0x020b9e80`/`0x020b9f94` overlay-info loaders,
    `0x020b4b60` CARDi_InitCommon.
- **Game-side chain**: sound loader `FUN_0202fb34` ("/res/sound_data.sdat" via
  ptr table `0x202fc60`) → `FUN_02063108` → BL `0x020b94e8` @ `0x206312c`,
  `0x020b9714` @ `0x2063140`, `0x020b9414` @ `0x2063150`. BL caller scan for
  `FS_ConvertPathToFileID` (mask `(w & 0x0F000000) == 0x0B000000`): 2 callers
  (`0x0206312c`, `0x020b93d4` inside FS_OpenFile).
- **I6b breakpoint targets**: `0x020b94e8` (r1 = path), `0x020b93c4`
  (FS_OpenFile), `0x020b9414` (r2 = file_id low), `0x020b95b4` (r1 = path).
  Map ids → paths via `extracted/fs/manifest.json`.

### Task I6b/I6c (2026-12-24): Title-screen FS open trace (dynamic)

Report: `analysis/reports/title_trace.md` (+ raw `title_trace_raw.log`).
Tools: `tools/trace_title.py` (GDB Python tracer), `tools/run_title_trace.sh`
(melonDS launch + gdb batch), `tools/map_trace_ids.py` (id→path via manifest).

- **31 events traced** to title-screen idle: 30 × `FS_OpenFileFast`
  (`0x020b9414`, r2 = file_id) + 1 × `FS_ConvertPathToFileID` (`0x020b94e8`,
  r1 = path). All from archive ptr `0x022c76bc` (BSS "rom" archive).
- **Sequence** (intro skipped): boot logos (ActimagineOriginal, n_logo) →
  intro movie `scr1_audio_stereo.vx` (id 4977, opened by path) + title_bgC →
  *(intro gate)* → after skip: `rfTxtCardError.bin`, title_bgA/B layers,
  `obj_title_menu01`/`obj_title_bgA`, and `sound_data.sdat` (id 4982, last).
  All 30 ids resolve uniquely to manifest paths.
- **Key caveat**: a long intro animation (`scr1_audio_stereo.vx`) gates the
  title load — an un-skipped run captured only the first 10 opens. The user
  must skip the intro during the trace. Two skipped runs reproduced the
  identical 30-open sequence.
- melonDS GDB stub software breakpoints work; melonDS segfaults on SIGTERM
  shutdown (cosmetic, trace unaffected). Bulk-read freeze caveat avoided
  (≤96-byte reads only).

### Task I4 (2026-12-24): Text format

Report: `analysis/reports/text_samples.md`. Tool: `tools/decode_text.py`.

- **Encoding = UTF-8** (verified): all 1099 rfTxt strings decode as valid
  UTF-8; multibyte chars decoded (… U+2026, ' U+2019, ・ U+30BB, fullwidth
  digits U+FF10..). rfTxt `length` field = UTF-8 **byte** length.
- **rfTxt string tables** (`res/rfTxt*.bin`, 18 files, 1099 strings):
  header = N×(u32 byte_len, u32 offset), `N = first_offset/8`, then UTF-8
  blob; `len==0` = empty terminator (rfTxtNameEntryDef has 2).
- **txt/event.bin** (588 KB): compiled event script — embedded UTF-8 text runs
  separated by control bytes (0x03 terminator) + interleaved u16/u32 ID
  tables; not wholly valid UTF-8 (binary tables). 17,906 text runs extracted,
  5,855 complete lines; printf-style placeholders (`%0`, `%2`, `%b`) present.
  Full record/opcode layout = **HYPOTHESIS** (follow-up: find event-script
  interpreter in arm9/overlays).
- F3/F4 arm9/arm7 code strings are identifiers/garbage, not display text;
  arm9 `0x2110950..` character tables possibly relate to name-entry palette
  (HYPOTHESIS, not pursued).

### Task I5 (2026-12-24): Porting strategy doc

Doc: `docs/PORTING.md`. **Scope revised by user 2026-12-24** (original spec:
options-only, no decision; user asked for a preliminary recommendation too).

- **Preliminary (non-binding) recommendation**: native cross-platform
  reimplementation + extracted/converted assets. Explicitly NOT a final
  architecture decision; revisit after 3 prototype gates (minimal playable
  Linux build; Persian dialogue-rendering prototype; Android PoC on shared
  core).
- **Required capabilities recorded**: Persian localization (UTF-8 pipeline,
  RTL/bidi, contextual shaping, fonts, control-code preservation; HarfBuzz /
  FreeType candidates) and Android (platform-independent logic, portable
  render/audio/input, shared Linux+Android codebase, touch, lifecycle).
  Recompiling the original NDS executable for Android is explicitly NOT a
  strategy (ARMv5TE + NDS HAL vs ARM64).
- **Evaluation**: 4 strategies (native reimplementation, decompile-and-
  reconstruct, emulation+patches, asset extraction into existing engine) x 6
  criteria (fidelity, dev complexity, asset compatibility, Persian, Android,
  maintainability) in a comparison matrix + per-strategy notes, grounded in
  I1–I4/I6a/I6b/G1/G2/H findings.
- Correction noted while writing: NDS bitmap-font format is **NFTR** (e.g.
  `res/ed_font12x12.NFTR`), not NSBTX/NSBTA (those are texture formats);
  `.vx` files are Actimagine VX media (G1 `Actimagine:VX` module).

### Task J1 (2026-12-24): Core control-flow decompilation

Report: `analysis/reports/core_decompilation.md`. Method: REA/Ghidra MCP
session (Ghidra 12.2, ephemeral, `extracted/arm9.bin` sha256 b4c3ad2c…) +
capstone raw-byte disassembly + `tools/verify_j1_core.py` (ALL PASS, 6
checks). **Address convention**: ROM = REA − 0x800 (re-anchored this session
via boot-stub word, BL target, DAT_ pool).

- **No Ghidra procedures** (analyze_function → procedure_not_found, verified
  2026-12-24): startup 0x200143c (REA), main loop 0x2001b68, frame tick
  0x2025880, system/tick 0x20210bc, scene setup 0x2025390. Documented from
  raw bytes: startup dump `analysis/reports/logs/startup_disasm.txt` (467
  lines), frame-tick dump `analysis/reports/logs/frame_tick_disasm.txt`
  (232 insns).
- **Main loop** re-verified word-exact: `e5940000 eb008f43 e5940000
  eb007d50 eafffffa` @ 0x02001368..0x02001378.
- **Scene machine** `FUN_02024824` (REA) = ROM 0x02024024: full pseudocode +
  assembly re-fetched (evidence ev_2878c9c9…/ev_015ff75e…); 706 insns, 128
  blocks, 46 callees, 0 Ghidra incoming refs. NEW findings: ramp blend
  counters at ctx **+0x1258e (current)/+0x12590 (target)** (s16, ±1 step,
  mirror store `*ctx+0x1258a` via DAT_0202537c=0x0211b3d4); scene-exit
  pattern `+5=2, +0x12590=0/0xfff0(−16), +0x20=0`; both jump tables
  raw-decoded (ramp ROM 0x0202406c, steady ROM 0x02024830, 12 slots each);
  steady slot 11 unreachable via `cmp #0xa` guard; steady state 5 is a
  *distinct* block from 1 (different global `*0x0211b3fc`), correcting the
  prior session's note. Handler inventory (25 functions, sizes/callees) in
  report §4.3; exit-check handlers decompiled verbatim (§4.4): states 3/4/6/9
  poll a global subsystem state, sentinel value **5** (HYPOTHESIS).
- **Caller discrepancy RESOLVED**: Ghidra's 0-caller report for the scene
  machine is an artifact — its only caller (frame tick `bl` @ ROM 0x0202538c,
  word 0xebfffb24, raw-verified) lives in a region Ghidra disassembled but
  never converted to a function, so ReferenceManager cannot attribute it.
- **Correction to H2**: 0x020143c8 IS a Ghidra procedure (`FUN_02014bc8`,
  20 insns, indirect callee, 37 callers) — the system-tick callback dispatch
  is a function-pointer table.
- symbols.csv: +31 `maybe_` rows (medium max, rule 8); no Ghidra renames
  applied (ephemeral session; renames need user approval).
- Open: twin machine reachability under REA naming; large handler bodies
  (FUN_0206ba58 1949 insns, FUN_02021788 721, FUN_0202880c 628, FUN_020e8488
  614) not decompiled (token budget); system/tick 0x020208bc raw disasm;
  teardown-helper dossiers; scene-state semantics (needs runtime trace).

### Task J2 (2026-12-26): Input (keypad) + rendering dispatch

Report: `analysis/reports/input_render_decompilation.md`. Method: capstone
raw-byte disassembly (ground truth per .rules); **no Ghidra this session**
(host load ~12; Ghidra re-analysis deferred). New scan tool
`tools/scan_io_regs.py` (resyncing linear sweep from entry, 293,208 insns,
4,118 resync skips) flags MOV-immediate / LDR-literal-pool / base-register
accesses to a watched NDS IO set → **708 hits** (L2=115, LP=319, BD=274;
`analysis/reports/logs/io_reg_scan.txt`). Addresses are ROM (0x02000000 base).

- **Keypad**: KEY_INPUT (0x04000130) read at exactly 2 sites. Primary scanner
  `0x02013e90` (reads 0x04000130 + shared 0x027fffa8, mask 0x2fff; key-state
  struct; edge-detect helper `0x02013fb8`, auto-repeat helper `0x02013f30`) —
  matches H3 (keypad IRQ is a no-op → input is polled). Second reader
  `0x020c4128` (state-snapshot fn also reads VCOUNT 0x04000006 + keys into an
  r6 struct; role HYPOTHESIS).
- **Rendering dispatch (3D)**: twin funcs ~`0x0205b408` / `0x0205b6bc` push 3D
  command words to GPU FIFO 0x04000400 (direct `str` + helper `0x020bff0c`
  data,size); render path branched on global `0x022bc428+0xfc` bits 0/1.
  Second FIFO cluster `0x020bd25c..0x020bd638` (incl. GPU_FIFO_CTRL 0x04000640)
  not dumped (follow-up).
- **Display/2D config**: region ~`0x02011700` writes DISPCNT 0x04000000 (mode
  RMW), BG1/2/3CNT 0x0400000a/c/e, BLDCNT 0x04000050, + a 0x04001000-region
  block (identity uncertain). DISPCNT is touched widely (115 L2 + 274 BD hits).
- symbols.csv: +7 `maybe_` rows (medium max; FIFO-push helper low). No Ghidra
  renames (rule 8; ephemeral/deferred). Dumps: `logs/j2_keypad1.txt`,
  `j2_keypad2.txt`, `j2_render_fifo.txt`, `j2_render_disp.txt`.
- **Caveat**: GBATEK register identities are HYPOTHESIS — local
  `docs/reference/raw/gbatek/` tree is empty (INDEX.md references it but the
  dir has no files); names come from memory of the NDS IO map and need a
  spec cross-check. Ghidra decompilation + caller xrefs for J2 functions are
  the main follow-up (links input → scene handlers from J1).

### Task J3 (2026-12-26): Asset-loading integration (FS open path → scene data)

Report: `analysis/reports/fs_scene_integration.md`. Method: capstone raw-byte
disassembly (ground truth per .rules); **no Ghidra this session** (host load
~12, deferred per J2). Verification script `tools/verify_j3_asset_loading.py`
(**16/16 PASS**). Addresses are ROM/runtime (file offset = addr − 0x02000000).

- **FS library** (I6a recap, re-verified): `FS_InitFile 0x020b9714`,
  `FS_OpenFileFast 0x020b9414`, `FS_Read` trampoline `0x020b9240` → body
  `0x020b952c` → `FSi_SendCommand 0x020b8c04` + poll `0x020b92ac`; FS_FILE
  fields +0xC stat / +0x24 size / +0x28 end / +0x2C pos.
- **Open wrapper `0x02012f58`** (CONFIRMED): close-if-open →
  `FS_OpenFileFast(file, archive 0x02122790, *r1=file_id)`; increments open
  counter `0x0212278c`; **22 asset-loader callers**. Close wrapper `0x02012f24`.
- **Scene-data file loader `0x02018654`** (CONFIRMED chain): InitFile →
  wrapper → FS_Read → close; **53 callers incl. 3 from the scene machine**
  (`0x020240b0/0x02024114/0x0202425c`) — the static scene→asset bridge. file_id
  source `*(sp+0x5c)` frame slot = HYPOTHESIS.
- **Scene-state → file_id tables**: seasonal object table `0x02108f3c` (9 ids:
  obj_season01..04 + obj_weather01..05.NCLR) indexed by season/weather byte at
  `0x02043868` (CONFIRMED). **Map registry `0x020425f8..0x02042818` = 136
  contiguous u32 file_ids, all resolving to `.map` manifest files** (FARM/
  MHOUSE/F_MAP/CITY/ROOM/DUNG, seasonal variants adjacent); **no static ref**
  anywhere (arm9/overlay/arm7) → runtime-computed index, consumer HYPOTHESIS.
- **Overlay_0** uses the same arm9 FS chain (InitFile ×7, wrapper ×1, FS_Read
  ×14, OpenDirect ×2, Open ×4); loader `0x022dfa48` loads object graphics
  (obj_wait01_256.NCLR id 4801). Overlay path strings use a `.l` suffix
  (`char/jtMain.nce.l`) — lazy/compressed-load variant, HYPOTHESIS (I3 found no
  file-level compression, so `.l` ≠ compression).
- symbols.csv: +10 `maybe_` rows (medium max). Dumps embedded in report; no
  separate log files. No Ghidra renames (rule 8).
- **Caveat**: scene-map loading itself not dynamically traced (needs a
  new-game/transition run); the chain above is a static reconstruction, with the
  title-screen open half already confirmed by I6b. Follow-ups: transition trace,
  Ghidra xrefs for `0x02018654`/`0x02012f58`/`0x02043868`, `.l` format resolution.

### Task J4 (2026-12-26): `src/` Linux reimplementation skeleton

- **Scope**: build system + platform abstraction layer only (per task text);
  no game logic, no assets, no converters (J5). J1 review confirmed done by
  user before starting (J4 gate).
- **Layout** (CMake, C11, `-Wall -Wextra -Werror`):
  - `CMakeLists.txt` (root) → `src/{core,pal,game}` subprojects.
  - `include/rf/pal.h` — PAL interface: lifecycle, timing, input (NDS
    KEY_INPUT bit layout kept stable as `enum rf_key` so recovered logic
    ports unchanged), rendering (begin/end framebuffer model), filesystem
    (open/read/close replacing NitroSDK FS chain from J3), asset root.
  - `src/pal/linux/pal_linux.c` — Linux stub backend: real timing via
    `clock_gettime(CLOCK_MONOTONIC)` + `nanosleep`; input/render/fs are
    documented stubs (return 0/NULL/(size_t)-1).
  - `src/core/core.{h,c}` — platform-free game context mirroring J1
    findings: scene_state/scene_next (ctx+4/+5), ramp_current/ramp_target
    (ctx+0x1258e/+0x12590), frame_count; `rf_game_tick`/`rf_game_scene_step`
    stubs citing ROM 0x02001368/0x02025080/0x02024024.
  - `src/game/main.c` — entry point mirroring the J1 main-loop structure
    (init → loop {render/frame tick/present} → shutdown); runs 3 stub
    frames at 60 Hz then exits so the build is verifiable headless.
- **Verification** (2026-12-26): `cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug`
  + `cmake --build build` clean under `-Werror`; `./build/src/game/rf`
  exits 0. No installs needed (gcc 16.2.1, cmake 4.5.1 already present).
- **Not done / next**: windowing + keyboard backend (SDL2 or GLFW both
  available via pkg-config; backend choice pending gate-1 prototype), real
  fs backend over `extracted/fs/` converted assets (J5), scene machine
  implementation (needs runtime trace, J1 open question).

### Task L3 (2026-12-26): Implement sprite/object rendering system

- **Scope**: Add overlay sprite rendering on top of BG maps with player 
  movement via arrow keys.
- **Implementation**:
  - `src/pal/sprite.{h,c}` — new sprite rendering module:
    - `rf_sprite_create()` — create sprite with position, size, color
    - `rf_sprite_move()`, `rf_sprite_get_pos()` — position management
    - `rf_sprite_render_all()` — render all active sprites into buffer
    - `rf_sprite_destroy()`, `rf_sprite_clear_all()` — cleanup
    - Max 64 sprites, solid colored rectangles (placeholder for NCER/NSBMD)
  - `src/game/main.c` — integrated sprite system:
    - Created player sprite (red 16×16 at center)
    - Arrow keys move sprite (2 pixels/frame), clamped to window bounds
    - Sprites rendered after BG in map state only
    - Proper cleanup on exit
  - `src/pal/CMakeLists.txt` — added sprite.c to build.
- **Verification** (2026-12-26): Builds clean under -Werror. Runs without 
  crashes. Red square sprite visible on camp background in map state. 
  Arrow keys move sprite smoothly. Sprite hidden in title/other states.
- **Not done / next**: NCER cell-based sprites (actual game graphics), 
  animation frames, multiple entity types, collision with sprites,
  sprite depth sorting.

- **Scope**: Make the scene machine functional with visible state transitions,
  handler logic, and exit conditions.
- **Implementation**:
  - `src/core/scene_machine.c` — implemented exit conditions:
    - Title state (1/5): Press ENTER → transition to Map state (2)
    - Map state (2): Press BACKSPACE/SELECT → transition to Title state (1)
    - Debug output every 60 frames showing current state
  - `src/game/main.c` — wired scene state to rendering:
    - State 1/5 (title): Solid blue screen (RGB 50,50,150)
    - State 2 (map): Render camp_bg03 asset with camera
    - Other states: Gray screen (RGB 128,128,128)
  - Updated console output to explain controls and state flow.
- **Verification** (2026-12-26): Builds clean under -Werror with PRIu64 
  format specifiers. Runs without crashes. State transitions visible:
  - Starts in state 0 → transitions to state 2 (map) on init
  - Press ENTER in title → goes to map
  - Press SELECT in map → goes back to title
  - Debug output confirms state changes in console.
- **Not done / next**: More state handlers (menu, battle, cutscene), 
  timer-based transitions, asset loading per state, input handling from 
  ROM port (L5).

- **Scope**: Port the 11-state scene machine from ROM 0x02024024 to C.
  Two-phase machine (ramp/steady) with blend ramp counters.
- **Implementation**:
  - `src/core/scene_machine.c` — new file implementing the scene machine.
    - 11 states defined: idle(0), title(1), map(2), menu(3), battle(4),
      title_alt(5), cutscene(6), empty(7), default(8), menu_alt(9), special(10).
    - Ramp phase: transition handlers when scene_state != scene_next.
    - Steady phase: per-frame handlers when scene_state == scene_next.
    - Blend ramp: moves ramp_current toward ramp_target by ±1 per frame.
    - Shared teardown block for states 3/4/6/9 (stub).
    - Handler stubs for all 11 states (ramp + steady phases).
  - `src/core/core.c` — updated init to start in state 0, transition to 
    state 2 (map). Added debug output.
  - `src/core/CMakeLists.txt` — added scene_machine.c to build.
- **State meanings** (HYPOTHESIS based on handler patterns from J1 report):
  - 0 = idle/unknown
  - 1 = title screen / intro (screen setup)
  - 2 = main game / map mode (complex initialization)
  - 3 = menu/pause (teardown)
  - 4 = battle/combat (teardown)
  - 5 = similar to 1 (different global)
  - 6 = cutscene/event (teardown)
  - 7 = empty handler
  - 8 = default/fallback
  - 9 = similar to 3
  - 10 = special
- **Verification** (2026-12-26): Builds clean under -Werror, runs without 
  crashes. Scene machine initializes correctly (state 0 → transition to 2).
  Handlers are stubs but structure is correct.
- **Not done / next**: Implement actual handler logic (screen setup, asset 
  loading, exit conditions), wire to PAL for platform-specific operations, 
  test state transitions with real game flow.

- **Scope**: Combine map loading, graphics, keyboard movement, and camera 
  behavior into a working interactive prototype. Simplified scope: no collision,
  no objects, no warps — just camera-controlled map rendering.
- **Implementation**:
  - `src/game/main.c` — renders camp_bg03 map (256×192 pixels with actual 
    colors). Added camera system with arrow key panning (2 pixels/frame), 
    clamped to map bounds.
  - `src/pal/asset.{h,c}` — added camera_x/camera_y parameters to
    `rf_asset_render()`. Renderer now supports viewport clipping: only draws
    tiles/pixels within the window bounds, accounting for camera offset.
  - Controls: Arrow keys = move camera, ESC = quit.
- **Test asset**: `converted/camp_bg03` — complete NSCR+NCGR+NCLR set with 
  actual colors (cyan + red, 2-color pattern). Map is 256×192, same as window,
  so **no camera panning possible** (both axes clamped to 0). This is expected
  behavior for a map that exactly fits the window.
- **Verification** (2026-12-26): Builds clean, runs at 60 Hz, displays camp
  background with cyan/red 2-color pattern. Input system works (keys detected)
  but camera cannot move due to map size matching window size. Console confirms
  asset load and control scheme.
- **Not done / next**: Collision detection, object sprites, warp transitions,
  .map file parsing, audio, save/load. Need larger map (e.g., 512×384) to
  demonstrate actual camera panning. This is a proof-of-concept validating
  the full asset→render→input pipeline.

- **Scope**: Investigate the 172 custom .map files; identify data needed to 
  load an actual location. Static analysis only (dynamic tracing deferred).
- **Analysis**:
  - All 172 .map files share header: `01 01 00 00` magic + `DSD\0` marker at 0x08.
  - Size range: 101KB - 1MB (avg 456KB).
  - Found tile-like ID regions (values 0-1000) likely referencing NCGR tiles.
  - Found coordinate pairs (x, y) in reasonable ranges (object/warp positions).
  - Observed record markers at offset 0x34: `04 06 00 ff` / `04 04 00 01` patterns.
  - Cross-referenced with J3 map registry (0x020425f8, 136 file_ids).
- **Report**: `analysis/reports/map_format.md` — comprehensive static analysis
  with confirmed findings, hypotheses, and open questions.
- **Tool**: `tools/analyze_map_format.py` — reusable analysis script.
- **Verification**: Script runs cleanly, report generated with evidence.
- **Not done / next**: Dynamic tracing in melonDS (required for complete format
  understanding), code cross-reference to find parsing functions, comparative
  analysis of seasonal variants, tile ID correlation with NCGR files.

- **Scope**: Render actual converted NCGR/NCLR/NSCR assets; verify palette,
  tile arrangement, and transparency against original asset.
- **Implementation**:
  - `src/pal/asset.{h,c}` — JSON-based asset loader using cJSON:
    - `rf_asset_load(base_name)` — loads `<base>_tiles.json` (NCGR),
      `<base>.json` (NCLR palette), `<base>_map.json` (NSCR BG map).
    - `rf_asset_render(scene, buffer, width, height)` — composites tiles
      from map grid into RGBA8 framebuffer using palette colors.
    - Supports 4bpp (color_depth=3) and 8bpp (color_depth=4) tile formats.
  - `src/pal/linux/pal_linux.c` — added `rf_render_update_texture()` to
    upload RGBA8 buffer to SDL texture and render to screen.
  - `include/rf/pal.h` — added `rf_render_update_texture()` declaration.
  - `src/game/main.c` — loads 10th anniversary logo asset (256×192, 768
    tiles, 256 colors) and renders it every frame.
  - `src/pal/CMakeLists.txt` — added cJSON dependency via pkg-config.
- **Bug fix (2026-12-26)**: J5 NSCR converter had offset bug — was reading
  map data from file offset 0x14 (inside NRCS header) instead of 0x24
  (NRCS start + 0x14). Fixed `tools/convert_nitro_assets.py` and re-ran
  converter (3529 files, 0 errors). Verified JSON now matches raw NSCR bytes.
- **Test asset**: `converted/10th_logo` — 256×192 screen, 32×24 tile grid,
  768 tiles (4bpp), 256-color BGR555 palette. Verified against ROM bytes
  in J5 report.
- **Verification** (2026-12-26): Builds clean under `-Werror` with cJSON
  1.7.19; runs at 60 Hz, displays logo with correct colors and tile
  arrangement. Absolute path to `converted/` hardcoded (test harness).
- **Not done / next**: dynamic asset path (asset root from PAL), multiple
  assets/scene switching, texture scaling/filtering, proper transparency
  blending (currently opaque), map attribute decoding (flip/priority bits
  ignored), 8bpp tile rendering untested.

- **Scope**: Implement SDL2-based windowing, keyboard input, and rendering
  backend to replace the 3-frame headless stub. Game logic must never call
  platform APIs directly (PORTING.md §2.2).
- **Implementation**:
  - `src/pal/linux/pal_linux.c` — SDL2 backend: creates 256×192 window
    (NDS native resolution), processes keyboard events, maps host keys to
    logical `rf_key` bitmask (X→A, Z→B, arrows→D-pad, Enter→Start, Backspace→
    Select, A/L, S/R), tracks held/pressed/released states per frame.
  - `include/rf/pal.h` — added `rf_pal_update_input()` (call once per frame
    before sampling keys) and `rf_pal_should_quit()` (window close or ESC key).
  - `src/game/main.c` — replaced fixed 3-frame loop with proper event loop:
    `while (!rf_pal_should_quit()) { update_input; render_begin; game_tick;
    render_end; wait_frame }`. Clears to dark gray (0x20,0x20,0x20).
  - `src/pal/CMakeLists.txt` — added pkg-config SDL2 detection, linked
    against SDL2 libraries.
- **Key mapping** (host → logical):
  - X → RF_KEY_A, Z → RF_KEY_B (SNES-style)
  - Arrow keys → RF_KEY_{UP,DOWN,LEFT,RIGHT}
  - Enter → RF_KEY_START, Backspace → RF_KEY_SELECT
  - A/S → RF_KEY_{L,R} (shoulder buttons)
  - ESC → quit
- **Verification** (2026-12-26): `cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug`
  + `cmake --build build` clean under `-Werror` with SDL2 2.32.74;
  `./build/src/game/rf` opens window, responds to keyboard, runs at 60 Hz
  until user quits. No installs needed (SDL2 already present via pkg-config).
- **Not done / next**: real texture rendering (K2: NCGR/NCLR/NSCR assets),
  filesystem backend over converted assets (J5), scene machine (K4).

### Task J5 (2026-12-26): Asset converters (2D Nintendo formats)

Report: `analysis/reports/asset_converters.md`. Tools: `tools/probe_j5_formats.py`
(header probe, 11/14 formats found), `tools/convert_nitro_assets.py` (converter,
**3529 files, 0 errors**), `tools/verify_j5_converters.py` (**28/28 PASS**).

- **Converted**: NCLR palettes (367), NCGR tiles 4bpp+8bpp (1058), NSCR BG maps (122),
  NANR animations (991), NCER cells (991) → JSON under `converted/` (derived, not committed).
- **Layouts verified against ROM bytes** (not just GBATEK): NCLR BGR555 palette at
  TTLP+8+0x10; NCGR 4bpp planar tiles (plane0 bytes 0–15, plane1 16–31, bit7=left);
  NCGR 8bpp direct; NSCR 16-bit map entries; NANR KNBA block/frame counts; NCER KBEC
  metatile table (8/16-B entries).
- **NSBMD structure findings** (converter deferred): Dict has two extra u16 fields
  (data-entry size, data-info size) after the Patricia tree before the data section —
  GBATEK diagram hides this. `model+8` = {u16 tex_pairing, u16 pal_pairing} + Materials
  Dict; material offsets relative to `model+8`. `board.nsbmd` parses cleanly (1 model,
  120 verts, 38 polys, bbox plausible). Vertex meshes/bone matrices/TEX0 not yet parsed.
- **Not converted**: NSBMD/NSBCA/NSBMA/NSBTA/NSBTP/NSBVA (3D, follow-up), NFTR fonts
  (custom, no GBATEK section; chunk walk done: FNIF/PLGC/HDWC/PAMC), VX video (Actimagine,
  1 file, needs decoder).

### Task L4 (2026-12-27): Map collision record reverse engineering (Phase 1)

- **Scope**: Identify and extract collision/walkability data from the 172 `.map`
  files. Static RE only; melonDS Phase 2 deferred.
- **Target**: `extracted/arm9.bin` opened in Ghidra as raw-binary @ base
  `0x02000800`, so **Ghidra address = ROM + 0x800** (matches the REA convention
  in `core_decompilation.md`). Report records Ghidra-space addresses.
- **CONFIRMED — hit-test function** `FUN_02043290` (Ghidra; ROM `0x02042a90`):
  point-in-AABB containment test over a record array with **stride 0x18 (24)**.
  Record fields: `x` u16 @ +0x06, `y` u16 @ +0x08, `w` u16 @ +0x0a,
  `h` u16 @ +0x0c; `flag` u8 @ +0x15 (`-1` skip, `0` register-touch via
  `FUN_0201dbd4`); event id u8 @ +0x0e (`-125`/`-1` = no interaction). Returns
  the record pointer on hit. **Only caller** = map-state update `FUN_02021788`
  (steady scene state 2), verified via `procedure_callers`.
- **CONFIRMED — record array location**: file offset **`0x36`** in every `.map`
  that has records; byte 0 = record index (u8 wrapping) acts as a
  self-validating marker. **172/172 maps parse, 550 records total.** Count
  distribution 1×44, 2×44, 3×35, 4×18, 5×11, 6×6, 7×2, 11×8, 12×4.
- **CONFIRMED — coordinate space**: all observed `w`/`h` are **multiples of 8**
  → 8-pixel tile granularity, so records are **pixel-space AABBs**, not tile
  indices. Max extent 2144×960 px = 268×120 tiles. `FUN_02042254` uses
  `tile * 0x18` (24 px = 3 tiles), consistent with 8px tiles.
- **CONFIRMED — season independence**: `CITY_01_{SPRING,SUMMER,AUTUMN,WINTER}`
  share identical record arrays → geometry is structural, not decorative.
- **Supporting functions** (all `maybe_`, see `symbols.csv`): `FUN_0205d428`
  (3×3 projection, 0x800 fixed-point, height 0xbf), `FUN_02042320` (wrapper),
  `FUN_02042068` (8-way bounds-checked cursor step, 23px), `FUN_02042254`
  (tile→screen). `FUN_020dcf68` is an entity-pool update (32×0x94), **not**
  collision — the initial lead was rejected.
- **NEGATIVE RESULT (important)**: the bulk `.map` payload is **not** a tile grid
  and **not** compressed with a known codec — entropy 7.2–7.55 bits/byte, 91–95%
  non-zero, but **not encrypted** (clustered histograms, 43 long constant runs).
  **LZ10 does not decode it**; **zlib/deflate does not decode it** (wbits
  15/-15/14/12/10/9 over `0x00..0x2000`). The file tail from `0x5d61c` is a
  sequential u16 tile-ID **allocation table**, not a spatial grid. K3's
  "tile-like ID regions" in `map_format.md` were a **false positive** (matched a
  monotonic counter ramp; its `<1000` threshold missed larger values).
- **Tool**: `tools/parse_map_collision.py` (`--all`, `--json OUT`, or explicit
  paths). Read-only; never touches `roms/` or `extracted/`.
- **Report**: `analysis/reports/map_collision_re.md`.
- **Verification**: parser run over all 172 maps, 550 records, no errors;
  record layout cross-checked field-by-field against the decompiled
  `FUN_02043290` access patterns.
- **Caveat**: this session's profile reports `ARM:LE:32:v7` while the persistent
  Task-D3 project used `ARM:LE:32:v5t` (ARM9 is ARMv5TE). Findings are
  self-consistent but v7-vs-v5t fidelity was **not** re-verified → medium
  confidence.
- **Phase 2 melonDS GDB trace (2026-12-27)**: `tools/trace_map_collision.py` +
  `tools/run_map_collision_trace.sh` (ARM9 stub port 3335, JIT off).
  Raw log `analysis/reports/map_collision_trace.log` (39,400 lines, 58 s).
  - **CONFIRMED — static parser is correct**: live game was on `FARM_01`; all 8
    dumped records match `FARM_01_SPRING.map` exactly (type/x/y/w/h, 8/8).
    `tools/parse_map_collision.py` is now verified against runtime ground truth.
  - **Corrects §2 of the report**: the record header (`r0`=0x0214ce6c, constant
    across 3,280 hits) is a **pointer table** into BSS (u32s 0x022c9d8c/db2/db4/
    db6), not inline fields. `+0x0c`/`+0x14` are NOT fixed field offsets.
  - **Revises the wall hypothesis**: `flag` (`+0x15`) was `0x00` for all 8
    FARM_01 records, so `flag == -1` does NOT mark walls. Wall-vs-interactable
    must come from `type`, another field, or the `evt` id — unresolved.
  - **Trace limitations**: breakpoint was at hit-test *entry* so the return
    value (NULL vs record ptr) was never logged; only first 8 of 11 records
    dumped; cursor ptr constant. A `0x55555555`-filled block at ~9 s confirms
    scene transitions reload the record array.
- **Phase 2b result-check trace (2026-12-27, CONCLUSIVE)**:
  `tools/trace_map_collision2.py` + `tools/run_map_collision_trace2.sh`.
  Log `analysis/reports/map_collision_trace2.log`. Breakpoint moved to the
  caller's result check (runtime `0x02021690` = `cmp r0,#0`, Ghidra
  `0x02021e90`) so `r0` = hit-test return value (0 = miss, ptr = hit).
  - **2,800+ misses, only 2 hits** in 90 s → hits are rare events, not
    per-frame wall contact.
  - HIT #1 → `FARM_01_SPRING.map` idx 0 (type 0x01, evt 0x02);
    HIT #2 → `FARM_ROOM01A.map` idx 0 (type 0xff, evt 0x00).
  - **CONFIRMED — `flag` (+0x15) is a runtime "touched" latch**: runtime record
    bytes are byte-identical to the `.map` file record except `+0x15`, which
    flips `0x00 → 0x01` on contact. Matches `FUN_02043290` calling
    `FUN_0201dbd4(...,1)` to register the touch. So `flag` does NOT mark walls.
  - **RESOLVED**: the record array is an **interactable/trigger table**, not a
    collision table. `evt` (+0x0e) is the interaction id; caller branches on
    `1..3` to pick a scene-transition type; `evt==0` = no interaction.
    Player-vs-terrain blocking is a separate, still-unfound system.
  - **Caveat (user-reported)**: both traces ran from **melonDS save states**,
    skipping the main menu. Only `FARM_01`/`FARM_ROOM01A` were seen, and both
    hits landed on **idx 0** — a special structural record (present in all 172
    maps; `type=0xff` in 168, `type=0x01` in only the 4 `FARM_01_*`). Hoe and
    wall-bumping produced **no hits**, consistent with terrain interactions not
    using the record table. A representative sample needs a normal boot into
    live gameplay across CITY/DUNG/ROOM.
- **Phase 2c normal-boot trace (2026-12-27, REPRESENTATIVE SAMPLE)**:
  `tools/trace_map_collision3.py` + `tools/run_map_collision_trace3.sh`
  (180 s). Log `analysis/reports/map_collision_trace3.log`; save-state trace
  preserved as `map_collision_trace2_savestate.log`.
  - **7,128 misses vs 9 hits across 5 distinct maps** (FARM_01, FARM_ROOM01A,
    CITY_01, CITY_02, F_MAP01). Every hit matched a `.map` file record exactly,
    including `evt` (+0x0e) and `id` (+0x0f) bytes.
  - Records **beyond idx 0** exercised (idx 1,2,3,6) — save-state caveat resolved.
  - `flag`=0x01 on every hit vs 0x00 in file — touch latch reproduces everywhere.
  - New `evt` ids: 0x06, 0x0d, 0x0e, 0x15 (interaction/trigger types).
  - **WALL QUESTION SETTLED NEGATIVELY**: user actively bumped terrain walls and
    objects, yet only 9 hits vs 7,128 misses. **Terrain walls are NOT in this
    record table.** Several hits are thin strips (h=8/16 = edges/borders), others
    block-shaped (112x48, 32x32), but none match the walls that blocked the player.
  - **FINAL L4 CONCLUSION**: the 24-byte record array is an
    **interactable/trigger table** (doors, signs, crops, warps, edge strips),
    NOT terrain collision. Player-vs-terrain blocking lives elsewhere — likely
    the undecoded `.map` tilemap payload or a tile-attribute layer.
- **Not done / next**: C-side loader in `src/`, player hitbox vs AABB test, and
  the real terrain-blocking system (NOT the record table — that is now resolved
  as interactables only).
- **Phase 2e static sweep (2026-12-27)**: swept every function in the map
  handler's call graph for terrain blocking — **it is not there**.
  - `FUN_02042068` (cursor step, ROM `0x02041868`): projects entity 3-D pos,
    steps ±23 px by direction nibble `((*(ent+0x10)>>13)+4)&7`, clamps to map
    width/height only. **No tile-walkability test.**
  - `FUN_0205d428` (ROM `0x0205cc28`): pure 3×3 matrix projection; returns -1
    only when off-screen. All 6 callers checked; `FUN_02092c88`/`FUN_02092cd8`
    are thin wrappers (ruled out).
  - Farming system `FUN_0201f7bc` (ROM `0x0201efbc`): reads per-tile u32
    attributes (row ptrs `DAT_0203bf24`, counts `DAT_0203bcb0`), checks bits
    24–28 == 1 ("plantable"). Those arrays have exactly one xref each —
    farming-only. Walkability is NOT read from them by movement code.
  - Ruled out: `FUN_020212e0` (visual redraw + camera), `FUN_0201b1e0`
    (camera clamp), `FUN_020905d0` (NPC overlap).
  - **Conclusion**: blocking lives in the entity/character update path outside
    the map handler. Player world pos HYPOTHESIS = `ent[0..2]` (the point
    `FUN_020bac24` transforms), direction = `ent+0x10`.
  - **Phase 2e trace prepared**: `tools/trace_map_collision5.py` +
    `tools/run_map_collision_trace5.sh` sample `ctx+0x2d0` (cursor x/y),
    `ctx+0x2dc` (step result), `ent[0..2]` (world pos), `ent+0x10` (direction)
    per frame; freeze detection on world pos with stable direction. Fixes the
    Phase 2d mistake (sampling `ent[0:16]` as one block = timers mixed in).
    Awaiting a user-run wall-only session.
- **Phase 2f wall-only trace (2026-12-27, CONFIRMS position field)**:
  user ran 30 s (1 s walk / 3 s wall-press ×5). Log
  `analysis/reports/map_collision_trace5.log` (1,803 frames). The 5 tracer
  freeze periods match the user's 5 wall presses exactly.
  - **CONFIRMED `ent[0..2]` = player world pos** (x, y=0, z). Walking changes
    x/z by **±20480**/frame (axis) or **±14480** (diagonal = 20480/√2,
    normalized); y always 0. Wall press freezes the tuple (208/215 frames
    identical). **Corrects Phase 2d** (the 16-byte block conflated position
    with animation/timer fields at ent[3..15]).
  - Cursor `ctx+0x2d0` is a derived screen-space output (x 13–17, y 9–12),
    NOT the collision position. `stepres` `ctx+0x2dc` is not a wall signal.
  - Entity struct (HYPOTHESIS): +0x00 x, +0x04 y=0, +0x08 z, +0x10 direction
    (move dir = `(v>>13)+4 & 7`). World coords ~4.5–5.3 M (distinct from the
    record table's pixel AABBs).
  - **Blocking lives in the character/entity update that writes `ent[0..2]`**
    (not the map handler). Next: find that writer + its terrain-walkability
    source. Options: (1) GDB watchpoint on `*(ent+0)`, (2) static hunt for
    movement constants 0x5000/0x3890, (3) defer exact RE and prototype.
    Report §11.
- **Phase 2g watchpoint trace (2026-12-27, FAILED)**: hardware write-watchpoint
  on `ent+0`/`ent+8` (trace6) **crashed gdb** (SEGV / SI_TKILL, core dumped)
  right after the watchpoints were armed; no hit logged; melonDS session died
  with gdb. melonDS GDB stub does not support hardware watchpoints → **watchpoint
  approach is a dead end.** Movement-constant search also dead (speed computed,
  not stored). Terrain blocking still unresolved: code hidden + data in the
  undecoded `.map` payload. Next session: (a) decode `.map` payload, (b) bounded
  static hunt for the character update, or (c) pivot to prototype (movement +
  record-table triggers), defer wall collision. Report §12.
- **Phase 2h entity-writer sweep (2026-12-27, PAUSED)**: user proposed a
  "full memory session" (2-5 s, collide with walls twice). Verdict: a true
  call-trace is impossible on melonDS (no single-step; SW bp table tiny;
  watchpoints crash, Phase 2g). Pivoted to two feasible tracks.
  - **Static sweep (fixed, reproducible)**: `tools/EntWriter.java` (headless,
    base-0 import) scans every function for a base reg that stores +0x00/+0x08
    and loads +0x10. Compile bug fixed (`getFunctionStart`→`getInstructions`).
    19 candidates; `0x000cdf80` (tiling) and `0x000a0100` (init) verified FALSE
    positives. Heuristic too broad → candidate generator only, low confidence.
    Report `analysis/reports/ent_writer_sweep.md`. Headless addr = runtime −
    0x02000000; report/MCP addr = runtime + 0x800.
  - **Scoped memory-diff trace (RUN, 1 bp)**: `tools/trace_ent_memdiff.py`
    captured 1159 frames/20 s with 44 freeze events; world coords advance while
    walking, freeze on wall-press. Confirms freeze detection + position fields.
    Does NOT identify the writer (samples memory, not code).
  - **Candidate-breakpoint trace (FAILED)**: `tools/trace_candidate_bp.py`.
    1-bp anchor works (363 frames/6 s); 6-bp set died at frame 1; a later 3-bp
    run never attached and **froze melonDS** (user-reported). melonDS GDB stub
    is unreliable for multi-SW-breakpoint tracing. Multi-bp route abandoned.
  - **Strong static filter (T1) empty**: no function loads ent from `[ctx+0x28]`
    AND stores +0/+8 AND loads +0x10 in-body → the writer receives the entity
    as an ARGUMENT. T2 (shape-only) still 19, 2 excluded. See
    `analysis/reports/ent_writer_sweep.md`.
  - **Pause state**: melonDS frozen (needs restart). Next options: (a) enumerate
    callers of the 17 unverified T2 candidates, keep those reached from the
    per-frame path; (b) single-bp cycle (anchor + 1 candidate/run) after
    restart; (c) defer terrain collision and prototype.
  - **DECISION (user)**: defer terrain collision; prototype movement +
    interactable triggers (Task L9). Delivered `src/game/triggers.{h,c}`
    (RE'd 24-byte record table + AABB enter-edge callback) wired into
    `src/game/main.c`; builds clean (-Werror). Real .map loading + wall
    collision remain follow-ups (extracted/ + converted/ empty).
- **Phase 2i DeSmuME GDB stub (2026-12-28, ENABLED — watchpoint strategy
  unblocked)**: user installed DeSmuME (CLI, `--arm9gdb PORT`); source at
  `~/desmume/desmume`. Verified live against the ROM (ROM copy in /tmp, real
  .sav untouched): connect ✅, register reads ✅ (`$pc`=0x02000800 = exact
  ARM9 entry → 'g' layout OK for r0-r15), memory reads ✅, **Z0 instruction
  breakpoints ✅** (fired at 0x02000c68, `$pc` read in handler). Software
  watchpoints (Z2/Z3/Z4) exist via memory-I/O interception
  (`gdb_write32 → check_breaks_gdb`) — unlike melonDS (Phase 2g crash).
  - **BUG FOUND + FIXED (user-approved)**: `make_stop_packet` emitted watchpoint
    stops as `T06` (SIGABRT) instead of standard `T05` (SIGTRAP); GDB rejected
    them (`SIGABRT not sent` → `Cannot execute this command while the target
    is running`). Patched `gdbstub.cpp:667-668` ABRT→TRAP, incremental ninja
    rebuild (backup `gdbstub.cpp.orig_t06`). SIGABRT error gone; Z0 unaffected.
  - **Mechanism confirmed in source**: `meson.build:307` adds `-DGDB_STUB`
    globally, so `MMU.h:1077-1082` routes CPU data reads/writes through
    `cpu->mem_if` = the stub's watchpoint-checking interface (comment: "so the
    GDB stub isn't broken"). JIT auto-off with stub on.
  - **Synthetic Z2 probes inconclusive**: watchpoints on 0x0211b3d4 + 7 other
    BSS globals (`tools/test_desmume_{watchpoint,bp,comb,multi}.py`) logged no
    hits during boot/title — most likely those words are simply not written in
    that window (test-address problem), not a mechanism failure; Z0 (same
    stop-propagation path) works. Definitive test needs gameplay (ent X/Z are
    written every frame while walking — Phase 2f).
  - **Stub quirks**: no detach packet ('D') → runner kills the emulator instead;
    exact-address watchpoint matching (size ignored) → ent words watched as
    `*(int*)` u32 stores.
  - **Trace prepared**: `tools/trace_desmume_ent_writer.py` +
    `tools/run_desmume_ent_writer.sh` (port 3336, log
    `analysis/reports/map_collision_trace7_desmume.log`). Phase A: Z0 anchor at
    map-update 0x02020F88 captures ctx→ent=`*(ctx+0x28)`; Phase B: Z2 on ent+0
    (X) / ent+8 (Z), logs pc/lr/sp/r0-r3 + stack code-like words per trap
    (runtime and +0x800 Ghidra forms), auto-stops after MAX_HITS=6. Awaiting
    user-run wall session.
- **Phase 2j watchpoint crash diagnosis + stub fixes (2026-12-28)**: user ran
    the trace; Phase A worked (ANCHOR READY ctx=0x02140b40 ent=0x02194308
    world=(6963200,0,2606848) dirraw=0x0) but **gdb SIGSEGV'd** the moment the
    first ent-write trap was delivered (rc=139, core dumped; no WATCH line).
  - **Core analyzed** (pid 1138638, `coredumpctl gdb`): crash is *inside gdb*
    at `mov 0x70(%rax),%rax` (vtable deref of a stale object) in gdb's
    C++ stop-dispatch path (frames #5-#8 unsymbolized; #16-#21 libpython3.14
    incl. PyEval_EvalCode). The DeSmuME watchpoint trap DID reach gdb —
    watchpoints work; gdb choked on the stop reply. No gdb debug symbols
    installed (`/usr/lib/debug/.build-id` empty) — did not install any.
  - **Stub defects found in source** (`~/desmume/.../gdbstub.cpp`, backup
    `gdbstub.cpp.bak_pre_watchfix`):
    (a) `make_stop_packet` emitted the watch address **LSB-nibble-first**
    (`0x02194308` → `80349120`) and no `thread:` field — spec-wrong, gdb
    cannot correlate the stop with the watchpoint;
    (b) `check_breaks_gdb` never set `found_break=1`, so after a match the
    list walk continued and could stall/re-notify repeatedly, overwriting
    `stop_type`/`stop_address` — inconsistent stop state.
  - **Fixes applied + rebuilt** (ninja clean): (a) stop reply now
    `T05{a,r}watch:thread:01;<addr MSB-first>;`; (b) `found_break = 1` after
    the first match. Build note: no `-DDEVELOPER`, so the `stalled` flag does
    NOT pause `armcpu_exec` — the CPU keeps running while gdb processes a
    stop, so a hot address can queue many traps.
  - **Trace hardened** (`tools/trace_desmume_ent_writer.py`): stop() handlers
    are now minimal — log a marker FIRST, no `parse_and_eval`/memory reads
    inside the handler; the first trap returns True (target stops), and the
    pc/lr/sp/r0-r3 + ent snapshot + stack scan are dumped AFTER `continue`
    returns, while the target is stopped. `TRAP_BUDGET` env (default 2) caps
    traps so gdb is never asked to process a burst of stop replies.
    Runner `tools/run_desmume_ent_writer.sh` passes TRAP_BUDGET.
  - **Z0 regression smoke test**: passed (breakpoint set/continue cycle OK;
    rc=124 was the batch-timeout exit, not a stub failure).
  - **Status**: awaiting a fresh user wall session to capture the ent[0..2]
    writer. On success: pc+0x800 → Ghidra function → decompile the writer →
    identify the terrain-walkability test (completes L4 terrain piece).
- **Phase 2k gdb watchpoint-creation crash ROOT-CAUSED (2026-12-28)**: user
    re-ran; crash recurred at the *save-game load transition* (not a wall
    press). Wire capture (`set debug remote 1`,
    `tools/run_desmume_wire_capture.sh` + `trace_desmume_wire_capture.py`,
    log `analysis/reports/map_collision_wire_capture.log{,.gdb}` — the
    217 MB `.gdb` capture was deleted 2026-12-29 as superseded; findings are
    preserved in this bullet, successful capture is
    `map_collision_wire_capture2.log.gdb`) proved the
    crash is **inside gdb while CREATING the watchpoint**, before any trap:
    gdb sends `qSupported:...hwbreak+;swbreak+;multi-wp-addr+...`, the stub
    replies EMPTY (unsupported); gdb still creates a *hardware* watchpoint
    (`Hardware watchpoint 2: *(int*)0x02194308`), reads a couple of words,
    then SIGSEGVs (NULL vtable deref) — no `Z2` packet was ever sent.
  - **ROOT CAUSE**: gdb 18.1 bug — creating a hardware watchpoint on a remote
    target that does not advertise `hwbreak` support leads to a NULL-deref in
    gdb's watchpoint bookkeeping. The DeSmuME stub never answers `qSupported`.
  - **FIX (verified)**: `set can-use-hw-watchpoints 0` forces software
    watchpoints; the stub intercepts all CPU stores (GDB_STUB build) and
    delivers Z2/Z3/Z4 traps. Synthetic test: watchpoint on `0x0211b3d4`
    created + deleted cleanly, gdb rc=0 (no crash). Applied in
    `tools/trace_desmume_ent_writer.py` (line ~45) and
    `tools/run_desmume_ent_writer.sh` (`-ex 'set can-use-hw-watchpoints 0'`).
    Watchpoint message changes from `Hardware watchpoint N` to `Watchpoint N`.
  - **Status**: fix verified at watchpoint-creation level; awaiting a fresh
    user wall session to capture the ent[0..2] writer for real.
- **Phase 2l watchpoint crash ROOT-CAUSED: creation inside stop() handler
  (2026-12-28)**: user re-ran; still crashed at the save-load transition.
  Wire capture (`tools/run_desmume_wire_capture.sh`) with the qSupported fix
  showed the stub now answers `qSupported` correctly
  (`PacketSize=800;swbreak+;hwbreak+...`) but gdb STILL crashed at the same
  instruction (`mov 0x70(%rax),%rax`, rax=0) right after `Watchpoint 2`
  was created — so qSupported was not the trigger.
  - **REPRODUCTION**: a synthetic test (anchor bp → continue → stop →
    create watchpoint *inside the stop() handler*) reproduced the SIGSEGV
    (rc=139); the same sequence with the watchpoint created *outside* the
    handler (main flow, after continue returns) worked (rc=0). **Root cause:
    gdb 18.1 SIGSEGVs when a watchpoint is created from inside a breakpoint
    stop() handler** (NULL vtable deref in watchpoint bookkeeping).
  - **FIX**: restructured `tools/trace_desmume_ent_writer.py` — the Anchor
    stop() handler now only captures ctx/ent and returns True (stopping the
    target); the EntWatch watchpoints are created from the MAIN flow after
    `continue` returns, while the target is stopped and gdb is clean. Then
    a second `continue` resumes. (Also kept: qSupported handler in the stub,
    `found_break=1`, MSB-first stop address, `can-use-hw-watchpoints 0`.)
  - **Status**: awaiting a fresh user wall session. If it still crashes, the
    next lever is the stub's stop-reply/`m`-packet behaviour during watchpoint
    value initialisation (gdb reads the watchpoint word twice before crashing).
- **Phase 2m gdb crash ROOT-CAUSED + plain-bp rewrite (2026-12-28)**: user
    re-ran; still crashed. Synthetic tests isolated TWO distinct gdb 18.1
    crash triggers on this stub (both NULL vtable deref, rc=139):
    (1) a Python breakpoint `stop()` handler **returning True**; and
    (2) **creating a watchpoint inside a `stop()` handler**. A handler that
    only logs and returns False is SAFE (388-hit test), and a **plain gdb
    breakpoint** (no Python handler) stopping the target is SAFE.
  - Also fixed: the stub's `qSupported` reply over-claimed (`QThreadEvents+`,
    `multiprocess+`) causing "QThreadEvents conflicting enabled responses";
    trimmed to `PacketSize=800;swbreak+;hwbreak+;xmlRegisters=arm`.
  - **REWRITE** (`tools/trace_desmume_ent_writer.py`): Phase A now uses a
    **plain Z0 breakpoint + main-flow polling loop** (continue → read ctx/ent
    → re-arm if invalid) — no Python handler for the anchor. Phase B creates
    the EntWatch watchpoints **from the main flow** (target stopped). EntWatch
    handlers log pc/lr/sp/r0-r3 + ent snapshot + stack for the first
    TRAP_BUDGET traps and **always return False** (never True, never touch
    watchpoints). Run ends at the runner timeout; log flushed per line.
    Runner gained a Ctrl-C `trap cleanup` so a manual stop is safe.
  - **Synthetic sanity check PASSED**: plain-bp anchor polled once, captured
    valid ent, created Watchpoint 2/3 from the main flow, no crash (rc=124 =
    expected timeout on a title-screen emulator that never writes the ent).
  - **Status**: awaiting a fresh user wall session. On success: map WATCH-CTX
    pc → Ghidra (+0x800) → decompile the writer → terrain-walkability test.
- **Phase 2n writer FOUND + collision chain RE'd (2026-12-29, SUCCESS)**:
  wire capture (`set debug remote 1`, log
  `analysis/reports/map_collision_wire_capture2.log.gdb`, parser
  `tools/extract_wire_pcs.py` → `analysis/reports/wire_pc_extract.txt`)
  captured **1,266 watchpoint traps** (633 X `0x02194308`, 633 Z
  `0x02194310`) in ~22 s. Writer pcs: `0x0208217c`/`0x0208218c` (runtime;
  Ghidra `0x0208297c`/`0x0208298c`) — the stub reports the post-store pc;
  the actual stores are `0x02082978: str r0,[r5]` and `0x02082988:
  str r0,[r5,#8]` in **`FUN_020828fc`** (Ghidra; runtime `0x020820fc`) =
  unconditional integration `ent[0]+=ent[0x18]`, `ent[8]+=ent[0x20]`.
  Trap regs: r5=ent, r10=r12=ctx, r0=stored world coord (6,963,200 X /
  2,606,848 Z), lr→`FUN_02082eb4` chain. Outliers `0x0208321c`/`0x02083228`
  = `FUN_020839f8` pos-writer helper (1 trap/session, load path).
  - **Blocking chain (CONFIRMED, static)**: `FUN_02082d84` (world→tile via
    `FUN_02041f9c`, clamp ±1) → `FUN_020830b0` (wall-slide resolver: gate
    current probe, zero blocked-axis velocity, slide probes (x±1,z)/(x,z±1),
    unblocked axis vel = ±**0x5000** = 20480 = the Phase 2f step) →
    **`FUN_02082eb4` walkability gate** (0=pass/2=blocked) with 5 probes:
    1. `FUN_0203aed8` **2-bpp terrain bitmap** (4×4-tile blocks, layer at
       `map+0xaf1c`; non-zero → BLOCKED) — primary terrain test;
    2. `FUN_0203be78` 3D-object matcher + ray projection `FUN_02092b04`;
    3. `FUN_02043524` record-solid test — **NEGATIVE: blocks only on
       flag==-1 records; 0/550 records in 172 maps have flag 0xff → inert**
       (corrects §9/§12: walls are not in the record table either);
    4. `FUN_020e76dc` POI/region matcher (16×0x4e, 16.16 fixed-point);
    5. `FUN_020dcea4` NPC/monster overlap (pool `DAT_020dcf64`).
    Map ctx = `*DAT_02083098` (8 reads in gate, **no resolved writer** —
    set indirectly; follow-up).
  - **Symbols**: 12 new rows in `docs/symbols.csv` (all `maybe_`, pending
    user approval per rule 8). Report: `analysis/reports/map_collision_re.md`
    §13.
  - **Remaining**: decode the `map+0xaf1c` terrain-bitmap layer (last piece
    for faithful C-side collision); identify the map-struct writer;
    `FUN_02092b04` ray semantics (low priority).

### Task L5 (2026-12-29): Port input handling from ROM

Report: `analysis/reports/input_port.md`. Method: capstone raw-byte
disassembly (ground truth per .rules) via resyncing sweep from entry.
**Ghidra 12.2 (REA) function boundaries in 0x02013e00..0x02014140 are
misaligned** (resolved 0x02013e90 -> unrelated FUN_02013e88, 0x02013fb8 ->
linked-list FUN_02013f88); Ghidra pseudocode NOT used for findings, recorded
only as misalignment evidence.

- **Keypad struct + 3 helpers CONFIRMED** (full disassembly): scanner
  `0x02013e90` (KEY_INPUT 0x04000130 active-low | shared 0x027fffa8,
  ^0x2fff -> active-high, &0x2fff; [r4+0x2c]!=0 -> reset path), edge
  `0x02013fb8` (held/pressed/released accumulators + d-pad exclusion
  LEFT<->RIGHT 0x20/0x10, UP<->DOWN 0x40/0x80; prev=[r0+4]), repeat
  `0x02013f30` (counter, tick at ==delay/>=rate -> repeat_out=held&0xff0,
  snapshots held_out/pressed_out, clears accumulators). Init `0x020140d8`
  sets delay/rate, zeroes state, scans x2 (ROM quirk).
- **Thresholds CONFIRMED**: init call `0x02025814` passes delay=0x18 (24),
  rate=0x1e (30) frames. At 60 Hz: first repeat ~400 ms after press, then
  every 6 frames (~100 ms); only d-pad+L/R (0xff0) repeat, buttons don't.
- **Callers CONFIRMED** (resyncing BL sweep): scanner called once per frame
  from frame tick `0x020250b0` (struct at ctx+0xa000+0xf0c); game reads
  held_out +0x24 testing L(0x200)/R(0x100)/SELECT(0x4)/START(0x8) at
  `0x020250ec..0x0202510c` (held-combo check) — confirms struct layout +
  NDS key-bit map.
- **Port**: `src/core/input.{h,c}` (rf_input_init/rf_input_scan, faithful
  struct offsets). Wired: rf_game_context gains `input` + `menu_cursor`;
  rf_game_init uses ROM thresholds; rf_game_tick scans once per frame
  (mirrors 0x020250b0); scene machine title/map use pressed_out edges
  (replace ad-hoc prev_keys), MENU handler drives menu_cursor from
  repeat_out (auto-repeat demo); MAP+START->MENU, MENU+SELECT->MAP.
- **Verification**: unit test `tools/test_input_port.c` (17/17 PASS: press/
  held/repeat timing — first tick frame 25, period 6; buttons no-repeat;
  directional exclusion; scan_gate reset). Scene integration test
  `tools/test_scene_input.c` (9/9 PASS: map->menu->cursor->map, headless).
  Full build clean (-Werror). **Live keyboard verification PASS** after the
  user enabled xdotool synthetic input on Wayland: `tools/test_menu_navigation.sh`
  drives the real SDL window (SDL_VIDEODRIVER=x11) through map->menu->cursor
  (down/down/up/clamp)->map — all checks pass. (Synthetic same-key double-press
  is occasionally dropped by xdotool; clamp is also proven headlessly.)
- symbols.csv: +5 rows (4 function maybe_ high, 1 data maybe_ low).
- **HYPOTHESIS**: shared-work word 0x027fffa8 role (no writer found);
  directional-exclusion gameplay intent; scan_gate +0x2c writer (none found
  statically); double-scan-in-init hardware reason.

### Task L6 (2026-12-29): Port asset loading chain

**Status**: ✅ COMPLETE

Implemented FS-style asset loading with file_id → path mapping, matching the original game's NitroSDK filesystem architecture.

**Key Deliverables**:

1. **Filesystem Index** (`src/pal/fs_index.{h,c}`)
   - Bidirectional file_id ↔ path lookup from `extracted/fs/manifest.json`
   - Supports 5,227 files across 3 directories
   - O(n) linear search (acceptable for current scale)
   - ~1.5 MB memory footprint

2. **PAL Filesystem Implementation** (`src/pal/linux/pal_linux.c`)
   - `rf_fs_open(path)`, `rf_fs_read(f, buf, size)`, `rf_fs_close(f)`
   - Added `rf_fs_get_size(f)` for size queries
   - Asset root configuration via `rf_assets_set_root(root)`
   - POSIX FILE* backend

3. **Asset Loader Update** (`src/pal/asset.c`)
   - Replaced direct `fopen()` with PAL filesystem API
   - Added `load_file_by_id()` for FS-style loading
   - Added `rf_asset_load_by_id(file_id)` public API (stub, ready for lazy loading)
   - Maintains backward compatibility with `rf_asset_load(base_name)`

4. **Testing**
   - `tools/test_fs_index.c`: All lookups verified (IDs 2, 3, 100; paths dwc/utility.bin, res/00_brushing.nsbca)
   - `tools/test_asset_loading.c`: FS operations, legacy asset loading, camp_bg03 rendering
   - All tests compile and pass ✅

**Architecture**:
```
Game Code → Asset Loader → PAL Filesystem → Filesystem Index → Manifest
```

**Backward Compatibility**: ✅ Legacy path-based API still works

**Future Work**: Lazy loading implementation, hash table optimization, streaming for large maps

**Report**: `analysis/reports/task_l6_asset_loading.md`

### Task L7 (2026-12-29): Add save/load system

**Status**: ✅ COMPLETE

Implemented complete save/load system with NEW binary format, validation, and scene machine integration.

**Key Deliverables**:

1. **Save Format** (`src/game/savegame.{h,c}`)
   - Binary, little-endian: magic 'RFSV' + version + payload_size + payload + FNV-1a-32 checksum
   - NEW format (original DS card-save not RE'd; rationale in report)
   - Full validation: magic, version, size consistency, checksum, bounds checks
   - Rejects corrupt/truncated/wrong-version files

2. **API**
   - `rf_savegame_save(data, path)` — serialize + write
   - `rf_savegame_load(data, path)` — read + validate + deserialize
   - `rf_savegame_exists(path)` — check file existence
   - Platform-independent (plain stdio I/O)

3. **Scene Machine Integration**
   - Added `menu_action` callback hook to `rf_game_context` (core.h)
   - MENU state: A press invokes hook with cursor item (0=Save, 1=Load, 3=Exit)
   - Core doesn't depend on game modules (clean layering)

4. **State Persistence**
   - Scene state: scene_state, scene_next, ramp counters, menu_cursor, frame_count
   - Player state: player_x, player_y
   - Map progress: map_id, trigger latches (256 entries via triggers.c API)
   - Inventory (prototype): 3 sample items (turnip seeds, watering can, bread)

5. **Testing**
   - `tools/test_savegame.c`: 21/21 PASS
   - Round-trip: save → load → compare all fields (15 checks)
   - Corrupt file rejection (byte flip)
   - Truncated file rejection
   - Wrong version rejection
   - Missing file handling
   - Full build clean (-Werror)

**Architecture**:
```
main.c (app) → savegame.c (module) → stdio I/O
                ↑
         rf_save_data struct
```

**Usage**: START → MENU → A on item 0 (Save) / 1 (Load) / 3 (Exit)

**Save Location**: `saves/rf1_save.dat` (created on startup)

**Backward Compatibility**: ✅ New system, no legacy save format to support

**Future Work**: Real inventory system, multiple save slots, compression, cloud saves

**Report**: `analysis/reports/task_l7_save_load.md`

### Task L8 (2026-12-29): Audio playback (optional/nice-to-have)

**Status**: ✅ COMPLETE (partial — SFX + BGM prototype; SSEQ sequencer deferred)

Implemented basic audio playback via SDL2 with converted WAV assets from the
Nintendo SDAT container (`res/sound_data.sdat`, file_id 4982).

**Key Deliverables**:

1. **SDAT format RE** (analysis/reports/audio_format.md)
   - FAT: 16-byte entries, **absolute** offsets from SDAT+0 (not FILE-relative)
   - STRM HEAD content at 0x18 (not via pointer at 0x10)
   - IMA-ADPCM: step index = `INDEX_TABLE[nibble&7]`, per-block predictor reset
   - Multi-block decode mandatory (single-stream drifts to DC)
   - Contents: 111 SSEQ, 39 SBNK, 2 SWAR, 504 STRM files

2. **Converter** (`tools/convert_sdat.py`)
   - Decodes all STRM + SWAR to WAV (PCM16 mono) in `converted/audio/`
   - 643 files, ~29 MB total
   - Quality checks pass (per-block decode, mean/rms/clipping stats)
   - SSEQ dumped as hex only (no sequencer)

3. **Audio backend** (`src/pal/audio.{h,c}`)
   - SDL2 audio with 8-channel pool (BGM + 7 SFX)
   - WAV loader (mono 16-bit PCM), linear-interpolation resampling
   - Graceful degradation: game runs silently if no audio device
   - API: `rf_audio_init/play_bgm/play_sfx/stop_all/shutdown/enabled`

4. **Wiring**
   - `src/pal/linux/pal_linux.c`: audio init in `rf_pal_init`, cleanup in shutdown
   - `src/game/main.c`: BGM on startup, SFX on menu cursor move + trigger events
   - `src/core/core.h`: `menu_cursor_move` hook added to `rf_game_context`
   - `src/core/scene_machine.c`: invokes hook when cursor changes

5. **Testing**
   - Build clean (-Werror)
   - Smoke test: `SDL_AUDIODRIVER=dummy ./build/src/game/rf` → "AUDIO: BGM playing"
   - Manual unit test: all API paths verified (init, play_bgm, play_sfx, stop, shutdown)

**Architecture**:
```
main.c (app) → rf_audio_* (PAL) → SDL2 audio callback → mixer → device
                ↑
         converted/audio/*.wav (from SDAT)
```

**Usage**: BGM plays automatically on startup; SFX on menu navigation + triggers.

**Limitations / Future Work**:
- **SSEQ sequencer**: 111 sequencer files (SEQ_*, SE_*) not implemented — requires
  full NDS sound hardware emulation (sequencer → APU → mixer). Estimate 500-1000 LOC.
- **Volume control**: Fixed volumes (BGM 100, SFX 128); original uses per-track volume.
- **Streaming**: Loads entire WAV into memory; original streams from ROM.
- **Resampling**: Linear interpolation (aliasing on high-freq content).

**Report**: `analysis/reports/audio_format.md`

**Note**: BGM "done when" criterion partially met via SFX prototype. Full BGM
requires SSEQ sequencer (deferred). Current implementation plays converted SWAR
samples as BGM (Bgm_MAIN_ARC_001.wav) — not ideal but demonstrates the pipeline.

### Task M0 (2026-12-29): Restore data pipeline

**Status**: ✅ COMPLETE

Regenerated all gitignored data dirs from the ROM (which was present at
`roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds`,
SHA-256 `5593da44…68ec6` matched by `tools/extract_ds_binaries.py`).

**Pipeline run (in order)**:
1. `tools/extract_ds_binaries.py` → arm9.bin (1,191,352 B, sha `b4c3ad2c…`)
   + arm7.bin (166,336 B, sha `50437f37…`) + `extracted/binary_manifest.json`.
2. `tools/extract_overlays.py` → overlay_0.bin (572,640 B) + overlay_1.bin
   (32 B) + manifest.
3. `tools/extract_fs.py` → 5,227 files, 109,272,715 B total +
   `extracted/fs/manifest.json`.
4. `tools/convert_nitro_assets.py` → 3,529 converted, 1,699 skipped, 0 errors.
5. `tools/convert_sdat.py` → 506 STRM + 2 SWAR → `converted/audio/*.wav`.

**Validation**:
- `tools/validate_task_c.py`: **40/40 PASS** (all 5,227 files sizes+hashes
  match ROM; total bytes match).
- `tools/verify_j5_converters.py`: **28/28 PASS** — after fixing a
  validator-only bug: `verify_nscr()` read screen data at file offset 0x14,
  but per GBATEK (`dsfiles2dvideo.md` NRCS chunk) map data is at NRCS+0x14
  with NRCS at file 0x10 → **0x24**. The converter has used 0x24 since the K2
  fix; only the validator was stale. Evidence: 10th_logo.NSCR NRCS chunk size
  1556 = 0x10 header + 1536 screen data ((256/8)*(192/8)*2), exactly filling
  the 1572 B file; data at 0x24 is uniform 0x4000 (tile 0, palette 2 —
  plausible for a logo screen).

**Build + smoke test**: CMake build clean (-Werror). `SDL_VIDEODRIVER=dummy`
run: game inits, loads real `converted/camp_bg03` asset set, plays BGM
(`converted/audio/Bgm_MAIN_ARC_001.wav`), stable 60 Hz loop (frame debug
output), exits only on timeout. Note: stdout is block-buffered when piped —
use `stdbuf -oL` to see startup messages.

### Task M1 (2026-12-29): Collision chain re-anchor — M1a DONE

Report: `analysis/reports/m1_collision_reanchor.md`. M1 split into M1a
(re-anchor) / M1b (decode) / M1c (port) after a blocking discovery:

- **Ghidra project was lost** (build/ had only CMake output). Re-imported
  arm9.bin fresh: 3,399 functions, auto-analysis clean (0 errors, 54 s).
  Created anchor functions `maybe_scene_machine` @ 0x02024024 +
  `maybe_frame_tick` @ 0x02025080 (Ghidra missed them; valid prologues;
  frame tick matches L5 exactly).
- **`map_collision_re.md` §13 addresses do NOT reproduce**: gate/resolver/
  bitmap/record addresses resolve to unrelated helpers; `DAT_02083098`
  contains ARM instructions, not a data pointer; semantic scans (0x5000,
  0xaf1c displacement) empty. Root cause (HYPOTHESIS): the lost project had
  different function boundaries (Ghidra discovery is analysis-order
  dependent). Report *semantics* still valid; *addresses* partially wrong.
- **Writer region CONFIRMED via capstone** (ground truth per .rules/L5
  precedent): 0x02082800..0x02082a00 references ent+0x18/+0x20 (velocity)
  and ent+0x10f (blocked flag), matching §13's writer description.
  Callees: 0x020826b4, 0x02038464 (jump-table dispatcher); caller 0x020826a8.
- **Seasonal diff negative result**: `tools/diff_map_seasons.py` — CITY_01
  SPRING vs AUTUMN only ~10% bytes identical; cannot isolate walkability
  layer this way. Approach abandoned.

**M1a COMPLETE (2026-12-29)** — trap capture + full chain resolved:

- **Trap capture SUCCEEDED** with a plain instruction breakpoint (Z0) at the
  ent-writer (runtime 0x0208217c): 6 traps in ~2 s after user walked the farm
  map. Trace: `analysis/reports/map_collision_trace7_desmume.log` (99 lines).
  pc=0x0208217c, lr=0x02082800, ΔZ=20480=0x5000 per trap (confirms slide
  velocity). User confirmed: walked on open ground, did NOT collide with
  walls — traps capture the *movement* path, not the blocking chain.
- **Corrected address table** in `m1_collision_reanchor.md` §6: ent-writer
  0x020820fc (trap pc inside; movement caller 0x02031bb0 via stack-scan
  correlation); gate G body 0x02082700..0x02082894 (prologue OPEN); probe
  wrapper 0x020826b4 reads **ctx+0xaf1c** layer ptr (§13's map+0xaf1c
  CONFIRMED); **2-bpp terrain probe 0x0203a6d8** algorithm matches §13.4
  verbatim; resolver W 0x020828b0 (sole caller 0x020826a8); all five §13.4
  probe runtime addresses are EXACT matches. Scene ctx ptr global 0x0211b3d4.
- 12 new symbols in `docs/symbols.csv` (ent writer, gate, resolver, probes,
  ctx ptr, dispatcher).
- **Open**: gate G prologue; dynamic collision capture (walk into wall —
  M1c verification); M1b .map payload decode.

**M1b DONE (2026-12-29)** — layer format DECODED + sanity-checked (report
`m1_collision_reanchor.md` §5). Details:

- **Map loader CONFIRMED**: 0x020255d4 (r8=ctx), called once per scene from
  the main scene loop 0x02001360 (loop = frame tick 0x02025080 [L5 anchor]
  + scene update 0x020208bc). Loads the walkability layer as a **type-8
  resource** (cat 0x12, id 8) via dispatcher 0x02013cf8 → resource manager
  0x02013958; stores ptr at ctx+0xa000+0xf1c = **ctx+0xaf1c**; then
  `bl 0x203a754` ZEROES the layer header (width=height=data=0) each load.
- **Fill is NOT in map-init** (verified 0x020255d4..0x02025940): the layer
  slot is filled later (scene update / deferred decode). The 15 BL callers
  of probe 0x0203a6d8 are all collision CHECK sites, none fill the layer.
- **NEGATIVE RESULT**: no sparse 2-bpp layer region in `.map` files
  (`tools/m1b_find_walkability_layer.py`); the zero-runs are the u16 tile-ID
  allocation table (§5 of map_collision_re.md), bulk is high-entropy.
  Hypothesis: layer is decoded at runtime from the tilemap, or a separate
  resource — needs runtime ground truth.
- **Trace SUCCEEDED** (`tools/run_desmume_walkability.sh`, Z0 bp at 0x020826dc):
  captured in the player's home. layer {width=128, height=64, data=BSS+0x84
  (0x022c9e04)} → runtime-generated fixed BSS scratch buffer, NOT raw .map data.
- **2-bpp decode CONFIRMED** (`tools/m1b_render_layer.py`; render in
  `analysis/reports/map_walkability_house_render.txt`): byte=data[z*32+(x>>2)],
  value=(byte>>((3-(x&3))*2))&3; **0=walkable, nonzero=blocked**. Histogram
  22.3% walk / 77.7% wall. **SANITY CHECK PASS**: render = house floor plan
  (wall border + central room + bottom corridor/doorway) — matches "player's
  home". Not inverted.
- **M1c planning question**: layer source (.map tilemap codec §5-unknown vs
  separate file) not yet pinned. Port paths: (A) precompute layers via the
  capture script per map (pragmatic, recommended; sidesteps the codec), or
  (B) decode the .map tilemap codec (faithful, more RE effort).

**Next**: M1c — C-side walkability loader + gate (0=pass/2=blocked) + slide
resolver (vel ±0x5000); decide layer source (A vs B); unit test + emulator
spot-check (incl. walking into a wall).

### Task M1c (2026-12-30): C-side collision port — DONE

- **Loader + resolver ported**: `src/game/walkability.{h,c}` (the u32@0x04+0x10
  formula, 2-bpp probe, clamp-to-bounds like ROM 0x0203a6d8) and
  `src/game/collision.{h,c}` (gate + resolver W semantics: next-tile probe,
  per-axis velocity zeroing, ±1-tile slide, vy=0; tile-space, 1 tile = 8 px).
- **Unit test PASS 15/15** (`tools/test_m1c_collision.py`): compiles the ported
  C against the REAL `FARM_ROOM01A.map` house layer — dims 128x64, floor plan
  (room interior passable, border blocked), gate returns exactly 2, corridor
  walk, wall block + velocity zero + position frozen, slide-west along a wall.
- **Integrated into `main.c`**: map-state movement now runs through the
  resolver in tile space when the layer loads (graceful fallback to the old
  px clamp when `extracted/` is absent). Build clean (-Werror); dummy-video
  smoke test loads the layer (128x64) and runs.
- **Emulator spot-check PASS** (`tools/m1c_spotcheck.py`): DeSmuME capture at
  probe call 0x020826dc; captured layer 128x64 (2048 B) **matches
  FARM_ROOM01A.map byte-for-byte** (M1b formula). Probe fired at (68,18)
  inside the house room. Trace: `analysis/reports/m1c_spotcheck_trace.log`.
- **Units resolved**: §11.1 walk step ±20480 world units/frame + the ±1-tile
  delta clamp (0x02082660..90) + 8-px tiles ⇒ 1 tile = 0x5000 world units;
  the world is camera-scaled ~10:1 vs screen px. Port uses tile space directly.
- **M1c COMPLETE**: the ported collision code is verified against both the
  static `.map` data (unit test) and the runtime ROM (spot-check). Next: M2
  (real `.map` loading: tilemap render, warps, camera).

### Task M2-evt (2026-12-30): evt field (+0x0e) trace — DONE (static)

Report: `analysis/reports/evt_field_trace.md`. Re-anchored the record
hit-test + transition chain in the current Ghidra session (base 0x02000000;
the L4 report's addresses are stale — cross-ref table in report §6).

- **Chain CONFIRMED by decompilation**: `FUN_02020f88` (map-state update) →
  `FUN_02042a90` (hit-test, returns record ptr) → latches `ctx+6=1` and stores
  `rec+0xe`→`ctx+0xc391` (evt), `rec+0xf`→`ctx+0xc392` (id). Next frame,
  `FUN_02021b34` (interaction state machine, 4 states on `ctx+6`) dispatches
  to `FUN_02021f98` (transition executor), which calls `FUN_02018654`
  (FS map-load chain) with `DAT_02022b34` (target map) and places the player
  via `FUN_020435e8` (record-table indexer, `i*0x18+ptr`).
- **evt semantics**: `evt` (`+0x0e`) is the **transition/interaction type**;
  `id` (`+0x0f`) selects which record in the destination map supplies the
  **spawn position** (`+0x10`/`+0x12` px) and **facing** (`+0x14`, 8-way).
  `evt` 1..3 are remapped through a scene/region byte (`*(DAT_02021ad0)+9`)
  — the special interaction classes. `0x83`/`0xff` are no-interaction
  sentinels (hit-test). evt=2 is farm-specific (5 records); HYPOTHESIS
  (medium): house-door / house-upgrade transition. NOT verified that evt=2
  loads FARM_ROOM01A — target map comes from `DAT_02022b34`, writer unknown.
- **Record layout corrected**: 24-byte records carry 3 fields the L4 report
  missed — `+0x10`/`+0x12` (spawn px) and `+0x14` (facing). 560/550 records
  have nonzero spawn data. Farm rec0 spawn tile (39,32) verified PASSABLE on
  the 160×84 walkability layer.
- **Open**: writer of `DAT_02022b34` (target map) — next step to confirm the
  evt→map mapping; then revise `main.c` warp (currently a HYPOTHESIS
  placeholder) and port `+0x10/+0x12/+0x14` into `map_loader.c`.

### Task M2-mapload (2026-12-30): target-map selection trace — static EXHAUSTED, dynamic trace prepared

Report: `analysis/reports/evt_field_trace.md` §8 (session 2). **Key correction**:
`DAT_02022b34` is NOT the target map — its static value `0x12de` = 4830 =
`pal_field01.NCLR` (a palette). The transition executor `FUN_02021f98` loads a
palette, not the destination `.map`. The scene machine `FUN_02024024` also
passes `0x12de` at its three transition call sites.

- **Registry `0x020425f8` has NO static consumer** (re-verified exhaustively):
  no u32 slot, no pointer, no `ldr`/`add` imm `0x5f8`, no ref in overlay_0/1;
  raw unaligned scan of all 136 registry values across arm9+overlays finds only
  instruction-byte false positives. No `.map` strings in arm9. Of 51
  `bl FUN_02018654` sites, none resolves to a map-range file_id. The registry
  is the ONLY map-id table (no copies). Consumer computes base/index at runtime
  — **static analysis cannot resolve it**.
- **Transition path confirmed**: hit-test latches evt/id → `FUN_02021b34`
  state machine → `FUN_02021f98` executor (spawn from record via `FUN_020435e8`,
  sentinels `0x2108810`/`0x2108820` = `0xffffffff`). `FUN_02023fb8` is the evt
  setter (remaps 1..3 via `*(DAT_02024020)+9`), called from `FUN_0206b258`.
  The destination map file_id is NOT passed to the executor — the map load
  happens elsewhere in the transition sequence.
- **Dynamic trace prepared**: `tools/trace_desmume_map_load.py` +
  `tools/run_desmume_map_load.sh` (Z0 bp at `FUN_02018654` + `FS_OpenFileFast`
  `0x020b9414`; logs every file_id + lr + stack scan). User must boot to farm,
  walk to the evt=2 side-wall trigger, press into the wall. Correlate captured
  file_ids with `extracted/fs/manifest.json` to identify the destination `.map`.
- **Dynamic trace RUN 2 (2026-12-30, budget 300): mechanism CONFIRMED.**
  `analysis/reports/map_load_trace.log` (296 hits, no crash). **Two full
  transition sequences captured**, both identical structure: `[LOAD] 4830
  pal_field01.NCLR lr=0x0202200c` (executor palette load — transition marker)
  → OPEN 804 (shadow) → OPEN 5228 (event.bin) → **OPEN destination `.map`**
  (lr=`0x02012fac`, generic FS wrapper) → OPEN 4849 (RAGNA player model) →
  OPEN 638 (fx). (1) 19.1s game start → `954 FARM_ROOM01A.map` (game boots
  into house, user-confirmed). (2) 35.8s **house→farm door transition** →
  `951 FARM_01_SPRING.map` — a REAL evt transition, proving the destination
  `.map` file_id passes through `FS_OpenFileFast` and the trace captures it.
  The executor loads only the palette; the map is loaded by a different
  function via the generic wrapper (why the 51 `bl FUN_02018654` sites never
  resolved a map id). `event.bin` opens immediately before the `.map`.
- **evt=2 (farm→house) NOT triggered** in run 2: user walked the farm
  (animation loads confirm movement) but no third `.map` load appeared — the
  warp was not fired. User confirmed they visited the evt=2 area but did not
  trigger it.
- **Dynamic trace RUN 3 (2026-12-30, budget 2000): farm→house CONFIRMED.**
  `map_load_trace.log` (374 hits, manual exit, no crash). User: boot → house →
  farm → **back to house**. All three transitions captured; the farm→house
  return (#315, 27.46s) loads **`954 FARM_ROOM01A.map`** (identical sequence:
  pal_field01 executor marker → shadow → event.bin → map → player → fx).
  **CONFIRMED**: farm→house destination = FARM_ROOM01A (954). Caveat: front
  door, not the evt=2 west-wall trigger (still unfired); trace logs file_ids,
  not evt fields.
- **Open**: evt=2 west-wall trigger still unconfirmed (separate item). The
  `main.c` evt==2→FARM_ROOM01A warp is now backed by dynamic evidence (front
  door). Next: port record spawn fields (+0x10/+0x12/+0x14) + data-driven
  warps into `map_loader.c`.

### Task M2 — COMPLETE (2026-12-30)

**Done**: Real `.map` loading, interactables, warps, camera follow/panning.

- **Data-driven warp table** (`src/game/main.c`): `g_warps[]` maps (source map path,
  evt) → destination map path. Single entry confirmed via dynamic trace run 3:
  farm→house `FARM_01_SPRING.map` evt=2 → `FARM_ROOM01A.map` (file_id 954).
  House→farm is NOT record-driven (FARM_ROOM01A rec1 is a degenerate spawn marker,
  no walkable trigger) → deferred to M4 event-system RE.
- **Record spawn fields ported**: `map_loader.c` parses 24-byte records (+0x0e evt,
  +0x0f id, +0x10/+0x12 spawn_px/py, +0x14 facing). Warp spawns use destination
  record's id-matched spawn_px/spawn_py (÷8 → tile) + facing; fallback to passable
  house-corridor tile (89,53) when record has no spawn data.
- **Spawn placement**: farm start changed {10,10}→{60,40} (verified passable central,
  `tools/verify_m2_warps.py`); house spawn (82,48) from FARM_ROOM01A rec0 id=0 → PASS.
- **Legacy sample_triggers removed**: replaced by real map records wired from
  `g_map->records` after `rf_map_load()` (line ~332). No hardcoded placeholder table.
- **Camera clamp bug fixed (K4 gap)**: final clamp block now uses map-aware dimensions
  (`rf_map_width/height * RF_TILE_PX`) when a map is loaded; falls back to hardcoded
  camp_bg03 256×192 otherwise. Prior bug clamped all maps to 256×192, pinning camera
  to (0,0) on large maps (farm 160×84 = 1280×672 px > 256×192 window).
- **Build**: clean (-Werror). Verification: `python3 tools/verify_m2_warps.py` PASS
  (farm spawn, house-door record, house return-warp absence, all walkability checks).
- **Evidence**: `analysis/reports/evt_field_trace.md` §8.6 (run 3 confirmation);
  `tools/verify_m2_warps.py` (spawn/warp records via walkability.c exact formula).

**Next**: Task M3 — NSBMD/NSBCA converter + 3D renderer for player/NPCs (804 .nsbmd +
579 .nsbca files in FS; supersedes L3 "NCER sprite" follow-up).

### Task M3a (2026-12-30): NSBMD format RE/probe — DONE

Report: `analysis/reports/nsbmd_format.md`. Tool: `tools/probe_nsbmd.py`
(parses BMD0 → MDL0 → Model Dict → Model → Material/Bone/Mesh/InvBind).

- **Parser validated on 15 models** (board prop, RAGNA player, BOSS00, 12
  random samples spanning characters/props/effects): 15/15 parse cleanly.
  RAGNA = player (file_id 4849, map-load trace) — standard 30-bone **Biped**
  skeleton (`world_root`, `Bip01`, `Bip01_Pelvis/Spine/L_Thigh/...`).
- **Verified layout** (GBATEK `dsfiles3dvideobmd0nsbmdmodeldata.md` + ROM
  bytes): BMD0 hdr (v2, LE), MDL0 chunk, Dict (Patricia tree + J5 "extra
  u16" gotcha confirmed), Model (counts/bbox origin+size), Material info
  (tex/pal pairing dicts → material-index lists, Materials Dict offsets rel.
  to model+8), BoneMatrix (flags + SIGNED 1.19.12 trans/scale), VertexMesh
  (GXFIFO blob + cmd histogram), InvBindMatrices (absent when off>=size).
- **Fixes vs J5/GBATEK**: Materials Dict offsets relative to mi (model+8);
  pairing entries `{u16 off, u8 count, u8 dummy}`; bone trans/scale signed
  (unsigned gave 1048575.x artifacts); bbox origin signed; invbind guard.
- **Deferred to M3b**: GXFIFO vertex decode (param sizes/VTX_* formats),
  RenderCommandList execution (bone→world), TEX0 texture parse. Need
  `ds3dgeometrycommands.md` + GXFIFO-aware decoder; prototype on RAGNA mesh 0
  (cross-check 353 verts).
- **NSBCA** (M3c): spec read (`dsfiles3dvideobca0nsbcacharacterskeletalanimation.md`);
  JNT0/J.AC/Track/Curve/Pivot/Basis layout documented, converter next.

### Task M3b (2026-12-30): NSBMD → JSON converter — DONE

Report: `analysis/reports/nsbmd_format.md` §M3b. Tools:
`tools/convert_nsbmd.py` (converter), `tools/test_gxfifo_decode.py` (validator).
Output: `converted/nsbmd/*.json` (804 files, gitignored derived data).

- **GXFIFO packed-command decode cracked + corpus-verified**: each 32-bit word
  packs up to 4 geometry commands (command1 = LOW byte); command count from the
  highest non-zero byte (dropped tops are always NOP/0-param, so param
  consumption stays aligned). Vertex formats VTX_16/10/XY/XZ/YZ/DIFF + TEXCOORD/
  NORMAL/COLOR decoded per GBATEK.
- **Validation (entire FS)**: 810/810 model entries match header **vert counts
  AND poly counts** (tris+quads derived from vertex-list primitive types),
  0 decode errors. RAGNA 353v/179tri, board 120v/10tri+28quad, BOSS00 970v/600tri.
- **TEX0 parse**: Texture Dict (8B entries) + Palette Dict (4B), BGR555 palettes,
  texture formats 1/2/3/4/6/7 decoded to RGBA8 (base64 in JSON); material↔tex/pal
  pairing linked. RAGNA: tex 64×64 fmt4 + pal 248 colors.
- **JSON schema**: models{counts,bbox,bones,materials,meshes{vertex_lists{prim,
  verts}},derived}, textures, palettes. Vertex lists keep primitive type for the
  M3d renderer to rebuild polygon topology (strips need alternating winding).
- **Open for M3d**: RenderCommandList (bone→world/skinning), camera/projection,
  strip winding, axis convention (RAGNA thighs mirror on Y).

### Task M3c (2026-12-30): NSBCA skeletal-animation converter — DONE

Report: `analysis/reports/nsbca_converter.md`. Tool: `tools/convert_nsca.py`.
Output: `converted/nsbca/*.json` (579 files, gitignored).

- **All 579 `.nsbca` convert with 0 errors.** Player actions are `00_*` clips
  (30 tracks ↔ RAGNA 30 bones, target-by-index); no `RAGNA.nsbca`.
- **Track-flag semantics derived empirically** (GBATEK ambiguous): bits1-2==0
  → trans present, bits6-7==0 → rot, bits9-10==0 → scale; const bits 3/4/5,
  8, 11/12/13. Verified 30/30 track size-match in 00_carry.
- **Curves**: constant + sampled (frameinfo start/end/width/rate, num_samples=
  (end-start)>>rate); sample sizes rot 2B, trans width0→4B/width≥1→2B, scale
  8B/4B. **Signed 1.19.12** for 32-bit values (unsigned bug fixed).
- **Pivot/Basis matrices**: region-bounded counts ((bas-piv)//6, (min_sampled-
  bas)//10); 00_carry 205 pivots + 476 basis (basis region 4760B=476×10 exact).
  BasisMatrix 13-bit packing + c=a×b decode **orthonormal (worst err 0.005)**;
  all rotation sample indices in range.
- **Open for M3d**: bone-matrix assembly (trans×rot×scale per frame → NSBMD
  BoneMatrices), row/column convention, frame stepping/loop, clip↔model mapping.

### Task M3d-1 (2026-12-30): NSBMD runtime loader (binary sidecar) — DONE

Report: `analysis/reports/nsbmd_runtime.md`. M3d (3D renderer) split into
M3d-1..M3d-6 in `docs/TASKS.md` (scope > 15 tool calls); M3d-1 = loader.

- **Decision: binary sidecar over JSON-in-C.** cjson is linked-but-unused in
  `rf_pal` (pre-existing); the chosen path keeps the game runtime free of a
  JSON parser + base64 decoder and is round-trip validated. Pipeline:
  `.nsbmd` → `convert_nsbmd.py` → JSON (M3b) → `pack_nsbmd.py` → `.rfm`.
- **RFM1 format** (LE, absolute offsets, 4-B aligned; spec in
  `tools/pack_nsbmd.py` docstring): header 52 B + string table + model(64)/
  texture(24)/palette(12) record arrays + data blob (bones 76 / materials 36 /
  meshes 16 / vlists 12 / verts 36 / RGBA8 pixels / RGB888 colors). Vertex-
  list records contiguous per mesh; verts follow all records. Material
  tex/pal = string indices (loader resolves by scan).
- **Tools**: `tools/pack_nsbmd.py` (JSON→.rfm; **804/804 pack, 0 errors**
  via `--all`), `tools/test_m3d_loader.py` (round-trip validator), C loader
  `src/game/model_loader.{h,c}` (added to build; packed structs +
  `_Static_assert` sizes; `-Werror` clean).
- **Validation**: full corpus round-trip **12309 checks, 0 failures**
  (counts/bbox/bones/materials/meshes/every vertex/texture pixel-sum/palette
  sum vs JSON). Spot: board/RAGNA/BOSS00 + 40-model random sample (607/0).
- **Next**: M3d-2 math, M3d-3 skinning, M3d-4 rasterizer, M3d-5 camera,
  M3d-6 integration; NSBCA sidecar/loader is M3e scope.

### Task M3d-2..M3d-6 (2026-12-31): 3D software renderer — DONE

Report: `analysis/reports/nsbmd_runtime.md` (M3d-2..M3d-5 section).

- **M3d-2 math** (`src/game/model_math.{h,c}`): column-major 4×4, row-major
  3×3 lift, perspective/ortho/look_at, viewport. `tools/test_m3d_math.py`
  ALL PASS. Clip-space convention resolved by test-render: `clip[r] =
  m[0*4+r]*x + m[1*4+r]*y + m[2*4+r]*z + m[3*4+r]` (row r of M; an earlier
  transposed draft collapsed vertices to the origin).
- **M3d-3 skinning**: static bind-pose render uses a **rigid world transform**
  (no per-bone skinning) — the corpus-verified GXFIFO decode found no
  per-vertex bone indices/weights and vertices are in a single coherent space.
  `rf_bone_matrix()` provided for the M3e skinning path (deferred).
- **M3d-4 rasterizer** (`src/game/model_render.c`): edge-function `raster_tri`
  (z-test, texel-unit UV wrap, vertex-color modulation), prim 0/1/2/3
  decomposition per GBATEK, **world-space-normal backface culling** (screen-
  area sign unreliable — verified by test-render), POLYGON_ATTR bit6/7 cull
  flags, first-textured-material selection. Validated by
  `tools/test_m3d_render.py` (board 494 px / RAGNA 287 px, textured; single-
  list isolation test renders a solid fan).
- **M3d-5 camera**: `rf_camera_frame_model` (3/4 view, AABB framing, tunable).
  Exact in-game view match deferred (J2 3D dispatch + DeSmuME trace).
- **M3d-6 integration**: debug overlay in `src/game/main.c` — R key toggles a
  static `RAGNA.rfm` render over the M2 map scene (lazy load, `float zbuffer`
  alongside `render_buffer`). Builds clean (`-Wall -Wextra -Werror`).
- **Bugs found + fixed during test-render**: (1) transposed clip-space
  indexing in `xform_vertex`; (2) `xform_vertex` passed texture dims to
  `rf_viewport` as the screen size (scaled coords into the 64×64 texture grid);
  (3) naive mats[0] material choice rendered RAGNA untextured (dummy_material).
- **Next**: M3e (spawn player + NPC 3D models as entities, NSBCA animation,
  per-bone skinning), then M4 (event system).

### Task M3e-1 (2026-12-31): NSBCA runtime loader — DONE

Report: `analysis/reports/nsbmd_runtime.md` (M3e skinning investigation +
M3e-1 sections). M3e split into M3e-1..M3e-4 in `docs/TASKS.md`.

- **Key finding (supersedes M3d-3 assumption)**: the NSBMD RenderCommandList
  is **unused** — `tools/dump_rendercmd.py` decodes it per GBATEK and finds
  only NOPs + garbage bytes in RAGNA/N22/NB05/BOSS00/board. The game renders
  3D via its own ARM9 code (J2 3D dispatch `0x0205b408`/`0x0205b6bc`, direct
  GPU FIFO pushes), not the embedded script. No per-vertex bone indices/
  weights or InvBindMatrices exist in the mesh data; the mesh→bone binding the
  game uses is **unknown** (would need Ghidra RE of the model renderer).
  **Decision**: gate-1 renders entities with rigid-body animation (root/world
  bone matrix from entity position/facing); full skeletal deformation deferred
  pending RE. Documented for user sign-off.
- **M3e-1 loader**: `tools/pack_nsca.py` (NSBCA JSON → `converted/animations/
  *.rfca`; **579/579 pack, 0 errors**) + C loader `src/game/anim_loader.{h,c}`
  (added to build; `-Wall -Wextra -Werror` clean). Format RFCA1: header 48 B +
  string table + joint records (20 B) + track records (24 B) + pose blob
  (per track: frames × 60 B = trans[3] + rot[9] row-major + scale[3]).
  **Design**: the packer pre-resolves curves (sampled/const) + pivot/basis
  rotation matrices into flat per-frame poses, so C sampling is O(1) and the
  runtime carries no curve/matrix logic. Effect-clip scale consts/samples may
  be `{val, unk}` dicts (M3c: val + 1/val) — packer extracts `val`.
- **Validation**: `tools/test_m3e_loader.py` round-trips loader output vs the
  JSON (re-resolved in Python): **37-clip sample (player 00_*, effects efc_*,
  NPC 01_*/02_*/03_*) — 0 failures**, ~250k pose-component checks. Full corpus
  packs 579/579.
- **Next**: M3e-2..M3e-4 DONE (see below).

### Task M3e-2..M3e-4 (2026-12-31): Animation runtime + entity system + map integration — DONE

**M3e-2 (animation runtime)**: `src/game/anim_play.{h,c}` — `rf_anim_state`
wraps `.rfca` with frame/loop/speed/playing state; `rf_anim_state_update()`
advances frames; `rf_anim_state_root_trans/rot()` sample track 0 for rigid-body
bone data. Key finding: root bone (track 0) in `00_walk_hold` has constant
trans=(0,0,0) and constant rotation; child bones (track 1+) vary — the clip
drives limb motion, not root bob. This is expected for rigid-body animation
where entity movement comes from the entity system, not the clip.

**M3e-3 (entity system)**: `src/game/entity.{h,c}` — `rf_entity` struct with
model/clip/position(tile)/facing(0..7)/anim_state/scale/visible; `rf_entity_list`
(max 16); `rf_entity_world_matrix()` builds translate*rotY*facing*scale;
`rf_entity_render()` renders via `rf_model_render` with the world transform.
Player entity: RAGNA.rfm + `00_walk_hold`/`00_wait_normal` clips, scale 0.5.
NPC entity: N22.rfm + `01_surprise` idle clip, spawned at a walkable tile near
farm center. Entities update per tick (frame progression); player facing/anim
state syncs from input velocity.

**M3e-4 (map integration)**: `src/game/main.c` — after `rf_map_render`, entities
are rendered with a top-down camera centered on the player (eye at y=200,
looking down +Z-up world). Zbuffer cleared per frame for entity depth testing.
R-key debug overlay retained as independent toggle. Entities load after map;
cleanup frees models/clips at exit.

**Validation**: `tools/test_m3e_entity.py` — 4/4 PASS: (1) anim frames advance
1,2,3; (2) clip has varying track data (child bones animate); (3) entity world
matrix maps origin correctly (80,0,160 for tile 10,20 east-facing); (4) entities
render 171 triangles / 15 pixels with correct bbox. Build clean (`-Wall -Wextra
-Werror`).

**Rigid-body limitation documented**: NSBCA clips provide per-bone pose data but
the mesh→bone binding is unknown (no per-vertex weights in GXFIFO data; RenderCommandList
garbage; see `analysis/reports/nsbmd_runtime.md` §M3e-2). Gate-1 renders entities
as rigid models positioned/rotated by the entity system; full skeletal animation
deferred pending RE of the game's ARM9 model renderer.

## Next Steps (updated 2026-12-31 — PIVOT to Phase N)

**Architecture pivot (user-approved, 2026-12-31): Phase M reimplementation is
SUPERSEDED.** Goal changed from "reimplement the game" to "decompile-and-
reconstruct" (~99% fidelity to original game logic, per user: "near 99% same
game logic instead of remaking it with assumed logics"). Decision recorded in
`docs/PORTING.md` §4 (Approach B). New roadmap: **Phase N in `docs/TASKS.md`
(N0–N7)** — reconstruct C from the ROM via Ghidra, adapt NitroSDK HAL calls to
SDL2, compile natively. Android + Persian localization deferred by user.

**Phase M progress (retained as history / reference)**: M0 DONE (data pipeline),
M1a/b/c DONE (collision re-anchor + port), M2 DONE (real maps + warps + camera),
M3a–M3e DONE (NSBMD/NSBCA converters, 3D software renderer, animation runtime,
entity system on the farm map; 4/4 test PASS). **M4a DONE then exhausted**:
static RE of event/dialogue system dead-ended (no Ghidra function at
0x02024xxx, scalar search misses pool-loaded constants, DeSmuME watchpoints
broken); dynamic traces captured only scene transitions, never dialogue
(`analysis/reports/event_trace.log`, `dialogue_trace.log`). Phase M code stays in
`src/game/` as reference only.

- **Data dirs are gitignored and currently EMPTY** (`roms/`, `extracted/`,
  `converted/`): a fresh checkout must regenerate them via the tools/ scripts
  before any runtime work.
- **N0 DONE** (2026-12-31): `src/reconstructed/` tree (`main.c`,
  `hal/hal.{c,h}`), NitroSDK headers → `include/nitro/` + `include/types.h`
  (fixed-width for LP64), CMake `rf_reconstructed` builds clean, runs.
- **N1 DONE (skeleton)** (2026-12-31): frame tick `FUN_02024824` (11-state
  SM) reconstructed → `src/reconstructed/frame_tick.c` + `game_ctx.h` +
  stubbed callees; `main.c` runs a 60Hz outer loop calling the tick
  (verified 600 frames/10s). Boot region `0x02000800`–`0x02002000` is all
  NitroSDK; no BL callers/pointers to the tick exist in arm9, so the exact
  outer loop is not statically recoverable (standard skeleton used).
  Offset-faithful translation of the tick deferred to N2.
  See `analysis/reports/n1_main_loop_findings.md` +
  `analysis/reports/n1_boot_region_decomp.c`.
- **Next: Task N2** (scene/state machine `FUN_02024024` + ramp/transition
  logic + faithful context offsets), then N3 (map load + collision),
  N4 (rendering), N5 (dialogue), N6 (HAL), N7 (validation).
- Reference projects for patterns (structural only — never copy code into
  `src/`): `docs/reference/raw/projects/fossil-fighters-decomp/` (~11,777 named
  functions, NitroSDK lib sources + headers) and `mlbis-decomp/`.

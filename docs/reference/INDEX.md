## Read first for extraction work

- `dscartridgeheader.md` — DS Cartridge Header
- `dscartridgesecurearea.md` — DS Cartridge Secure Area
- `dscartridgenitroromandnitroarcfilesystems.md` — DS Cartridge NitroROM and NitroARC File Systems
- `dsmemorymaps.md` — DS memory maps
- `dsmemorycontrolcacheandtcm.md` — DS Memory Control - Cache and TCM

## Online: NitroSDK Function Reference Manual (US Version) — fetch on demand

Source: https://twlsdk.randommeaninglesscharacters.com/docs/nitro/NitroSDK/
("NITRO-SDK Function Reference Manual (US Version)", supports NITRO-SDK
Release 4.0, ©2003-2006 Nintendo). Official per-function API reference:
C specification, arguments, return values, description, see-also. NOT
mirrored locally — fetch individual pages on demand (project rule
exception: this URL and its contents only; nothing else from the web).
Condensed notes: `notes/nitrosdk-manual.md`.

Entry points:

- `contents.html` — TOC linking every module's Full List page
- `<mod>/<mod>.html` — module Full List (function names by category;
  resolve detail-page hrefs against this page's URL)
- `information/headerfiles.html`, `information/compiletarget.html` —
  SDK headers + NITRO_FINALROM/NITRO_DEBUG/NITRO_RELEASE build options

Modules (function detail pages, 1,639 unique): gx 428, os 258,
fx 128, wm 106, fs 94, snd 77, mb 65, card 63, spi 60, mi 56, ctrdg 46,
wbt 44, math 42, rtc 35, prc 31, env 18, tools 18, std 17, svc 15,
cp 13, vib 9, wvr 4, ext 4, cht 3, romfiles 3, pad 2. (MTX/VEC/NVRAM/
MIC/PM/TP live under fx/spi.)

Access: `curl`/fetch tool work; python urllib is 403'd (Cloudflare TLS
fingerprint). Windows-1252 pages; occasional resets under sustained
rapid requests — retry, don't hammer.

## raw/gbatek/ — kept GBATEK sections (146 grouped + 00_preamble.md)

- `00_preamble.md` — GBATEK preamble (title + table-of-contents boxes)

### Cartridge/ROM (7)

- `dscartridgebackup.md` — DS Cartridge Backup
- `dscartridgeheader.md` — DS Cartridge Header
- `dscartridgeicontitle.md` — DS Cartridge Icon/Title
- `dscartridgenitrofontresourceformat.md` — DS Cartridge Nitro Font Resource Format
- `dscartridgenitroromandnitroarcfilesystems.md` — DS Cartridge NitroROM and NitroARC File Systems
- `dscartridgesecurearea.md` — DS Cartridge Secure Area
- `dscartridgesencryptionfirmware.md` — Cartridge ROM headers, encryption, firmware

### Memory/System (21)

- `dsdmatransfers.md` — DS DMA Transfers
- `dsinterprocesscommunicationipc.md` — DS Inter Process Communication (IPC)
- `dsinterrupts.md` — DS Interrupts
- `dsiomaps.md` — DS I/O maps
- `dskeypad.md` — DS Keypad
- `dsmainmemorycontrol.md` — DS Main Memory Control
- `dsmaths.md` — DS Maths
- `dsmemorycontrol.md` — DS memory control (waitstates, MASTER_BIOS)
- `dsmemorycontrolbios.md` — DS Memory Control - BIOS
- `dsmemorycontrolcacheandtcm.md` — DS Memory Control - Cache and TCM
- `dsmemorycontrolcartridgesandmainram.md` — DS Memory Control - Cartridges and Main RAM
- `dsmemorycontrolvram.md` — DS Memory Control - VRAM
- `dsmemorycontrolwram.md` — DS Memory Control - WRAM
- `dsmemorymaps.md` — DS memory maps
- `dspowercontrol.md` — DS Power Control
- `dsrealtimeclockrtc.md` — DS Real-Time Clock (RTC)
- `dsserialperipheralinterfacebusspi.md` — DS Serial Peripheral Interface Bus (SPI)
- `dssystemandbuiltinperipherals.md` — DS system and built-in peripherals (I/O regs overview)
- `dstechnicaldata.md` — DS technical data (CPUs, memory, timings)
- `dstimers.md` — DS Timers
- `dstouchscreencontrollertsc.md` — DS Touch Screen Controller (TSC)

### Video 2D (7)

- `dsvideo.md` — DS video (2D/3D rendering pipeline)
- `dsvideobgmodescontrol.md` — DS Video BG Modes / Control
- `dsvideocaptureandmainmemorydisplaymode.md` — DS Video Capture and Main Memory Display Mode
- `dsvideodisplaysystemblockdiagram.md` — DS Video Display System Block Diagram
- `dsvideoextendedpalettes.md` — DS Video Extended Palettes
- `dsvideoobjs.md` — DS Video OBJs
- `dsvideostuff.md` — DS Video Stuff

### Video 3D (24)

- `ds3ddisplaycontrol.md` — DS 3D Display Control
- `ds3dfinal2doutput.md` — DS 3D Final 2D Output
- `ds3dgeometrycommands.md` — DS 3D Geometry Commands
- `ds3diomap.md` — DS 3D I/O Map
- `ds3dmatrixexamplesmathsbasics.md` — DS 3D Matrix Examples (Maths Basics)
- `ds3dmatrixexamplesprojection.md` — DS 3D Matrix Examples (Projection)
- `ds3dmatrixexamplesrotatescaletranslate.md` — DS 3D Matrix Examples (Rotate/Scale/Translate)
- `ds3dmatrixloadmultiply.md` — DS 3D Matrix Load/Multiply
- `ds3dmatrixstack.md` — DS 3D Matrix Stack
- `ds3dmatrixtypes.md` — DS 3D Matrix Types
- `ds3doverview.md` — DS 3D Overview
- `ds3dpolygonattributes.md` — DS 3D Polygon Attributes
- `ds3dpolygondefinitionsbyvertices.md` — DS 3D Polygon Definitions by Vertices
- `ds3dpolygonlightparameters.md` — DS 3D Polygon Light Parameters
- `ds3drearplane.md` — DS 3D Rear-Plane
- `ds3dshadowpolygons.md` — DS 3D Shadow Polygons
- `ds3dstatus.md` — DS 3D Status
- `ds3dtests.md` — DS 3D Tests
- `ds3dtextureattributes.md` — DS 3D Texture Attributes
- `ds3dtextureblending.md` — DS 3D Texture Blending
- `ds3dtexturecoordinates.md` — DS 3D Texture Coordinates
- `ds3dtextureformats.md` — DS 3D Texture Formats
- `ds3dtoonedgefogalphablendingantialiasing.md` — DS 3D Toon, Edge, Fog, Alpha-Blending, Anti-Aliasing
- `ds3dvideo.md` — DS 3D video (GPU 3D pipeline, polygon/textures)

### Sound (15)

- `dsfilessoundsdatetc.md` — DS Files - Sound (SDAT etc.)
- `dssound.md` — DS sound (audio engines, channels)
- `dssoundblockdiagrams.md` — DS Sound Block Diagrams
- `dssoundcapture.md` — DS Sound Capture
- `dssoundchannels015.md` — DS Sound Channels 0..15
- `dssoundcontrolregisters.md` — DS Sound Control Registers
- `dssoundfileshwasmultiblocksoundwavedata.md` — DS Sound Files - HWAS (Multiblock Sound Wave Data)
- `dssoundfilessbnksoundbank.md` — DS Sound Files - SBNK (Sound Bank)
- `dssoundfilessdatsounddataarchive.md` — DS Sound Files - SDAT (Sound Data Archive)
- `dssoundfilesssarsoundsequencearchive.md` — DS Sound Files - SSAR (Sound Sequence Archive)
- `dssoundfilessseqsoundsequence.md` — DS Sound Files - SSEQ (Sound Sequence)
- `dssoundfilesstrmsoundwavestream.md` — DS Sound Files - STRM (Sound Wave Stream)
- `dssoundfilesswarsoundwavearchive.md` — DS Sound Files - SWAR (Sound Wave Archive)
- `dssoundfilesswavsoundwavedata.md` — DS Sound Files - SWAV (Sound Wave Data)
- `dssoundnotes.md` — DS Sound Notes

### File formats (12)

- `dsfileformats.md` — DS File Formats
- `dsfiles2dvideo.md` — DS Files - 2D Video
- `dsfiles3dvideo.md` — DS Files - 3D Video
- `dsfiles3dvideobca0nsbcacharacterskeletalanimation.md` — DS Files - 3D Video BCA0 (.NSBCA Character Skeletal Animation)
- `dsfiles3dvideobma0nsbmamaterialanimation.md` — DS Files - 3D Video BMA0 (.NSBMA Material Animation)
- `dsfiles3dvideobmd0nsbmdmodeldata.md` — DS Files - 3D Video BMD0 (.NSBMD Model Data)
- `dsfiles3dvideobta0nsbtatexturecoordinateanimation.md` — DS Files - 3D Video BTA0 (.NSBTA Texture Coordinate Animation)
- `dsfiles3dvideobtp0nsbtptexturepatternanimation.md` — DS Files - 3D Video BTP0 (.NSBTP Texture Pattern Animation)
- `dsfiles3dvideobtx0nsbtxtexturedata.md` — DS Files - 3D Video BTX0 (.NSBTX Texture Data)
- `dsfiles3dvideonva0nsbvaunknownvisanimation.md` — DS Files - 3D Video NVA0 (.NSBVA Unknown Vis Animation)
- `dsfilestextmessagesmesg.md` — DS Files - Text Messages (MESG)
- `ndsreference.md` — NDS Reference

### CPU (42)

- `armclassicvsualsyntaxunifiedassemblerlanguage.md` — ARM Classic vs UAL Syntax (Unified Assembler Language)
- `armcp14icebreakerdebugcommunicationschannel.md` — ARM CP14 ICEbreaker Debug Communications Channel
- `armcp15cachecontrol.md` — ARM CP15 Cache Control
- `armcp15controlregister.md` — ARM CP15 Control Register
- `armcp15idcodes.md` — ARM CP15 ID Codes
- `armcp15memorymanagmentunitmmu.md` — ARM CP15 Memory Managment Unit (MMU)
- `armcp15misc.md` — ARM CP15 Misc
- `armcp15overview.md` — ARM CP15 Overview
- `armcp15protectionunitpu.md` — ARM CP15 Protection Unit (PU)
- `armcp15systemcontrolcoprocessor.md` — ARM CP15 System Control Coprocessor
- `armcp15tightlycoupledmemorytcm.md` — ARM CP15 Tightly Coupled Memory (TCM)
- `armcpu26bitmemoryinterface.md` — ARM CPU 26bit Memory Interface
- `armcpudatasheet.md` — ARM CPU Data Sheet
- `armcpuexceptions.md` — ARM CPU Exceptions
- `armcpuflagsconditionfieldcond.md` — ARM CPU Flags & Condition Field (cond)
- `armcpuinstructioncycletimes.md` — ARM CPU Instruction Cycle Times
- `armcpumemoryalignments.md` — ARM CPU Memory Alignments
- `armcpuoverview.md` — ARM CPU Overview
- `armcpureference.md` — ARM CPU Reference
- `armcpuregisterset.md` — ARM CPU Register Set
- `armcpuversions.md` — ARM CPU Versions
- `arminstructionsummary.md` — ARM Instruction Summary
- `armopcodesbranchandbranchwithlinkbblbxblxswibkpt.md` — ARM Opcodes: Branch and Branch with Link (B, BL, BX, BLX, SWI, BKPT)
- `armopcodescoprocessorinstructionsmrcmcrldcstccdpmcrrmrrc.md` — ARM Opcodes: Coprocessor Instructions (MRC/MCR, LDC/STC, CDP, MCRR/MRRC)
- `armopcodesdataprocessingalu.md` — ARM Opcodes: Data Processing (ALU)
- `armopcodesmemoryblockdatatransferldmstm.md` — ARM Opcodes: Memory: Block Data Transfer (LDM, STM)
- `armopcodesmemoryhalfworddoublewordandsigneddatatransfer.md` — ARM Opcodes: Memory: Halfword, Doubleword, and Signed Data Transfer
- `armopcodesmemorysingledataswapswp.md` — ARM Opcodes: Memory: Single Data Swap (SWP)
- `armopcodesmemorysingledatatransferldrstrpld.md` — ARM Opcodes: Memory: Single Data Transfer (LDR, STR, PLD)
- `armopcodesmultiplyandmultiplyaccumulatemulmla.md` — ARM Opcodes: Multiply and Multiply-Accumulate (MUL, MLA)
- `armopcodespsrtransfermrsmsr.md` — ARM Opcodes: PSR Transfer (MRS, MSR)
- `armopcodesspecialarm11instructionsmisc.md` — ARM Opcodes: Special ARM11 Instructions (Misc)
- `armopcodesspecialarm11instructionssimd.md` — ARM Opcodes: Special ARM11 Instructions (SIMD)
- `armopcodesspecialarm9instructionsclzqaddqsub.md` — ARM Opcodes: Special ARM9 Instructions (CLZ, QADD/QSUB)
- `armpseudoinstructionsanddirectives.md` — ARM Pseudo Instructions and Directives
- `thumbinstructionsummary.md` — THUMB Instruction Summary
- `thumbopcodesjumpsandcalls.md` — THUMB Opcodes: Jumps and Calls
- `thumbopcodesmemoryaddressingaddpcsp.md` — THUMB Opcodes: Memory Addressing (ADD PC/SP)
- `thumbopcodesmemoryloadstoreldrstr.md` — THUMB Opcodes: Memory Load/Store (LDR/STR)
- `thumbopcodesmemorymultipleloadstorepushpopandldmstm.md` — THUMB Opcodes: Memory Multiple Load/Store (PUSH/POP and LDM/STM)
- `thumbopcodesnewthumbopcodesinarm11.md` — THUMB Opcodes: New THUMB Opcodes in ARM11
- `thumbopcodesregisteroperationsalubx.md` — THUMB Opcodes: Register Operations (ALU, BX)

### BIOS (12)

- `biosarithmeticfunctions.md` — BIOS Arithmetic Functions
- `biosdecompressionfunctions.md` — BIOS Decompression Functions
- `biosdifferencesbetweengbaandndsfunctions.md` — BIOS Differences between GBA and NDS functions
- `biosfunctions.md` — BIOS Functions
- `biosfunctionsummary.md` — BIOS Function Summary
- `bioshaltfunctions.md` — BIOS Halt Functions
- `biosmemorycopy.md` — BIOS Memory Copy
- `biosmiscfunctions.md` — BIOS Misc Functions
- `biosramusage.md` — BIOS RAM Usage
- `biosresetfunctions.md` — BIOS Reset Functions
- `biosrotationscalingfunctions.md` — BIOS Rotation/Scaling Functions
- `biossoundfunctions.md` — BIOS Sound Functions

### Decompression (6)

- `inflatecorefunctions.md` — Inflate - Core Functions
- `inflateheadersandchecksums.md` — Inflate - Headers and Checksums
- `inflateinitializationtreecreation.md` — Inflate - Initialization & Tree Creation
- `lzdecompressionfunctions.md` — LZ Decompression Functions
- `lzdecompressionfunctionsash0.md` — LZ Decompression Functions ASH0
- `zipdecompression.md` — ZIP Decompression

## raw/itanium-cxx-abi/ — Itanium C++ ABI (split by chapter)

The C++ ABI specification (itanium-cxx-abi.github.io). Relevant to Task G2:
the ARM9 C++ runtime's typeinfo/RTTI strings follow this ABI. Use for
typeinfo/vtable layout, name mangling, RTTI, and linkage questions. Split
from `raw/itanium-cxx-abi.html` with `tools/split_gbatek.py --mode headings`
(split level 2; nested subsections stay inside their chapter file; in-page
links rewritten to section files).

- `itanium-c-abi.md` — document title page
- `contents.md` — table of contents (links into every chapter)
- `acknowledgements.md` — Acknowledgements
- `chapter-1-introduction.md` — Chapter 1: Introduction (definitions, limits, runtime libraries)
- `chapter-2-data-layout.md` — Chapter 2: Data Layout (object layout, POD types, member pointers, non-POD class types, virtual table layout, VTT)
- `chapter-3-code-emission-and-apis.md` — Chapter 3: Code Emission and APIs
- `chapter-4-exception-handling.md` — Chapter 4: Exception Handling (pointer to the separate ABI-EH document)
- `chapter-5-linkage-and-object-files.md` — Chapter 5: Linkage and Object Files (mangling, vtables/RTTI in object files, guard variables, thunks)
- `appendix-r-revision-history.md` — Appendix R: Revision History

## raw/libstdcxx-typeinfo/ — libstdc++ std::type_info class reference

GCC libstdc++ documentation for `std::type_info` (RTTI), including the
`__cxxabiv1` internal hierarchy hints. Directly relevant to the typeinfo
strings found in the ARM9 library rodata (Tasks G1/G2). Split from
`raw/libstdcxx-typeinfo.html` with `tools/split_gbatek.py --mode headings`
(split level 2).

- `00_preamble.md` — page header + quick links to the member sections
- `std-type-info-class-reference.md` — class overview, inheritance list
- `public-member-functions.md` — public members (name, before, hash_code, operator==/!=)
- `protected-member-functions.md` — protected members (__do_catch, __do_upcast, type_info ctor)
- `protected-attributes.md` — the `__name` attribute
- `detailed-description.md` — detailed description
- `constructor-destructor-documentation.md` — destructor notes (controls where typeinfo structures are emitted)
- `member-function-documentation.md` — name() documentation

## raw/lsb-cxx-classes/ — Linux Standard Base C++ spec, Chapter 7

LSB 3.0 "C++ Class Representations": how object files represent C++ classes
(class components, virtual tables, RTTI). Normatively references the Itanium
C++ ABI above. Split from `raw/lsb-cxx-classes.html` with
`tools/split_gbatek.py --mode headings` (split level 2).

- `chapter-7-c-class-representations.md` — chapter title page
- `7-1-c-data-representation.md` — 7.1 C++ Data Representation
- `7-1-1-class-representation.md` — 7.1.1 Class Representation (Table 7-1 class components; nested: 7.1.1.1 Virtual Table, 7.1.1.2 Run-Time Type Information)

Note: links to `normativerefs.html` / `cxxclasses.html` pages point into the
original LSB book, which is not vendored here — dead ends, text is readable.

## raw/projects/ — reference decompilation projects (read-only)

Two complete decompilation projects of other Nintendo DS games, vendored as
read-only reference (git-ignored; do not modify, do not commit their contents).
Both are 2009-era DS titles built with the same toolchain family as Rune
Factory 1 (Metrowerks mwccarm + NitroSDK), so they inform Task G3 (library
symbol tables) and DS code-structure comparisons. Their addresses/symbols
belong to those games, NOT this ROM — use for structure, naming conventions,
and library code only, never as direct addresses for RF1.

### fossil-fighters-decomp/ (~28 MB; totomam/fossil-fighters-decomp)

Hand-written decompilation of Fossil Fighters (USA, `YKHE`); mwccarm 2.0,
NitroSDK 4.0; 11,777 functions named; byte-identical rebuild workflow.

- `README.md` — overview, build instructions, mwcc/Itanium mangling conventions (useful for G2/G3)
- `config/usa/arm9/` — `symbols.txt`, `relocs.txt`, `delinks.txt` for ARM9 main, ITCM, DTCM and 8 overlays (`overlays/ov000..ov007/`): example of per-module symbol maps like the ones this project will build
- `docs/classes.md` — class names + vtable addresses recovered from RTTI (same technique as the typeinfo strings in arm9 rodata; G1/G2)
- `libs/nitrosdk/` (98 files), `libs/nitrosystem/` (16), `libs/msl/` (70), `libs/msl_cpp/` (37), `libs/runtime/` (7), `libs/dlmalloc/` (1) — reference library sources/headers: PRIMARY reference for Task G3 symbol tables
- `src/` (245 files) — recovered game code (`game/`, `m/` engine, `ov000..ov007/`)
- `tools/` — helper scripts (`sdk_names`, `rtti_names`, `progress.py`, ...)

### mlbis-decomp/ (~15 MB; weaversworkshop/mlbis-decomp)

Matching decompilation of Mario & Luigi: Bowser's Inside Story (NDS, 2009);
mwccarm; 1,856/1,869 main-function match per its README.

- `README.md`, `docs/RUNBOOK.md` — workflow and SDK-mapping documentation
- `arm9/include/`, `arm9/src/` — game TUs, one per file (`unk_<addr>` naming until named)
- `config/arm9/` + `config/sdk_mappings.json` — ROM address -> SDK symbol map
- `progress/report.json` — per-function match status
- `lib/NitroSDK/`, `lib/NitroSystem/`, `lib/mw-libraries/` — git submodules, NOT initialized (empty); use `fossil-fighters-decomp/libs/` for library sources instead
- `tools/` — pinned `dsd`, helper scripts

License note: fossil-fighters-decomp project code is CC0, but `libs/msl` is
Metrowerks code (not CC0) and kept `asm`/`dcd` bodies are Nintendo's;
mlbis-decomp is educational/preservation. Reference only — do not copy game
code into `src/`.

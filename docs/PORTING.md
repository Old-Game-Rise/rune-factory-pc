# Porting Strategy — Rune Factory PC Port

**Task**: I5 · **Date**: 2026-12-24 · **Status**: options + trade-offs +
preliminary (non-binding) recommendation. **No final architecture decision
has been made.**

This document evaluates porting strategies and records required capabilities
(Persian localization, Android). It is an engineering options document: the
preliminary recommendation in §1 must be validated through the prototypes in
§4 before any architecture decision.

Evidence base: RE findings in `analysis/reports/` (fs_survey I1,
nitro_formats I2, decompression I3, text_samples I4, fs_function_map I6a,
title_trace I6b/c) and `docs/STATE.md` (G1 SDK, G2 compiler, H1–H4).

## 1. Preliminary recommendation

The current recommended direction is a **native, cross-platform
reimplementation** using **extracted and converted assets** from the original
game.

This is a preliminary engineering recommendation, not a final architecture
decision. It must be validated through prototypes and documented compatibility
tests (§4).

Rationale (summary; full evaluation in §3):

- The asset pipeline is the most tractable, highest-value work: ~5,000 of
  5,228 files are standard Nintendo formats with known parsers (I1/I2); the
  filesystem has no compression (I3); text is UTF-8 with a known string-table
  format (I4).
- Game logic is only partially reversed (scene-machine fragments H4;
  `event.bin` opcode layout still HYPOTHESIS). A reimplementation lets the RE
  serve as a living spec, with melonDS as a behavior oracle (I6b trace
  workflow).
- Persian RTL/shaping and Android are far more feasible with a modern portable
  text/render stack than by patching or reconstructing the NDS binary (§2).
- Fits the legal scope: personal-use research; no ROM or original-code
  artifacts are committed or distributed.

## 2. Required capabilities

### 2.1 Persian localization (planned requirement)

Persian language support is a planned requirement.

The engine must support:

- UTF-8 text throughout the localization pipeline (source text is already
  UTF-8 — I4).
- Right-to-left text layout and bidirectional text.
- Contextual Arabic-script shaping.
- Persian-specific character handling.
- Appropriate font loading and glyph coverage.
- Correct line wrapping, punctuation, mixed-direction text, and text-window
  alignment.
- Preservation of event control codes, variables, and formatting during
  extraction and repacking (`event.bin` embeds text with control codes and
  printf-style placeholders such as `%0`, `%2`, `%b` — I4).

The text system should use a **reusable shaping and layout pipeline** rather
than language-specific rendering hacks. HarfBuzz and FreeType are candidates
for implementation.

Pipeline sketch (to validate in prototype 2):
extract (rfTxt tables / `event.bin` text runs) → translate (externalized text
resources) → repack (same formats, UTF-8) → render (HarfBuzz shaping +
FreeType glyphs + RTL/bidi layout).

Note: the original NDS text path uses bitmap fonts (NFTR, e.g.
`res/ed_font12x12.NFTR`) with no RTL/shaping support (I2); a Persian build
cannot reuse it as-is.

### 2.2 Android platform support (planned future platform)

Android is a planned future platform.

The architecture should:

- Keep game logic and data independent of platform-specific APIs.
- Use portable rendering, audio, and input abstractions.
- Support Linux desktop and Android from a shared codebase.
- Allow touch controls and mobile-specific interface adaptations.
- Account for Android application lifecycle, packaging, and asset delivery.

**Recompiling the original Nintendo DS executable for Android is not an
intended strategy.** ARM9 is ARMv5TE and bound to the NDS hardware /
NitroSDK HAL (G1, I6a); Android is ARM64 with no NDS layer. Android support
will come from the native reimplementation.

## 3. Architectural evaluation

Strategies considered:

- **A. Native reimplementation** — new engine + game logic; assets converted;
  RE as the living spec; emulator as behavior oracle.
- **B. Decompile-and-reconstruct** — recover C from the ROM (Ghidra), replace
  the NitroSDK HAL with PC equivalents, compile natively.
- **C. Emulation (+ patches)** — run the original ARM binaries under an
  emulator/recompiler with a PC HAL shim; optional ROM patches.
- **D. Asset extraction into an existing engine** — convert assets and build
  the game on a third-party engine/framework.

### 3.1 Comparison matrix

Criteria: game fidelity · development complexity · asset compatibility ·
Persian localization · Android portability · long-term maintainability.

| Criterion | A. Reimplementation | B. Decompile-reconstruct | C. Emulation | D. Existing engine |
|---|---|---|---|---|
| Game fidelity | Med–High (RE-dependent; oracle-validated) | High in principle; decompiler risk | Highest (original code) | Engine-dependent |
| Dev complexity | High upfront, bounded, incremental | Very high, fragile | Low to run; high to patch | Medium (host-engine research) |
| Asset compatibility | High (converters; formats known I1/I2/I4) | Same converters needed | None (uses ROM as-is) | High (same converters; host may reject NDS formats) |
| Persian localization | Excellent (HarfBuzz/FreeType/RTL stack) | Hard (replace NDS font path in reconstructed code) | Very hard (bitmap NFTR fonts; RTL inside NDS engine) | Host-dependent (most engines lack RTL/shaping) |
| Android portability | Excellent (portable engine; shared core) | Poor (NDS HAL/memory-map assumptions) | Via NDS emulator apps; not a port; ROM distribution issue | Host-dependent |
| Long-term maintainability | Best (clean codebase, tests) | Poor (inherits original structure/bugs) | None (patch set against a binary) | Medium (upstream dependency) |

### 3.2 Notes per strategy

**A. Native reimplementation** (preliminary recommendation)

- Fidelity is the main risk: logic understanding is partial (H2/H4;
  `event.bin` HYPOTHESIS). Mitigation: melonDS GDB oracle (I6b), trace-driven
  validation, prototype gates (§4).
- Assets: ~5,000 standard-format files (I2) + ~220 custom (172 `.map`,
  45 `.bin`, 1 `.vx`, text). The `.vx` files are Actimagine VX media (the
  `Actimagine:VX` SDK module, G1) and need a decoder; only 1 such file
  (`res/scr1_audio_stereo.vx`, the intro).
- No FS compression simplifies loading (I3).
- Persian/Android are first-class requirements (§2).
- Cost: the largest total effort — engine and game logic are both written.

**B. Decompile-and-reconstruct**

- Ghidra decompilation of ARMv5TE + overlays yields pseudo-C needing heavy
  manual reconstruction; 1.2 MB ARM9 + ARM7 + overlays + an unreversed event
  format make this slow and bug-prone. Compiler vendor is unresolved (G2),
  so runtime/ABI assumptions carry risk.
- Persian and Android remain hard even after reconstruction (the NDS text and
  HAL assumptions live in the code).
- Derived-code licensing questions (personal use only; not distributable).
- Viable niche: reconstruct specific subsystems as reference while A proceeds.

**C. Emulation (+ patches)**

- Fastest path to "playable on PC"; highest fidelity.
- Not a port: performance/quality overhead; distribution requires bundling
  ROM + emulator (legal conflict with project scope).
- Persian would require redrawing bitmap fonts (NFTR) and RTL rendering
  inside the NDS engine — disproportionate effort.
- Valuable as a **tool** regardless of strategy: behavior oracle, trace
  source (I6b), format validation.

**D. Asset extraction into an existing engine**

- Less engine work, but the host engine must support 2D NDS-style rendering,
  RTL text, and Android; finding such a host is itself research.
- Game logic is still written from scratch (the engine provides subsystems,
  not gameplay), so the fidelity risk equals A's while adding an upstream
  dependency.

## 4. Decision status

**DECIDED 2026-12-31: Approach B — Decompile-and-reconstruct.**

User decision: prioritize ~99% fidelity to original game logic over
reimplementation. Android and Persian localization deferred for rethink
after the core port is functional.

Rationale:
- Reimplementation (Approach A) deviates from original logic by design;
  achieving 99% fidelity would require years of RE + validation.
- Decompile-and-reconstruct starts with actual game code from Ghidra,
  adapts NitroSDK HAL calls to PC equivalents, and compiles natively.
- Reference decompilation projects (fossil-fighters-decomp, mlbis-decomp)
  provide mwccarm/NitroSDK patterns, library sources, and build workflows.
- Emulator (DeSmuME) remains available as behavior oracle for validation.

Scope adjustment:
- **In scope**: PC (Linux) native build using reconstructed arm9/overlay code.
- **Deferred**: Android port, Persian/RTL text support (user will revisit
  after core port is playable).
- **Retained from Phase M**: asset pipeline (extracted/converted), RE tools,
  Ghidra sessions, emulator trace infrastructure.

Next steps (Phase N in TASKS.md):
1. Set up reconstruction build infrastructure (headers, SDK stubs, Makefile).
2. Decompile + reconstruct the main game loop (0x02001368 / 0x02025080).
3. Reconstruct scene machine + map loading.
4. Reconstruct collision + entity systems.
5. Replace NitroSDK HAL calls with PC equivalents (SDL2 backend already exists).
6. Validate against emulator behavior at each step.

## 5. References

- `analysis/reports/fs_survey.md` (I1) — file inventory (5,228 files)
- `analysis/reports/nitro_formats.md` (I2) — format identification + parsers
- `analysis/reports/decompression.md` (I3) — no filesystem compression
- `analysis/reports/text_samples.md` (I4) — UTF-8 text, rfTxt/event.bin
- `analysis/reports/fs_function_map.md` (I6a) — NitroSDK FS/CARD mapping
- `analysis/reports/title_trace.md` (I6b/c) — dynamic trace workflow (oracle)
- `docs/STATE.md` — G1 (NitroSDK), G2 (Itanium ABI), H1–H4, memory map
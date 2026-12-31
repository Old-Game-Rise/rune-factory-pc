# N1: Main Game Loop — Initial Findings

**Date**: 2026-12-31
**Binary**: arm9.bin (SHA-256 b4c3ad2c…4b974e5), load 0x02000000
**Ghidra session**: ephemeral, 3366 procedures analyzed

## Problem

The handoff's address table listed `0x02001368` as "main loop" and
`0x02025080` as "frame tick". Verification in this session:

- **`0x02001368`**: `resolve_containing_procedure` → `not_in_procedure`.
  No Ghidra function at or containing this address. The low-address region
  (`0x02000800`–`0x02001xxx`) is **undisassembled** — Ghidra's auto-analysis
  started from entry `0x02000800` (boot stub `software_udf`) but did not
  reach the startup/main-loop code.
- **`0x02025080`**: resolves to `FUN_02024824` (body `0x2024824`–`0x202532b`,
  2824 bytes). This is the **twin scene machine** (structurally identical to
  `FUN_02024024`), NOT the frame tick. It has **no resolved callers** — likely
  called via the undisassembled region or a runtime-filled dispatch table.
- **`0x02000c3c`** ("real startup" per handoff): also `not_in_procedure`.

## What IS disassembled

### Scene machine `FUN_02024024`
- Callers: `0x0206ba58` (34K code units, too large for inline decompile),
  `0x020e8488`.
- 11-state switch on context byte +4/+5 (same pattern as FUN_02024824).

### `FUN_020e8488` (caller of scene machine)
- 12-state machine (cases 0–10, 0xb). Appears to be a **boot/intro sequence**:
  - State 0: init, load fonts/textures
  - State 1: timer-based sub-states (fade, logo display)
  - State 2–3: more init/transition
  - State 4–5: texture animation, font loading
  - State 6–7: scene setup, BGM
  - State 8–9: transition wait
  - State 10: return 1 (complete)
  - State 0xb: another transition
- Uses `FUN_02014a18` (likely frame advance/wait), `FUN_02013494` (delay).
- References `DAT_020e8e20` (game context global?), `DAT_020e8e70` (input?).
- This looks like the **title screen / boot sequence**, not the main game loop.

### Entry point `0x02000800`
- `entry()` calls `software_udf(0xfdef, 0x2000800)` then indirect call.
  This is the NDS boot stub; real startup is elsewhere.

## CORRECTION: Handoff address table was wrong

- **`0x02001368` is NOT code** — bytes are `b8 2d 12 02 80 ae 11 02 …` followed
  by ASCII `[SDK+ Nintendo BACKUP][SDK+Act`. This is a **data/string region**,
  not executable code. The handoff's "main loop" label was incorrect.
- **`0x02025080` resolves to `FUN_02024824`** (twin scene machine, body
  `0x2024824`–`0x202532b`). This IS the top-level frame tick / state machine
  (calls 45 functions including `FUN_020e8488` boot/intro and `FUN_0206ba58`).
- **`FUN_02024824` has no resolved callers** — the caller is in the
  undisassembled low-address region.

## Corrected call chain

```
[undisassembled main loop] → FUN_02024824 (frame tick, 11-state SM)
                                  ├→ FUN_020e8488 (boot/intro, 12-state SM)
                                  │     └→ FUN_02024024 (scene machine, 11-state)
                                  ├→ FUN_0206ba58 (34K code units, scene machine caller)
                                  └→ … 42 other callees
```

## Revised N1 plan

Since `FUN_02024824` IS the frame tick and is fully decompiled, we can
reconstruct it now. The missing piece is the **outer main loop** that calls
it, which lives in the undisassembled region. Split N1 into:

- **N1a**: Reconstruct `FUN_02024824` (frame tick) → compilable C. DONE?
- **N1b**: Hand-decode or seed Ghidra to disassemble the startup/main-loop
  region (`0x02000800`–`0x02002000`). Find the outer loop.
- **N1c**: Wire N1a + N1b into `src/reconstructed/main.c` with HAL stubs.

**Recommendation**: Start with N1a (we have the pseudocode already). For N1b,
use Ghidra seed file or manual disassembly of the boot sequence.

## Resolution (2026-12-31, persistent-project pass)

Ran `analysis/scripts/n1_boot_region.java` via analyzeHeadless against the
persistent `build/rf` project's `arm9` program (which HAS more analysis than
the ephemeral MCP import). Findings:

- The region `0x02000800`–`0x02002000` contains **29 functions, all NitroSDK**
  (card/FS drivers, cache flush, message queues, string utils). NONE is the
  game main loop. Decompilations: `analysis/reports/n1_boot_region_decomp.c`.
- **No BL callers and no data pointers to `FUN_02024824` (frame tick) or
  `FUN_02024024` (scene SM) exist anywhere in arm9** (verified by
  `search_bytes` for the little-endian address + Ghidra reference scan).
  The frame tick is reached only through code Ghidra has not disassembled
  (the `0x02024xxx`–`0x02025xxx` dispatch region) or via a runtime-filled
  table. The exact outer loop is **not statically recoverable** without
  further disassembly seeding.
- **Decision**: for a functional port, reconstruct the frame tick
  (`FUN_02024824`, fully decompiled) + a standard NDS outer-loop skeleton
  (`while(1){ waitVBlank; frameTick(ctx); }`) wired to the HAL. The outer
  loop shape is low-risk (vblank-paced tick dispatch); the game logic lives
  in the frame tick and its callees, which we reconstruct faithfully.

## Evidence

- `resolve_containing_procedure(0x02001368)` → not_in_procedure
- `resolve_containing_procedure(0x02000c3c)` → not_in_procedure
- `resolve_containing_procedure(0x02025080)` → FUN_02024824 (twin scene machine)
- `procedure_callers(0x02024024)` → [0x206ba58, 0x20e8488]
- `procedure_callers(0x02024824)` → [] (no resolved callers)
- `procedure_pseudo_code(0x02000800)` → entry() with software_udf
- `procedure_pseudo_code(0x020e8488)` → 12-state boot/intro machine
- `list_procedures` → 3366 total procedures

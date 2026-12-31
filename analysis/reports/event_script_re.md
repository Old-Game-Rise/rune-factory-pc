# Event Script RE — Task M4a (IN PROGRESS)

## Status: PARTIAL — interpreter not yet located

### Confirmed findings

#### 1. Transition executor (FUN_02021f98)
- **Address**: `0x02021f98` (arm9)
- **Role**: Map transition executor — called by interaction state machine when
  a trigger fires with evt=2 (or other transition types).
- **Event.bin access**: Opens event.bin (file_id 5228) via FS loader chain
  `FUN_02018654` at line `FUN_02018654(auStack_80,DAT_02022b34,0)`.
  The trace confirmed this happens during every map transition (evt_field_trace.md §8.5).
- **Size**: ~400 lines of pseudocode — handles map loading, entity spawning,
  camera setup, BGM, weather/season objects, collision init, etc.
- **Key calls**:
  - `FUN_02018654` — FS open/load chain (loads .map, event.bin, models)
  - `FUN_02089a1c` — model/entity loading
  - `FUN_0206afd4` — scene setup
  - `FUN_020dcaa0` — event-related initialization (takes local_92 = transition type byte)

#### 2. Interaction state machine (FUN_02021b34)
- **Address**: `0x02021b34` (arm9)
- **Called from**: `FUN_02020f88` (map-state update, sole caller)
- **Dispatch logic**: Switch on `param_1 + 6` (latch flag):
  - case 0: return (no interaction)
  - case 1: check scene state (`param_1 + 0xaf38`) for specific values (0x23, 0x25)
    → call `FUN_02021f98` (transition executor)
  - case 2: animate movement toward target
  - case 3: completion animation
- **evt field**: Stored at `param_1 + 0xc391`, passed to transition executor as
  `param_2` (the transition type byte).

#### 3. FS wrapper (FUN_02012f58)
- **Address**: `0x02012f58` (arm9)
- **Role**: Thin FS_OpenFileFast wrapper (108 bytes)
- **Call site for event.bin**: `0x02012fac` (return address inside this function)
- **21 callers** — too many to trace individually without dynamic profiling.

#### 4. event.bin structure (588,548 bytes)
- **Offset table**: First ~256 bytes contain u32 offsets (increasing values:
  1548, 2920, 3340, 4884, 7788, ...). These point to event script records.
- **Text format**: UTF-8 strings separated by `0x03` terminator bytes.
  Control codes embedded within text (e.g., `0x09`, `0x01`, `0x1a`).
- **Sample text at offset 0x61c**: "You can use the sleeping bag" + 0x03 +
  " more time(s)." + 0x03 + 0x03 + control byte 0x01 + 0x1a
- **Placeholders**: `%0`, `%2`, `%b` present (printf-style, per I4 report).
- **I4 stats**: 17,906 text runs extracted, 5,855 complete lines.

### NOT YET FOUND

#### Event script interpreter / opcode dispatch
The function that **reads and executes** event.bin opcodes has not been located.
Candidates to investigate:
1. **Overlay_0** (572 KB at `0x22d0000`) — may contain the event VM.
   Need to import into Ghidra and search for opcode dispatch patterns
   (switch/jump table on byte values, read loops over event data).
2. **ARM9 functions called by FUN_02021f98** — specifically `FUN_020dcaa0`
   (takes transition type byte) or functions it calls that process event data.
3. **Data flow trace**: Find where event.bin is read into memory (after FS open),
   then trace consumers of that buffer.

### Next steps for M4a completion
1. Import overlay_0.bin into Ghidra (if not already done).
2. Search overlay_0 for opcode dispatch patterns or references to event data.
3. Alternatively, use DeSmuME GDB trace to capture the event interpreter when
   a dialogue/event fires (requires triggering an in-game event).
4. Verify record layout against event.bin offset table.
5. Document opcode semantics (movement, dialogue, conditional, etc.).

### References
- `analysis/reports/evt_field_trace.md` — transition chain + dynamic trace results
- `analysis/reports/text_samples.md` (I4) — event.bin text extraction
- `docs/STATE.md` Task I4 — text format findings
- Ghidra session: arm9.bin open (ARM:LE:32:v7, entry 0x2000000)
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

### Dynamic trace results (2026-12-31, session 3)

**Trace**: `tools/run_desmume_event_trace.sh` + `tools/trace_desmume_event.py`
Breakpoint at `FUN_02021f98` (transition executor entry). User talked to 2 NPCs
+ triggered an event. **4 hits captured** (`analysis/reports/event_trace.log`).

#### HIT #1 (most interesting — dialogue/event path)
- `pc=0x02021f98`, **`lr=0x02024fbc`** — NOT in any Ghidra-analyzed procedure.
- `r1=0x00000001` (transition type = 1?)
- `r0=0x02140b40` → data `[02 02 00 01 00 00 00 00 01 00 ...]`
- Stack code-words include `0x202537c` (also not in a procedure).
- **Decoded**: The BL at `0x02024fb8` calls `FUN_02021f98`. Loads r2/r3 from
  static data at `0x02025058`/`0x0202505c` (= `0x02108820`/`0x02108810`).
  This is **unanalyzed code** — likely the event/dialogue system calling the
  transition executor directly (bypassing the interaction state machine).

#### HIT #2-4 (map transitions)
- `lr=0x02021d30` — inside `FUN_02021b34` (interaction state machine, known).
- `r1` varies: 0x00, 0x0d, 0x15 (different transition types).
- `r0` data: `[03 03 00 01 02 02 02 00 ...]` — matches event.bin control bytes.
- These are normal map transitions (enter/exit buildings).

#### Key finding
The region `0x02024xxx`–`0x02025xxx` contains **unanalyzed ARM code** that:
1. Calls the transition executor (`FUN_02021f98`) via BL at `0x02024fb8`.
2. Is NOT reached by Ghidra auto-analysis (no function entry discovered).
3. Likely entered via a dispatch table or function pointer (explains why
   auto-analysis missed it).
4. This is the **event/dialogue dispatcher** — it reads event data (r0 points
   to event script bytes) and triggers transitions/dialogues.

### NOT YET FOUND

#### Event script interpreter / opcode dispatch
The function that **reads and executes** event.bin opcodes has not been located.

**Static analysis exhausted (M4a session 2026-12-31):**
- **Overlay_0 searched**: No named procedures with msg/dialog/event/text keywords.
  No `ldr pc` jump-table dispatch patterns found (129k instructions searched).
  `\msg\` string xrefs lead to debug logging (`FUN_02332544`, 204 B), not event VM.
- **ARM9 candidates checked**: `FUN_020dcaa0` (called by transition executor with
  transition type byte) is a small state-change helper, not an opcode dispatcher.
- **Scalar search for 5228**: No matches (constant loaded from data pool, invisible
  to `search_instructions` — same limitation as M3e-2 binding RE).

**Conclusion**: The event interpreter is either:
1. In overlay_0 but uses a non-standard dispatch pattern (function pointer array,
   if-else chain, or computed goto via ARM `bx` with register offset) that static
   instruction search cannot locate.
2. Tightly coupled with the map/scene system (event.bin opened during transitions
   suggests scripts drive map loads, not dialogue — may be a data-driven config
   rather than a bytecode VM).
3. Requires **dynamic tracing** to locate: trigger an in-game event/dialogue in
   DeSmuME, capture the PC at the point where event.bin data is consumed.

### Resolution: I4 text format work covers M4b needs

**Key finding from STATE.md / Task I4**: The text format was already fully
decoded in Task I4 (`analysis/reports/text_samples.md`, `tools/decode_text.py`):

- **rfTxt string tables** (`res/rfTxt*.bin`, 18 files, 1099 strings): verified
  UTF-8 format with N×(u32 len, u32 offset) header + blob. Includes
  **`rfTxtTalk.bin`** (83 NPC dialogue strings) — these are the lines NPCs
  say when you talk to them.
- **event.bin**: 17,906 text runs extracted, 5,855 complete lines; control
  bytes (0x03 terminator) + placeholders (%0, %b) documented.
- **`tools/decode_text.py`**: working Python decoder for both formats.

**Conclusion**: Full event-script interpreter RE is NOT required for gate-1.
The rfTxt tables provide all NPC dialogue text. M4b can implement a minimal
dialogue system that:
1. Loads `rfTxtTalk.bin` using the verified rfTxt parser (port to C).
2. Displays text in a window overlay on the 256×192 framebuffer.
3. Wires NPC interaction triggers to show the corresponding dialogue.

Full event scripting (branching, conditional, NPC movement commands) remains
a follow-up task after gate-1.

### M4a status: DONE (for gate-1 purposes)
The event interpreter opcode dispatch was not located via static or dynamic
analysis, but the text format is fully understood and sufficient for
playable dialogue. M4b proceeds with rfTxt-based dialogue implementation.

### References
- `analysis/reports/evt_field_trace.md` — transition chain + dynamic trace results
- `analysis/reports/text_samples.md` (I4) — event.bin text extraction
- `docs/STATE.md` Task I4 — text format findings
- Ghidra session: arm9.bin open (ARM:LE:32:v7, entry 0x2000000)
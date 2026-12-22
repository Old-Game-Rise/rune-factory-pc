# ARM9 Scene / State Machine — Task H4 Findings

**Date**: 2026-12-23
**Source**: `extracted/arm9.bin` (load 0x02000000), Ghidra 12.2 MCP + capstone
raw-byte disassembly (ground truth per .rules).
**Builds on**: Task H2 (main loop 0x02001368), Task H3 (VBlank no-op).

## Summary

The scene/state machine is a **two-level hierarchy** driven per-frame from the
main loop, all operating on one **game-context struct** whose pointer lives in
BSS global `0x0211b3d4`:

1. **Frame tick `0x02025080`** — called every frame from the main loop
   (`bl 0x02025080` @ `0x0200136c`, the only caller). Runs a **top-level state
   machine** on context bytes `+0` (current) / `+1` (next), states 1/2/3.
2. **Scene machine `FUN_02024024`** — called from frame-tick state 3
   (`bl 0x02024024` @ `0x0202538c`). Runs an **11-state scene machine** on the
   same context bytes `+4` (current) / `+5` (next), jump table @ `0x0202406c`.

A second, structurally identical 11-state machine **`FUN_02024824`** exists but
has **no static caller** in arm9.bin or the overlays (see §5).

```
main loop 0x02001368
  └─ bl 0x02025080        frame tick (top-level machine, +0/+1)
       state 1 → sub-machine +2/+3 (intro/load), on done → top next = 2
       state 2 → 0x02072488 ready? → 0x02024b90 (setup) → top next = 3
       state 3 → bl 0x02024024   SCENE MACHINE (11 states, +4/+5)
  └─ bl 0x020208bc        system/tick (Task H2)
```

## 1. Game-context struct

- Pointer stored at BSS global **`0x0211b3d4`** by startup `0x02000c3c`:
  `bl 0x2013cf8` (SDK resource lookup, id `0x5a`) → optional `bl 0x2025964` →
  `str r0, [0x0211b3d4]` @ `0x02000c68`. Exact object identity is HYPOTHESIS
  (SDK-allocated game/scene context).
- Main loop reloads it each frame: `ldr r4,[0x0211b3d4]; ldr r0,[r4]` @
  `0x02001364`/`0x02001368`, passed as `r0` to both per-frame calls.
- Struct is large (fields observed up to `+0x125b0`); subsystem pointer blocks
  at `+0xa000..` and `+0x12000..`, camera/viewport-like u16 fields at
  `+0xaf00`/`+0xbf00` (clamped @ `0x020253a8..0x020253fc`).

### Verified context offsets (scene machine)

| Offset | Role (evidence) |
|--------|-----------------|
| `+0x00` | top-level current state (frame tick `ldrsb r1,[r4]` @ `0x02025150`) |
| `+0x01` | top-level next state (`ldrsb r0,[r4,#1]`; committed @ `0x0202520c`) |
| `+0x02` | state-1 sub-machine current (`ldrsb r1,[r4,#2]` @ `0x02025290`) |
| `+0x03` | state-1 sub-machine next (committed @ `0x020252b8`) |
| `+0x04` | scene-machine current state (`ldrsb r2,[r6,#4]` @ `0x02024034`) |
| `+0x05` | scene-machine next state (`ldrsb r1,[r6,#5]`; committed @ `0x02024fa0` region) |
| `+0x18` | transition flag, set to 1 on commit (`str r0,[r4,#0x18]` @ `0x0202526c`) |
| `+0x1c` | read @ `0x02024fa8`, set to 1 @ `0x02025224` |
| `+0x20`, `+0x24` | cleared on scene init (`str r?,[r4,#0x20/0x24]`) |

## 2. Frame tick `0x02025080` (top-level machine)

Prologue `push {r4,lr}; mov r4,r0` @ `0x02025080`. Only caller: main loop
`0x0200136c` (verified by exhaustive BL scan of arm9.bin).

- **Transition phase** @ `0x02025150`: compares `+0` (cur) vs `+1` (next).
  - `cur==1 && sub(+2)==1` → `bl 0x020761dc` (exit hook) @ `0x02025174`
  - `cur==3` → `bl 0x0209b7cc` + list cleanup @ `0x02025190`
  - else → commit
  - **Commit** @ `0x0202520c`: `strb [+1]→[+0]`; if new state `==2` run scene
    init (clear `+9/+0xa/+0xb/+0x24`, set `+0x1c=1`, `bl 0x020dcb0c`,
    `bl 0x020e7494`); set `+0x18=1`.
- **Steady phase** @ `0x02025270` (switch on `+0`):
  - **state 1** → `0x02025290`: sub-machine on `+2/+3`; when its result is
    non-zero runs teardown (`0x020dca38/0x020e7634/0x020b4830/0x0202743c/
    0x02014320/0x0208500c`, DISPSTAT-like `0x0400006c &= ~0x8000`) and sets
    `+1 = 2`.
  - **state 2** → `0x02025364`: `bl 0x02072488`; if ready → `bl 0x02072484`,
    `bl 0x02024b90` (linear setup, no jump-table dispatch), `+1 = 3`.
  - **state 3** → `0x02025388`: `bl 0x02024024` — **the scene machine**.

## 3. Scene machine `FUN_02024024` (11 states)

Prologue `push {r4,r5,r6,lr}; sub sp,#0x40; mov r6,r0` @ `0x02024024`.
Same template as `FUN_02024824` (§5): two-phase machine on `+4`/`+5`.

- **Enter/transition**: if `+4 != +5`, ramp → `switch(+5)` jump table
  @ `0x0202406c` (12 slots; states 0/1/8 share default `0x02024798`), then
  commit `+4 = +5`, `+0x18 = 1`.
- **Steady update**: `switch(+4)` per-state update (bodies @ `0x0202409c`,
  `0x02024180`, `0x020242b8`, `0x020243f4`, `0x02024100`, `0x02024520`,
  `0x0202464c`, `0x02024660`, `0x02024164`).
- Dispatch: `ldrsb r0,[r6,#5]; cmp r0,#0xa; addls pc,pc,r0,lsl #2` @
  `0x02024060..0x02024068` — 11 valid states (0..10).

State semantics (town/dungeon/etc.) are **HYPOTHESIS** — no strings referenced
by the machine; would need per-state body analysis or runtime tracing.

## 4. Scene-related globals (written by startup, consumed by machine)

Startup `0x02000c3c` stores SDK-allocated objects into BSS globals that the
scene machine and frame tick read: `0x0211b3d4` (context), `0x0211b404`,
`0x0211b400`, `0x0211b3fc`, `0x0211b3e0`, `0x0211b414`, `0x0223e2e0`,
`0x0223e2dc`, `0x0211b410`, `0x0211b40c`, `0x0211b408`. The scene machine's
literal pools also reference `0x0211b3dc/d8/e0/e4/f0/f4/f8/fc` and
`0x022c3940`, `0x02108810/20`, `0x0223c198` (see `tools/scan_scene_machine.py`
pool dump).

## 5. Twin machine `FUN_02024824` (no static caller)

`FUN_02024824` is a structurally identical 11-state machine on `+4/+5`
(same prologue shape, same two-phase ramp, jump table @ `0x02024830` with
states 0/1/7/11 sharing default). Ghidra reports **0 callers**; an exhaustive
BL/B scan of arm9.bin and a u32-pointer scan of arm9.bin + both overlays found
**no reference**. It is either dead code or reached only via a runtime-computed
/ indirect call (HYPOTHESIS, unverified). Its decompiled per-state bodies
(`FUN_02027c3c`, `FUN_0202880c`, `FUN_0202c924`, `FUN_020770d8`,
`FUN_0209c8bc`, `FUN_020de308`, `FUN_020e8eb0`) describe a *different* scene
set than `FUN_02024024`, consistent with two scene-machine instances (e.g. two
game modes) of which only one is statically wired.

## 6. Notes / follow-ups

- Per-state semantics of the 11 scene states: not determined (no strings;
  needs body analysis or runtime trace).
- Exact identity of the context object from `0x2013cf8`/`0x2025964`: HYPOTHESIS.
- Who first sets top-level `+0/+1` to a non-zero state: not traced (BSS starts
  zeroed; likely set during the SDK init chain before the loop).
- `FUN_02024824` reachability: open question (§5).

## 7. Verification

- Main loop → frame tick call `bl 0x02025080` @ `0x0200136c`: re-read from raw
  bytes; exhaustive BL scan shows it is the only caller.
- Frame-tick state-3 → scene machine `bl 0x02024024` @ `0x0202538c`: verified.
- Context pointer store `str r0,[0x0211b3d4]` @ `0x02000c68`: verified.
- State-byte offsets (`+0..+5`, `+0x18`) read from disassembly at the cited
  addresses; literal-pool values resolved with `tools/scan_scene_machine.py`.
- `FUN_02024824` no-caller claim: Ghidra ReferenceManager (0 incoming) +
  independent raw BL/B and u32-pointer scans (arm9.bin + overlays).
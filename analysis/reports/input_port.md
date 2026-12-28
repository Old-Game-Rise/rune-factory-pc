# Input (Keypad) Port — Task L5

**Date**: 2026-12-29
**Source**: `extracted/arm9.bin` (sha256 `b4c3ad2c…b974e5`, load 0x02000000).
**Method**: capstone raw-byte disassembly (ground truth per .rules) via the
resyncing sweep from entry. Ghidra 12.2 (REA) was consulted but its function
boundaries in the `0x02013e00..0x02014140` region are **misaligned** — it
resolved `0x02013e90` to an unrelated `FUN_02013e88` and `0x02013fb8` to a
linked-list walker `FUN_02013f88`, neither matching the actual bytes. All
findings below therefore come from capstone; Ghidra output is recorded only as
evidence of the misalignment. Addresses are **ROM addresses** (0x02000000 base).

**Builds on**: J2 (`input_render_decompilation.md` — located the keypad
scanner, edge + repeat helpers, KEY_INPUT read sites), H3 (keypad IRQ is a
no-op → input is polled), J1 (frame tick 0x02025080).

---

## 1. Function inventory (CONFIRMED by disassembly)

| ROM addr | Role | Evidence |
|---|---|---|
| `0x02013e90` | Keypad scanner (per-frame entry) | dump `logs/j2_keypad1.txt`, `logs/l5_keypad_edge_full.txt` |
| `0x02013fb8` | Edge detection helper | `logs/l5_keypad_edge_full.txt` |
| `0x02013f30` | Auto-repeat / hold helper | `logs/j2_keypad1.txt` |
| `0x020140d8` | Init (sets thresholds, zeroes state, scans ×2) | `logs/l5_keypad_edge_full.txt` tail |

Callers (resyncing BL sweep from entry, 6 hits):

- `0x020250b0` — **frame tick** `0x02025080` calls the scanner once per frame
  with the key struct at `ctx+0xa000+0xf0c`.
- `0x02025814` — init call: `r0=struct, r1=0x18 (delay=24), r2=0x1e (rate=30)`.
- `0x0201412c`, `0x02014134` — the init function itself scans twice after
  zeroing (ROM quirk; see §5).
- `0x02013f14`, `0x02013f1c` — scanner calls edge + repeat.

Game-logic read site (CONFIRMED): frame tick `0x020250ec..0x0202510c` loads
`[struct+0x24]` (held_out) and tests bits `0x200` (L), `0x100` (R), `0x4`
(SELECT), `0x8` (START) — a held-combo check. Confirms the struct layout and
the NDS key-bit map (SELECT=bit2, START=bit3, R=bit8, L=bit9).

## 2. Key-state struct layout (CONFIRMED from field offsets)

| Offset | Field (port name) | ROM behaviour |
|---|---|---|
| +0x00 | `keys` | current-frame keys, active-high, masked 0x2fff |
| +0x04 | `prev_keys` | previous-frame keys (updated by edge helper) |
| +0x08 | `held` | held accumulator (internal; cleared each scan) |
| +0x0c | `pressed` | pressed accumulator (internal; cleared each scan) |
| +0x10 | `released` | released accumulator (internal; cleared each scan, **not** exposed) |
| +0x14 | `repeat_ctr` | auto-repeat counter |
| +0x18 | `repeat_delay` | repeat delay threshold (init = 24) |
| +0x1c | `repeat_rate` | repeat rate threshold (init = 30) |
| +0x20 | `pressed_out` | pressed snapshot (output) |
| +0x24 | `held_out` | held snapshot (output; read by game logic) |
| +0x28 | `repeat_out` | repeat indicator (output) |
| +0x2c | `scan_gate` | nonzero → reset path (zero all state, skip scan) |

## 3. Scanner — `0x02013e90` (CONFIRMED)

```
push {r4,lr}; mov r4,r0
if ([r4+0x2c] != 0):            // scan_gate
    zero +0x10,+0xc,+8,+4,+0,+0x14,+0x28,+0x24,+0x20; return   // reset path
// scan path:
r3 = *(u16*)0x04000130          // KEY_INPUT (active-low)
r1 = *(u16*)0x027fffa8          // shared-work word (role HYPOTHESIS)
r2 = 0x2fff
r1 = ((r3 | r1) ^ r2) & r2      // invert active-low -> active-high, mask
[r4+0] = r1                     // (lsl#16/lsr#16 pair is a 16-bit no-op)
bl 0x02013fb8                   // edge
bl 0x02013f30                   // repeat
pop {r4,pc}
```

The XOR with 0x2fff converts the NDS active-low keypad word to active-high;
the 0x2fff mask keeps the 14 key bits. The shared-work word at `0x027fffa8`
is OR'd in before inversion — its role is **HYPOTHESIS** (no writer found;
possibly a second key source or a mask). On PC the PAL supplies the final
active-high key state, so the port uses `raw_keys & 0x2fff` directly.

## 4. Edge detection — `0x02013fb8` (CONFIRMED)

```
cur = [r0]; prev = [r0+4]
[r0+8] |= cur                          // held accumulator
// directional exclusion on held: LEFT(0x20)->clear RIGHT(0x10),
//   RIGHT->clear LEFT, UP(0x40)->clear DOWN(0x80), DOWN->clear UP
edge = cur & (prev ^ cur)              // = cur & ~prev  (pressed)
[r0+0xc] |= edge                      // pressed accumulator (+ same exclusion)
rel  = prev & (prev ^ cur)            // = prev & ~cur  (released)
[r0+0x10] |= rel                      // released accumulator (+ same exclusion)
[r0+4] = cur                          // prev = cur (for next frame)
```

The directional exclusion removes the opposite direction whenever a direction
is present in the accumulator (both LEFT+RIGHT held → both cleared). Exact
gameplay intent is **HYPOTHESIS** (likely prevents contradictory d-pad state);
the port reproduces it verbatim.

## 5. Auto-repeat — `0x02013f30` (CONFIRMED)

```
[r0+0x28] = [r0+0xc]                 // repeat_out = pressed
ctr = [r0+0x14] + 1; [r0+0x14] = ctr
if (([r0+0x24] & 0xff0) != ([r0+8] & 0xff0)):   // held set changed
    ctr = 0
if (ctr == [r0+0x18]):               // == delay
    ctr = [r0+0x18]; [r0+0x28] = [r0+8] & 0xff0   // repeat tick
else if (ctr >= [r0+0x1c]):          // >= rate
    ctr = [r0+0x18]; [r0+0x28] = [r0+8] & 0xff0   // repeat tick
[r0+0x24] = [r0+8]                  // held_out = held
[r0+0x20] = [r0+0xc]                // pressed_out = pressed
[r0+0x10] = 0; [r0+8] = 0; [r0+0xc] = 0   // clear accumulators
```

With the ROM thresholds (delay=24, rate=30): a held key fires its first repeat
24 frames after press, then every `rate - delay = 6` frames (≈100 ms at 60 Hz).
`repeat_out` carries the fresh press on the press frame and the held-direction
mask (`& 0xff0`, i.e. d-pad + L/R only) on repeat-tick frames — so buttons
A/B/SELECT/START never auto-repeat, only directions/shoulders.

**Init `0x020140d8`**: sets delay/rate from r1/r2, zeroes all state, sets
scan_gate=0, then calls the scanner **twice**. The double-scan is a ROM quirk
(no second key source on PC); a single scan on the first frame settles the
state identically, so the port inits without it (noted, not reproduced).

## 6. Port

`src/core/input.{h,c}` reproduces the struct + three helpers verbatim
(`rf_input_init` / `rf_input_scan`, with `edge_detect` / `auto_repeat`
static). Wiring:

- `rf_game_context` gains `rf_key_state input` + `int menu_cursor`.
- `rf_game_init` calls `rf_input_init(&ctx->input, 24, 30)` (ROM thresholds).
- `rf_game_tick` calls `rf_input_scan(&ctx->input, rf_pal_keys_held())`
  before `rf_game_scene_step` (mirrors frame tick 0x020250b0).
- Scene machine title/map handlers use `ctx->input.pressed_out` for START /
  SELECT edges (replacing the ad-hoc `static prev_keys` detection).
- MENU steady handler drives `menu_cursor` from `repeat_out` (fresh press +
  auto-repeat ticks); MAP+START → MENU and MENU+SELECT → MAP make it
  reachable for the demo.

## 7. CONFIRMED vs HYPOTHESIS

**CONFIRMED**: struct layout (offsets above); scanner/edge/repeat/init logic
(full disassembly); thresholds delay=24/rate=30 (init call 0x02025814);
scanner called once per frame from frame tick 0x020250b0; game reads held_out
+0x24 with L/R/SELECT/START bit tests (0x020250ec..0x0202510c); KEY_INPUT
active-low + 0x2fff mask; directional exclusion pairs.

**HYPOTHESIS**: role of shared-work word 0x027fffa8 (no writer found);
gameplay intent of directional exclusion; writer of scan_gate +0x2c (no static
writer found — likely set by game logic during transitions); whether the
double-scan in init has a hardware reason.

## 8. Verification

- Disassembly dumps: `logs/j2_keypad1.txt`, `logs/l5_keypad_edge_full.txt`.
- Caller sweep: resyncing capstone BL scan from entry (6 hits, §1).
- Unit test: `tools/test_input_port.c` — synthetic key sequences check
  pressed/held/repeat timing (first repeat at frame 24, period 6). Run:
  `gcc -O2 -Isrc/core tools/test_input_port.c src/core/input.c -o /tmp/t_input && /tmp/t_input`.
- No ROM/extracted files modified (read-only analysis).
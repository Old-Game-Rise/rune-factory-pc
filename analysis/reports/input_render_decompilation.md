# Input (Keypad) + Rendering Dispatch — Task J2

**Date**: 2026-12-26
**Source**: `extracted/arm9.bin` (sha256 `b4c3ad2c…b974e5`, faithful copy of
ROM 0x4000..0x126db8, load 0x02000000).
**Method**: capstone raw-byte disassembly (ground truth per .rules) via a new
IO-register scan (`tools/scan_io_regs.py`) + region dumps (`tools/disasm_entry.py`).
Ghidra was NOT used this session (host load ~12; Ghidra re-analysis deferred —
see Open questions). All addresses below are **ROM addresses** (0x02000000
base), the primary convention of `docs/symbols.csv`. Ghidra REA names, if any,
would be ROM + 0x800 (cf. `core_decompilation.md` §Address convention).

**Builds on**: J1 (`core_decompilation.md` — startup→main loop→frame tick→
scene machine), H2 (system tick reads 0x04000006), H3 (keypad IRQ is a no-op;
input is polled, not interrupt-driven).

---

## How the targets were found

`tools/scan_io_regs.py` sweeps arm9.bin from the entry (file 0x800) with a
resyncing linear disassembly (293,208 insns decoded, 4,118 resync skips) and
flags three access patterns to a watched set of NDS IO registers:

- **L2** — `mov rN, #<reg>` immediate.
- **LP** — `ldr rN, [pc, #imm]` whose literal-pool slot holds `<reg>`.
- **BD** — memory access `[rB, #disp]` where rB was loaded with 0x04000000
  earlier (base-register pattern; marking invalidated on register overwrite).

Watched: KEY_INPUT 0x04000130, DISPCNT 0x04000000, DISPSTAT 0x04000004,
VCOUNT 0x04000006, BG0..3CNT 0x04000008..0E, WININ/OUT 0x04000010/12,
BLDCNT 0x04000050, BLDALPHA 0x04000052, POSTFLG 0x0400006C, GPU FIFO push
0x04000400, GPU FIFO ctrl/flush 0x04000640/644. (Identities are GBATEK-based;
the local `docs/reference/raw/gbatek/` tree is currently empty, so register
names remain **HYPOTHESIS** pending a spec cross-check — see Open questions.)

Result: **708 hits** (L2=115, LP=319, BD=274). Full list:
`analysis/reports/logs/io_reg_scan.txt`. KEY_INPUT is read in exactly **two**
places (both LP): `0x02013ee8` and `0x020c41a8`. GPU FIFO push (0x04000400)
clusters around `0x0205b4b0..0x0205b950` and `0x020bd25c..0x020bd638`.

---

## 1. Keypad scanner — ROM `0x02013e90` (CONFIRMED)

Dump: `analysis/reports/logs/j2_keypad1.txt` (ROM 0x02013e00..0x02014060).

`push {r4,lr}; mov r4,r0` — operates on a key-state struct passed in r0.

- Branch at `0x02013ea0` on `[r4+0x2c]`: if zero → keypad-scan path
  (`0x02013ee8`); else → a field-reset path (`0x02013ea4..0x02013ee4`) that
  zeroes/copies struct fields +0x10/+0xc/+8/+4/+0/+0x14/+0x28/+0x24/+0x20 and
  returns. (Exact meaning of +0x2c is HYPOTHESIS.)
- **Keypad scan path** (`0x02013ee8`):
  - `ldr r2,[pc]` → pool `0x04000130` (**KEY_INPUT**); `ldrh r3,[r2]` reads the
    current key word (active-low).
  - `ldr r1,[pc]` → pool `0x027fffa8` (shared-work area, cf. memory-map note
    "Shared Work 0x027FF000"); `ldrh r1,[r1]` reads a second key-related word.
  - Masks with `0x00002fff`, combines (`orr`/`eor`/`and`, plus a `lsl #16`/
    `lsr #16` pair), stores the result to `[r4+0]`.
  - `bl 0x02013fb8` then `bl 0x02013f30`, then `pop {r4,pc}`.
- **Helper `0x02013fb8` — edge detection (CONFIRMED pattern)**: reads
  `[r0]` (current) and `[r0+8]` (previous), ORs them, and computes
  `current & ([r0+4] ^ current)` into `[r0+0xc]` (a pressed/edge accumulator).
  Repeatedly clears cross bits (0x20↔0x10, 0x40↔0x80) — directional/shoulder
  key handling (exact key map HYPOTHESIS).
- **Helper `0x02013f30` — auto-repeat / hold timer (CONFIRMED pattern)**:
  increments a counter at `[r0+0x14]`, compares against thresholds at
  `[r0+0x18]`/`[r0+0x1c]`, clamps/resets — classic key auto-repeat.

Struct fields observed: +0 (combined keys), +4, +8 (previous), +0xc (edge),
+0x10, +0x14 (repeat counter), +0x18/+0x1c (thresholds), +0x20/+0x24/+0x28,
+0x2c (scan gate). **This is the game's primary keypad input scan/state
tracker.** Consistent with H3: the keypad IRQ handler is a no-op, so input is
sampled here by polling.

## 2. Second KEY_INPUT reader — state snapshot, ROM `0x020c4128` (CONFIRMED reads)

Dump: `analysis/reports/logs/j2_keypad2.txt` (ROM 0x020c40f0..0x020c4280).

`push {r4,r5,r6,r7,lr}; sub sp,#4` — r6 = r0 (output struct). Gathers a
per-frame state word from several sources and stores it field-by-field:

- `0x020c4130`: reads **VCOUNT** (`0x04000006`, pool 0x020c4200) via `ldrh`.
- Reads shared `0x027ffc00`, global `0x022c7b30`, and `0x04000600`.
- `0x020c41a8`: `ldr r3,[pc]` → pool `0x04000130` (**KEY_INPUT**);
  `0x020c41dc ldrh r3,[r3]`. Also reads `0x027fffa8` and `[r1+0x98]`, combines
  (`orr`), stores to `[r6+0x1c]`.
- Results written to `[r6+0]`, `[r6+4]`, `[r6+8]`, `[r6+0xc]`, `[r6+0x10]`,
  `[r6+0x14]`, `[r6+0x18]`, `[r6+0x1c]`.

This is a **state-snapshot / input+display gather** function (role HYPOTHESIS —
it mixes VCOUNT, keys, and shared/global state into one struct; possibly a
frame-state sample or telemetry). It reads KEY_INPUT directly (independent of
the §1 scanner). Note it also touches VCOUNT, tying input sampling to display
timing.

## 3. Rendering dispatch — 3D GPU FIFO submission, ROM ~`0x0205b408` (CONFIRMED)

Dump: `analysis/reports/logs/j2_render_fifo.txt` (ROM 0x0205b400..0x0205ba60).

Two near-identical (twin) functions submit 3D commands to the **GPU FIFO**:

- Body A ≈ `0x0205b408..0x0205b68c`; twin Body B ≈ `0x0205b6bc..0x0205b9f0`
  (`push {r3,r4,...,lr}; sub sp,#0xc8`). Both end `pop {...,pc}`.
- **Direct FIFO pushes**: `ldr r1,[pc]` → pool `0x04000400` (**GPU FIFO
  push**); `str r2,[r1]` writes 3D command words (e.g. `0x00151110`,
  `0x00171012`, `0x00001b19`) straight to the FIFO (`0x0205b4b8..0x0205b4c0`,
  `0x0205b588`, `0x0205b5ac`, …).
- **FIFO-push helper `0x020bff0c`** (candidate GX FIFO/DMA push): called
  repeatedly as `bl 0x020bff0c` with r0 = source data, r2 = byte size
  (`0x0205b58c/59c/5b4`, `0x0205b5d4/5e4/5fc`, …).
- **Dispatch branch on a global flag**: `ldr r0,[r1,#0xfc]` with r1 =
  `0x022bc428` (global), then `tst r0,#1` / `tst r0,#2` selects between two
  render paths / data sources (e.g. `0x0210ec30` vs `0x0210ec38`, sizes 8 /
  0x30 / 0x3c). This is the **render-dispatch switch** (HYPOTHESIS: engine or
  pass selector).
- Supporting calls: `0x020bd48c` (looped until it returns 0 — candidate
  "next/FIFO-space" query), `0x020ba3f0`, `0x020bab2c`, `0x020bb238`,
  `0x020bb0f8` (matrix/vector helpers, HYPOTHESIS), `0x02059ed0/0x02059f08/
  0x02059e34` (setup).

A second FIFO cluster exists at ROM `0x020bd25c..0x020bd638` (incl.
GPU_FIFO_CTRL 0x04000640 at `0x020bd4b4`) — not dumped this session (follow-up).

**This is the 3D rendering command dispatch**: geometry/attribute words are
queued to the GPU FIFO (0x04000400) either by direct stores or via helper
0x020bff0c, with a global-flag branch choosing the path.

## 4. Display / 2D configuration — ROM ~`0x02011700` (CONFIRMED register writes)

Dump: `analysis/reports/logs/j2_render_disp.txt` (ROM 0x02011700..0x02011900,
mid-function; the function starts before the dump window).

A display-initialization routine that configures the 2D video hardware:

- A run of `bl` helpers with r0 = bit values (1, 6, 8, 0x10, 0x20, 0x40, 0x80,
  0x100) — candidate per-bit display/IRQ setup (HYPOTHESIS).
- `bl 0x20bff24` with r1=0x06800000, r2=0xa4000 — VRAM clear/fill (HYPOTHESIS).
- **DISPCNT** (`0x04000000`) read-modify-write at `0x02011788..0x020117ac`
  (`bic #0x38000000`, `bic #0x7000000`, `orr #0x1000000`) — display-mode
  configuration (exact bit semantics HYPOTHESIS; GBATEK cross-check needed).
- **BG1/2/3CNT** (`0x0400000a/c/e`): read, `and #0x43`, `orr` with configured
  values (0x00004108 / 0x0000a810 / 0x0000b020), write back — background-layer
  setup.
- **BLDCNT** (`0x04000050`): via helpers `0x20bd0c8` / `0x20bd18c` — blending
  config.
- A `0x04001000`-region block (`0x02011824..`) sets bits 8-12 and writes
  0x04001008/0a/0c/0e with 0x00008004/0x0000810c/0x00008214/0x0000831c —
  register identity **uncertain** (not in the watched set; HYPOTHESIS:
  power/backlight or LCD-extra — needs GBATEK).

The scan also found many per-frame DISPCNT read-modify-write sites (the 115 L2
+ 274 BD hits, mostly `mov rN,#0x04000000` + `ldr/str`), i.e. DISPCNT is
touched widely across the codebase, not only here.

---

## 5. CONFIRMED vs HYPOTHESIS

**CONFIRMED (raw bytes, this session):**
- KEY_INPUT (0x04000130) is read at exactly two sites: `0x02013ee8` (scanner
  §1) and `0x020c41a8` (snapshot §2). Both via `ldrh` from a pool-loaded
  address.
- `0x02013e90` is a keypad scan/state-tracker with edge-detection (0x02013fb8)
  and auto-repeat (0x02013f30) helpers; reads 0x04000130 + 0x027fffa8, mask
  0x2fff.
- GPU FIFO push register 0x04000400 is written by direct `str` and via helper
  `0x020bff0c` in the twin functions ~`0x0205b408` / ~`0x0205b6bc`; a global
  flag at `0x022bc428+0xfc` (bits 0/1) branches the render path.
- Display init ~`0x02011700` writes DISPCNT/BG1-3CNT/BLDCNT.
- Scan totals: 708 hits (L2=115, LP=319, BD=274); 293,208 insns swept.

**HYPOTHESIS (needs verification):**
- GBATEK register identities (KEY_INPUT/DISPCNT/VCOUNT/GPU FIFO/etc.) — local
  `raw/gbatek/` tree is empty; names are from memory of the NDS IO map.
- Exact key-bit map and the 0x2fff mask semantics; +0x2c scan-gate meaning.
- Role of §2 (0x020c4128) as a frame-state snapshot.
- Helper identities: 0x020bff0c (FIFO push), 0x020bd48c, 0x020ba3f0/bab2c/
  bb238/bb0f8 (matrix/vector), 0x020bd0c8/bd18c (blend).
- DISPCNT bit semantics in §4; the 0x04001000-region register identity.
- Whether §3 twins are engine-A/B, two passes, or two object types.

## 6. Open questions / follow-ups

- **Ghidra decompilation** of §1–§4 for pseudocode + caller/callee xrefs (this
  session used capstone only; host load ~12 made Ghidra re-analysis impractical).
  Confirm whether these ROM addresses correspond to Ghidra functions (the
  arm9_functions.csv addressing base is ambiguous vs J1's REA naming).
- Second GPU-FIFO cluster `0x020bd25c..0x020bd638` (incl. GPU_FIFO_CTRL
  0x04000640) not dumped.
- DISPSTAT/VCOUNT polling sites (0x020bb768, 0x020c399c, …) — frame-sync /
  vblank-wait functions not analyzed.
- Cross-check all register identities against GBATEK (restore
  `docs/reference/raw/gbatek/` or fetch dsiomaps).
- Trace callers of the §1 scanner to see how key state reaches the scene
  machine / game logic (links J2 → J1 scene handlers).

## 7. Verification

- `tools/scan_io_regs.py` — IO-register access scan (resyncing sweep; L2/LP/
  BD). Output `analysis/reports/logs/io_reg_scan.txt`. Re-run:
  `python3 tools/scan_io_regs.py analysis/reports/logs/io_reg_scan.txt`.
- `tools/disasm_entry.py` region dumps (capstone, pool-annotated):
  `j2_keypad1.txt`, `j2_keypad2.txt`, `j2_render_fifo.txt`,
  `j2_render_disp.txt`.
- KEY_INPUT hit count independently confirmed: exactly 2 LP hits in the scan.
- No ROM/extracted files were modified (read-only analysis).
# ARM9 Autoload Table — Task C1 Findings

**Date**: 2026-12-20
**Source**: `extracted/arm9.bin` (faithful copy of ROM 0x4000..0x126db8; load 0x02000000)
**Scripts**: `tools/dump_autoload.py`, `tools/find_autoload_refs.py`, `tools/disasm_entry.py`, `tools/check_autoload_targets.py`
**Reference**: `docs/reference/raw/gbatek/dsmemorymaps.md`, `docs/reference/raw/gbatek/dsmemorycontrolcacheandtcm.md`

## Summary

The ARM9 binary carries a 2-entry autoload list at its tail. At startup, a
processor function copies each entry's bytes from a sequential source region
to the entry's runtime **destination address**, then zeros its BSS tail. The
two destinations are the game's **ITCM mirror window** (block0, code) and its
**DTCM** (block1, data + stack + IRQ vector slot). Entry layout is
`(dest_addr, size, bss_size)` — confirmed by disassembly of the processor,
not assumed.

## 1. Autoload list (ground truth)

Location: arm9.bin `0x122da0..0x122db8` (ROM `0x126da0..0x126db8`), i.e. the
last 24 bytes of the binary; `autoload_list_end` = EOF. Referenced by
ModuleParams[0]/[1] = `0x02122da0` / `0x02122db8` (runtime addrs).

| # | file off | dest addr | size | bss_size | dest end |
|---|----------|-----------|------|----------|----------|
| 0 | 0x122da0 | 0x01ff8000 | 0x6ee0 (28,384) | 0x00 | 0x01fffee0 |
| 1 | 0x122dac | 0x027e0000 | 0x1040 (4,160)  | 0x20 (32) | 0x027e1060 |

Bytes (little-endian u32), verified by `dump_autoload.py`:
`00 80 ff 01 | e0 6e 00 00 | 00 00 00 00 | 00 7e 7e 02* | 40 10 00 00 | 20 00 00 00`
(*entry1 addr = `00 00 7e 02`.)

## 2. Entry semantics — confirmed by the processor (not assumed)

Function at runtime `0x020009fc` (file `0x9fc`), called from startup at
`0x0200089c`. Key loop (capstone, ARM mode):

```
0x020009fc: ldr r0, =0x02000b64   ; ModuleParams
0x02000a00: ldr r1, [r0]          ; r1 = list ptr   (ModuleParams[0])
0x02000a04: ldr r2, [r0, #4]      ; r2 = list end   (ModuleParams[1])
0x02000a08: ldr r3, [r0, #8]      ; r3 = src cursor (ModuleParams[2] = 0x0211ae80)
0x02000a0c: cmp r1, r2            ; while (ptr != end)
0x02000a10: beq done
0x02000a14: ldr r5, [r1], #4      ; r5 = dest      = entry[0]
0x02000a18: ldr r7, [r1], #4      ; r7 = size      = entry[1]
0x02000a1c: add r6, r5, r7        ; r6 = dest_end
0x02000a24: cmp r4, r6            ; copy loop:
0x02000a28: ldrmi r7, [r3], #4    ;   r7 = *src++  (sequential source!)
0x02000a2c: strmi r7, [r4], #4    ;   *dest++ = r7
0x02000a30: bmi copy_loop
0x02000a34: ldr r7, [r1], #4      ; r7 = bss_size  = entry[2]
0x02000a38: add r6, r4, r7        ; zero bss tail at dest+size .. dest+size+bss
0x02000a40: (zero loop, strlo r7=0)
0x02000a4c: (cache flush: I-cache invalidate + D-cache clean over dest region)
0x02000a68: b copy_loop           ; next entry
```

So each entry is `(dest_addr, size, bss_size)`; source bytes are consumed
**sequentially** from `ModuleParams[2]`, never from `dest_addr`. The
"address" field is the literal copy destination.

## 3. Source block layout (arithmetic verified)

Source cursor starts at `ModuleParams[2] = 0x0211ae80` (runtime) = file
`0x11ae80`. Blocks tile the region up to the list exactly:

| block | file range | runtime src | size | dest | content |
|-------|-----------|-------------|------|------|---------|
| 0 | 0x11ae80..0x121d60 | 0x0211ae80 | 0x6ee0 | 0x01ff8000 | ARM **code** (6.8% zero bytes; `PUSH {R4,LR}` prologue at head) |
| 1 | 0x121d60..0x122da0 | 0x02121d60 | 0x1040 | 0x027e0000 | **data**: pointer table (18.8% zero; leading words are main-RAM ptrs `0x020c04d0`…) |

Check: `0x11ae80 + 0x6ee0 + 0x1040 = 0x122da0` = `autoload_list_start`. ✓
(`dump_autoload.py` consistency section.)

## 4. Destination identity — ITCM / DTCM

GBATEK (`dsmemorycontrolcacheandtcm.md`):
- ITCM 32K @ `0x00000000`, fixed — but firmware sizes it to 32MB, producing
  **ITCM mirrors at `0x00000000..0x01FFFFFF`**; "That trick allows to move
  ITCM anywhere within the lower 32MB of memory."
- DTCM 16K, **base moveable**, default `0x027C0000`.
- (`dsmemorymaps.md`): "The IRQ handler redirects to [DTCM+3FFCh]."

**Block0 → 0x01ff8000 = ITCM mirror window** (lower 32MB). Corroboration:
block0 contains **280 u32 self-references** inside `[0x01ff8000,0x01fffee0)`
(e.g. file 0x11b030 holds `0x01ff81b4`), and its +0x15c is an interrupt
dispatcher (see §5) — i.e. code that executes from there. 28,384 B < 32KB ITCM.

**Block1 → 0x027e0000 = the game's DTCM** (moved from GBATEK default
0x027C0000). Corroboration:
- Startup zeroes exactly `0x4000` (16KB = DTCM size) at 0x027e0000 and places
  SP inside it (§5).
- Startup writes the IRQ-handler pointer `0x01ff815c` to `0x027e3ffc` =
  `0x027e0000 + 0x3FFC` — exactly the GBATEK `[DTCM+3FFCh]` redirect slot.
- Block1 contains **21 self-references** inside `[0x027e0000,0x027e4000)`
  (e.g. file 0x121dd0 holds `0x027e04b8`) plus 84 main-RAM pointers.

The CP15 setup function at `0x02000a78` also writes 0x027e0000-based values to
coprocessor registers (e.g. `0x027e0000|0xa` → CP15 c9,c1,#0; `0x027e0021` /
`0x027e001b` → c6). **HYPOTHESIS**: one of these reconfigures the DTCM base /
PU region to 0x027e0000; the exact register is unverified.

## 5. Startup cross-references (file 0x800..0x914)

From `disasm_entry.py` (entry 0x02000800):
- IRQ-mode SP = `0x027e0000 + 0x3fc0` = 0x027e3fc0; SVC-mode SP = 0x027e3f7c.
- `memset32(0x027e0000, 0, 0x4000)` — clear the 16KB DTCM region.
- `bl 0x2000950` with r0 = ModuleParams[5] (`compressed_static_end` = 0) →
  decompressor no-ops; **independently re-confirms arm9.bin is not compressed**.
- `bl 0x20009fc` — the autoload processor (§2).
- BSS zero loop `0x0211ae80..0x022c9d80` (ModuleParams[3]..[4]): zeroes the
  binary tail (now-redundant autoload source + list) and BSS beyond the image.
- `*0x027fff9c = 0` — **unexplained** (see open items).
- `*0x027e3ffc = 0x01ff815c` — installs the IRQ dispatcher (below).
- Tail: `bx 0x02000c3c` (handoff to game main).

IRQ dispatcher at runtime `0x01ff815c` (file `0x11afdc`, inside block0):
pushes LR, reads flag/mask regs near `0x04000208`/`0x04000210`/`0x04000214`,
early-outs if clear, else `clz` bit-scans the pending flags, writes the
cleared bit back to `0x04000214`, and tail-calls a jump-table entry. (Register
identities not named here — separate task.)

## 6. ModuleParams confirmation

Words at arm9.bin 0xb64..0xb88 byte-match STATE.md's table (9 u32 + magic
`21 06 c0 de de c0 06 21`). Labels remain the user-supplied NitroSDK-order
HYPOTHESIS; the **values** are ground truth and are now cross-used by the
startup/processor code exactly as labeled (list start/end, source cursor,
BSS range, compressed_static_end=0).

## 7. Corrections to prior STATE.md notes

- "ARM9 spans 0x4000..0x1271b8" is wrong: 0x4000 + 0x122db8 = **0x126db8**.
  The OVT @ ROM 0x126e00 therefore lies **just past** arm9.bin's end (in the
  gap 0x126db8..0x127000), not "within the tail of the ARM9 binary region".
- The autoload "address fields do not map to file offsets via addr - load"
  note is resolved: they are **runtime destination addresses** (ITCM mirror /
  DTCM), unrelated to file offsets; source position comes from the sequential
  cursor (ModuleParams[2]).

## 8. Open items (not C1)

- `*0x027fff9c = 0` at startup — purpose unknown.
- Which CP15 register moves the DTCM base to 0x027e0000 (HYPOTHESIS: c9/c6).
- Block1 pointer-table semantics (points into main RAM 0x020cxxxx and itself)
  — for a later data task.
- Block1 tail 0x20 bytes are `0x3f` ('?') — unexplained.
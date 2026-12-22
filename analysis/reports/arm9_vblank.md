# ARM9 VBlank Handler — Task H3 Findings

**Date**: 2026-12-23
**Source**: `extracted/arm9.bin` (faithful copy of ROM 0x4000..0x126db8; load 0x02000000)
**Method**: capstone disassembly of raw bytes (ground truth per .rules); GBATEK
`dsinterrupts.md` / `dsiomaps.md` for register identities. Scripts:
`tools/disasm_entry.py` (region dumps), `tools/scan_irq_enable2.py` (IE/IF
helper call scan). Read-only.

## Summary

**The VBlank IRQ handler is `0x020c04d0`, and it is a no-op (`bx lr`,
word `0xe12fff1e`).** The game installs an IRQ dispatcher that routes the
VBlank bit to this stub, so VBlank interrupts are acknowledged and discarded —
the game does no VBlank-driven work in IRQ context. This is consistent with
Task H2's finding that the main loop is a free-running game tick, not
VBlank-synchronized.

The game *does* enable the VBlank (+HBlank) interrupt-enable bits in its init
(IE |= 0x3 at `0x0201246c`), but since the dispatched handler is a no-op the
effect is nil. Real per-frame/per-event work is done by the free-running loop
(H2) and by **timer / DMA / keypad / IPC / game-card** IRQs, which have
distinct (non-no-op) handlers.

## 1. IRQ entry point and dispatcher (VERIFIED)

- Startup writes `0x01ff815c` to `0x027e3ffc` = `0x027e0000 + 0x3FFC` = the
  GBATEK **DTCM+3FFCh "NDS9 IRQ Handler"** redirect slot (C1 §5;
  `dsiomaps.md` L126). On a CPU IRQ the vector jumps there.
- Dispatcher at runtime `0x01ff815c` (autoload block0, file `0x11afdc`):

```
stmdb sp!, {lr}
mov  ip, #0x4000000
add  ip, ip, #0x210          ; ip = 0x04000210
ldr  r1, [ip, #-8]           ; r1 = [0x04000208] = IME
cmp  r1, #0
ldmeq sp!, {pc}              ; IME==0 -> return
ldm  ip, {r1, r2}            ; r1 = [0x04000210] = IE, r2 = [0x04000214] = IF
ands r1, r1, r2              ; pending = IE & IF
ldmeq sp!, {pc}              ; nothing pending -> return
mov  r3, #0x80000000
loop: clz  r0, r1            ; find highest set bit
      bics r1, r1, r3, lsr r0
      bne  loop              ; clear bits top-down until r1==0
lsr  r1, r3, r0              ; r1 = mask of LOWEST set bit
str  r1, [ip, #4]            ; IF = mask  (acknowledge that one bit)
rsbs r0, r0, #0x1f           ; r0 = bit index (0x1f - clz)
ldr  r1, =0x027e0000         ; jump table base (DTCM)
ldr  r0, [r1, r0, lsl #2]    ; handler = table[bit]
ldr  lr, =0x01ff81b4         ; post-handler epilogue
bx   r0                      ; tail-call handler
```

Register identities (GBATEK `dsinterrupts.md`, VERIFIED against the code):
- `0x04000208` = **IME** (Interrupt Master Enable)
- `0x04000210` = **IE** (32-bit Interrupt Enable)
- `0x04000214` = **IF** (32-bit Interrupt Request Flags; writing 1 acks/clears)
- IE/IF bit 0 = **LCD V-Blank**, bit 1 = H-Blank, bit 2 = V-Counter Match,
  bits 3-6 = Timer 0-3, bits 8-11 = DMA 0-3, bit 12 = Keypad,
  bit 18 = IPC Recv, bit 19 = Game Card transfer, bit 21 = Geometry FIFO.

Dispatch policy: **lowest-numbered** pending+enabled bit wins; only that bit is
acked; the handler is tail-called. (Traced by hand: for IE&IF = 0x9, bit 0 is
acked and table[0] is called; bit 3 stays pending and re-fires later.)

## 2. IRQ jump table at DTCM `0x027e0000` (VERIFIED)

The table base `0x027e0000` is the destination of autoload **block1**, whose
source is file `0x121d60`. So `table[bit]` = u32 at file `0x121d60 + 4*bit`.
Dumped bytes (first entries):

| bit | IRQ source | handler | note |
|-----|-----------|---------|------|
| 0 | LCD V-Blank | **0x020c04d0** | **no-op (`bx lr`)** |
| 1 | LCD H-Blank | 0x020c04d0 | no-op |
| 2 | V-Counter Match | 0x020c04d0 | no-op |
| 3 | Timer 0 | 0x020c03e4 | thunk -> 0x020c0434 (idx 4) |
| 4 | Timer 1 | 0x020c03d4 | thunk -> 0x020c0434 (idx 5) |
| 5 | Timer 2 | 0x020c03c4 | thunk -> 0x020c0434 (idx 6) |
| 6 | Timer 3 | 0x020c03b4 | thunk -> 0x020c0434 (idx 7) |
| 7 | SIO/RTC | 0x020c04d0 | no-op |
| 8 | DMA 0 | 0x020c0424 | thunk -> 0x020c0434 (idx 0) |
| 9 | DMA 1 | 0x020c0414 | thunk -> 0x020c0434 (idx 1) |
| 10 | DMA 2 | 0x020c0404 | thunk -> 0x020c0434 (idx 2) |
| 11 | DMA 3 | 0x020c03f4 | thunk -> 0x020c0434 (idx 3) |
| 12 | Keypad | 0x020c04d0 | no-op |
| 13-21 | (slot/IPC/etc.) | 0x020c04d0 | no-op |
| 22+ | not NDS9 IRQs | 0x0 / data | table ends ~bit 21; rest is block1 data |

The timer/DMA thunks each `mov r0, #idx; bx 0x020c0434`. The common dispatcher
`0x020c0434` indexes callback arrays at `0x022c7798` (fn ptr, stride 12),
`0x022c77a0` (arg), `0x022c779c` (post-fn), reads a u16 type at `0x02115678`,
calls the callback, re-arms via the DTCM+3FF8 "IRQ check bits" word
(`0x027e3ff8`), and optionally disables the IE bit via `0x020c053c`.

## 3. VBlank handler = `0x020c04d0` (no-op) — VERIFIED

- `table[0]` = u32 at file `0x121d60` = `0x020c04d0` (bytes `d0 04 0c 02`).
- Word at file `0xc04d0` = `0xe12fff1e` = **`bx lr`** — returns immediately,
  doing nothing. Same stub is the default for bits 1, 2, 7, 12-21.
- Therefore a VBlank IRQ (IF bit 0 set, IE bit 0 set, IME set) is: dispatched
  to `0x020c04d0`, which acks nothing extra and returns; the dispatcher already
  acked IF bit 0 before the call. Net effect: **VBlank IRQ is consumed and
  discarded.**

## 4. Is VBlank even enabled? (VERIFIED enable; execution path not traced)

`tools/scan_irq_enable2.py` finds 33 direct BL calls into the four IE/IF
helpers (`0x020c0508` ack, `0x020c053c` disable, `0x020c0584` enable,
`0x020c05bc` set). Recovered r0 masks include:

- **`0x3` -> enable_IE @ `0x0201246c`** (IE bits 0+1 = VBlank + HBlank), inside
  an init function at `0x020123dc` (push{r4,lr}; a long init chain). So the
  game *does* set IE VBlank+HBlank.
- `0x4` (V-Counter Match) enable @ `0x020c3b68`; `0x8` (Timer0) @ `0x020c33bc`;
  `0x10` (Timer1) @ `0x020c38d0`; `0x1000` (Keypad); `0x40000` (IPC Recv);
  `0x80000` (Game Card); `0x200000` (Geometry FIFO); `0x3fffff` (bits 0-21)
  disable @ `0x020c7614`.

So VBlank/HBlank IRQs are enabled but routed to a no-op. (Whether the
`0x020123dc` init path definitely executes at runtime is not traced here —
HYPOTHESIS, low impact on the conclusion.)

## 5. Post-handler epilogue (follow-up, not H3)

The dispatcher sets `lr = 0x01ff81b4` before `bx r0`, so after any handler
returns, control goes to `0x01ff81b4` (file `0x11b034`). That code walks a
DTCM linked list at `0x027e1040` (setting `+0x64=1`, clearing `+0x78/+0x7c`,
moving `+0x80`), then tests BSS halfword `0x022c7814` and, if non-zero,
switches to SVC mode and runs a context save/restore via `0x020b6148` /
`0x020b6188`. This is a shared IRQ epilogue (possibly deferred-work / task
reschedule) — a separate follow-up, not the VBlank handler itself.

## 6. Conclusion / answer to H3

- **VBlank handler address: `0x020c04d0`** (IRQ dispatch table slot for IF/IE
  bit 0). It is a **no-op (`bx lr`)**.
- The game has **no substantive VBlank-driven IRQ work**; VBlank IRQs are
  enabled but acknowledged-and-discarded. Frame pacing comes from the
  free-running main loop (H2, `0x02001368`) and from timer/DMA/other IRQs with
  real handlers (`0x020c0434` common dispatcher).

## 7. Verification log

- Dispatcher body 0x01ff815c disassembled from raw bytes; IME/IE/IF read at
  0x04000208/210/214 matches GBATEK `dsinterrupts.md`. 2026-12-23.
- Jump table dumped from block1 source (file 0x121d60..); table[0..2] bytes
  `d0040c02` = 0x020c04d0. 2026-12-23.
- 0x020c04d0 word = 0xe12fff1e = `bx lr` (capstone). 2026-12-23.
- IE/IF helper call scan: 33 direct BLs; masks recovered (scan_irq_enable2.py).
  2026-12-23.
# ARM9 Entry Point Disassembly — Task H1

**Date**: 2026-12-22
**Source**: `extracted/arm9.bin` (faithful copy of ROM 0x4000..0x126db8; load 0x02000000)
**Entry**: 0x02000800 (ROM header field @ 0x24 = 0x02000800, verified 2026-12-22)
**Script**: `tools/disasm_entry.py` (capstone 5.x, ARM mode LE); literal-pool values re-verified against raw bytes
**Scope**: 0x02000800..0x02000914 (78 instructions, BX LR / BX r1 handoff)

## Summary

The ARM9 entry is a classic NitroSDK-style boot stub: it waits for the
cartridge bus to be ready, disables interrupts/cache/MMU, switches CPU modes
to set up IRQ/FIQ/SVC/ABT/UND stacks in DTCM, zeroes BSS and VRAM, installs
the IRQ handler into DTCM+0x3FFC, copies ModuleParams-autoloaded blocks
(Task C1), then calls three init helpers and **tail-jumps to the real
startup function at 0x02000c3c** (which itself calls into SDK init).

## 1. Instruction-by-instruction (key phases)

### Phase 1 — cartridge wait (0x02000800..0x02000810)

```
0x02000800: mov  ip, #0x4000000      ; IME base
0x02000804: str  ip, [ip, #0x208]    ; IME_REG @ 0x04000208 = 0x4000000 (write latch?)
0x02000808: ldrh r0, [ip, #6]        ; read @ 0x04000206 (cartridge/slot status)
0x0200080c: cmp  r0, #0
0x02000810: bne  #0x2000808          ; spin until nonzero
```

HYPOTHESIS: 0x04000206 is the cartridge ROM/Slot-1 status byte; the spin
waits for the cart to answer. The `str` to 0x04000208 is HYPOTHESIS: IME
interrupt-master-enable write (GBATEK: 0x04000208 = IME, 0x10000000+ latch).
Unverified register identities — separate task.

### Phase 2 — helper call + mode switch (0x02000814..0x0200081c)

```
0x02000814: bl   #0x2000a78          ; CPU/cache/init helper (see §3)
0x02000818: mov  r0, #0x13           ; IRQ mode (0x13)
0x0200081c: msr  cpsr_c, r0
```

### Phase 3 — IRQ stack setup (0x02000820..0x02000828)

```
0x02000820: ldr  r0, [pc, #0xf0]     ; pool[0x02000918] = 0x027e0000 (DTCM base, Task C1)
0x02000824: add  r0, r0, #0x3fc0     ; 0x027e3fc0
0x02000828: mov  sp, r0             ; IRQ-mode SP = 0x027e3fc0
```

### Phase 4 — SVC stack setup (0x0200082c..0x02000848)

```
0x0200082c: mov  r0, #0x12           ; SVC mode
0x02000830: msr  cpsr_c, r0
0x02000834: ldr  r0, [pc, #0xdc]     ; 0x027e0000
0x02000838: add  r0, r0, #0x3fc0     ; 0x027e3fc0
0x0200083c: sub  r0, r0, #0x40       ; 0x027e3f80
0x02000840: sub  sp, r0, #4          ; SVC SP = 0x027e3f7c
0x02000844: tst  sp, #4              ; 8-byte alignment check
0x02000848: subeq sp, sp, #4
```

Matches Task C1 note: "SVC-mode SP = 0x027e3f7c".

### Phase 5 — ABT/UND stack setup (0x0200084c..0x0200085c)

```
0x0200084c: ldr  r1, [pc, #0xc8]     ; pool[0x0200091c] = 0x00000400
0x02000850: sub  r1, r0, r1          ; r1 = SVC SP base - 0x400
0x02000854: mov  r0, #0x1f           ; ABT mode? (0x1f = ABT per ARM; 0x1b=UND)
0x02000858: msr  cpsr_fsxc, r0       ; set mode flags (F|S|X|C bits from r0)
0x0200085c: sub  sp, r1, #4
```

HYPOTHESIS: 0x1f selects ABT mode; the 0x400-byte gap between SVC stack and
ABT/UND stack is the reserved exception-stack region. Mode-bit encoding
unverified.

### Phase 6 — zero DTCM + VRAM + PA (0x02000860..0x0200088c)

```
0x02000860: mov  r0, #0              ; fill value 0
0x02000864: ldr  r1, [pc, #0xac]     ; 0x027e0000 (DTCM)
0x02000868: mov  r2, #0x4000         ; 16KB
0x0200086c: bl   #0x200093c          ; memset(r1=0, 0x027e0000, 0x4000)
0x02000870: mov  r0, #0
0x02000874: ldr  r1, [pc, #0xa4]     ; 0x05000000 (VRAM main)
0x02000878: mov  r2, #0x400          ; 1KB
0x0200087c: bl   #0x200093c          ; memset VRAM
0x02000880: mov  r0, #0x200
0x02000884: ldr  r1, [pc, #0x98]     ; 0x07000000 (PAram)
0x02000888: mov  r2, #0x400
0x0200088c: bl   #0x200093c          ; memset PA
```

`0x200093c` is a 4-instruction word-store memset loop (verified: `add ip,r1,r2;
cmp; stmlt r1!,{r0}; blt`). Note: only 0x400 bytes of VRAM/PA are zeroed here,
not the full 640KB/4KB — HYPOTHESIS: later init zeroes the rest, or these are
partial pre-clears. Unverified.

### Phase 7 — ModuleParams + autoload (0x02000890..0x0200089c)

```
0x02000890: ldr  r1, [pc, #0x90]     ; pool[0x02000928] = 0x02000b64 (ModuleParams)
0x02000894: ldr  r0, [r1, #0x14]     ; ModuleParams[5] = compressed_static_end = 0
0x02000898: bl   #0x2000950          ; decompress/static-init helper (see §3)
0x0200089c: bl   #0x20009fc          ; autoload processor (Task C1, runtime 0x020009fc)
```

`0x2000950` (FUN_02000950 in arm9_functions.csv, 172 B): reads a u32 from r0,
branches if zero; otherwise loads a range and does a byte-copy loop with
`ldrb/strb` and a `tst r5,#0x80` high-bit test — HYPOTHESIS: this is the
LZ-style/static-section decompressor or copy routine (arm9 is NOT compressed
per ModuleParams word 5 = 0, so it likely no-ops here). Unverified.

### Phase 8 — BSS zero + cache maintenance (0x020008a0..0x020008d8)

```
0x020008a0: ldr  r0, [pc, #0x80]     ; 0x02000b64 (ModuleParams)
0x020008a4: ldr  r1, [r0, #0xc]      ; static_bss_start = 0x0211ae80
0x020008a8: ldr  r2, [r0, #0x10]     ; static_bss_end   = 0x022c9d80
0x020008ac: mov  r3, r1
0x020008b0: mov  r0, #0
0x020008b4: cmp  r1, r2
0x020008b8: strlo r0, [r1], #4       ; zero loop
0x020008bc: blo  #0x20008b4
0x020008c0: bic  r1, r3, #0x1f       ; align down
0x020008c4: mcr  p15,#0,r0,c7,c10,#4 ; DRAIN (drain write buffer)
0x020008c8: mcr  p15,#0,r1,c7,c5,#1  ; I-cache invalidate range
0x020008cc: mcr  p15,#0,r1,c7,c14,#1 ; D-cache clean range
0x020008d0: add  r1, r1, #0x20
0x020008d4: cmp  r1, r2
0x020008d8: blt  #0x20008c4
```

Zeroes ModuleParams[3..4] (static BSS) then flushes/invalidates caches over
that range. Consistent with Task C1 (autoload source consumed from 0x0211ae80).

### Phase 9 — IRQ handler install (0x020008dc..0x020008f4)

```
0x020008dc: ldr  r1, [pc, #0x48]     ; pool[0x0200092c] = 0x027fff9c
0x020008e0: str  r0, [r1]            ; r0 = 0 (clears slot? or writes 0)
0x020008e4: ldr  r1, [pc, #0x2c]     ; 0x027e0000 (DTCM)
0x020008e8: add  r1, r1, #0x3fc0     ; 0x027e3fc0
0x020008ec: add  r1, r1, #0x3c       ; 0x027e3ffc = DTCM+0x3FFC (IRQ vector slot)
0x020008f0: ldr  r0, [pc, #0x38]     ; pool[0x02000930] = 0x01ff815c (IRQ dispatcher)
0x020008f4: str  r0, [r1]            ; install IRQ handler @ DTCM+0x3FFC
```

Matches Task C1: "IRQ handler 0x01ff815c (in block0) installed at DTCM+0x3FFC".
The `str r0,[0x027fff9c]` with r0=0 is HYPOTHESIS: clears a boot flag or
VIC slot near the top of the 0x027f0000 region. Unverified.

### Phase 10 — three init calls + tail jump (0x020008f8..0x02000914)

```
0x020008f8: bl   #0x200f5b4          ; -> "bx lr" (empty/stub? see §3)
0x020008fc: bl   #0x20123d0          ; -> ldr ip,[pc]; bx ip (thunk to real init)
0x02000900: bl   #0x2010ea0          ; -> C++ static-init loop over table @ 0x02107db4
0x02000904: ldr  r1, [pc, #0x28]     ; pool[0x02000934] = 0x02000c3c (real startup)
0x02000908: ldr  lr, [pc, #0x28]     ; pool[0x02000938] = 0xffff0000
0x0200090c: tst  sp, #4
0x02000910: subne sp, sp, #4         ; keep SP 8-aligned for the callee
0x02000914: bx   r1                  ; TAIL JUMP to 0x02000c3c (lr = 0xffff0000)
```

## 2. Literal pool (0x02000918..0x02000938)

| Pool addr | Value | Meaning |
|-----------|-------|---------|
| 0x02000918 | 0x027e0000 | DTCM base (Task C1) |
| 0x0200091c | 0x00000400 | exception-stack gap size |
| 0x02000920 | 0x05000000 | VRAM main |
| 0x02000924 | 0x07000000 | PAram |
| 0x02000928 | 0x02000b64 | ModuleParams |
| 0x0200092c | 0x027fff9c | HYPOTHESIS: boot-flag/VIC slot |
| 0x02000930 | 0x01ff815c | IRQ dispatcher (Task C1) |
| 0x02000934 | 0x02000c3c | real startup function |
| 0x02000938 | 0xffff0000 | LR sentinel for startup |

All pool values re-read from raw `extracted/arm9.bin` bytes 2026-12-22
(ground truth), not from Ghidra.

## 3. Called helpers (cross-checked vs `analysis/reports/arm9_functions.csv`)

| Target | Ghidra function? | What it is (from disasm) |
|--------|------------------|--------------------------|
| 0x02000a78 | no | CPU init: reads SCTLR (c1), clears bits 0x000f9005, writes back; invalidates I/D caches + write buffer; writes 0x04000033 / 0x0200002d to c6 (HYPOTHESIS: cache/TCM region ops). Not named by Ghidra. |
| 0x0200093c | no | 4-insn word memset loop (r0=val, r1=dst, r2=len). |
| 0x02000950 | **FUN_02000950** (172 B) | range copy/decompress helper; no-ops when r0==0. HYPOTHESIS: static-section decompressor (arm9 uncompressed → no-op here). |
| 0x020009fc | no | autoload processor (Task C1, `analysis/reports/autoload_table.md`). |
| 0x0200f5b4 | no | `bx lr` — empty stub / thunk placeholder. |
| 0x020123d0 | no | `ldr ip,[pc]; bx ip` — thunk; real target in its literal pool (follow-up task). |
| 0x02010ea0 | no | C++ static-init loop: iterates u32 table @ 0x02107db4 (referenced only from 0x02010ecc), calls each nonzero entry via `blx r0`. Matches Itanium `__cxa_atexit`-style ctor table (Task G2). |
| 0x02000c3c | no | **real startup** (tail-jump target): `push {r4,lr}; sub sp,#8; bl 0x20861c0; ...` — calls SDK init chain (0x2013cf8 = HYPOTHESIS OS_Init-like). Follow-up: H2 (main loop) likely reachable from here. |

## 4. Notes / follow-ups

- Entry 0x02000800 is **not** a Ghidra function start in `arm9_functions.csv`
  (auto-analysis did not create one for the boot stub); the region is covered
  by this manual disassembly. FUN_02000950 and FUN_02000b60 (4 B) are the only
  Ghidra functions overlapping/near the stub.
- The boot stub ends in a **tail jump** (`bx r1`, LR=0xffff0000) to 0x02000c3c;
  the "real" C startup lives there. H2 (main loop) should start from 0x02000c3c.
- Register identities for 0x04000206/0x04000208 and the 0x027fff9c write are
  HYPOTHESIS — mark unverified; a dedicated IO-register task should confirm.
- No Ghidra decompile was run for this task (capstone disassembly of raw bytes
  is ground truth per .rules; Ghidra functions absent at these addresses).

## 5. Verification

- Entry word at arm9.bin 0x800 = 0xe3a0c301 (`mov ip, #0x4000000`) — matches
  ROM header entry 0x02000800 (field @ 0x24). Verified 2026-12-22.
- All 9 literal-pool values re-read from raw bytes (script above), match the
  disassembly annotations.
- BL targets cross-checked against `arm9_functions.csv` (D6): only 0x02000950
  is a named Ghidra function; the rest are manual-disassembly only.
- Stack/IRQ facts consistent with Task C1 (`analysis/reports/autoload_table.md`):
  DTCM base 0x027e0000, IRQ slot 0x027e3ffc, dispatcher 0x01ff815c.
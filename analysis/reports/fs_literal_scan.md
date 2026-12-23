# Cart-space literal scan + FS function disasm (Task I6a cont 4)

> **SUPERSEDED (2026-12-24)**: This scan looked for `0x08xxxxxx` cart-space
> literals in the wrong address space. RF1's bootloader copies the card header
> to DTCM at `0x027ffe00`; the game references DTCM, not cart addresses.
> Ground truth: `analysis/reports/fs_function_map.md`. Kept for history only.

## 1. 4-byte LE words in cart space (0x08000000..0x08FFFFFF)

- `0x2000038` = `0x8ffeb42` (data region)
- `0x2000544` = `0x8b1940d` (data region)
- `0x20005a8` = `0x87a6958` (data region)
- `0x2000b40` = `0x8000035` (data region)
- `0x2001b90` = `0x8bd8010` in `FUN_02001b48`
- `0x200206c` = `0x8bd8030` in `FUN_02002038`
- `0x200232c` = `0x8bd4ff0` in `FUN_02002234`
- `0x2002918` = `0x8bd4ff0` in `FUN_02002234`
- `0x200299c` = `0x8bd4ff0` in `FUN_02002234`
- `0x20029d8` = `0x8bd4ff0` in `FUN_02002234`
- `0x2002a18` = `0x8bd4ff0` in `FUN_02002234`
- `0x2002a60` = `0x8bd4ff0` in `FUN_02002234`
- `0x2003594` = `0x8bd4ff0` in `FUN_0200322c`
- `0x20041d4` = `0x8bd8ff0` (data region)
- `0x2004ec4` = `0x8bd8ff0` in `FUN_020043d4`
- `0x200552c` = `0x8bd8010` (data region)
- `0x2005538` = `0x8bd8010` (data region)
- `0x2005580` = `0x8bd8010` (data region)
- `0x2005640` = `0x8bd8010` in `FUN_02005608`
- `0x2005668` = `0x8bd8010` in `FUN_02005608`
- `0x20056e4` = `0x8bd8010` in `FUN_02005608`
- `0x2005758` = `0x8bd8000` in `FUN_02005744`
- `0x200577c` = `0x8bd8000` in `FUN_02005744`
- `0x20057d8` = `0x8bd8010` in `FUN_020057a8`
- `0x20057f4` = `0x8bd8010` in `FUN_020057a8`
- `0x200584c` = `0x8bd8010` in `FUN_020057a8`
- `0x20069f4` = `0x8bd8ff0` in `FUN_02005988`
- `0x20078e8` = `0x8bd4ff0` (data region)
- `0x2007eb0` = `0x8bd4ff0` (data region)
- `0x2007f38` = `0x8bd4ff0` (data region)
- `0x2007f78` = `0x8bd4ff0` (data region)
- `0x2007fbc` = `0x8bd4ff0` (data region)
- `0x2008004` = `0x8bd4ff0` (data region)
- `0x2009224` = `0x8bd4ff0` in `FUN_020091f0`
- `0x200a618` = `0x8bd4070` in `FUN_0200a530`
- `0x200b2ac` = `0x8bd80f0` in `FUN_0200b270`
- `0x200b560` = `0x8bd8030` in `FUN_0200b524`
- `0x200b9c4` = `0x8bd8030` in `FUN_0200b708`
- `0x200badc` = `0x8bd8000` in `FUN_0200ba8c`
- `0x200bb2c` = `0x8bd8000` in `FUN_0200ba8c`
- `0x200bcbc` = `0x8bd8ff0` in `FUN_0200bb40`
- `0x200c2f4` = `0x8bd8810` in `FUN_0200c29c`
- `0x200c838` = `0x8bd4010` in `FUN_0200c738`
- `0x200c848` = `0x8bd4010` in `FUN_0200c738`
- `0x200c99c` = `0x8bd4010` in `FUN_0200c738`
- `0x200c9a8` = `0x8bd4010` in `FUN_0200c738`
- `0x200c9b8` = `0x8bd4010` in `FUN_0200c738`
- `0x200cd30` = `0x8bd40f0` in `FUN_0200cc5c`
- `0x200cd3c` = `0x8bd40f0` in `FUN_0200cc5c`
- `0x200cd4c` = `0x8bd40f0` in `FUN_0200cc5c`
- `0x200cefc` = `0x8bd40f0` in `FUN_0200cc5c`
- `0x200cf08` = `0x8bd40f0` in `FUN_0200cc5c`
- `0x200cf18` = `0x8bd40f0` in `FUN_0200cc5c`
- `0x200d0c4` = `0x8bd4070` in `FUN_0200cfc0`
- `0x200d11c` = `0x8bd4070` in `FUN_0200cfc0`
- `0x200d12c` = `0x8bd4070` in `FUN_0200cfc0`
- `0x200d24c` = `0x8bd4010` in `FUN_0200d164`
- `0x200d25c` = `0x8bd4010` in `FUN_0200d164`
- `0x200e3e4` = `0x8bd4000` in `FUN_0200e0dc`
- `0x200f358` = `0x8bd4070` in `FUN_0200f070`

Total cart-space word hits: 1544

## 2. FS-candidate function disassembly

### `0x2063108` = `FUN_02063108` (size 136)

```
  02063108:  stmdb sp!,{r4,r5,r6,lr}
  0206310c:  mov r6,r0
  02063110:  mov r12,#0x0
  02063114:  str r12,[r6,#0x8c]
  02063118:  str r12,[r6,#0x84]
  0206311c:  add r0,r6,#0x7c
  02063120:  mov r5,r2
  02063124:  mov r4,r3
  02063128:  str r12,[r6,#0x88]
  0206312c:  bl 0x020b94e8
  02063130:  cmp r0,#0x0
  02063134:  moveq r0,#0x0
  02063138:  ldmiaeq sp!,{r4,r5,r6,pc}
  0206313c:  add r0,r6,#0x34
  02063140:  bl 0x020b9714
  02063144:  add r1,r6,#0x7c
  02063148:  add r0,r6,#0x34
  0206314c:  ldmia r1,{r1,r2}
  02063150:  bl 0x020b9414
  02063154:  cmp r0,#0x0
  02063158:  moveq r0,#0x0
  0206315c:  ldmiaeq sp!,{r4,r5,r6,pc}
  02063160:  mov r3,#0x1
  02063164:  mov r0,r6
  02063168:  mov r1,r5
  0206316c:  mov r2,r4
  02063170:  str r3,[r6,#0x30]
  02063174:  bl 0x02063194
  02063178:  cmp r0,#0x0
  0206317c:  ldrne r1,[0x2063190]
  02063180:  moveq r0,#0x0
  02063184:  movne r0,#0x1
  02063188:  strne r6,[r1,#0x0]
  0206318c:  ldmia sp!,{r4,r5,r6,pc}
```

### `0x20b94e8` = `FUN_020b94e8` (size 68)

```
  020b94e8:  stmdb sp!,{r4,r5,lr}
  020b94ec:  sub sp,sp,#0x4c
  020b94f0:  mov r5,r0
  020b94f4:  add r0,sp,#0x0
  020b94f8:  mov r4,r1
  020b94fc:  bl 0x020b9714
  020b9500:  add r0,sp,#0x0
  020b9504:  mov r1,r4
  020b9508:  mov r2,r5
  020b950c:  mov r3,#0x0
  020b9510:  bl 0x020b95b4
  020b9514:  cmp r0,#0x0
  020b9518:  movne r0,#0x1
  020b951c:  moveq r0,#0x0
  020b9520:  add sp,sp,#0x4c
  020b9524:  ldmia sp!,{r4,r5,lr}
  020b9528:  bx lr
```

### `0x20b9714` = `FUN_020b9714` (size 48)

```
  020b9714:  mov r3,#0x0
  020b9718:  str r3,[r0,#0x0]
  020b971c:  ldr r2,[r0,#0x0]
  020b9720:  mov r1,#0xe
  020b9724:  str r2,[r0,#0x4]
  020b9728:  str r3,[r0,#0x1c]
  020b972c:  ldr r2,[r0,#0x1c]
  020b9730:  str r2,[r0,#0x18]
  020b9734:  str r3,[r0,#0x8]
  020b9738:  str r1,[r0,#0x10]
  020b973c:  str r3,[r0,#0xc]
  020b9740:  bx lr
```

### `0x2064530` = `FUN_02064530` (size 156)

```
  02064530:  stmdb sp!,{r4,r5,r6,r7,r8,lr}
  02064534:  mov r4,r0
  02064538:  bl 0x02063444
  0206453c:  mov r6,#0x0
  02064540:  mov r5,r6
  02064544:  mov r0,r6
  02064548:  bl 0x02063648
  0206454c:  movs r7,r0
  02064550:  beq 0x020645b8
  02064554:  ldrb r1,[r7,#0x0]
  02064558:  mov r0,r6
  0206455c:  bl 0x02062004
  02064560:  ldrh r1,[r7,#0x2]
  02064564:  mov r0,r6
  02064568:  bl 0x02062024
  0206456c:  ldr r0,[r7,#0x4]
  02064570:  cmp r0,#0x0
  02064574:  cmpne r4,#0x0
  02064578:  beq 0x020645b8
  0206457c:  ldrb r0,[r7,#0x0]
  02064580:  mov r8,r5
  02064584:  cmp r0,#0x0
  02064588:  ble 0x020645b8
  0206458c:  ldr r2,[r7,#0x4]
  02064590:  mov r0,r6
  02064594:  mov r1,r4
  02064598:  bl 0x0206203c
  0206459c:  cmp r0,#0x0
  020645a0:  moveq r0,#0x0
  020645a4:  ldmiaeq sp!,{r4,r5,r6,r7,r8,pc}
  020645a8:  ldrb r0,[r7,#0x0]
  020645ac:  add r8,r8,#0x1
  020645b0:  cmp r8,r0
  020645b4:  blt 0x0206458c
  020645b8:  add r6,r6,#0x1
  020645bc:  cmp r6,#0x20
  020645c0:  blt 0x02064544
  020645c4:  mov r0,#0x1
  020645c8:  ldmia sp!,{r4,r5,r6,r7,r8,pc}
```

### `0x2063648` = `FUN_02063648` (size 96)

```
  02063648:  ldr r1,[0x20636a8]
  0206364c:  ldr r3,[r1,#0x0]
  02063650:  ldr r2,[r3,#0x8c]
  02063654:  ldr r1,[r2,#0x18]
  02063658:  cmp r1,#0x0
  0206365c:  moveq r2,#0x0
  02063660:  addne r2,r2,r1
  02063664:  cmp r2,#0x0
  02063668:  moveq r0,#0x0
  0206366c:  bxeq lr
  02063670:  cmp r0,#0x0
  02063674:  movlt r0,#0x0
  02063678:  bxlt lr
  0206367c:  ldr r1,[r2,#0x0]
  02063680:  cmp r0,r1
  02063684:  movcs r0,#0x0
  02063688:  bxcs lr
  0206368c:  add r0,r2,r0, lsl #0x2
  02063690:  ldr r1,[r0,#0x4]
  02063694:  ldr r0,[r3,#0x8c]
  02063698:  cmp r1,#0x0
  0206369c:  moveq r0,#0x0
  020636a0:  addne r0,r0,r1
  020636a4:  bx lr
```

## 3. Instructions with 'lsl #3' or 'lsl #2' (index scaling)

Count 'lsl #3': 0; 'lsl #2': 0

Functions containing 'lsl #3' (first 40): 0

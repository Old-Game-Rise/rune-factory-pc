# ARM9 key string cross-references

Generated 2026-12-22 by `analysis/scripts/string_xrefs_arm9.java`
(Task F3). Key strings selected from `analysis/reports/arm9_strings.txt`
(Task F1); each string's bytes re-verified against program memory before
use. Reference discovery: (a) scan of all 4-byte LE words equal to the
string address across all readable memory blocks (literal-pool entries and
data-table pointers), (b) Ghidra's recorded references to the address.

## `0x2000b87` — `![SDK+NINTENDO:BACKUP]`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x2000ba0` — `[SDK+Actimagine:VX]`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x20ce418` (no function — data region)
  - `0x20ce414` `ldmia sp!,{r4,r5,r6,r7,pc}`
  - `0x20ce410` `add sp,sp,#0x4`
  - `0x20ce40c` `bl 0x020cead4`
  - `0x20ce408` `mov r3,r4`
Ghidra references to string address: 1
- `0x20ce3e8` -> `PARAM`

## `0x2000bb4` — `[SDK+NINTENDO:DWC1.2.30000.060622.1851_DWC_1_2]`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x2000be4` — `[SDK+UBIQUITOUS:CPS]`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x2000bfc` — `[SDK+NINTENDO:WiFi1.0.30000.0603161109]`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x2000c24` — `[SDK+UBIQUITOUS:SSL]`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x20fea08` — `INFINITY`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x2006910` (no function — data region)
  - `0x200690c` `b 0x02006940`
  - `0x2006908` `add r1,r0,r2`
  - `0x2006904` `add r0,sp,#0x9f`
  - `0x2006900` `strne r0,[sp,#0x14]`
Ghidra references to string address: 1
- `0x2005a34` -> `READ`

## `0x20ffc68` — `/res/sound_data.sdat`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x202fc60` (no function — data region)
  - `0x202fc5c` `ldmia sp!,{r4,pc}`
  - `0x202fc58` `add sp,sp,#0x18`
  - `0x202fc54` `str r0,[r4,#0x38]`
  - `0x202fc50` `str r0,[r4,#0x5c]`
Ghidra references to string address: 1
- `0x202fb4c` -> `READ`

## `0x2107ee4` — `Assertion (%s) failed in "%s", function "%s", line %d`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x200167c` (no function — data region)
  - `0x2001678` `ldmia sp!,{r4,pc}`
  - `0x2001674` `add sp,sp,#0x8`
  - `0x2001670` `bl 0x02001588`
  - `0x200166c` `bl 0x020020a0`
Ghidra references to string address: 1
- `0x200165c` -> `PARAM`

## `0x2107f44` — `%m/%d/%y`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x2107f94` (no function — data region)
Ghidra references to string address: 1
- `0x2107f94` -> `DATA`

## `0x2107f5c` — `%I:%M:%S %p`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x2107f90` (no function — data region)
Ghidra references to string address: 1
- `0x2107f90` -> `DATA`

## `0x2107f68` — `%a %b %e %T %Y`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x2107f8c` (no function — data region)
Ghidra references to string address: 1
- `0x2107f8c` -> `DATA`

## `0x21082c8` — `St9exception`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x21082dc` (no function — data region)
Ghidra references to string address: 0

## `0x21083c0` — `exception`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x200bfd4` (no function — data region)
  - `0x200bfd0` `bx lr`
  - `0x200bfcc` `ldr r0,[0x200bfd4]`
  - `0x200bfc4` `bx lr`
Ghidra references to string address: 1
- `0x200bfcc` -> `DATA`

## `0x2108430` — `vector length error`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x200c690` (no function — data region)
  - `0x200c684` `ldmia sp!,{r4,r5,r11,pc}`
  - `0x200c680` `add sp,r11,#0x10`
Ghidra references to string address: 2
- `0x200c608` -> `PARAM`
- `0x200c660` -> `PARAM`

## `0x210eefc` — `vector.h`

Bytes verified. 4-byte LE pointer occurrences: **2**

- `0x206d398` (no function — data region)
- `0x2089990` (no function — data region)
Ghidra references to string address: 2
- `0x206d2f8` -> `PARAM`
- `0x2089900` -> `PARAM`

## `0x210ef34` — `vector.h`

Bytes verified. 4-byte LE pointer occurrences: **2**

- `0x206d38c` (no function — data region)
- `0x2089984` (no function — data region)
  - `0x208997c` `ldmia sp!,{r4,r5,r6,r7,r8,pc}`
  - `0x2089978` `str r5,[r4,#0xc]`
  - `0x2089974` `str r7,[r4,#0x4]`
Ghidra references to string address: 2
- `0x206d244` -> `PARAM`
- `0x2089844` -> `PARAM`

## `0x210ef6c` — `vector.h`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x206d380` (no function — data region)
  - `0x206d378` `ldmia sp!,{r4,r5,r6,r7,r8,r9,pc}`
  - `0x206d374` `add sp,sp,#0x4`
  - `0x206d370` `str r5,[r4,#0xc]`
Ghidra references to string address: 1
- `0x206d18c` -> `PARAM`

## `0x210fd58` — `Jul 10 2007`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x20763e8` (no function — data region)
Ghidra references to string address: 1
- `0x20763e8` -> `DATA`

## `0x210fd64` — `15:29:24`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x20763ec` (no function — data region)
Ghidra references to string address: 1
- `0x20763ec` -> `DATA`

## `0x210fd94` — `- SOUND TEST -`

Bytes verified. 4-byte LE pointer occurrences: **1**

- `0x2076740` (no function — data region)
Ghidra references to string address: 1
- `0x2076740` -> `DATA`

---

Total 4-byte pointer occurrences across all key strings: 18

## Notes / observations

- 5 of the 6 `[SDK+...]` module strings (`![SDK+NINTENDO:BACKUP]`,
  `[SDK+NINTENDO:DWC1.2...]`, `[SDK+UBIQUITOUS:CPS]`,
  `[SDK+NINTENDO:WiFi1.0...]`, `[SDK+UBIQUITOUS:SSL]`) have **no** 4-byte LE
  pointer anywhere in arm9.bin and no Ghidra references. HYPOTHESIS: they are
  referenced from overlay_0 code (not yet scanned for xrefs) or reached via a
  table of relative offsets / built into a module list at runtime. Follow-up:
  scan overlay_0 (0x022d0000) for the same pointers.
- `[SDK+Actimagine:VX]` has one pointer at 0x20ce418 (data region) plus a
  Ghidra PARAM reference at 0x20ce3e8 — likely a module-info table entry.
- `exception` (0x21083c0) is loaded by code at 0x200bfcc
  (`ldr r0,[0x200bfd4]`) — a direct code reference, not just a table pointer.
- `Jul 10 2007` / `15:29:24` are pointed to by adjacent words at
  0x20763e8/0x20763ec — consistent with a `__DATE__`/`__TIME__` struct;
  build stamp of the SDK/runtime library region (~0x2100000-0x2112000).
  Relevant to Phase G (SDK/compiler identification).
- Most pointer occurrences land in "data region" (no Ghidra function) — the
  pointer tables/literal pools were not covered by function creation; the
  preceding-instruction listing shows the surrounding code where present.

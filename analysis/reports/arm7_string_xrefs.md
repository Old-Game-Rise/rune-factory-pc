# ARM7 string cross-references

Generated 2026-12-22 by `analysis/scripts/string_xrefs_arm7.java`
(Task F4). Covers all 13 strings from `analysis/reports/arm7_strings.txt`
(Task F2); each string's bytes re-verified against program memory before
use. Reference discovery: (a) scan of all 4-byte LE words equal to the
string address across all readable memory blocks (literal-pool entries and
data-table pointers), (b) Ghidra's recorded references to the address.

## `0x238323d` (ASCII) — `PE <`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x238c748` (ASCII) — `UUUU3333`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x238cf54` (ASCII) — `AVPT`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 1
- `0x238cef4` -> `READ`

## `0x238d308` (ASCII) — `AVPT`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 1
- `0x238d258` -> `READ`

## `0x238ffbe` (ASCII) — `%+16<AGLQUZ^bfjmpsuxz{}~~`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x23900f5` (ASCII) — `&3?IT\dmt{`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x2397098` (ASCII) — `gfff`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x2397a56` (ASCII) — `/!80`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x23a0057` (ASCII) — `:%&@`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x23a8998` (ASCII) — `2.78.00`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x23a83fa` (UTF16LE) — `$0H'l`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x23a862a` (UTF16LE) — ` !&),-./034567e`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

## `0x23a8670` (UTF16LE) — `'M]^_'adf`

Bytes verified. 4-byte LE pointer occurrences: **0**

Ghidra references to string address: 0

---

Total 4-byte pointer occurrences across all strings: 0

## Notes / observations

- All 13 strings byte-verified. **Zero** 4-byte LE pointer occurrences for any
  string address anywhere in arm7.bin — independently cross-checked with a
  python regex scan of `extracted/arm7.bin` (none found), so the zero result
  is real, not a scan bug.
- The two `AVPT` strings (0x238cf54, 0x238d308) each have one Ghidra `READ`
  reference from nearby code (0x238cef4, 0x238d258) despite having no stored
  pointer. HYPOTHESIS: analyzer artifacts or PC-relative/computed access
  rather than a literal-pool pointer; revisit when disassembling ARM7 code
  (Phase G/H).
- Most entries are short code-byte noise (e.g. `PE <`, `gfff`, `:%&@`). The
  only clearly meaningful string is `2.78.00` at 0x23a8998 (near the end of
  the ram block) — HYPOTHESIS: firmware/SDK version string; relevant to
  Phase G. The three UTF16LE runs near the block end (0x23a83fa-0x23a8670)
  look like data-table fragments, not text.
- Implication: ARM7 code does not reference these strings via absolute
  pointers; any string use would be via offsets or absent — consistent with
  ARM7 being firmware/glue code (see STATE.md Task E facts).

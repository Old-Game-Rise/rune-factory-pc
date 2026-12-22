# Compiler notes (Task G2 context)

Condensed notes for the RF1 ARM9 compiler-identification question (Task G2).
Items marked **UNVERIFIED EXTERNAL CLAIM** come from community/external sources
and have NOT been checked against the ROM or a reference binary; treat as leads,
not facts. Local-check evidence (from vendored reference decomp projects) is
separate and cited by file path + line.

## External claims (UNVERIFIED — for lookup)

- **UNVERIFIED EXTERNAL CLAIM**: A community reference claims PowerPoint-era MWCC
  (GameCube/Wii) uses a non-Itanium RTTI layout (`{name, baseList}`). Applicability
  to `mwccarm` (ARM) is unknown. *Lookup target: MWCC GameCube/Wii RTTI/typeinfo
  layout docs; whether it differs from the ARM `mwccarm` Itanium layout.*

- **UNVERIFIED EXTERNAL CLAIM**: The CodeWarrior 3.2 manual limits its
  vendor-independent C++ ABI to Mac OS Mach-O targets. *Lookup target: CodeWarrior
  3.2 (or relevant) manual, C++ ABI support section — does it exclude non-Mach-O
  (e.g. ARM/DS) targets?*

- **UNVERIFIED EXTERNAL CLAIM**: Nintendo selected CodeWarrior as an official DS
  toolchain in 2004. *Lookup target: DS development history / Nintendo SDK
  announcements 2004.*

- **UNVERIFIED EXTERNAL CLAIM**: A suggestion that NitroSDK 4.1 (released
  2007-07-10) matches RF1's build stamp (`Jul 10 2007`, Task G1). Our binary's
  ModuleParams SDK word suggests 3.2, so treat this as a likely coincidence.
  *Lookup target: NitroSDK release history (4.0 vs 4.1 dates); RF1 ModuleParams
  SDK-version word interpretation.*

## Local-check evidence (vendored reference decomp projects)

Source: `docs/reference/raw/projects/fossil-fighters-decomp/` (Fossil Fighters
USA, 2009, **mwccarm 2.0**, NitroSDK 4.0) and `mlbis-decomp/` (Mario & Luigi BIS,
2009, mwccarm). Both read-only, git-ignored.

- **No prebuilt objects/asm/map/binaries are vendored.** `find` for `*.o *.obj
  *.a *.map *.asm *.s *.dcd *.bin *.nds` returns nothing; `extract/` holds only
  `README.md` (ROM-derived artifacts are git-ignored). So no real mwccarm-emitted
  typeinfo *name strings* can be inspected directly — only the projects' own
  symbol/config files and tool source.

- **`fossil-fighters-decomp/tools/rtti_names.py`**:
  - L22-23: `TYPEINFO_VTABLES = {0x020c608c, 0x020c607c, 0x020c606c}` commented
    "vtables (+8) of `__cxxabiv1::__class_type_info`, `__si_class_type_info` and
    `__vmi_class_type_info`". The tool matches base typeinfos by **vtable address**,
    not by name string — so it does not by itself prove the emitted name form.
  - L106 docstring: `is_mangled_name` example lists `N10__cxxabiv117__class_type_infoE`
    — the **`__cxxabiv1::` full-name mangling** (not the `abi::` alias). The tool
    scans ROM NTBS strings (`re.finditer` over `mod.bin`, L123), so this example
    reflects names the tool expects to find in a mwccarm ROM.
  - L156-157: names type-name strings `_ZTS<name>` and typeinfos `_ZTI<name>`
    (Itanium special-name codes, ABI §5.1.4.1).

- **`fossil-fighters-decomp/config/usa/arm9/symbols.txt`** (mwccarm 2.0 ROM symbols):
  - L6365-6371: `_ZN10__cxxabiv117__class_type_infoD1Ev`,
    `_ZN10__cxxabiv120__si_class_type_infoD1Ev`,
    `_ZN10__cxxabiv121__vmi_class_type_infoD1Ev` (base-typeinfo destructor funcs).
  - L12998-13000: `_ZTIN10__cxxabiv117__array_type_infoE`,
    `_ZTIN10__cxxabiv119__pointer_type_infoE`,
    `_ZTIN10__cxxabiv116__enum_type_infoE` (base-typeinfo data).
  - => FF's mwccarm ROM uses **`__cxxabiv1::` full-name mangling** for base typeinfos.

- **`mlbis-decomp/config/arm9/symbols.txt`** (mwccarm ROM symbols):
  - L2193-2195: `_ZTIN10__cxxabiv121__vmi_class_type_infoE`,
    `_ZTIN10__cxxabiv120__si_class_type_infoE`,
    `_ZTIN10__cxxabiv117__class_type_infoE`.
  - => mlbis (mwccarm) also uses **`__cxxabiv1::` full-name mangling**.

- **Exception tables**: FF `config/usa/arm9/delinks.txt` L3 etc. show `.exceptix`
  sections (mwccarm exception-table format); `libs/msl/README.md` L7 confirms
  "original MSL objects were built with exception tables (`.exceptix` at
  `0x02088498`)". RF1's flat binary has no sections, so `.exceptix` can't be
  compared directly.

## Result of local check (HYPOTHESIS)

**Question**: do mwccarm-emitted typeinfo names use `abi::` or `__cxxabiv1::`?

**Finding**: Both reference mwccarm projects (FF, mlbis) use the **`__cxxabiv1::`
full-name mangling** (`N10__cxxabiv1...`) for base typeinfos, per their
`symbols.txt`. RF1's ROM uses the **`abi::` alias** (`N3abi17__class_type_infoE`
@ `0x2108568`, `N3abi20__si_class_type_infoE` @ `0x2108584`); `__cxxabiv1` full
name is absent.

**Caveat**: the FF/mlbis `symbols.txt` names are *assigned by the decomp authors*
(via `rtti_names.py --apply` / hand-naming), not necessarily byte-extracted NTBS
from the ROM. The `rtti_names.py` docstring (L106) lists `N10__cxxabiv1...` as an
expected mangled name, which supports (but does not prove) that mwccarm ROMs
contain `__cxxabiv1::` NTBS strings. No prebuilt ROM objects are vendored to
confirm by direct byte inspection.

**Implication (HYPOTHESIS)**: The `abi::`-vs-`__cxxabiv1::` difference is a
*potential* discriminator. If mwccarm reliably emits `__cxxabiv1::` (full) and
GCC/libstdc++ reliably emits `abi::` (alias), then RF1's `abi::` strings point
**away from mwccarm and toward GCC/libstdc++** — partially reversing the earlier
"mwccarm well-supported" lean. This is NOT confirmed: it rests on author-assigned
symbol names, not verified ROM NTBS bytes, and on an unverified assumption about
each compiler's alias preference.

**Status**: compiler **unresolved, low priority**. Keep as HYPOTHESIS. To confirm:
byte-inspect a known mwccarm-built DS binary's typeinfo NTBS region (does it
contain `N10__cxxabiv1...` or `N3abi...`?), and check GCC/libstdc++'s emitted
form. See `docs/reference/notes/mwccarm-typeinfo-evidence.md` and
`docs/reference/notes/cxx-typeinfo-abi.md`.
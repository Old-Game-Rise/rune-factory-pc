# Note: mwccarm typeinfo/RTTI evidence (reference decomp projects)

Source: `docs/reference/raw/projects/fossil-fighters-decomp/` (Fossil Fighters USA,
`YKHE`, 2009; **Metrowerks CodeWarrior for ARM 2.0 `mwccarm`, NitroSDK 4.0**) and
`docs/reference/raw/projects/mlbis-decomp/` (Mario & Luigi: Bowser's Inside Story,
2009; mwccarm). Both vendored read-only (git-ignored; do not commit contents).

## Key facts for Task G2 (RF1 compiler ID)

- INDEX.md states both reference projects are "2009-era DS titles built with the
  **same toolchain family as Rune Factory 1 (Metrowerks mwccarm + NitroSDK)**".
  Fossil Fighters README confirms: Compiler = `mwccarm` 2.0, NitroSDK 4.0.
- Fossil Fighters README (line ~64): "**mwcc 2.0 uses Itanium name mangling**
  (`_ZN12SoundManager4InitEv`)." So mwccarm emits Itanium-ABI mangled names.
- `tools/rtti_names.py` (FF) defines:
  `TYPEINFO_VTABLES = {0x020c608c, 0x020c607c, 0x020c606c}` commented
  "vtables (+8) of `__cxxabiv1::__class_type_info`, `__si_class_type_info` and
  `__vmi_class_type_info`". => **mwccarm 2.0 emits the Itanium `__cxxabiv1`
  base-typeinfo hierarchy** (the same structures RF1's ROM contains).
- MSL user-facing `std::type_info` (libs/msl_cpp/include/typeinfo, from rb3
  decomp) is a simpler `{m_Name, m_HashCode}` + virtual dtor; the *base*
  typeinfo hierarchy is the Itanium `__cxxabiv1` one emitted by the compiler.

## Application to RF1

- RF1 arm9 library region has `abi::__class_type_info` (`N3abi17__class_type_infoE`
  @ 0x2108568) and `abi::__si_class_type_info` (`N3abi20__si_class_type_infoE`
  @ 0x2108584); `__vmi_class_type_info` NOT present (RF1 likely has no
  multiple-inheritance RTTI classes). `__cxxabiv1` full-name mangling NOT used
  (RF1 uses the `abi` alias).
- This typeinfo structure is consistent with mwccarm AND with GCC/libstdc++
  (both produce the Itanium `__cxxabiv1`/`abi` hierarchy). It does NOT uniquely
  prove either.
- **The `abi::`-vs-`__cxxabiv1::` mangling difference is NOT a discriminator**:
  the FF/mlbis `symbols.txt` names are author-assigned, not byte-extracted ROM
  NTBS, and no prebuilt objects are vendored to confirm what mwccarm emits.
- **HYPOTHESIS**: GCC mangles typeinfo with the real namespace `__cxxabiv1`;
  RF1's `abi::` form suggests a vendor runtime that declares `namespace abi`.
  Unverified.
- Net: compiler **unresolved, low priority**. No further compiler investigation
  unless it blocks a task.
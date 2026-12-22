# Note: C++ typeinfo / RTTI and the `abi::` namespace

Source: `docs/reference/raw/itanium-cxx-abi/chapter-1-introduction.md` (§1.3
Namespace and Header), `docs/reference/raw/lsb-cxx-classes/7-1-1-class-representation.md`
(§7.1.1.2 Run-Time Type Information, Figs 7-3/7-4), `docs/reference/raw/libstdcxx-typeinfo/std-type-info-class-reference.md`.

## Key facts

- **Itanium ABI typeinfo layout** (LSB Fig 7-3/7-4): typeinfo struct is
  `{basevtable, name}` (no-base class) or `{basevtable, name, basetype}`
  (single-base). Vtable: `{offset_to_top, typeinfo, virtfuncs[...]}` (Fig 7-1).
- **`abi::` is an ALIAS, not a vendor marker.** Itanium ABI §1.3: the ABI
  places its APIs in namespace `__cxxabiv1` and "will also declare a namespace
  alias `abi` for `__cxxabiv1`. It is expected that users will use the alias."
  So mangled names like `N3abi17__class_type_infoE` (= `abi::__class_type_info`)
  appear in ANY Itanium-conforming runtime that uses the alias — they do NOT
  identify GCC/libstdc++ specifically.
- **libstdc++'s real internal classes** are in `__cxxabiv1::` (per
  `raw/libstdcxx-typeinfo/std-type-info-class-reference.md`: `std::type_info`
  is inherited by `__cxxabiv1::__class_type_info`, `__cxxabiv1::__array_type_info`,
  etc.). So libstdc++-emitted typeinfo names would reference `__cxxabiv1`,
  though a runtime using the `abi` alias emits `abi::` instead.

## Application to Task G2 (Rune Factory DS compiler ID)

- arm9 library region (`0x20fe7a8..0x211b270`) typeinfo at `0x2108508`/`0x21082d8`
  matches the Itanium/LSB layout => runtime is **Itanium-ABI-conformant** (high conf.).
- The `abi::` namespace strings prove conformance, **NOT** the vendor. Earlier
  G2 claim "`abi::` = libstdc++/GCC-specific" is **retracted**.
- Vendor (GCC/libstdc++ vs MWCC/MSL) remains an open hypothesis; needs NitroSDK
  toolchain docs, MWCC/MSL typeinfo docs, or a comparison binary.
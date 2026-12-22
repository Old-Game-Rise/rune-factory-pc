#!/usr/bin/env python3
"""Task G2 helper: analyze the library data region (function gap) for
compiler-identifying structures: C++ typeinfo vtables, exception tables,
and RTTI name strings.

Region: arm9 0x20fe7a8 .. 0x211b270 (from arm9_functions.csv gap).
Run: python3 tools/analyze_lib_region.py
"""
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARM9 = os.path.join(ROOT, "extracted", "arm9.bin")
ARM9_BASE = 0x02000000
GAP_START = 0x20fe7a8
GAP_END = 0x211b270


def load(path):
    with open(path, "rb") as f:
        return f.read()


def find_all(data, needle):
    offs = []
    start = 0
    while True:
        i = data.find(needle, start)
        if i < 0:
            break
        offs.append(i)
        start = i + 1
    return offs


def main():
    arm9 = load(ARM9)
    gap = arm9[GAP_START - ARM9_BASE:GAP_END - ARM9_BASE]
    print(f"library region: {GAP_START:#010x}..{GAP_END:#010x} ({len(gap):,} bytes)")
    print()

    # 1. All printable ASCII runs >= 4 chars in the region
    print("=== ASCII strings in region ===")
    strings = []
    cur = bytearray()
    cur_start = 0
    for i, b in enumerate(gap):
        if 32 <= b < 127:
            if not cur:
                cur_start = i
            cur.append(b)
        else:
            if len(cur) >= 4:
                strings.append((GAP_START + cur_start, cur.decode()))
            cur = bytearray()
    if len(cur) >= 4:
        strings.append((GAP_START + cur_start, cur.decode()))
    for addr, s in strings:
        print(f"  {addr:#010x}  {s!r}")
    print(f"  ({len(strings)} strings)")
    print()

    # 2. Look for typeinfo vtable pattern: pointer to typeinfo name string,
    #    pointer to __class_type_info / __si_class_type_info / __si_class_type_info
    #    Search for references to the known RTTI name strings.
    print("=== RTTI name string references ===")
    rtti_names = [
        b"St9type_info",
        b"N3abi17__class_type_infoE",
        b"N3abi20__si_class_type_infoE",
        b"N3abi20__si_class_type_infoE",
        b"NSt3tr16detail18shared_ptr_deleterIcNSt6detail18apply_array_deleteEEE",
        b"St12length_error",
        b"St11logic_error",
        b"St13bad_exception",
        b"St9exception",
    ]
    for name in rtti_names:
        # find in whole arm9
        offs = find_all(arm9, name)
        for off in offs:
            rt = ARM9_BASE + off
            # find 4-byte LE pointer references to this address
            ptr = struct.pack("<I", rt)
            refs = find_all(arm9, ptr)
            in_region = [r for r in refs if GAP_START <= ARM9_BASE + r < GAP_END]
            print(f"  {name.decode()!r} @ {rt:#010x}: {len(refs)} refs ({len(in_region)} in region)")
    print()

    # 3. Scan for .ARM.extab-like structures: look for pairs of u32 that look
    #    like (call-site offset, table offset) — hard without sections.
    #    Instead, check for the GCC personality routine signature:
    #    GCC uses __gxx_personality_v0; MWCC uses its own.
    #    Search for "v0" or personality-related strings.
    print("=== personality / unwind markers ===")
    for marker in [b"__gxx_personality", b"personality", b"__Unwind", b"_Unwind",
                   b"__cxa_throw", b"__cxa_begin_catch", b"__cxa_end_catch",
                   b"__cxa_allocate_exception", b"__terminate", b"verbose_terminate"]:
        offs = find_all(arm9, marker)
        if offs:
            print(f"  {marker.decode()!r}: {[hex(ARM9_BASE+o) for o in offs[:8]]}")
    print()

    # 4. Check the region for a high density of pointers into the code region
    #    (vtable/function-pointer tables) vs pure data.
    print("=== pointer density in region ===")
    code_lo, code_hi = 0x02000000, 0x02122db8
    ptr_count = 0
    total_words = len(gap) // 4
    for i in range(0, len(gap) - 3, 4):
        w = struct.unpack_from("<I", gap, i)[0]
        if code_lo <= w < code_hi:
            ptr_count += 1
    print(f"  words pointing into arm9 code/data range: {ptr_count}/{total_words} "
          f"({100.0*ptr_count/total_words:.1f}%)")


if __name__ == "__main__":
    main()
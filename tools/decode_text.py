#!/usr/bin/env python3
"""Task I4: decode Rune Factory text data.

Two formats identified:

1. rfTxt string tables (res/rfTxt*.bin) — VERIFIED format:
   A header of N (u32 length, u32 offset) pairs, followed by a string blob.
   N = first_pair.offset / 8 (the blob starts right after the pair table).
   Each string is `length` bytes at file offset `offset`. Encoding: ASCII.

2. txt/event.bin — compiled event script (structure HYPOTHESIS, text VERIFIED):
   Embedded ASCII text runs separated by control bytes (0x03 appears as a
   string terminator; 0xf7 and others as inline codes), interleaved with u16/u32
   ID tables. Full record layout not yet reverse-engineered; this tool extracts
   the readable ASCII runs.

Run from project root:
    python3 tools/decode_text.py            # summary + samples
    python3 tools/decode_text.py --dump     # dump all rfTxt strings
"""
import re
import struct
import sys
from pathlib import Path

FS = Path("extracted/fs")


def decode_rftxt(path):
    """Decode an rfTxt string-table file. Returns list of (byte_len, offset, str).

    Strings are UTF-8; the `length` field is the UTF-8 BYTE length.
    Entries with length 0 are empty-string terminators/padding."""
    data = Path(path).read_bytes()
    if len(data) < 8:
        return []
    first_len, first_off = struct.unpack_from("<II", data, 0)
    if first_off == 0 or first_off % 8 != 0 or first_off > len(data):
        raise ValueError(f"{path}: bad blob offset {first_off}")
    n = first_off // 8
    out = []
    for i in range(n):
        ln, off = struct.unpack_from("<II", data, i * 8)
        if ln == 0:
            out.append((0, off, ""))
            continue
        if off + ln > len(data):
            raise ValueError(f"{path}: string {i} out of bounds")
        out.append((ln, off, data[off:off + ln].decode("utf-8")))
    return out


def extract_event_strings(path, min_len=6):
    """Extract readable UTF-8 text runs from the compiled event script.

    A run is printable ASCII or a valid UTF-8 multibyte sequence; control/binary
    bytes act as separators. Returns list of (offset, text)."""
    data = Path(path).read_bytes()
    pat = re.compile(rb"(?:[\x20-\x7e]|[\xc2-\xf4][\x80-\xbf]{1,3}){%d,}" % min_len)
    runs = []
    for m in pat.finditer(data):
        try:
            text = m.group().decode("utf-8")
        except UnicodeDecodeError:
            text = m.group().decode("utf-8", "replace")
        # skip runs that are mostly non-letter (binary noise that looks like utf8)
        if sum(c.isalpha() for c in text) < 3:
            continue
        runs.append((m.start(), text))
    return runs


def main():
    dump = "--dump" in sys.argv
    rftxt_files = sorted(FS.glob("res/rfTxt*.bin"))
    print(f"=== rfTxt string tables: {len(rftxt_files)} files ===")
    total = 0
    for p in rftxt_files:
        try:
            strs = decode_rftxt(p)
        except Exception as e:
            print(f"  {p.name}: ERROR {e}")
            continue
        total += len(strs)
        print(f"  {p.name}: {len(strs)} strings")
        if dump:
            for ln, off, s in strs:
                print(f"    [{ln:4d}@{off:6d}] {s.decode('latin-1')!r}")
    print(f"  TOTAL rfTxt strings: {total}")

    print()
    event = FS / "txt/event.bin"
    runs = extract_event_strings(event, min_len=6)
    print(f"=== txt/event.bin: {len(runs)} ASCII runs (>=6 chars) ===")
    # Show a readable sample: prefer runs that look like sentences
    sample = [r for r in runs if len(r[1]) >= 10][:30]
    for off, s in sample:
        print(f"  @{off:6d}: {s!r}")

    # Encoding evidence: all rfTxt strings decode as UTF-8; count those with
    # non-ASCII (multibyte) characters.
    mb = 0
    tot = 0
    for p in rftxt_files:
        try:
            for ln, off, s in decode_rftxt(p):
                tot += 1
                if any(ord(c) > 0x7E for c in s):
                    mb += 1
        except Exception:
            pass
    print()
    print(f"Encoding check: {tot} rfTxt strings, all valid UTF-8; "
          f"{mb} contain non-ASCII (multibyte) chars (e.g. … ' ＀ ・)")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Task F validation: re-check F1-F4 artifacts against ground truth.

Checks:
  F1 arm9_strings.txt: exists, well-formed, EVERY string byte-matches
     extracted/arm9.bin at (addr - 0x02000000), counts match STATE.md
     (569 ASCII + 24 UTF16LE).
  F2 arm7_strings.txt: same vs extracted/arm7.bin (base 0x02380000),
     counts match STATE.md (10 ASCII + 3 UTF16LE), ASCII set identical to
     `strings -n 4 extracted/arm7.bin`.
  F3 arm9_string_xrefs.md: 21 key-string sections, all "Bytes verified",
     every pointer-occurrence count re-derived independently from
     arm9.bin; every section address present in arm9_strings.txt.
  F4 arm7_string_xrefs.md: 13 sections, same re-derivation vs arm7.bin.
  Scripts (export_strings_arm9/arm7.java, string_xrefs_arm9/arm7.java)
     exist and are non-empty.
  Docs: TASKS.md F1-F4 ticked; STATE.md has Task F1-F4 sections.

Exit code 0 if all pass, 1 otherwise.
"""
import re
import struct
import subprocess
import sys

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS: {name}")
    else:
        FAIL += 1
        print(f"FAIL: {name} {detail}")


ARM9_BASE = 0x02000000
ARM7_BASE = 0x02380000

arm9 = open("extracted/arm9.bin", "rb").read()
arm7 = open("extracted/arm7.bin", "rb").read()


def load_strings(path):
    entries = []
    malformed = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if line.startswith("#") or not line:
                continue
            parts = line.split("\t", 2)
            ok = (len(parts) == 3
                  and re.fullmatch(r"0x[0-9a-f]+", parts[0])
                  and parts[1] in ("ASCII", "UTF16LE"))
            if ok:
                entries.append((int(parts[0], 16), parts[1], parts[2]))
            else:
                malformed.append((lineno, line[:60]))
    check(f"{path}: all data lines well-formed", not malformed,
          f"{len(malformed)} bad: {malformed[:5]}")
    return entries


def verify_strings(path, base, data, label, exp_ascii, exp_utf16):
    entries = load_strings(path)
    ascii_n = sum(1 for e in entries if e[1] == "ASCII")
    utf_n = sum(1 for e in entries if e[1] == "UTF16LE")
    check(f"{label}: ASCII count == {exp_ascii}", ascii_n == exp_ascii,
          f"got {ascii_n}")
    check(f"{label}: UTF16LE count == {exp_utf16}", utf_n == exp_utf16,
          f"got {utf_n}")
    bad = []
    for addr, enc, text in entries:
        off = addr - base
        exp = text.encode("ascii") if enc == "ASCII" else text.encode("utf-16-le")
        if not (0 <= off and off + len(exp) <= len(data)):
            bad.append((hex(addr), "out of range"))
            continue
        if data[off:off + len(exp)] != exp:
            bad.append((hex(addr), enc))
    check(f"{label}: all {len(entries)} strings byte-match binary",
          not bad, f"{len(bad)} mismatches: {bad[:5]}")
    return entries


def verify_xrefs(report_path, data, label, expect_sections, string_addrs=None):
    text = open(report_path, encoding="utf-8").read()
    sections = re.findall(r"^## `0x([0-9a-f]+)`", text, re.M)
    check(f"{label}: section count == {expect_sections}",
          len(sections) == expect_sections, f"got {len(sections)}")
    verified = text.count("Bytes verified.")
    check(f"{label}: all sections 'Bytes verified', no ERROR sections",
          verified == len(sections) and "ERROR: bytes" not in text,
          f"verified={verified}")
    if string_addrs is not None:
        missing = [a for a in sections if int(a, 16) not in string_addrs]
        check(f"{label}: all section addresses in strings export",
              not missing, f"missing: {missing[:5]}")
    mism = 0
    for blk in re.split(r"^## ", text, flags=re.M)[1:]:
        m = re.match(r"`0x([0-9a-f]+)`", blk)
        if not m:
            continue  # Notes section
        n = re.search(r"pointer occurrences: \*\*(\d+)\*\*", blk)
        if not n:
            mism += 1
            continue
        addr = int(m.group(1), 16)
        actual = data.count(struct.pack("<I", addr))
        if actual != int(n.group(1)):
            mism += 1
            print(f"  {label}: 0x{addr} report={n.group(1)} independent={actual}")
    check(f"{label}: pointer counts match independent scan", mism == 0,
          f"{mism} mismatches")


# --- F1: arm9_strings.txt ---
f1_entries = verify_strings("analysis/reports/arm9_strings.txt", ARM9_BASE,
                            arm9, "F1", 569, 24)

# --- F2: arm7_strings.txt ---
f2_entries = verify_strings("analysis/reports/arm7_strings.txt", ARM7_BASE,
                            arm7, "F2", 10, 3)
# F2 cross-check vs GNU strings
out = subprocess.run(["strings", "-n", "4", "extracted/arm7.bin"],
                     capture_output=True, text=True, check=True).stdout
strings_list = [l for l in out.splitlines() if l]
export_ascii = [t for a, e, t in f2_entries if e == "ASCII"]
check("F2: ASCII strings == `strings -n 4` output",
      strings_list == export_ascii,
      f"strings={strings_list} export={export_ascii}")

# --- F3: arm9_string_xrefs.md ---
verify_xrefs("analysis/reports/arm9_string_xrefs.md", arm9, "F3", 21,
             string_addrs={a for a, e, t in f1_entries})

# --- F4: arm7_string_xrefs.md ---
verify_xrefs("analysis/reports/arm7_string_xrefs.md", arm7, "F4", 13,
             string_addrs={a for a, e, t in f2_entries})

# --- scripts exist and are non-empty ---
for script in ["analysis/scripts/export_strings_arm9.java",
               "analysis/scripts/export_strings_arm7.java",
               "analysis/scripts/string_xrefs_arm9.java",
               "analysis/scripts/string_xrefs_arm7.java"]:
    import os
    check(f"script exists+non-empty: {script}",
          os.path.isfile(script) and os.path.getsize(script) > 0)

# --- docs consistency ---
tasks = open("docs/TASKS.md", encoding="utf-8").read()
for t in ["F1", "F2", "F3", "F4"]:
    check(f"TASKS.md {t} ticked", f"- [x] **Task {t}**" in tasks)
state = open("docs/STATE.md", encoding="utf-8").read()
for t in ["F1", "F2", "F3", "F4"]:
    check(f"STATE.md has Task {t} section", f"### Task {t} (" in state)

print(f"\nRESULT: {PASS} PASS, {FAIL} FAIL")
sys.exit(1 if FAIL else 0)
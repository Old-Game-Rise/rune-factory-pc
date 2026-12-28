#!/usr/bin/env python3
"""Extract watchpoint-trap writer PCs from a DeSmuME wire capture.

Parses `set debug remote 1` gdb logs: finds every T05 stop reply carrying
`watch:<addr>`, then the following `$g` register dump, and prints the r15
(program counter) with counts. Also prints the instruction bytes gdb read at
the reported pc (the `$m<pc>,4` reads that follow the $g).

Usage: python3 tools/extract_wire_pcs.py <wire_log.gdb>
"""
import re
import sys
from collections import Counter

PACKET_RE = re.compile(r"Packet received: (.*)")
T05_RE = re.compile(r"T05.*watch:([0-9a-fA-F]+);")
G_RE = re.compile(r"Packet received: ([0-9a-f]{100,})")


def parse_g_regs(hexstr):
    """g 'g' packet: r0..r15 then CPSR, 4 bytes (8 hex chars) per register.
    DeSmuME emits each register LSB-first on the wire, so parse each 4-byte
    group directly as a little-endian u32."""
    words = [hexstr[i:i + 8] for i in range(0, len(hexstr), 8)]
    regs = {}
    for i in range(16):
        if i < len(words):
            regs["r%d" % i] = int.from_bytes(bytes.fromhex(words[i]), "little")
    return regs


def main():
    path = sys.argv[1]
    lines = open(path, errors="replace").read().splitlines()

    traps = []  # (watch_addr, pc)
    pc_insns = Counter()  # (pc, insn_hex) -> count
    i = 0
    n = len(lines)
    while i < n:
        m = T05_RE.search(lines[i])
        if not m:
            i += 1
            continue
        watch = int(m.group(1), 16)
        # find the next $g packet reply
        pc = None
        j = i + 1
        while j < n and j < i + 20:
            if "Packet received:" in lines[j]:
                payload = lines[j].split("Packet received: ", 1)[1]
                if re.fullmatch(r"[0-9a-f]{100,}", payload):
                    regs = parse_g_regs(payload)
                    pc = regs.get("r15")
                    break
            j += 1
        if pc is not None:
            traps.append((watch, pc))
            # collect the instruction reads gdb did right after (m<pc>,4)
            k = j + 1
            while k < n and k < j + 15:
                mm = re.search(r"Sending packet: \$m([0-9a-f]+),4", lines[k])
                if mm:
                    addr = int(mm.group(1), 16)
                    kk = k + 1
                    while kk < n and "Packet received:" not in lines[kk]:
                        kk += 1
                    if kk < n:
                        payload = lines[kk].split("Packet received: ", 1)[1]
                        pc_insns[(pc, addr, payload)] += 1
                    k = kk + 1
                    continue
                k += 1
        i += 1

    print("total traps: %d" % len(traps))
    per_watch = Counter(a for a, _ in traps)
    for a, c in per_watch.most_common():
        print("  watch 0x%08x: %d traps" % (a, c))
    print("\npc distribution (runtime; Ghidra = +0x800):")
    pcs = Counter(pc for _, pc in traps)
    for pc, c in pcs.most_common():
        print("  0x%08x (ghidra 0x%08x): %d" % (pc, pc + 0x800, c))
    print("\ninstruction bytes read at each reported pc (top):")
    for (pc, addr, insn), c in pc_insns.most_common(20):
        print("  pc=0x%08x read 0x%08x = %s  (x%d)" % (pc, addr, insn, c))


if __name__ == "__main__":
    main()
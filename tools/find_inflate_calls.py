#!/usr/bin/env python3
"""Task I3: Find InflateDec (SWI 0x30) call sites in arm9.bin and overlay_0.bin.

Scans for SWI 0x30 instructions and extracts context (surrounding instructions,
data references) to understand how decompression is invoked.

Run from repo root:
    python3 tools/find_inflate_calls.py
"""
import os
import struct

BINARIES = [
    ("arm9.bin", "extracted/arm9.bin", 0x02000000),
    ("overlay_0.bin", "extracted/overlays/overlay_0.bin", None),
]

def find_swi_30_calls(path, base_addr=None):
    """Find all SWI 0x30 (InflateDec) calls and extract context."""
    calls = []
    
    with open(path, "rb") as f:
        data = f.read()
    
    # Thumb SWI 0x30: 0xDF30 (2-byte alignment)
    for offset in range(0, len(data) - 1, 2):
        halfword = struct.unpack_from("<H", data, offset)[0]
        if halfword == 0xDF30:
            # Extract context: 10 instructions before and after
            context_start = max(0, offset - 20)
            context_end = min(len(data), offset + 22)
            context = data[context_start:context_end]
            
            # Calculate actual address if base_addr is known
            if base_addr is not None:
                addr = base_addr + offset
            else:
                addr = offset  # overlay, address unknown
            
            calls.append({
                "offset": offset,
                "addr": addr,
                "context": context,
                "context_offset": context_start,
            })
    
    # ARM SWI 0x30: 0xEF000030 (4-byte alignment)
    for offset in range(0, len(data) - 3, 4):
        word = struct.unpack_from("<I", data, offset)[0]
        if word == 0xEF000030:
            context_start = max(0, offset - 20)
            context_end = min(len(data), offset + 24)
            context = data[context_start:context_end]
            
            if base_addr is not None:
                addr = base_addr + offset
            else:
                addr = offset
            
            calls.append({
                "offset": offset,
                "addr": addr,
                "context": context,
                "context_offset": context_start,
            })
    
    return calls


def main():
    all_calls = []
    
    for name, path, base_addr in BINARIES:
        if not os.path.exists(path):
            print(f"WARNING: {path} not found, skipping")
            continue
        
        calls = find_swi_30_calls(path, base_addr)
        print(f"{name}: found {len(calls)} InflateDec calls")
        
        for call in calls:
            all_calls.append((name, call))
    
    # Write report
    report_path = "analysis/reports/inflate_calls.md"
    lines = []
    lines.append("# InflateDec (SWI 0x30) Call Sites (Task I3)")
    lines.append("")
    lines.append(f"Total InflateDec calls found: **{len(all_calls)}**")
    lines.append("")
    
    for binary_name, call in all_calls:
        lines.append(f"## {binary_name} @ offset 0x{call['offset']:08x}")
        lines.append("")
        if call['addr'] != call['offset']:
            lines.append(f"Address: 0x{call['addr']:08x}")
            lines.append("")
        
        lines.append("Context (20 bytes before, 22 bytes after):")
        lines.append("```")
        # Format as hex dump
        context = call['context']
        for i in range(0, len(context), 16):
            chunk = context[i:i+16]
            hex_part = ' '.join(f'{b:02x}' for b in chunk)
            offset_in_context = call['context_offset'] + i
            lines.append(f"{offset_in_context:08x}: {hex_part}")
        lines.append("```")
        lines.append("")
        
        # Try to identify data references in the context
        lines.append("**Analysis**:")
        lines.append("- Look for register setup before the SWI call (r0, r1, r2, r3)")
        lines.append("- Identify source/destination pointers or file IDs")
        lines.append("- Check for header parsing or size calculations")
        lines.append("")
    
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    
    print(f"\nwrote {report_path}")
    print(f"Total InflateDec calls: {len(all_calls)}")


if __name__ == "__main__":
    main()

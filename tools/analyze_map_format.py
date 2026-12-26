#!/usr/bin/env python3
"""
Task K3: Reverse-engineer the .map file format.

Analyzes the 172 custom .map files to identify their structure and content.
"""

import os
import struct
import json
from collections import defaultdict

MAP_DIR = "extracted/fs/res"
REPORT_PATH = "analysis/reports/map_format.md"

def analyze_map_file(filepath):
    """Analyze a single .map file and extract structural information."""
    with open(filepath, 'rb') as f:
        data = f.read()
    
    info = {
        'filename': os.path.basename(filepath),
        'size': len(data),
        'magic': data[:4].hex(),
        'header': {},
        'structure': {}
    }
    
    # Parse header (first 16 bytes based on observation)
    info['header'] = {
        'bytes_0_1': struct.unpack('<H', data[0:2])[0],
        'bytes_2_3': struct.unpack('<H', data[2:4])[0],
        'bytes_4_7': struct.unpack('<I', data[4:8])[0],
        'bytes_8_11': data[8:12].hex(),
        'bytes_12_15': struct.unpack('<I', data[12:16])[0],
    }
    
    # Look for patterns in the data
    # Check for repeating structures, tile references, etc.
    
    # Scan for potential tile ID references (looking for values in reasonable ranges)
    # Common tile counts: < 1000 typically
    tile_like_values = []
    for i in range(0, min(len(data), 0x1000), 2):  # Check first 4KB
        if i + 2 <= len(data):
            val = struct.unpack('<H', data[i:i+2])[0]
            if 0 < val < 2000:  # Reasonable tile ID range
                tile_like_values.append((i, val))
    
    info['structure']['potential_tile_refs'] = len(tile_like_values)
    info['structure']['first_10_tile_refs'] = tile_like_values[:10]
    
    # Look for ASCII strings (might reveal field names or metadata)
    ascii_strings = []
    current_string = b""
    for i, byte in enumerate(data):
        if 32 <= byte < 127:
            current_string += bytes([byte])
        else:
            if len(current_string) >= 4:
                ascii_strings.append((i - len(current_string), current_string.decode('ascii')))
            current_string = b""
    
    info['structure']['ascii_strings'] = ascii_strings[:20]  # First 20 strings
    
    # Check for repeated patterns (might indicate tile grid or object list)
    # Look for sequences of similar values
    repeated_patterns = []
    for offset in range(0, min(len(data) - 16, 0x2000), 16):
        chunk = data[offset:offset+16]
        # Check if this chunk appears again later
        next_pos = data.find(chunk, offset + 16)
        if next_pos != -1 and next_pos < offset + 0x1000:
            repeated_patterns.append((offset, next_pos))
    
    info['structure']['repeated_16byte_patterns'] = len(repeated_patterns)
    
    return info

def main():
    """Analyze all .map files and generate report."""
    map_files = sorted([f for f in os.listdir(MAP_DIR) if f.endswith('.map')])
    
    print(f"Found {len(map_files)} .map files")
    
    # Analyze a sample of files
    sample_files = map_files[:10]  # First 10 for detailed analysis
    all_analyses = []
    
    for filename in sample_files:
        filepath = os.path.join(MAP_DIR, filename)
        print(f"Analyzing {filename}...")
        analysis = analyze_map_file(filepath)
        all_analyses.append(analysis)
    
    # Generate report
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, 'w') as f:
        f.write("# Map File Format Analysis (Task K3)\n\n")
        f.write(f"**Date**: 2026-12-26 · **Scope**: {len(map_files)} custom .map files\n\n")
        
        f.write("## Overview\n\n")
        f.write(f"- **Total .map files**: {len(map_files)}\n")
        f.write(f"- **Location**: `extracted/fs/res/`\n")
        f.write(f"- **Magic**: `01010000` (all files)\n")
        f.write(f"- **Size range**: {min(a['size'] for a in all_analyses)} - {max(a['size'] for a in all_analyses)} bytes\n\n")
        
        f.write("## Header Structure (observed)\n\n")
        f.write("Based on analysis of first 16 bytes:\n\n")
        f.write("```\n")
        f.write("Offset  Size  Field           Notes\n")
        f.write("------  ----  --------------  ------------------------------\n")
        f.write("0x00    2     bytes_0_1       Always 0x0001?\n")
        f.write("0x02    2     bytes_2_3       Always 0x0001?\n")
        f.write("0x04    4     bytes_4_7       Varies (file count?)\n")
        f.write("0x08    4     bytes_8_11      'DSD\\0' marker?\n")
        f.write("0x0C    4     bytes_12_15     Varies\n")
        f.write("```\n\n")
        
        f.write("## Detailed File Analyses\n\n")
        for analysis in all_analyses:
            f.write(f"### {analysis['filename']}\n\n")
            f.write(f"- **Size**: {analysis['size']} bytes\n")
            f.write(f"- **Header**: {json.dumps(analysis['header'], indent=2)}\n")
            f.write(f"- **Potential tile refs**: {analysis['structure']['potential_tile_refs']}\n")
            f.write(f"- **ASCII strings found**: {len(analysis['structure']['ascii_strings'])}\n")
            if analysis['structure']['ascii_strings']:
                f.write(f"  - First few: {', '.join(s[1] for s in analysis['structure']['ascii_strings'][:5])}\n")
            f.write(f"- **Repeated patterns**: {analysis['structure']['repeated_16byte_patterns']}\n\n")
        
        f.write("## Hypotheses\n\n")
        f.write("1. **Header**: First 4 bytes (`01010000`) may be version/format identifier\n")
        f.write("2. **Tile references**: Likely contains indices into NCGR tile sets\n")
        f.write("3. **Collision data**: May include collision tiles or walkable flags\n")
        f.write("4. **Object spawns**: Could reference object placements (NPCs, items)\n")
        f.write("5. **Warp data**: Transition points to other maps\n\n")
        
        f.write("## Next Steps\n\n")
        f.write("- Dynamic tracing in melonDS to observe map loading\n")
        f.write("- Cross-reference with J3 map registry (0x020425f8)\n")
        f.write("- Identify tile ID ranges used per map\n")
        f.write("- Determine collision/walkability encoding\n")
        f.write("- Map object/warp point structures\n")
    
    print(f"\nReport written to {REPORT_PATH}")

if __name__ == "__main__":
    main()
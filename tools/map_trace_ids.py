#!/usr/bin/env python3
"""Task I6b: map traced FS file ids to paths via extracted/fs/manifest.json.

Reads the raw GDB trace log (analysis/reports/title_trace_raw.log) produced by
tools/trace_title.py and resolves each FS_OpenFileFast id (r2) to a manifest
path. PATH2ID lines (FS_ConvertPathToFileID) carry the path directly.

Run from project root:
    python3 tools/map_trace_ids.py [trace_log]
"""
import json
import re
import sys
from pathlib import Path

TRACE = sys.argv[1] if len(sys.argv) > 1 else "analysis/reports/title_trace_raw.log"
MANIFEST = Path("extracted/fs/manifest.json")

manifest = json.loads(MANIFEST.read_text())
by_id = {f["file_id"]: f for f in manifest["files"]}

# Also index by name for PATH2ID cross-reference
by_path = {}
for f in manifest["files"]:
    by_path[f"{f['directory']}/{f['name']}"] = f["file_id"]

openfast_re = re.compile(r"\[\s*([\d.]+)s\]\s+OPENFAST\s+#(\d+)\s+pc=\S+\s+arc=(\S+)\s+id=(\S+)")
path2id_re = re.compile(r"\[\s*([\d.]+)s\]\s+PATH2ID\s+#(\d+)\s+pc=\S+\s+r1=\S+\s+path='([^']*)'")

rows = []
with open(TRACE) as fh:
    for line in fh:
        line = line.rstrip("\n")
        m = openfast_re.search(line)
        if m:
            t, n, arc, id_hex = m.groups()
            fid = int(id_hex, 16)
            f = by_id.get(fid)
            path = f"{f['directory']}/{f['name']}" if f else "<unknown id>"
            size = f["size"] if f else "?"
            rows.append((float(t), n, "OPENFAST", fid, path, size, arc))
            continue
        m = path2id_re.search(line)
        if m:
            t, n, path = m.groups()
            fid = by_path.get(path)
            rows.append((float(t), n, "PATH2ID", fid if fid else -1, path, "?", ""))

# De-duplicate: PATH2ID and the following OPENFAST usually refer to the same
# file; keep both but mark. Sort by timestamp then hit number.
rows.sort(key=lambda r: (r[0], int(r[1])))

print(f"{'t(s)':>8}  {'hit':>4}  {'type':<8}  {'file_id':>7}  {'size':>9}  path")
print("-" * 90)
for t, n, typ, fid, path, size, arc in rows:
    fid_s = f"{fid}" if fid >= 0 else "n/a"
    print(f"{t:8.2f}  {n:>4}  {typ:<8}  {fid_s:>7}  {size:>9}  {path}")

print()
print(f"Total opens: {len(rows)}  "
      f"(OPENFAST={sum(1 for r in rows if r[2]=='OPENFAST')}, "
      f"PATH2ID={sum(1 for r in rows if r[2]=='PATH2ID')})")
arcs = set(r[6] for r in rows if r[6])
print(f"Archive pointer(s) seen: {sorted(arcs)}")
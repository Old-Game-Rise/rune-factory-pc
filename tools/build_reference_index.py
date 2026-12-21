#!/usr/bin/env python3
"""Rebuild docs/reference/INDEX.md from the kept GBATEK sections only.

Reads the pre-trim INDEX.md to recover each section's one-line description,
lists the files kept in docs/reference/raw/gbatek/ by tools/trim_reference.py,
groups them by filename prefix, writes the new INDEX.md, and verifies the
result within the same run: every entry exists on disk, no entry points into
gbatek_unused/, and the group counts add up to the kept file count (excluding
the preamble).

Usage (from the project root):

    python3 tools/build_reference_index.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "docs/reference"
SRCDIR = REF / "raw/gbatek"
INDEX = REF / "INDEX.md"
PREAMBLE = "00_preamble.md"

# "Read first for extraction work" block (filenames in docs/reference/raw/gbatek/).
READ_FIRST = [
    "dscartridgeheader.md",
    "dscartridgesecurearea.md",
    "dscartridgenitroromandnitroarcfilesystems.md",
    "dsmemorymaps.md",
    "dsmemorycontrolcacheandtcm.md",
]

# Prefix rules in MATCHING order (first match wins).  Sound's dsfilessound*
# must be tested before File formats' dsfile* so that dsfilessoundsdatetc.md
# lands in Sound.  Anything unmatched falls through to Memory/System.
GROUPS = [
    ("Cartridge/ROM", ("dscartridge",)),
    ("Video 2D", ("dsvideo",)),
    ("Video 3D", ("ds3d",)),
    ("Sound", ("dssound", "dsfilessound")),
    ("File formats", ("dsfile", "ndsreference")),
    ("CPU", ("arm", "thumb")),
    ("BIOS", ("bios",)),
    ("Decompression", ("lz", "inflate", "zip")),
]
FALLBACK = "Memory/System"

# Display order in the written INDEX (Memory/System is the fallback group).
DISPLAY_ORDER = ["Cartridge/ROM", "Memory/System", "Video 2D", "Video 3D",
                 "Sound", "File formats", "CPU", "BIOS", "Decompression"]


def read_old_descriptions() -> dict[str, str]:
    """filename -> one-line description, from the pre-trim INDEX.md.

    Entries are lines starting with '- ' followed by a backticked filename;
    the description is the remainder of the line after the '—' separator.
    """
    desc: dict[str, str] = {}
    if not INDEX.exists():
        return desc
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^- `([^`]+)`", line)
        if not m:
            continue
        rest = line[m.end():].lstrip()
        if rest.startswith("—"):
            rest = rest[1:].strip()
        desc[m.group(1)] = rest
    return desc


def group_for(name: str) -> str:
    """Group label for a filename, by prefix; Memory/System is the fallback."""
    for label, prefixes in GROUPS:
        if name.startswith(prefixes):
            return label
    return FALLBACK


def verify(grouped: dict[str, list[str]]) -> list[str]:
    """Re-read the written INDEX.md and check it.  Return failures (empty=OK).

    Prints each group's count, the total, and the expected kept-file count.
    """
    failures: list[str] = []
    text = INDEX.read_text(encoding="utf-8")
    group = None
    counted: dict[str, int] = {}
    entries: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^### (.+?) \(\d+\)$", line)
        if m:
            group = m.group(1)
            counted.setdefault(group, 0)
            continue
        if line.startswith("## "):
            group = None
            continue
        m = re.match(r"^- `([^`]+)`", line)
        if m:
            name = m.group(1)
            entries.append(name)
            if group:
                counted[group] = counted.get(group, 0) + 1

    # Every entry exists on disk; no entry points into gbatek_unused/.
    for name in entries:
        if "gbatek_unused" in name:
            failures.append(f"entry points into gbatek_unused/: {name}")
        if not (SRCDIR / name).exists():
            failures.append(f"entry not on disk: {name}")

    # Group counts add up to the kept .md files excluding the preamble.
    expected = sum(1 for p in SRCDIR.iterdir()
                   if p.is_file() and p.suffix == ".md" and p.name != PREAMBLE)
    total = sum(counted.values())
    print("group counts:")
    for label in DISPLAY_ORDER:
        print(f"  {label}: {counted.get(label, 0)}")
    print(f"total grouped entries: {total}")
    print(f"kept .md files excluding {PREAMBLE}: {expected}")
    if total != expected:
        failures.append(f"group total {total} != kept files {expected}")
    for label, members in grouped.items():
        if counted.get(label, 0) != len(members):
            failures.append(f"count mismatch for {label}")
    return failures


def main() -> None:
    if not SRCDIR.is_dir():
        sys.exit(f"missing {SRCDIR}")
    desc = read_old_descriptions()
    files = sorted(p.name for p in SRCDIR.iterdir()
                   if p.is_file() and p.suffix == ".md")
    grouped: dict[str, list[str]] = {label: [] for label in DISPLAY_ORDER}
    for name in files:
        if name == PREAMBLE:
            continue  # kept on disk, listed separately, not part of any group
        grouped[group_for(name)].append(name)

    lines = [
        "# Reference Index",
        "",
        "Trimmed to the DS-relevant GBATEK sections by `tools/trim_reference.py`.",
        "",
        "> **`raw/gbatek_unused/` must never be opened** (moved-out sections;",
        "> open them only if explicitly asked).",
        "> After re-running `tools/split_gbatek.py`, re-run",
        "> `python3 tools/trim_reference.py --apply` to re-apply the trim.",
        "",
        "## Read first for extraction work",
        "",
    ]
    for name in READ_FIRST:
        lines.append(f"- `{name}` — {desc.get(name, name)}")
    n_grouped = sum(len(v) for v in grouped.values())
    lines += [
        "",
        f"## raw/gbatek/ — kept GBATEK sections ({n_grouped} grouped "
        f"+ {PREAMBLE})",
        "",
        f"- `{PREAMBLE}` — {desc.get(PREAMBLE, PREAMBLE)}",
        "",
    ]
    for label in DISPLAY_ORDER:
        members = sorted(grouped[label])
        lines.append(f"### {label} ({len(members)})")
        lines.append("")
        for name in members:
            lines.append(f"- `{name}` — {desc.get(name, name)}")
        lines.append("")
    INDEX.write_text("\n".join(lines), encoding="utf-8")

    failures = verify(grouped)
    if failures:
        print("\nFAIL:")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print("\nPASS")


if __name__ == "__main__":
    main()
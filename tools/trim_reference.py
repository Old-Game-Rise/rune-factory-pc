#!/usr/bin/env python3
"""Trim docs/reference/raw/ down to the DS-relevant GBATEK sections.

Moves (never deletes) everything that does not match the explicit KEEP rules
below into docs/reference/raw/gbatek_unused/, and moves the superseded
docs/reference/raw/nds/ directory to docs/reference/raw/gbatek_unused/nds_old/.

Dry-run is the default: it prints the kept/moved counts and the full kept list
without touching the filesystem. Pass --apply to actually move files.

Usage (from the project root):

    python3 tools/trim_reference.py            # dry run: counts + kept list
    python3 tools/trim_reference.py --apply    # execute the moves

NOTE: re-run this (with --apply) after any regeneration by
tools/split_gbatek.py, which rewrites raw/gbatek/ from raw/gbatek.htm.
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRCDIR = ROOT / "docs/reference/raw/gbatek"
UNUSED = ROOT / "docs/reference/raw/gbatek_unused"
NDS_DIR = ROOT / "docs/reference/raw/nds"

# --- KEEP ruleset (explicit; everything else is moved) -----------------------

# Group 1: keep if the stem equals the rule or starts with it
# ("dsmemorycontrol (all variants)" is covered by prefix matching).
EXACT_OR_PREFIX = [
    "dscartridgeheader",
    "dscartridgesecurearea",
    "dscartridgenitroromandnitroarcfilesystems",
    "dscartridgeicontitle",
    "dscartridgesencryptionfirmware",
    "dscartridgebackup",
    "dscartridgenitrofontresourceformat",
    "dsmemorymaps",
    "dsmemorycontrol",
    "dsmainmemorycontrol",
    "dstechnicaldata",
    "dsiomaps",
    "dssystemandbuiltinperipherals",
    "dsinterrupts",
    "dsinterprocesscommunicationipc",
    "dsdmatransfers",
    "dstimers",
    "dskeypad",
    "dstouchscreencontrollertsc",
    "dsmaths",
    "dsrealtimeclockrtc",
    "dspowercontrol",
    "dsserialperipheralinterfacebusspi",
    "dsfileformats",
    "dsfilestextmessagesmesg",
    "ndsreference",
]

# Group 2: keep if the stem starts with the rule.
PREFIXES = [
    "dsvideo",
    "ds3d",
    "dsfiles2dvideo",
    "dsfiles3dvideo",
    "dssound",
    "dsfilessound",
    "arm",       # but see ARM_EXCLUSIONS below
    "thumb",
    "lzdecompression",
    "inflate",
    "zipdecompression",
]

# "arm" prefix exclusions: stems starting with any of these are NOT kept.
ARM_EXCLUSIONS = ("arm11", "armvfp", "armvector")

# Group 3: BIOS sections, exact stem match only.
BIOS_EXACT = [
    "biosarithmeticfunctions",
    "biosdecompressionfunctions",
    "biosdifferencesbetweengbaandndsfunctions",
    "biosfunctions",
    "biosfunctionsummary",
    "bioshaltfunctions",
    "biosmemorycopy",
    "biosmiscfunctions",
    "biosramusage",
    "biosresetfunctions",
    "biosrotationscalingfunctions",
    "biossoundfunctions",
]

# Always kept, exact stem (filename without .md).
EXACT_STEMS = ["00_preamble"]


def keep(stem: str) -> bool:
    """Decide whether a GBATEK section stem (filename without .md) is kept."""
    if stem in EXACT_STEMS:
        return True
    if any(stem == r or stem.startswith(r) for r in EXACT_OR_PREFIX):
        return True
    if any(stem.startswith(r) for r in PREFIXES):
        if stem.startswith("arm") and stem.startswith(ARM_EXCLUSIONS):
            return False
        return True
    if stem in BIOS_EXACT:
        return True
    return False


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true",
                    help="actually move files (default: dry run)")
    args = ap.parse_args()

    if not SRCDIR.is_dir():
        sys.exit(f"source directory not found: {SRCDIR}")

    files = sorted(p for p in SRCDIR.iterdir() if p.is_file())
    kept = [p for p in files if keep(p.stem)]
    moved = [p for p in files if not keep(p.stem)]

    # Sanity check requested by the task: these three must be in the kept list.
    for required in ("dsinterrupts.md", "dsinterprocesscommunicationipc.md",
                     "dsiomaps.md"):
        status = "OK" if required in {p.name for p in kept} else "MISSING"
        print(f"required file {required}: {status}")

    print(f"\ntotal files in {SRCDIR.name}/: {len(files)}")
    print(f"kept:   {len(kept)}")
    print(f"moved:  {len(moved)}  -> {UNUSED.relative_to(ROOT)}/")
    if NDS_DIR.is_dir():
        nds_files = sorted(p for p in NDS_DIR.iterdir() if p.is_file())
        print(f"nds/ directory: {len(nds_files)} files "
              f"-> {UNUSED.relative_to(ROOT)}/nds_old/")
    else:
        print("nds/ directory: not present (nothing to move)")

    print("\nkept files:")
    for p in kept:
        print(f"  {p.name}")

    if not args.apply:
        print("\nDRY RUN — no files moved. Re-run with --apply to execute.")
        return

    UNUSED.mkdir(parents=True, exist_ok=True)
    for p in moved:
        shutil.move(str(p), str(UNUSED / p.name))
    if NDS_DIR.is_dir():
        dest = UNUSED / "nds_old"
        if dest.exists():
            sys.exit(f"refusing to overwrite existing {dest}")
        shutil.move(str(NDS_DIR), str(dest))
        print(f"\nmoved nds/ -> {dest.relative_to(ROOT)}/")
    print(f"\nAPPLIED: moved {len(moved)} files to "
          f"{UNUSED.relative_to(ROOT)}/, kept {len(kept)}.")


if __name__ == "__main__":
    main()
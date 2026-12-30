#!/usr/bin/env python3
"""Task M1c: unit test for the C-side walkability loader + collision resolver.

Loads the REAL FARM_ROOM01A.map walkability layer (the house map captured in
M1b) and checks:

  1. Layer dims: 128x64 tiles (matches the captured runtime struct).
  2. House floor plan: border walls, central room, bottom corridor/doorway
     (same sanity check as the M1b ASCII render).
  3. Gate semantics: 0 = pass, 2 = blocked (nonzero 2-bpp values all block).
  4. Resolver behaviour (simulated frames):
     - walk from the doorway into the room: not blocked, position advances;
     - walk into a wall: blocked flag set, velocity zeroed on the blocked axis;
     - slide: walking diagonally into a wall slides along the free axis.

The C resolver is exercised through a tiny harness binary built from
src/game/collision.c + walkability.c (no SDL needed).

Usage: python3 tools/test_m1c_collision.py
"""
from __future__ import annotations
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAP = os.path.join(ROOT, "extracted/fs/res/FARM_ROOM01A.map")


def build_harness():
    """Compile a small test binary against the ported collision code."""
    src = os.path.join(ROOT, "src/game")
    tmp = tempfile.mkdtemp(prefix="m1c_")
    exe = os.path.join(tmp, "m1c_test")
    harness = os.path.join(tmp, "harness.c")
    with open(harness, "w") as f:
        f.write(HARNESS_C)
    cmd = ["gcc", "-std=c11", "-Wall", "-Werror", "-I", src,
           harness, os.path.join(src, "walkability.c"),
           os.path.join(src, "collision.c"), "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    return exe


HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "walkability.h"
#include "collision.h"

static int fails = 0;
static void check(int cond, const char *what)
{
    if (!cond) { printf("FAIL: %s\n", what); fails++; }
    else       { printf("ok:   %s\n", what); }
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: %s <map>\n", argv[0]); return 2; }
    rf_walkability *w = rf_walkability_load(argv[1]);
    if (!w) { fprintf(stderr, "load failed\n"); return 2; }

    /* 1. dims */
    check(rf_walkability_width(w) == 128, "width == 128");
    check(rf_walkability_height(w) == 64, "height == 64");

    /* 2. floor plan: the room interior (cols 57-107, rows 15-49 per the M1b
     * render) is walkable; the border (row 0, col 0) is blocked. */
    check(rf_walkability_probe(w, 80, 30) == RF_WALK_PASS, "room interior passable");
    check(rf_walkability_probe(w, 0, 0) == RF_WALK_BLOCKED, "border blocked");
    check(rf_walkability_probe(w, 127, 63) == RF_WALK_BLOCKED, "corner blocked");

    /* 3. gate mapping: a blocked tile returns exactly 2 (not 1/3). */
    check(rf_walkability_probe(w, 0, 0) == 2, "blocked gate value == 2");

    /* 4. resolver: walk from the doorway (cols 81-83, rows 50-55 corridor)
     * NORTH into the room. */
    rf_collision_ent ent = { .x = 82, .z = 55, .vx = 0, .vz = -1 };
    bool blocked = rf_collision_resolve(&ent, w);
    check(!blocked, "corridor->room not blocked");
    check(ent.z == 54, "moved north one tile");

    /* walk into the top wall: (70,15) is room, (70,14) is wall (value 1). */
    ent.x = 70; ent.z = 15; ent.vx = 0; ent.vz = -1;
    blocked = rf_collision_resolve(&ent, w);
    check(blocked, "wall blocks");
    check(ent.vz == 0, "blocked axis velocity zeroed");
    check(ent.z == 15, "position unchanged when blocked");

    /* slide: walking north into a wall with a free side slides along X.
     * (91,14) room; (91,13) wall; (90,13) free -> slide west (vx = -1).
     * (ROM W slide case 0x02082a4c: probe (nx-1,nz)/(nx+1,nz), free axis gets
     * vel = -/+0x5000 = -/+1 tile. */
    ent.x = 91; ent.z = 14; ent.vx = 0; ent.vz = -1;
    blocked = rf_collision_resolve(&ent, w);
    check(blocked, "wall blocks (slide case)");
    check(ent.vx == -1, "slide applied along free axis (west)");
    check(ent.vz == 0, "blocked axis (z) zeroed");
    check(ent.x == 90 && ent.z == 14, "slid one tile west");

    rf_walkability_free(w);
    printf(fails ? "RESULT: FAIL (%d)\n" : "RESULT: PASS\n", fails);
    return fails ? 1 : 0;
}
"""


def main():
    if not os.path.exists(MAP):
        print(f"SKIP: {MAP} not found (run M0 pipeline first)")
        return 0
    exe = build_harness()
    r = subprocess.run([exe, MAP], capture_output=True, text=True)
    print(r.stdout, end="")
    if r.stderr:
        print(r.stderr, end="", file=sys.stderr)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())

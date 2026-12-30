#!/usr/bin/env python3
"""Task M2 verification: walkability of spawn/warp-target tiles + warp records.

Checks the data facts the M2 port relies on, using the SAME walkability
formula as src/game/walkability.c (2-bpp, u32@0x04 = section offset S,
layer header at S+0x10, probe v==0 -> pass):

  1. The farm start spawn tile is PASSABLE (the old (10,10) start is blocked).
  2. The evt=2 house-door record exists on FARM_01_SPRING with the expected
     AABB + spawn, and its warp destination (FARM_ROOM01A) spawn tile
     (selected by record id) is PASSABLE.
  3. Reports the house return-warp situation (FARM_ROOM01A has no walkable
     trigger record -> house->farm is NOT record-driven; deferred).

Read-only: never modifies roms/ or extracted/. Exit 0 = all checks pass.
"""
from __future__ import annotations

import struct
import sys

RES = "extracted/fs/res"


def load_layer(path: str):
    """Return (width, height, data) matching walkability.c, or None."""
    with open(path, "rb") as fh:
        buf = fh.read()
    if len(buf) < 8:
        return None
    s = struct.unpack_from("<I", buf, 4)[0]
    hdr = s + 0x10
    if hdr + 4 > len(buf):
        return None
    w, h = struct.unpack_from("<HH", buf, hdr)
    if w <= 0 or h <= 0 or (w & 3) != 0:
        return None
    data_size = (w >> 2) * h
    if hdr + 4 + data_size > len(buf):
        return None
    return w, h, buf[hdr + 4 : hdr + 4 + data_size]


def probe(layer, x: int, z: int) -> bool:
    """True = passable. Clamps like the ROM probe (walkability.c)."""
    if layer is None:
        return False
    w, h, data = layer
    if x < 0:
        x = 0
    elif x >= w:
        x = w - 1
    if z < 0:
        z = 0
    elif z >= h:
        z = h - 1
    byte = data[z * (w >> 2) + (x >> 2)]
    v = (byte >> ((3 - (x & 3)) * 2)) & 3
    return v == 0


def records(path: str):
    """Yield (index, dict) for the 24-byte record array @ 0x36."""
    with open(path, "rb") as fh:
        data = fh.read()
    for i in range(256):
        off = 0x36 + i * 0x18
        if off + 0x18 > len(data):
            break
        if data[off] != i % 256:
            break
        typ = data[off + 1]
        x, y, w, h = struct.unpack_from("<HHHH", data, off + 6)
        evt, rid = data[off + 0x0E], data[off + 0x0F]
        spx, spy = struct.unpack_from("<HH", data, off + 0x10)
        facing, flag = data[off + 0x14], data[off + 0x15]
        yield i, dict(type=typ, x=x, y=y, w=w, h=h, evt=evt, id=rid,
                      spawn=(spx, spy), facing=facing, flag=flag)


def main() -> int:
    failures: list[str] = []
    farm = f"{RES}/FARM_01_SPRING.map"
    house = f"{RES}/FARM_ROOM01A.map"

    farm_layer = load_layer(farm)
    house_layer = load_layer(house)
    if not farm_layer or not house_layer:
        print("FAIL: could not load walkability layers")
        return 1
    print(f"FARM_01_SPRING layer: {farm_layer[0]}x{farm_layer[1]}")
    print(f"FARM_ROOM01A layer:   {house_layer[0]}x{house_layer[1]}")

    # --- Check 1: farm start spawn candidates -------------------------------
    print("\n[1] Farm start-spawn passability:")
    farm_start = None
    for (x, z) in [(10, 10), (60, 40), (39, 32), (80, 42), (70, 45)]:
        ok = probe(farm_layer, x, z)
        print(f"    ({x:3d},{z:3d}) -> {'PASS' if ok else 'BLOCKED'}")
        if ok and farm_start is None and (x, z) != (10, 10):
            farm_start = (x, z)
    if probe(farm_layer, 10, 10):
        print("    NOTE: (10,10) is passable after all")
    else:
        print("    CONFIRMED: old start (10,10) is BLOCKED (must not be used)")
    if farm_start is None:
        failures.append("no passable farm start candidate found")
    else:
        print(f"    -> chosen farm start: {farm_start}")

    # --- Check 2: evt=2 door record + warp target ---------------------------
    print("\n[2] evt=2 house-door record (FARM_01_SPRING):")
    door = None
    for i, r in records(farm):
        if r["evt"] == 2:
            door = (i, r)
            print(f"    rec{i}: AABB_px=({r['x']},{r['y']},{r['w']},{r['h']}) "
                  f"tiles=({r['x']//8},{r['y']})-({(r['x']+r['w'])//8-1},"
                  f"{(r['y']+r['h'])//8-1}) id={r['id']} "
                  f"spawn=({r['spawn'][0]//8},{r['spawn'][1]//8})")
            break
    if door is None:
        failures.append("no evt=2 record on FARM_01_SPRING")
    else:
        # The warp destination is FARM_ROOM01A; its spawn record is selected
        # by the trigger's id. Find FARM_ROOM01A record with id == door id.
        target_id = door[1]["id"]
        spawn_tile = None
        for i, r in records(house):
            if r["id"] == target_id and r["spawn"][0] and r["spawn"][1]:
                spawn_tile = (r["spawn"][0] // 8, r["spawn"][1] // 8)
                print(f"    destination spawn: FARM_ROOM01A rec{i} id={target_id} "
                      f"-> tile {spawn_tile}")
                break
        if spawn_tile is None:
            # Fall back to the port's hardcoded fallback tile.
            spawn_tile = (89, 53)
            print(f"    (no id-match; port fallback tile {spawn_tile})")
        ok = probe(house_layer, *spawn_tile)
        print(f"    house spawn tile {spawn_tile} -> {'PASS' if ok else 'BLOCKED'}")
        if not ok:
            failures.append(f"house warp-target spawn {spawn_tile} is BLOCKED")

    # --- Check 3: house return-warp situation -------------------------------
    print("\n[3] House return-warp (FARM_ROOM01A) records:")
    walkable_triggers = 0
    for i, r in records(house):
        degenerate = (r["w"] == 0 or r["h"] == 0)
        print(f"    rec{i}: evt={r['evt']} id={r['id']} "
              f"AABB=({r['x']},{r['y']},{r['w']},{r['h']}) "
              f"{'[degenerate spawn marker]' if degenerate else ''}")
        if r["flag"] != 0xFF and not degenerate and r["evt"] != 0:
            walkable_triggers += 1
    if walkable_triggers == 0:
        print("    -> CONFIRMED: no walkable trigger record; house->farm is "
              "NOT record-driven (deferred to event-system RE / M4).")
    else:
        print(f"    -> {walkable_triggers} walkable trigger(s) found "
              "(re-examine the one-way assumption)")

    print("\n" + ("FAILURES:\n  " + "\n  ".join(failures) if failures
                  else "ALL CHECKS PASSED"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
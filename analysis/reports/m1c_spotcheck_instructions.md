# Task M1c: Emulator Spot-Check Instructions

**Goal**: verify the ported collision code against the real game at runtime.
Two things to confirm:

1. **Data source**: the walkability layer the ROM uses is byte-for-byte the
   data the port's loader reads from the `.map` file (M1b formula).
2. **Blocking chain**: when the player walks into a wall, the ROM gate blocks
   (probe returns 2) and the slide resolver fires — matching the port's
   resolver semantics.

## Prerequisites

- DeSmuME custom build at `/home/gigabyte/desmume/desmume/src/frontend/posix/build/cli/desmume-cli`
- `gdb` (any recent version)
- ROM at `roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds`
- `extracted/` populated (M0 pipeline)

## Step 1 — Run the capture

```sh
python3 tools/m1c_spotcheck.py --timeout 300
```

This launches DeSmuME, attaches gdb, and sets a Z0 breakpoint at the probe
call `0x020826dc`. Watch the trace log:

```sh
tail -f analysis/reports/m1c_spotcheck_trace.log
```

## Step 2 — Play

Once the DeSmuME window appears (give it a few seconds to boot):

1. **Click the DeSmuME window** so it has keyboard focus.
2. Boot to a **MAP** (the farm or your house — any outdoor/indoor area).
3. **Walk around** for a few seconds (arrow keys = D-pad).
4. **Walk into a wall** and hold the direction against it for ~5 seconds.
   The trace logs every probe hit; we want to see the probe fire repeatedly
   while you're pressed against the wall (that's the resolver probing the
   blocked tile).
5. Wait for the trace to finish (or press Ctrl+C in the terminal running the
   script).

## Step 3 — Verify

The script prints:

- The captured layer dims + size.
- Whether the captured layer matches a `.map` file byte-for-byte (the
  M1b formula). **PASS** means the port reads the same data the ROM uses.
- The number of probe hits + their coordinate ranges.

If the layer matches and you saw probes fire while wall-pressed, the
spot-check is complete. The port's resolver (unit-tested 15/15) implements
the same semantics.

## Known DeSmuME quirks (from M1a/M1b)

- The stub has **no detach packet** — the script kills DeSmuME after gdb exits.
- **Watchpoints are broken** on this stub; only Z0 instruction breakpoints work.
- The emulator may exit when the trace budget is reached — that's normal.
- If the emulator crashes or the trace is empty, check that you reached a MAP
  and walked (the probe only fires on player-vs-terrain checks on a map).

## What "done" looks like

- `m1c_spotcheck.py` prints `MATCH: captured layer == <map> (byte-for-byte)`.
- The trace log shows probe hits with coordinates inside the map's tile range.
- (Optional) The trace log shows repeated probes at the same coordinates while
  you hold against a wall — that's the resolver confirming the block.

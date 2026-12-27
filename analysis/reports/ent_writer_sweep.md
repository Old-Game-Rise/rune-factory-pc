# Entity-position writer sweep (Task L4 Phase 2h)

**Date**: 2026-12-27 · **Status**: writer NOT isolated; dynamic route unstable.

## Method
- Static: `tools/EntWriter.java` (headless Ghidra, base-0 import). Two tiers:
  - T1 (strong): reg loaded from `[reg,#0x28]` (entity from ctx+0x28) AND that
    reg stores +0x00/+0x08 and loads +0x10.
  - T2 (weak): shape only (store +0/+8, load +0x10), any reg.
- Headless addr = runtime − 0x02000000; report/MCP addr = runtime + 0x800.
- Dynamic: `tools/trace_candidate_bp.py` (SW breakpoints on candidates +
  per-frame map-update anchor); `tools/trace_ent_memdiff.py` (1-bp window dump).

## Result
- **T1_COUNT = 0**: the writer does NOT load the entity from ctx+0x28 in-body;
  it receives the entity as an argument. Strong filter finds nothing.
- **T2_COUNT = 19** (same list as before). Verified false positives:
  `0x000cdf80` (tiling scroll), `0x000a0100` (struct init).
- **Dynamic instability**: 1-breakpoint anchor trace works (363 frames/6 s).
  6-breakpoint set died at frame 1; a subsequent 3-breakpoint run never
  attached and **froze melonDS** (user-reported). melonDS GDB stub is not
  reliable for multi-SW-breakpoint tracing (consistent with Phase 2g
  watchpoint crash). Do not rely on multi-bp traces.

## Conclusion
Static shape heuristics are too broad (19 weak candidates) and the strong
data-flow filter is empty because the writer takes the entity as an argument.
The writer is most likely a callee of the per-frame path (map update / scene
machine / frame tick) that receives `ent` in a register. Next step options:
(a) enumerate callers of the 17 unverified T2 candidates and keep those reached
from the per-frame path; (b) single-breakpoint cycle (anchor + 1 candidate per
run) once melonDS is restarted; (c) defer terrain collision and prototype.

**Confidence**: low. Do not rename/claim any candidate as the writer until
confirmed.
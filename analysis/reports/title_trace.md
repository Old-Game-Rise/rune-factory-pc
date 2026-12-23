# Title-Screen FS File-Open Trace (Task I6b)

Dynamic trace of the file opens the game performs from boot until the title
screen is fully loaded, captured via the melonDS GDB stub in batch mode.

## Method

- **Breakpoints** (from I6a static map, `analysis/reports/fs_function_map.md`):
  - `FS_ConvertPathToFileID` @ `0x020b94e8` — logs r1 as a path string (`PATH2ID`)
  - `FS_OpenFileFast` @ `0x020b9414` — logs r1 (archive ptr) and r2 (file_id) (`OPENFAST`)
- **Tooling**: `tools/trace_title.py` (GDB Python stop-handler tracer) driven by
  `tools/run_title_trace.sh` (launches melonDS, attaches gdb on ARM9 port 3335,
  traces for N seconds, detaches/kills). ID→path resolution:
  `tools/map_trace_ids.py` against `extracted/fs/manifest.json`.
- **Raw data**: `analysis/reports/title_trace_raw.log` (+ gdb stderr in
  `title_trace_raw.log.gdb`).
- **Safety**: only gdb connected (raw sockets poison the stub); all memory reads
  ≤96 bytes (bulk reads freeze the stub); no raw 0x03 sent.

## Caveats observed

1. **Intro animation gates the title load.** The game plays a long intro
   (`res/scr1_audio_stereo.vx`, 8.9 MB) after the logos. Title-screen resources
   are NOT opened until the intro is skipped/finishes. A 60 s run without
   skipping captured only the first 10 opens; runs with the intro skipped
   captured the full 30-open sequence. **The user must skip the intro during
   the trace.**
2. melonDS pauses the CPU while gdb is attached (expected); `continue` resumes.
3. melonDS **segfaults on shutdown** when killed (SIGTERM) — trace data is
   unaffected (log fully written before the kill); no stray processes remain.
   Cosmetic; worth noting for reproducibility.
4. The in-script time expiry only fires on a breakpoint hit; when the title
   screen goes idle the runner's `timeout` bounds the run (gdb rc=124). Harmless.

## Traced sequence (intro skipped; 120 s run)

All opens come from a single archive pointer `0x022c76bc` (BSS global — the
"rom" cartridge archive; cf. `rom:/` paths in overlay_0). file_id → path via
manifest.

| t (s) | file_id | path | size | phase |
|------:|--------:|------|-----:|-------|
| 0.06 | 137 | res/ActimagineOriginal.NCLR | 552 | boot logo |
| 0.06 | 136 | res/ActimagineOriginal.NCGR | 24640 | boot logo |
| 0.08 | 138 | res/ActimagineOriginal.NSCR | 1572 | boot logo |
| 0.08 | 4528 | res/n_logo.NCLR | 552 | boot logo |
| 0.08 | 4527 | res/n_logo.NCGR | 24640 | boot logo |
| 0.10 | 4529 | res/n_logo.NSCR | 2084 | boot logo |
| 3.73 | 4977 | res/scr1_audio_stereo.vx | 8892392 | intro (PATH2ID→open) |
| 3.78 | 5069 | res/title_bgC.NCLR | 552 | intro / title bg C |
| 3.78 | 5068 | res/title_bgC.NCGR | 49216 | intro / title bg C |
| 3.81 | 5070 | res/title_bgC.NSCR | 2084 | intro / title bg C |
| — | | *(intro animation playing; user skips)* | | |
| 22.69 | 4912 | res/rfTxtCardError.bin | 138 | title text bank |
| 23.16 | 5063 | res/title_bgB01.NCLR | 552 | title bg B |
| 23.16 | 5065 | res/title_bgB02.NCLR | 552 | title bg B |
| 23.16 | 5062 | res/title_bgB.NCGR | 65600 | title bg B |
| 23.21 | 5064 | res/title_bgB01.NSCR | 2084 | title bg B |
| 23.21 | 5066 | res/title_bgB02.NSCR | 2084 | title bg B |
| 23.21 | 5067 | res/title_bgB03.NSCR | 2084 | title bg B |
| 23.22 | 5057 | res/title_bgA01.NCLR | 552 | title bg A |
| 23.22 | 5059 | res/title_bgA02.NCLR | 552 | title bg A |
| 23.22 | 5056 | res/title_bgA.NCGR | 65600 | title bg A |
| 23.26 | 5060 | res/title_bgA02.NSCR | 2084 | title bg A |
| 23.27 | 5058 | res/title_bgA01.NSCR | 2084 | title bg A |
| 23.27 | 4789 | res/obj_title_menu01.NCLR | 90 | title menu obj |
| 23.27 | 4785 | res/obj_title_bgA.NCLR | 328 | title menu obj |
| 23.27 | 4786 | res/obj_title_menu01.NANR | 210 | title menu obj |
| 23.28 | 4787 | res/obj_title_menu01.NCER | 442 | title menu obj |
| 23.28 | 4788 | res/obj_title_menu01.NCGR | 1968 | title menu obj |
| 23.28 | 4783 | res/obj_title_bgA.NCER | 267 | title menu obj |
| 23.28 | 4784 | res/obj_title_bgA.NCGR | 12336 | title menu obj |
| 23.31 | 4982 | res/sound_data.sdat | 7889983 | sound bank (last) |

**31 events: 30 × FS_OpenFileFast + 1 × FS_ConvertPathToFileID** (the PATH2ID
for `scr1_audio_stereo.vx`, id 4977, is immediately followed by the matching
OPENFAST — confirming the `FS_OpenFile` = ConvertPathToFileID → OpenFileFast
chain from I6a).

## Phases

1. **Boot logos (0.06–0.10 s)**: Actimagine (dev) logo + Nintendo logo
   (NCGR/NCLR/NSCR triads).
2. **Intro (3.7–~22 s)**: `scr1_audio_stereo.vx` opened by path, then title
   background layer C. Intro movie plays (gated — see caveat 1).
3. **Title assembly (~22.7–23.3 s, after skip)**: text bank (`rfTxtCardError`),
   background layers B and A, title menu/background 3D objects, and finally the
   7.9 MB `sound_data.sdat` sound bank. Title screen then idles (no further
   opens until input).

## Reproducibility

Two independent runs with the intro skipped (30 s and 120 s limits) produced
the **identical 30-open sequence** (timestamps differ only by intro-skip
timing). The un-skipped 60 s run reproduced only the first 10 opens, confirming
the intro gate.

## Limitations / next

- `FS_OpenFileDirect` (`0x020b9490`) and directory listings were not traced;
  title resources appear to use only path→id + OpenFileFast.
- Opens occurring before gdb attached (~boot) are not captured; attachment was
  early enough to catch the first logo opens.
- file_id semantics: r2 at `FS_OpenFileFast` entry = manifest `file_id`
  (verified: all 30 ids resolve uniquely). r1 = archive pointer (constant here).
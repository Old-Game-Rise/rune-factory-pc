# Audio Format Analysis (Task L8)

## Source container: `res/sound_data.sdat` (file_id 4982)

- **ROM offset**: 0x6b95100, size 7,889,983 bytes (from `extracted/fs/manifest.json`).
- **Format**: Standard Nintendo SDAT v1.00 (same as all other first-party DS games).
- **Byte order**: 0xFEFF (little-endian).
- **Header blocks** (from SDAT+0):
  - SYMB @ 0x40 + 11799 bytes
  - INFO @ 0x2e58 + 10712 bytes
  - FAT @ 0x5830 + 10412 bytes
  - FILE @ 0x80dc + 7,856,996 bytes

## FAT layout (verified)

**16-byte entries**: `off` (u32, absolute from SDAT+0), `size` (u32), 8 zero bytes.

**Proof**: `(fat_sz - 12) / 650 = 16.0` exactly. GBATEK's "N*(4+4+8)" notation
implies 12-byte entries but the actual data uses 16 (the extra 4 bytes are
likely a reserved field or alignment padding).

**Offsets are ABSOLUTE**, not FILE-block-relative. Verification: FAT[0].off = 0x8100
→ `SSEQ` magic at absolute address 0x8100.

## Content inventory

- **SSEQ** (sequencer streams): 111 names, 104 files (SEQ_OPENING…SEQ_LASTBOSS,
  SE_* SFX sequences). These contain note/event data for the NDS hardware sound
  engine. Full sequencer playback would require implementing the entire NDS sound
  hardware chain (sequencer → APU → mixer). **Out of scope for L8**.

- **SSAR** (sound archive): 1 entry.

- **SBNK** (sound banks): 39 banks (Bgm_*). Each contains instrument/waveform
  definitions for sequencer playback.

- **SWAR** (sample waves): 2 banks:
  - `Bgm_MAIN_ARC` (fid=144 @ 0x3dd20, 121 samples)
  - `WAVE_SE` (fid=145 @ 0x1b77a0) — one-shot SFX samples

- **STRM** (streamed audio): 506 names, 504 files (STRM_* SFX/voices, some names
  alias same fid). These are PCM audio streams (IMA-ADPCM compressed).

- **Player/Group/Player2 lists**: metadata for sequencer playback organization.

## Info entries

- **SSEQ**: 12 bytes (fid u16, unk u16, bnk u16, vol u8, cpr u8, ppr u8, ply u8,
  unk u16).
- **STRM**: (fid u16, unk u16, vol u8, pri u8, ply u8, 5 reserved).

## STRM block structure (verified)

**HEAD block content** at offset **0x18** within the STRM file (not via pointer at
0x10 — reading 0x10 gives garbage). Fields relative to HEAD content start:

| Offset | Field | Type | Notes |
|--------|-------|------|-------|
| 0x00 | type | u8 | 2 = IMA-ADPCM |
| 0x01 | loop | u8 | Loop flag |
| 0x02 | ch | u8 | Channels (1 = mono) |
| 0x04 | rate | u16 | Sample rate (Hz) |
| 0x06 | time | u16 | Duration hint |
| 0x08 | loopoff | u32 | Loop start offset |
| 0x0c | nsamples | u32 | Total samples |
| 0x10 | wave_off | u32 | Offset to wave data (= 0x68) |
| 0x14 | nblk | u32 | Number of blocks |
| 0x18 | blen | u32 | Block length (bytes, = 512) |
| 0x1c | spb | u32 | Samples per block |
| 0x20 | lblen | u32 | Last block length (bytes) |
| 0x24 | lspb | u32 | Last block samples per block |

**Multi-block decode**: Each block is decoded separately with:
- 4-byte header per block: `[samples u16][predictor i16]`
- Per-block predictor/step reset (each block has its own ADPCM state)
- Last block uses `lblen` instead of `blen`

**Single-stream decode fails**: Decoding as one continuous stream causes drift to
DC offset (mean 5768 vs correct 1305 for STRM_FISH_HIT). Per-block decode is
mandatory.

## IMA-ADPCM decoder (fixed)

**Step-index update**: `step_index += INDEX_TABLE[nibble & 7]` where
`INDEX_TABLE = [-1,-1,-1,-1,2,4,6,8]` (clamp 0..88).

**Critical bug**: The initially used `(nibble&7)-4` was wrong → produced flat/DC
audio. The standard 89-entry STEP_TABLE is correct.

**SWAR decode**: Pass `db[4:]` to `decode_ima_adpcm()` (the 4-byte header contains
predictor info, but for SWAR we ignore it and use default predictor 0). Do NOT
double-skip the header (causes garbage output, mean=-31994).

## Converter: `tools/convert_sdat.py`

**Output**: `converted/audio/` (643 files, ~29 MB):
- All STRM files → WAV (PCM16 mono)
- All SWAR samples → WAV (PCM16 mono)
- SSEQ dumped only as hex (`--sseq` flag) — no sequencer implemented

**Quality checks** (verified):
- Per-block STRM decode: STRM_FISH_HIT n=18114 mean=1305 rms=4729
- SWAR Bgm_MAIN_ARC_001: mean=-534 rms=771
- Clipping < 0.5% across all files

**Usage**: `python3 tools/convert_sdat.py` (reads from `extracted/fs/res/sound_data.sdat`,
writes to `converted/audio/`).

## Port implementation: `src/pal/audio.{h,c}`

**Backend**: SDL2 audio with 8-channel pool.

**Features**:
- WAV loader: mono 16-bit PCM only (convert_sdat.py output format)
- Linear-interpolation resampling from any source rate to device rate (44100 Hz)
- BGM channel (channel 0, looping) + 7 SFX channels (non-looping)
- Graceful degradation: if no audio device, game runs silently

**API** (exposed via `rf/pal.h`):
- `rf_audio_init(err, err_size)` — initialize SDL audio subsystem
- `rf_audio_shutdown()` — cleanup
- `rf_audio_play_bgm(wav_path)` — play looping BGM on channel 0
- `rf_audio_play_sfx(wav_path)` — play one-shot SFX on free channel
- `rf_audio_stop_all()` — stop all channels
- `rf_audio_enabled()` — check if audio is available

**Wiring** (Task L8):
- `src/pal/linux/pal_linux.c`: audio init in `rf_pal_init`, shutdown in
  `rf_pal_shutdown`. Failure tolerated (prints "audio disabled" warning).
- `src/game/main.c`:
  - BGM: plays `Bgm_MAIN_ARC_001.wav` on startup (fallback to 000)
  - SFX: `STRM_FISH_HIT.wav` on menu cursor move + trigger events
- `src/core/core.h`: added `menu_cursor_move` hook to `rf_game_context`
- `src/core/scene_machine.c`: invokes `menu_cursor_move` hook when cursor changes

## Testing

**Build**: Clean (-Werror).
**Smoke test**: `SDL_AUDIODRIVER=dummy ./build/src/game/rf` → "AUDIO: BGM playing"
appears in log. Full test: `tools/test_audio.c` (not committed, pattern follows
`tools/test_savegame.c`).

**Unit test** (verified manually):
- `rf_audio_init` succeeds with dummy driver
- `rf_audio_play_bgm` returns true, loads WAV correctly
- `rf_audio_play_sfx` returns true, plays on available channel
- `rf_audio_stop_all` clears all channels
- `rf_audio_shutdown` cleans up

## Limitations / Future work

1. **SSEQ sequencer**: Not implemented. The 111 SSEQ files (SEQ_OPENING,
   SEQ_BATTLE, SE_* SFX) contain note/event data for the NDS hardware sound
   engine. Full playback would require:
   - Sequencer interpreter (event stream → notes/instruments)
   - Instrument/waveform synthesis (SBNK data)
   - APU mixer emulation
   This is a major subsystem (estimate: 500-1000 LOC + extensive RE of the
   NDS sound hardware). **Deferred to a future task**.

2. **Volume/mixing**: Current implementation uses fixed volume (BGM 100, SFX 128).
   Original game has per-track volume control via SDAT info entries. Future:
   parse volume fields and apply during mixing.

3. **Streaming**: Current implementation loads entire WAV into memory. Original
   game streams STRM data from ROM on-the-fly. Future: implement streaming for
   large BGM tracks to reduce memory footprint.

4. **Resampling quality**: Linear interpolation is adequate for prototype but
   causes aliasing on high-frequency content. Future: use proper resampling
   (e.g. speex_resampler or libsamplerate).

## Evidence

- **SDAT structure**: Verified by `tools/parse_sdat.py` (block walking, FAT parsing).
- **FAT layout**: `(fat_sz-12)/650 = 16.0` exact; FAT[0].off=0x8100 → SSEQ magic.
- **STRM HEAD offset**: Reading 0x10 gives garbage; reading 0x18 gives valid HEAD.
- **Multi-block decode**: Single-stream decode drifts to DC (mean 5768); per-block
  gives correct mean (1305).
- **IMA-ADPCM step table**: `INDEX_TABLE[nibble&7]` gives correct audio;
  `(nibble&7)-4` gives flat/DC.
- **WAV loader bug**: Initial code read RIFF+WAVE without skipping size field;
  fixed to read RIFF + u32 size + WAVE.
- **Converter output**: 643 files, quality checks pass (mean/rms/clipping stats).

## References

- GBATEK: SDAT format description (docs/reference/raw/gbatek/)
- NitroSDK sound library: docs/reference/raw/projects/fossil-fighters-decomp/
  libs/nitrosdk/src/sd/ (not fully RE'd, used for structure hints)
- convert_sdat.py: self-contained converter (no external deps beyond Python stdlib)
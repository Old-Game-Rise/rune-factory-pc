/*
 * Audio backend — Task L8 (optional/nice-to-have).
 *
 * The NDS original streams all audio from a single Nintendo SDAT container
 * (res/sound_data.sdat, file_id 4982): BGM via SSEQ sequencer streams
 * (SWAR/STRM), SFX via SSEQ + WAVE samples. Full RE of the container and the
 * IMA-ADPCM decoder live in tools/convert_sdat.py and
 * analysis/reports/audio_format.md; this port plays the converted PCM WAV
 * files under converted/audio (mono 16-bit) instead.
 *
 * Backend: SDL2 audio with a small channel pool. Game code must not call
 * SDL directly; this module is the PAL boundary (include/rf/pal.h exposes
 * the same API surface for the game).
 */
#ifndef RF_AUDIO_H
#define RF_AUDIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Initialize the audio backend (SDL audio subsystem + channel pool).
 * Returns false and sets *err (up to err_size bytes) on failure. Safe to
 * call even when no audio device exists (caller may disable audio then). */
bool rf_audio_init(char *err, size_t err_size);

/* Shut down the audio backend. Safe to call when not initialized. */
void rf_audio_shutdown(void);

/* Play a BGM track (WAV, mono 16-bit PCM) on the BGM channel. Looping is
 * enabled. Returns true on success. Passing NULL stops the BGM. */
bool rf_audio_play_bgm(char const *wav_path);

/* Play a one-shot SFX (WAV, mono 16-bit PCM) on a free channel. Returns
 * true on success, false if no channel is available. */
bool rf_audio_play_sfx(char const *wav_path);

/* Stop all channels (BGM included). */
void rf_audio_stop_all(void);

/* True if the audio backend is initialized and usable. */
bool rf_audio_enabled(void);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_AUDIO_H */
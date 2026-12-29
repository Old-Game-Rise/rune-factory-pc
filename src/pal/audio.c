/*
 * Audio backend implementation — Task L8.
 *
 * SDL2 audio with a fixed channel pool. Each channel holds a decoded WAV
 * (mono 16-bit PCM) and a playback cursor; the SDL callback mixes active
 * channels into the output buffer. WAVs at any rate are resampled to the
 * device rate with linear interpolation. No external deps beyond SDL2/libc.
 */
#include "audio.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <SDL2/SDL.h>

#define RF_AUDIO_CHANNELS 8
#define RF_AUDIO_SAMPLE_RATE 44100

typedef struct {
    int16_t *samples; /* PCM16 mono */
    uint32_t n_samples;
    uint32_t src_rate;    /* source sample rate (Hz) */
    double pos_frac;      /* fractional read cursor in source samples */
    bool loop;
    bool active;
} rf_audio_channel;

static rf_audio_channel g_channels[RF_AUDIO_CHANNELS];
static bool g_audio_ready = false;
static SDL_AudioDeviceID g_device = 0;
static uint32_t g_device_rate = 0;

/* WAV loader: mono 16-bit PCM (convert_sdat.py output). Returns true on
 * success; caller owns *out_samples (free() it). */
static bool load_wav(char const *path, int16_t **out_samples,
                     uint32_t *out_n, uint32_t *out_rate)
{
    FILE *f = fopen(path, "rb");
    if (!f) return false;

    char riff[4], wave[4];
    uint32_t riff_size = 0;
    if (fread(riff, 1, 4, f) != 4 || fread(&riff_size, 1, 4, f) != 4 ||
        fread(wave, 1, 4, f) != 4 || memcmp(riff, "RIFF", 4) != 0 ||
        memcmp(wave, "WAVE", 4) != 0) {
        fclose(f);
        return false;
    }

    uint32_t rate = 0, bits = 0, channels = 0;
    bool have_fmt = false;
    int16_t *samples = NULL;
    uint32_t n_samples = 0;

    for (;;) {
        char id[4];
        uint32_t size = 0;
        if (fread(id, 1, 4, f) != 4) break;
        if (fread(&size, 1, 4, f) != 4) break;

        if (memcmp(id, "fmt ", 4) == 0) {
            uint16_t audio_format = 0;
            if (size < 16) break;
            if (fread(&audio_format, 2, 1, f) != 1) break;
            if (fread(&channels, 2, 1, f) != 1) break;
            if (fread(&rate, 4, 1, f) != 1) break;
            uint32_t byte_rate = 0;
            if (fread(&byte_rate, 4, 1, f) != 1) break;
            uint16_t block_align = 0;
            if (fread(&block_align, 2, 1, f) != 1) break;
            if (fread(&bits, 2, 1, f) != 1) break;
            have_fmt = true;
            if (audio_format != 1) break; /* PCM only */
            if (size > 16) {
                if (fseek(f, (long)(size - 16), SEEK_CUR) != 0) break;
            }
        } else if (memcmp(id, "data", 4) == 0) {
            if (!have_fmt || channels != 1 || bits != 16) break;
            samples = (int16_t *)malloc(size ? size : 1);
            if (!samples) break;
            if (size && fread(samples, 1, size, f) != size) {
                free(samples);
                fclose(f);
                return false;
            }
            n_samples = size / 2;
            break;
        } else {
            if (size && fseek(f, (long)size, SEEK_CUR) != 0) break;
        }
    }
    fclose(f);

    if (!samples || n_samples == 0 || rate == 0) {
        free(samples);
        return false;
    }

    *out_samples = samples;
    *out_n = n_samples;
    *out_rate = rate;
    return true;
}

static void channel_free(rf_audio_channel *ch)
{
    free(ch->samples);
    ch->samples = NULL;
    ch->n_samples = 0;
    ch->src_rate = 0;
    ch->pos_frac = 0.0;
    ch->loop = false;
    ch->active = false;
}

static void channel_start(rf_audio_channel *ch, int16_t *samples,
                          uint32_t n_samples, uint32_t src_rate, bool loop)
{
    channel_free(ch);
    ch->samples = samples; /* takes ownership */
    ch->n_samples = n_samples;
    ch->src_rate = src_rate;
    ch->pos_frac = 0.0;
    ch->loop = loop;
    ch->active = true;
}

static void sdl_audio_callback(void *userdata, Uint8 *stream, int len)
{
    (void)userdata;
    int16_t *out = (int16_t *)stream;
    int frames = len / 2;
    memset(out, 0, (size_t)len);

    for (int i = 0; i < RF_AUDIO_CHANNELS; i++) {
        rf_audio_channel *ch = &g_channels[i];
        if (!ch->active || !ch->samples) continue;

        double step = (double)ch->src_rate / (double)g_device_rate;
        if (step <= 0.0) step = 1.0;

        for (int f = 0; f < frames; f++) {
            uint32_t i0 = (uint32_t)ch->pos_frac;
            if (i0 >= ch->n_samples) {
                if (ch->loop) {
                    ch->pos_frac = 0.0;
                    i0 = 0;
                } else {
                    ch->active = false;
                    break;
                }
            }
            uint32_t i1 = i0 + 1 < ch->n_samples ? i0 + 1 : i0;
            double frac = ch->pos_frac - (double)i0;
            int32_t s = (int32_t)(ch->samples[i0] * (1.0 - frac) +
                                  ch->samples[i1] * frac);
            if (s > 32767) s = 32767;
            if (s < -32768) s = -32768;
            out[f] = (int16_t)(out[f] + s);
            ch->pos_frac += step;
        }
    }
}

bool rf_audio_init(char *err, size_t err_size)
{
    if (g_audio_ready) return true;

    if (SDL_InitSubSystem(SDL_INIT_AUDIO) < 0) {
        if (err) snprintf(err, err_size, "SDL audio init failed: %s",
                          SDL_GetError());
        return false;
    }

    SDL_AudioSpec want;
    SDL_zero(want);
    want.freq = RF_AUDIO_SAMPLE_RATE;
    want.format = AUDIO_S16SYS;
    want.channels = 1;
    want.samples = 1024;
    want.callback = sdl_audio_callback;
    want.userdata = NULL;

    g_device = SDL_OpenAudioDevice(NULL, 0, &want, NULL, 0);
    if (g_device == 0) {
        if (err) snprintf(err, err_size, "SDL_OpenAudioDevice failed: %s",
                          SDL_GetError());
        SDL_QuitSubSystem(SDL_INIT_AUDIO);
        return false;
    }

    SDL_AudioSpec obtained;
    SDL_GetAudioDeviceSpec(g_device, 0, &obtained);
    g_device_rate = obtained.freq > 0 ? (uint32_t)obtained.freq
                                      : RF_AUDIO_SAMPLE_RATE;

    for (int i = 0; i < RF_AUDIO_CHANNELS; i++) {
        memset(&g_channels[i], 0, sizeof(g_channels[i]));
    }
    g_audio_ready = true;
    SDL_PauseAudioDevice(g_device, 0);
    return true;
}

void rf_audio_shutdown(void)
{
    if (!g_audio_ready) return;
    SDL_PauseAudioDevice(g_device, 1);
    for (int i = 0; i < RF_AUDIO_CHANNELS; i++) {
        channel_free(&g_channels[i]);
    }
    SDL_CloseAudioDevice(g_device);
    g_device = 0;
    g_device_rate = 0;
    g_audio_ready = false;
    SDL_QuitSubSystem(SDL_INIT_AUDIO);
}

bool rf_audio_play_bgm(char const *wav_path)
{
    if (!g_audio_ready || !wav_path) return false;

    /* Stop previous BGM and reuse channel 0. */
    rf_audio_channel *bgm = &g_channels[0];
    channel_free(bgm);

    int16_t *samples = NULL;
    uint32_t n_samples = 0, rate = 0;
    if (!load_wav(wav_path, &samples, &n_samples, &rate)) {
        return false;
    }

    channel_start(bgm, samples, n_samples, rate, true);
    return true;
}

bool rf_audio_play_sfx(char const *wav_path)
{
    if (!g_audio_ready || !wav_path) return false;

    int16_t *samples = NULL;
    uint32_t n_samples = 0, rate = 0;
    if (!load_wav(wav_path, &samples, &n_samples, &rate)) {
        return false;
    }

    /* Find a free channel (skip BGM channel 0). */
    for (int i = 1; i < RF_AUDIO_CHANNELS; i++) {
        if (!g_channels[i].active) {
            channel_start(&g_channels[i], samples, n_samples, rate, false);
            return true;
        }
    }

    /* No free channel — drop the oldest SFX (channel 1). */
    channel_free(&g_channels[1]);
    channel_start(&g_channels[1], samples, n_samples, rate, false);
    return true;
}

void rf_audio_stop_all(void)
{
    if (!g_audio_ready) return;
    for (int i = 0; i < RF_AUDIO_CHANNELS; i++) {
        channel_free(&g_channels[i]);
    }
}

bool rf_audio_enabled(void)
{
    return g_audio_ready;
}
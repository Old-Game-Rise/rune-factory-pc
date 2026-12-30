/*
 * Platform Abstraction Layer (PAL) — Task J4 skeleton.
 *
 * The NDS original talks to fixed-function hardware through memory-mapped IO
 * (docs/memory_map.md) and to game data through the NitroSDK filesystem
 * (analysis/reports/fs_scene_integration.md). This header isolates those
 * concerns so game logic never touches platform APIs directly (PORTING.md
 * §2.2: keep game logic and data independent of platform-specific APIs).
 *
 * Every function here is a SKELETON STUB: it defines the interface and the
 * expected lifetime, not behavior. Implementations land with the Linux
 * prototype gates in PORTING.md §4.
 */
#ifndef RF_PAL_H
#define RF_PAL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "audio.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ------------------------------------------------------------------ */
/* Lifecycle                                                           */
/* ------------------------------------------------------------------ */

/* Initialize platform services (window, timer, input). Called once before
 * rf_pal_run(). Returns false and sets *err (up to err_size bytes) on
 * failure. */
bool rf_pal_init(char *err, size_t err_size);

/* Shut down platform services and release resources. */
void rf_pal_shutdown(void);

/* ------------------------------------------------------------------ */
/* Timing — replaces NDS VBlank-driven pacing (H3: VBlank IRQ is a    */
/* no-op, so the original main loop 0x02001368 is free-running).      */
/* ------------------------------------------------------------------ */

/* Wall-clock milliseconds since rf_pal_init(). Monotonic. */
uint64_t rf_pal_time_ms(void);

/* Block until the next frame boundary (target frame period in ns).
 * Returns false if the platform timer failed. */
bool rf_pal_wait_frame(uint64_t frame_period_ns);

/* ------------------------------------------------------------------ */
/* Input — replaces the polled KEY_INPUT scanner at ROM 0x02013e90    */
/* (J2: edge-detect 0x02013fb8, auto-repeat 0x02013f30). The NDS      */
/* keypad is a 16-bit active-low bitmask; rf_pal maps host keys onto   */
/* the same logical key set so recovered logic ports unchanged.        */
/* ------------------------------------------------------------------ */

/* Logical keys — the NDS KEY_INPUT bit layout, kept stable so game logic
 * recovered from the ROM can be reused verbatim. */
enum rf_key {
    RF_KEY_A       = 1u << 0,
    RF_KEY_B       = 1u << 1,
    RF_KEY_SELECT  = 1u << 2,
    RF_KEY_START   = 1u << 3,
    RF_KEY_RIGHT   = 1u << 4,
    RF_KEY_LEFT    = 1u << 5,
    RF_KEY_UP      = 1u << 6,
    RF_KEY_DOWN    = 1u << 7,
    RF_KEY_R       = 1u << 8,
    RF_KEY_L       = 1u << 9,
};

/* Keys currently held (bitmask of enum rf_key), sampled once per frame. */
uint32_t rf_pal_keys_held(void);

/* Keys that transitioned to held since the previous frame (edge). */
uint32_t rf_pal_keys_pressed(void);

/* Keys that transitioned to released since the previous frame. */
uint32_t rf_pal_keys_released(void);

/* Update input state from platform events. Must be called once per frame
 * before sampling keys. (Task K1) */
void rf_pal_update_input(void);

/* Returns true if the user has requested to quit (window close or ESC key). */
bool rf_pal_should_quit(void);

/* Task M2 (test-only): inject a held-key bitmask, overriding the physical
 * keyboard until called again with 0. Headless tests use this because
 * synthetic SDL events do not reach SDL_GetKeyboardState on this host
 * (see tools/test_scene_input.c). Not used by game code. */
void rf_pal_test_set_keys(uint32_t mask);

/* ------------------------------------------------------------------ */
/* Rendering — replaces the NDS 2D/3D dispatch found in J2            */
/* (GPU FIFO 0x04000400, DISPCNT/BG config ~0x02011700). The skeleton */
/* exposes a framebuffer-clear + present model; real backends (GL,     */
/* SDL2 renderer, DRM/KMS) plug in later without touching game code.  */
/* ------------------------------------------------------------------ */

enum rf_pixel_format {
    RF_PIXEL_RGBA8 = 0, /* 32-bit, R at lowest byte */
};

/* Begin a frame: clear the back buffer to the given color. */
void rf_render_begin(uint8_t r, uint8_t g, uint8_t b);

/* Present the back buffer to the screen and flip. */
void rf_render_end(void);

/* Update the render texture with RGBA8 buffer data (Task K2).
 * Call after rf_render_begin() and before rf_render_end(). */
void rf_render_update_texture(uint8_t const *rgba_buffer, size_t width, size_t height);

/* ------------------------------------------------------------------ */
/* Filesystem — replaces NitroSDK FS_OpenFileFast/FS_Read             */
/* (J3: open wrapper 0x02012f58 -> FS chain). The port reads converted */
/* assets from a native directory tree instead of ROM file ids.        */
/* ------------------------------------------------------------------ */

/* Opaque handle for an open asset file. */
typedef struct rf_file rf_file;

/* Open an asset by path relative to the asset root. Returns NULL on
 * failure. */
rf_file *rf_fs_open(char const *path);

/* Get file size. Returns 0 on error. */
long rf_fs_get_size(rf_file *f);

/* Read up to size bytes into buf. Returns bytes read, or (size_t)-1. */
size_t rf_fs_read(rf_file *f, void *buf, size_t size);

/* Close an open asset file. NULL is ignored. */
void rf_fs_close(rf_file *f);

/* ------------------------------------------------------------------ */
/* Assets — placeholder for the J5 converter output.                  */
/* ------------------------------------------------------------------ */

/* Set the root directory that rf_fs_open() resolves paths against.
 * Returns false if the root cannot be used. */
bool rf_assets_set_root(char const *root);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_PAL_H */

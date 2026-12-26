/*
 * Linux PAL implementation — Task J4 skeleton.
 *
 * STUB ONLY: timing uses clock_gettime; input/render/fs are placeholders.
 * Real backends (windowing, keyboard, GPU) land with the PORTING.md §4
 * gate-1 prototype. Game logic must never call these directly.
 */
#include "rf/pal.h"

#include <stdio.h>
#include <time.h>

static uint64_t g_start_ms;

bool rf_pal_init(char *err, size_t err_size)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        if (err) snprintf(err, err_size, "clock_gettime failed");
        return false;
    }
    g_start_ms = (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
    return true;
}

void rf_pal_shutdown(void)
{
}

uint64_t rf_pal_time_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    uint64_t now = (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
    return now - g_start_ms;
}

bool rf_pal_wait_frame(uint64_t frame_period_ns)
{
    struct timespec ts;
    ts.tv_sec = (time_t)(frame_period_ns / 1000000000u);
    ts.tv_nsec = (long)(frame_period_ns % 1000000000u);
    return nanosleep(&ts, NULL) == 0;
}

uint32_t rf_pal_keys_held(void)
{
    return 0; /* stub */
}

uint32_t rf_pal_keys_pressed(void)
{
    return 0; /* stub */
}

uint32_t rf_pal_keys_released(void)
{
    return 0; /* stub */
}

void rf_render_begin(uint8_t r, uint8_t g, uint8_t b)
{
    (void)r; (void)g; (void)b; /* stub */
}

void rf_render_end(void)
{
}

rf_file *rf_fs_open(char const *path)
{
    (void)path;
    return NULL; /* stub */
}

size_t rf_fs_read(rf_file *f, void *buf, size_t size)
{
    (void)f; (void)buf; (void)size;
    return (size_t)-1; /* stub */
}

void rf_fs_close(rf_file *f)
{
    (void)f; /* stub */
}

bool rf_assets_set_root(char const *root)
{
    (void)root;
    return true; /* stub */
}

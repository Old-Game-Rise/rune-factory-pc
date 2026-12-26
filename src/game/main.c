/*
 * Entry point — Task J4 skeleton + Task K1 event loop + Task K2 rendering.
 *
 * Mirrors the NDS main loop structure (J1: ROM 0x02001368):
 *   init -> load assets -> loop { poll events; frame tick; render; present } -> shutdown
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "core.h"
#include "rf/pal.h"
#include "asset.h"

#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */
#define RF_WINDOW_WIDTH 256
#define RF_WINDOW_HEIGHT 192

int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;

    char err[128];
    if (!rf_pal_init(err, sizeof(err))) {
        fprintf(stderr, "rf: PAL init failed: %s\n", err);
        return 1;
    }

    rf_game_context ctx;
    if (!rf_game_init(&ctx)) {
        fprintf(stderr, "rf: game init failed\n");
        rf_pal_shutdown();
        return 1;
    }

    /* Load the 10th anniversary logo as a test asset.
     * Use absolute path to the converted assets directory. */
    rf_asset_scene *scene = rf_asset_load("/home/gigabyte/Projects/rune-factory-pc/converted/10th_logo");
    if (!scene) {
        fprintf(stderr, "rf: failed to load test asset (10th_logo)\n");
        rf_pal_shutdown();
        return 1;
    }

    /* Allocate render buffer */
    uint8_t *render_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
    if (!render_buffer) {
        fprintf(stderr, "rf: failed to allocate render buffer\n");
        rf_asset_free(scene);
        rf_pal_shutdown();
        return 1;
    }

    /* Main event loop — runs until user quits (window close or ESC key) */
    while (!rf_pal_should_quit()) {
        /* Update input state from platform events */
        rf_pal_update_input();

        /* Begin frame (clears to dark gray) */
        rf_render_begin(0x20, 0x20, 0x20);

        /* Game logic tick */
        rf_game_tick(&ctx);

        /* Render asset into buffer */
        if (rf_asset_render(scene, render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT)) {
            /* Update SDL texture with the rendered buffer */
            rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
        }

        /* Present frame */
        rf_render_end();

        /* Wait for next frame boundary */
        rf_pal_wait_frame(RF_FRAME_PERIOD_NS);
    }

    free(render_buffer);
    rf_asset_free(scene);
    rf_pal_shutdown();
    return 0;
}

/*
 * Entry point — Task J4 skeleton + Task K1 event loop.
 *
 * Mirrors the NDS main loop structure (J1: ROM 0x02001368):
 *   init -> loop { poll events; frame tick; system tick; present } -> shutdown
 *
 * Task K1: Replaced the 3-frame headless stub with a proper event loop.
 */
#include <stdio.h>
#include <stdlib.h>

#include "core.h"
#include "rf/pal.h"

#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */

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

    /* Main event loop — runs until user quits (window close or ESC key) */
    while (!rf_pal_should_quit()) {
        /* Update input state from platform events */
        rf_pal_update_input();

        /* Begin frame (clears to dark gray) */
        rf_render_begin(0x20, 0x20, 0x20);

        /* Game logic tick */
        rf_game_tick(&ctx);

        /* Present frame */
        rf_render_end();

        /* Wait for next frame boundary */
        rf_pal_wait_frame(RF_FRAME_PERIOD_NS);
    }

    rf_pal_shutdown();
    return 0;
}

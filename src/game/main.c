/*
 * Entry point — Task J4 skeleton.
 *
 * Mirrors the NDS main loop structure (J1: ROM 0x02001368):
 *   init -> loop { frame tick; system tick; present } -> shutdown
 *
 * STUB: runs a fixed number of frames then exits so the build is
 * verifiable without a windowing backend. Gate-1 prototype (PORTING.md
 * §4) replaces this with a real event loop.
 */
#include <stdio.h>
#include <stdlib.h>

#include "core.h"
#include "rf/pal.h"

#define RF_SKELETON_FRAMES 3
#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */

int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;

    char err[64];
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

    for (int i = 0; i < RF_SKELETON_FRAMES; i++) {
        rf_render_begin(0, 0, 0);
        rf_game_tick(&ctx);
        rf_render_end();
        rf_pal_wait_frame(RF_FRAME_PERIOD_NS);
    }

    rf_pal_shutdown();
    return 0;
}

// src/reconstructed/main.c — reconstructed main loop (Phase N).
//
// The original arm9 outer main loop is not statically recoverable (no BL
// callers or data pointers to the frame tick FUN_02024824 exist in arm9;
// see analysis/reports/n1_main_loop_findings.md). This is a standard NDS
// outer-loop skeleton: init -> 60 Hz loop { poll input, run frame tick,
// present }. The frame tick (frame_tick.c) carries the reconstructed game
// state machine.
#include <stdio.h>
#include "hal/hal.h"
#include "game_ctx.h"
#include "frame_tick.h"

int main(int argc, char **argv)
{
    (void)argc; (void)argv;

    if (hal_init() != 0) return 1;
    if (hal_window_init("Rune Factory PC (reconstructed)", 512, 256) != 0) {
        hal_quit();
        return 1;
    }

    // Game context (arm9 global 0x0211b3d4 equivalent). Start in state 0.
    static GameCtx ctx;
    ctx_set_u8(&ctx, CTX_CUR_STATE, CTX_STATE_0);
    ctx_set_u8(&ctx, CTX_NEXT_STATE, CTX_STATE_0);

    setvbuf(stdout, NULL, _IONBF, 0);
    printf("Reconstructed loop: running frame tick at 60 Hz. Ctrl-C or close window to exit.\n");

    unsigned long frames = 0;
    while (1) {
        hal_begin_frame();          // poll input (HAL_KEY_*), pace start
        frame_tick(&ctx);           // reconstructed FUN_02024824 state machine
        hal_end_frame();            // present + 60 Hz pacing
        frames++;
        if ((frames % 600) == 0) {
            printf("frame %lu  state=%u next=%u\n", frames,
                   ctx_u8(&ctx, CTX_CUR_STATE), ctx_u8(&ctx, CTX_NEXT_STATE));
        }
    }

    hal_quit();
    return 0;
}

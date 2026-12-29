/*
 * Game core implementation — Task J4 skeleton + K5 scene machine.
 *
 * Scene machine ported from ROM 0x02024024 (see scene_machine.c).
 */
#include "core.h"
#include <stdio.h>

bool rf_game_init(rf_game_context *ctx)
{
    if (!ctx) return false;
    ctx->scene_state = 0;   /* Start in idle state */
    ctx->scene_next = 2;    /* Transition to map state */
    ctx->ramp_current = 0;
    ctx->ramp_target = 0;
    ctx->menu_cursor = 0;
    ctx->menu_action = NULL;
    ctx->menu_action_user = NULL;
    ctx->menu_cursor_move = NULL;
    ctx->menu_cursor_move_user = NULL;
    /* Auto-repeat thresholds from the ROM init call at 0x02025814
     * (delay=0x18=24, rate=0x1e=30 frames at 60 Hz). */
    rf_input_init(&ctx->input, RF_INPUT_REPEAT_DELAY_DEFAULT,
                  RF_INPUT_REPEAT_RATE_DEFAULT);
    ctx->frame_count = 0;
    printf("DEBUG: Game context initialized, state=%d, next=%d\n", 
           ctx->scene_state, ctx->scene_next);
    return true;
}

void rf_game_tick(rf_game_context *ctx)
{
    if (!ctx) return;
    ctx->frame_count++;
    /* Scan the keypad once per frame, mirroring the ROM frame tick at
     * 0x020250b0 (scanner 0x02013e90). The PAL supplies the active-high
     * held-key bitmask. */
    rf_input_scan(&ctx->input, rf_pal_keys_held());
    rf_game_scene_step(ctx);
}

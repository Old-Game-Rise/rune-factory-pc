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
    ctx->frame_count = 0;
    printf("DEBUG: Game context initialized, state=%d, next=%d\n", 
           ctx->scene_state, ctx->scene_next);
    return true;
}

void rf_game_tick(rf_game_context *ctx)
{
    if (!ctx) return;
    ctx->frame_count++;
    rf_game_scene_step(ctx);
}

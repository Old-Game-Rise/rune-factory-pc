/*
 * Game core implementation — Task J4 skeleton.
 *
 * Stubs mirroring the J1 control chain. Scene machine step is a no-op
 * placeholder until scene-state semantics are traced (J1 open question).
 */
#include "core.h"

bool rf_game_init(rf_game_context *ctx)
{
    if (!ctx) return false;
    ctx->scene_state = 0;
    ctx->scene_next = 0;
    ctx->ramp_current = 0;
    ctx->ramp_target = 0;
    ctx->frame_count = 0;
    return true;
}

void rf_game_tick(rf_game_context *ctx)
{
    if (!ctx) return;
    ctx->frame_count++;
    rf_game_scene_step(ctx);
}

void rf_game_scene_step(rf_game_context *ctx)
{
    /* Placeholder for ROM 0x02024024 scene machine.
     * Real implementation needs runtime trace (J1 follow-up). */
    (void)ctx;
}

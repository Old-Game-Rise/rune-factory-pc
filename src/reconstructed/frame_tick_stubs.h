// frame_tick_stubs.h — stub declarations for frame_tick.c callees.
// Each stub corresponds to an arm9 function called by FUN_02024824.
// Bodies are empty until their reconstruction task fills them.
// Mapping (arm9 addr -> stub) recorded in frame_tick.c comments.
#ifndef RF_FRAME_TICK_STUBS_H
#define RF_FRAME_TICK_STUBS_H

#include "game_ctx.h"

// Boot/intro machine (arm9 FUN_020e8488, called from state 10 / next-state 1).
void stub_boot_intro(GameCtx *ctx);
// Scene-machine update (arm9 FUN_02024024 / FUN_02024824 twin).
void stub_scene_machine(GameCtx *ctx);
// Shared scene-update block (states 3/4/6/9 common prologue).
void stub_scene_update_block(GameCtx *ctx);
// State-specific tails.
void stub_tail_3(GameCtx *ctx);  // FUN_0202c924
void stub_tail_4(GameCtx *ctx);  // FUN_020770d8
void stub_tail_6(GameCtx *ctx);  // FUN_0209c8bc
void stub_tail_9(GameCtx *ctx);  // FUN_020de308
// Map/interaction update (state 2).
void stub_map_update(GameCtx *ctx);
// Transition executor (state 7, arm9 FUN_020242a8).
void stub_transition(GameCtx *ctx);
// State 8 / 10 handlers.
void stub_state8(GameCtx *ctx);   // FUN_02021640 + scene updates
void stub_state10(GameCtx *ctx);  // FUN_020e8eb0

#endif // RF_FRAME_TICK_STUBS_H

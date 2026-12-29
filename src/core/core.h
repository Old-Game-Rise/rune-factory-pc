/*
 * Game core — platform-independent logic (Task J4 skeleton).
 *
 * Mirrors the control chain documented in J1
 * (analysis/reports/core_decompilation.md):
 *
 *   main loop (ROM 0x02001368, free-running)
 *     -> frame tick (0x02025080)
 *          -> scene machine (0x02024024, 11 states on ctx +4/+5)
 *     -> system tick (0x020208bc)
 *
 * The core owns no platform calls; everything it needs comes through
 * rf/pal.h. Scene state values below are placeholders pending runtime
 * trace work (J1 open question: scene-state semantics).
 */
#ifndef RF_CORE_H
#define RF_CORE_H

#include <stdbool.h>
#include <stdint.h>

#include "rf/pal.h"
#include "input.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Game context — the NDS original keeps this at global 0x0211b3d4 with
 * scene state at ctx+4 / next-state at ctx+5 (ldrsb in the frame tick).
 * Only the fields needed by the skeleton are defined here. */
typedef struct rf_game_context {
    /* Scene machine state (ROM 0x02024024): current + next. */
    int8_t scene_state;
    int8_t scene_next;

    /* Blend-ramp counters (J1 NEW finding): ctx+0x1258e current /
     * +0x12590 target, s16, +-1 step. Kept here as named fields. */
    int16_t ramp_current;
    int16_t ramp_target;

    /* Ported keypad input state (ROM 0x02013e90 family; Task L5). The ROM
     * keeps this at ctx+0xa000+0xf0c and scans it once per frame from the
     * frame tick (0x020250b0). */
    rf_key_state input;

    /* Menu cursor index (Task L5 demo navigation in the MENU state). */
    int menu_cursor;

    /* Menu action hook (Task L7): invoked on A press in the MENU state with
     * the cursor item index. Set by the app (main.c) to wire save/load etc.
     * without the core depending on game-side modules. */
    void (*menu_action)(struct rf_game_context *ctx, int item, void *user);
    void *menu_action_user;

    /* Menu cursor-move SFX hook (Task L8): invoked when the MENU cursor
     * changes index. Set by the app to play a UI sound; core stays
     * platform-independent. */
    void (*menu_cursor_move)(int from_item, int to_item, void *user);
    void *menu_cursor_move_user;

    uint64_t frame_count;
} rf_game_context;

/* Initialize the game core. Returns false on failure. */
bool rf_game_init(rf_game_context *ctx);

/* Run one frame of game logic (the frame-tick equivalent). */
void rf_game_tick(rf_game_context *ctx);

/* Advance the scene machine one step (placeholder for 0x02024024). */
void rf_game_scene_step(rf_game_context *ctx);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_CORE_H */

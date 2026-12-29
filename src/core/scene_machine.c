/*
 * Scene state machine — Ported from ROM 0x02024024 (Task K5).
 *
 * Original: FUN_02024824 (REA) = ROM 0x02024024
 * 11-state two-phase machine with ramp/steady phases.
 * Based on analysis in analysis/reports/core_decompilation.md §4.
 *
 * State meanings (HYPOTHESIS based on handler patterns):
 *   0 = idle/unknown
 *   1 = title screen / intro (screen setup, FUN_02027c3c)
 *   2 = main game / map mode (teardown + setup, complex initialization)
 *   3 = menu/pause (teardown, FUN_02030090 with param 0x29)
 *   4 = battle/combat (teardown, FUN_020770d8 finalizer)
 *   5 = similar to 1 (different global reference)
 *   6 = cutscene/event (teardown, FUN_0209c8bc finalizer)
 *   7 = empty handler (bare break)
 *   8 = default/fallback (FUN_020986ec, FUN_02052030)
 *   9 = similar to 3 (teardown + FUN_020de308)
 *  10 = special (clear ramp, FUN_020e8eb0)
 *  11 = alias of 10 (unreachable via guarded dispatch)
 */

#include "core.h"
#include <stdio.h>
#include <inttypes.h>  /* For PRIu64 */

/* Scene state values (from ROM ctx+4 and ctx+5) */
#define SCENE_STATE_IDLE       0
#define SCENE_STATE_TITLE      1
#define SCENE_STATE_MAP        2
#define SCENE_STATE_MENU       3
#define SCENE_STATE_BATTLE     4
#define SCENE_STATE_TITLE_ALT  5
#define SCENE_STATE_CUTSCENE   6
#define SCENE_STATE_EMPTY      7
#define SCENE_STATE_DEFAULT    8
#define SCENE_STATE_MENU_ALT   9
#define SCENE_STATE_SPECIAL    10
#define SCENE_STATE_SPECIAL_ALT 11

/* Ramp counter offsets in game context */
#define CTX_RAMP_CURRENT   0x1258e  /* s16, current blend ramp value */
#define CTX_RAMP_TARGET    0x12590  /* s16, target blend ramp value */
#define CTX_SCENE_STATE    4        /* current scene state */
#define CTX_SCENE_NEXT     5        /* next scene state */
#define CTX_COMMIT_FLAG    0x18     /* commit flag */

/* Forward declarations for handler stubs */
static void scene_ramp_handler_title(rf_game_context *ctx);
static void scene_ramp_handler_map(rf_game_context *ctx);
static void scene_ramp_handler_menu(rf_game_context *ctx);
static void scene_ramp_handler_battle(rf_game_context *ctx);
static void scene_ramp_handler_title_alt(rf_game_context *ctx);
static void scene_ramp_handler_cutscene(rf_game_context *ctx);
static void scene_ramp_handler_empty(rf_game_context *ctx);
static void scene_ramp_handler_default(rf_game_context *ctx);
static void scene_ramp_handler_menu_alt(rf_game_context *ctx);
static void scene_ramp_handler_special(rf_game_context *ctx);

static void scene_steady_handler_title(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_map(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_menu(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_battle(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_title_alt(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_cutscene(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_empty(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_default(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_menu_alt(rf_game_context *ctx, int ramp_flag);
static void scene_steady_handler_special(rf_game_context *ctx, int ramp_flag);

/* Shared teardown block (cases 3/4/6/9) */
static void scene_teardown_common(rf_game_context *ctx)
{
    (void)ctx;  /* Stub: Original calls multiple cleanup functions */
    /* FUN_020dd238, FUN_020e7ce8, FUN_020b5030, FUN_02043c1c, FUN_020a1728 */
    /* Conditional frees on ctx+0xc51c sub-objects */
    /* This is a placeholder for the actual teardown logic */
}

/* Blend ramp step: move current toward target by ±1 */
static void blend_ramp_step(rf_game_context *ctx)
{
    if (ctx->ramp_current < ctx->ramp_target) {
        ctx->ramp_current++;
    } else if (ctx->ramp_current > ctx->ramp_target) {
        ctx->ramp_current--;
    }
    
    /* Mirror to *context+0x1258a (original behavior) */
    /* Stub: not implemented yet */
}

/* Commit: set current state = next state, set commit flag */
static void scene_commit(rf_game_context *ctx)
{
    ctx->scene_state = ctx->scene_next;
    /* Commit flag not in our struct yet - stub */
}

/* Scene-exit pattern: set next=2, ramp target=0 or -16, clear +0x20 */
__attribute__((unused))
static void scene_exit_to_map(rf_game_context *ctx, int ramp_target)
{
    ctx->scene_next = SCENE_STATE_MAP;
    ctx->ramp_target = (int16_t)ramp_target;  /* 0 or -16 (0xfff0) */
    /* Clear +0x20 (stub - not in our struct) */
}

void rf_game_scene_step(rf_game_context *ctx)
{
    if (!ctx) return;
    
    int ramp_flag = 0;
    
    /* === RAMP PHASE === */
    if (ctx->scene_state != ctx->scene_next) {
        /* Transition in progress */
        if (ctx->ramp_current != ctx->ramp_target) {
            /* Blend ramp step */
            blend_ramp_step(ctx);
            ramp_flag = 1;
            return;  /* Wait for ramp to complete */
        }
        
        /* Ramp complete, execute transition handler */
        switch (ctx->scene_next) {
            case SCENE_STATE_TITLE:
                scene_ramp_handler_title(ctx);
                break;
            case SCENE_STATE_MAP:
                scene_ramp_handler_map(ctx);
                break;
            case SCENE_STATE_MENU:
                scene_ramp_handler_menu(ctx);
                break;
            case SCENE_STATE_BATTLE:
                scene_ramp_handler_battle(ctx);
                break;
            case SCENE_STATE_TITLE_ALT:
                scene_ramp_handler_title_alt(ctx);
                break;
            case SCENE_STATE_CUTSCENE:
                scene_ramp_handler_cutscene(ctx);
                break;
            case SCENE_STATE_EMPTY:
                scene_ramp_handler_empty(ctx);
                break;
            case SCENE_STATE_DEFAULT:
                scene_ramp_handler_default(ctx);
                break;
            case SCENE_STATE_MENU_ALT:
                scene_ramp_handler_menu_alt(ctx);
                break;
            case SCENE_STATE_SPECIAL:
            case SCENE_STATE_SPECIAL_ALT:
                scene_ramp_handler_special(ctx);
                break;
            default:
                /* Unknown state, treat as default */
                scene_ramp_handler_default(ctx);
                break;
        }
        
        /* Commit: cur = next */
        scene_commit(ctx);
    } else {
        /* === STEADY PHASE === */
        /* Re-check ramp counters (in case they changed) */
        if (ctx->ramp_current != ctx->ramp_target) {
            blend_ramp_step(ctx);
            ramp_flag = 1;
            return;
        }
        
        /* Execute steady-state handler */
        switch (ctx->scene_state) {
            case SCENE_STATE_TITLE:
                scene_steady_handler_title(ctx, ramp_flag);
                break;
            case SCENE_STATE_MAP:
                scene_steady_handler_map(ctx, ramp_flag);
                break;
            case SCENE_STATE_MENU:
                scene_steady_handler_menu(ctx, ramp_flag);
                break;
            case SCENE_STATE_BATTLE:
                scene_steady_handler_battle(ctx, ramp_flag);
                break;
            case SCENE_STATE_TITLE_ALT:
                scene_steady_handler_title_alt(ctx, ramp_flag);
                break;
            case SCENE_STATE_CUTSCENE:
                scene_steady_handler_cutscene(ctx, ramp_flag);
                break;
            case SCENE_STATE_EMPTY:
                scene_steady_handler_empty(ctx, ramp_flag);
                break;
            case SCENE_STATE_DEFAULT:
                scene_steady_handler_default(ctx, ramp_flag);
                break;
            case SCENE_STATE_MENU_ALT:
                scene_steady_handler_menu_alt(ctx, ramp_flag);
                break;
            case SCENE_STATE_SPECIAL:
            case SCENE_STATE_SPECIAL_ALT:
                scene_steady_handler_special(ctx, ramp_flag);
                break;
            default:
                /* Unknown state, no action */
                break;
        }
    }
}

/* === RAMP PHASE HANDLERS (Transition Setup) === */

static void scene_ramp_handler_title(rf_game_context *ctx)
{
    /* Screen setup + FUN_02027c3c(ctx+0xc51c) */
    /* Clear ramp target */
    ctx->ramp_target = 0;
}

static void scene_ramp_handler_map(rf_game_context *ctx)
{
    /* Complex initialization: FUN_02052030, screen setup, FUN_0202880c, etc. */
    /* Clear ramp target */
    ctx->ramp_target = 0;
}

static void scene_ramp_handler_menu(rf_game_context *ctx)
{
    /* Shared teardown + FUN_02030090(param 0x29) */
    scene_teardown_common(ctx);
    ctx->ramp_target = 0;
}

static void scene_ramp_handler_battle(rf_game_context *ctx)
{
    /* Shared teardown + FUN_020770d8 finalizer */
    scene_teardown_common(ctx);
    ctx->ramp_target = 0;
}

static void scene_ramp_handler_title_alt(rf_game_context *ctx)
{
    /* Like title but different global */
    scene_ramp_handler_title(ctx);
}

static void scene_ramp_handler_cutscene(rf_game_context *ctx)
{
    /* Shared teardown + FUN_0209c8bc finalizer */
    scene_teardown_common(ctx);
    ctx->ramp_target = 0;
}

static void scene_ramp_handler_empty(rf_game_context *ctx)
{
    (void)ctx;
    /* Empty handler (bare break in original) */
}

static void scene_ramp_handler_default(rf_game_context *ctx)
{
    (void)ctx;
    /* FUN_020986ec, FUN_02052030 */
}

static void scene_ramp_handler_menu_alt(rf_game_context *ctx)
{
    /* Shared teardown + FUN_02030090 + FUN_020de308 */
    scene_teardown_common(ctx);
    ctx->ramp_target = 0;
}

static void scene_ramp_handler_special(rf_game_context *ctx)
{
    /* Clear ramp target + FUN_020e8eb0 */
    ctx->ramp_target = 0;
}

/* === STEADY PHASE HANDLERS (Per-Frame Logic) === */

static void scene_steady_handler_title(rf_game_context *ctx, int ramp_flag)
{
    (void)ramp_flag;
    /* Debug: print state info */
    if (ctx->frame_count % 60 == 0) {
        printf("DEBUG: Title state (frame %" PRIu64 ")\n", ctx->frame_count);
    }

    /* Exit condition: START press edge. Uses the ported input scanner
     * (ROM 0x02013e90 family) pressed_out snapshot, scanned once per frame
     * by rf_game_tick — replaces the old ad-hoc prev_keys edge detection. */
    if (rf_input_pressed(&ctx->input) & RF_KEY_START) {
        printf("DEBUG: START pressed in title, transitioning to map\n");
        ctx->scene_next = SCENE_STATE_MAP;
        ctx->ramp_target = 0;
    }
}

static void scene_steady_handler_map(rf_game_context *ctx, int ramp_flag)
{
    (void)ramp_flag;
    /* Debug: print state info */
    if (ctx->frame_count % 60 == 0) {
        printf("DEBUG: Map state (frame %" PRIu64 ")\n", ctx->frame_count);
    }

    /* Exit condition: SELECT press edge -> title (ported input). */
    if (rf_input_pressed(&ctx->input) & RF_KEY_SELECT) {
        printf("DEBUG: SELECT pressed in map, transitioning to title\n");
        ctx->scene_next = SCENE_STATE_TITLE;
        ctx->ramp_target = 0;
    }

    /* START -> menu (Task L5 menu-navigation demo). */
    if (rf_input_pressed(&ctx->input) & RF_KEY_START) {
        printf("DEBUG: START pressed in map, transitioning to menu\n");
        ctx->scene_next = SCENE_STATE_MENU;
        ctx->ramp_target = 0;
    }
}

static void scene_steady_handler_menu(rf_game_context *ctx, int ramp_flag)
{
    (void)ramp_flag;
    /* Menu navigation (Task L5). repeat_out carries the fresh press on the
     * press frame and the held-direction mask (0xff0) on auto-repeat tick
     * frames — ROM 0x02013f30. UP/DOWN move the cursor with auto-repeat;
     * SELECT returns to the map. */
    uint32_t nav = rf_input_repeat(&ctx->input);
    static int prev_cursor = 0;

    if (nav & RF_KEY_UP)   ctx->menu_cursor--;
    if (nav & RF_KEY_DOWN) ctx->menu_cursor++;
    if (ctx->menu_cursor < 0) ctx->menu_cursor = 0;
    if (ctx->menu_cursor > 3) ctx->menu_cursor = 3;

    if (ctx->menu_cursor != prev_cursor) {
        printf("DEBUG: Menu cursor -> %d\n", ctx->menu_cursor);
        /* Task L8: notify the app so it can play a cursor SFX. */
        if (ctx->menu_cursor_move) {
            ctx->menu_cursor_move(prev_cursor, ctx->menu_cursor,
                                  ctx->menu_cursor_move_user);
        }
        prev_cursor = ctx->menu_cursor;
    }

    if (rf_input_pressed(&ctx->input) & RF_KEY_SELECT) {
        printf("DEBUG: SELECT pressed in menu, transitioning to map\n");
        ctx->scene_next = SCENE_STATE_MAP;
        ctx->ramp_target = 0;
    }

    /* Task L7: A press runs the menu action hook (save/load/exit). The app
     * sets ctx->menu_action; item 3 (Exit) falls back to map here when no
     * hook is installed. */
    if (rf_input_pressed(&ctx->input) & RF_KEY_A) {
        if (ctx->menu_action) {
            ctx->menu_action(ctx, ctx->menu_cursor, ctx->menu_action_user);
        } else if (ctx->menu_cursor == 3) {
            ctx->scene_next = SCENE_STATE_MAP;
            ctx->ramp_target = 0;
        }
    }
}

static void scene_steady_handler_battle(rf_game_context *ctx, int ramp_flag)
{
    (void)ctx; (void)ramp_flag;
    /* FUN_020770a4: if !=0 → exit to map with ramp -16 */
    /* Stub: no exit check */
}

static void scene_steady_handler_title_alt(rf_game_context *ctx, int ramp_flag)
{
    /* Like title but different global */
    scene_steady_handler_title(ctx, ramp_flag);
}

static void scene_steady_handler_cutscene(rf_game_context *ctx, int ramp_flag)
{
    (void)ctx; (void)ramp_flag;
    /* FUN_0209c820: if !=0 → exit to map with ramp -16 */
    /* Stub: no exit check */
}

static void scene_steady_handler_empty(rf_game_context *ctx, int ramp_flag)
{
    (void)ctx; (void)ramp_flag;
    /* FUN_020242a8(ctx, ramp_flag) */
}

static void scene_steady_handler_default(rf_game_context *ctx, int ramp_flag)
{
    (void)ctx; (void)ramp_flag;
    /* No action (default case) */
}

static void scene_steady_handler_menu_alt(rf_game_context *ctx, int ramp_flag)
{
    (void)ctx; (void)ramp_flag;
    /* FUN_020de28c: if !=0 → exit to map with ramp -16 */
    /* Stub: no exit check */
}

static void scene_steady_handler_special(rf_game_context *ctx, int ramp_flag)
{
    (void)ctx; (void)ramp_flag;
    /* FUN_020e8488: if !=0 → exit to map */
    /* Stub: no exit check */
}
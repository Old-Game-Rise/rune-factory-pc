/*
 * Headless integration test: ported input (Task L5) wired into the scene
 * machine. Drives rf_game_scene_step directly with synthetic key states —
 * no SDL/xdotool needed (synthetic X events do not reach SDL on this
 * Wayland/XWayland host). Verifies map->menu transition, menu cursor
 * navigation (press edges), and menu->map return.
 *
 * Build & run (from project root):
 *   gcc -O2 -Wall -Wextra -Isrc/core -Iinclude tools/test_scene_input.c \
 *       src/core/core.c src/core/input.c src/core/scene_machine.c \
 *       -o /tmp/test_scene_input && /tmp/test_scene_input
 */
#include <stdio.h>
#include "core.h"

/* Minimal PAL stub: this test feeds keys via rf_input_scan directly and calls
 * rf_game_scene_step (not rf_game_tick), so the only PAL symbol pulled in at
 * link time (rf_game_tick -> rf_pal_keys_held) is stubbed here. */
uint32_t rf_pal_keys_held(void) { return 0; }

#define UP    0x40u
#define DOWN  0x80u
#define START 0x08u
#define SELECT 0x04u

static int g_fail;
#define CHECK(cond, msg) do { \
    if (!(cond)) { printf("FAIL: %s (line %d)\n", msg, __LINE__); g_fail++; } \
    else { printf("ok: %s\n", msg); } \
} while (0)

/* Advance one frame with the given held-key mask. */
static void frame(rf_game_context *ctx, uint32_t keys)
{
    rf_input_scan(&ctx->input, keys);
    rf_game_scene_step(ctx);
}

int main(void)
{
    rf_game_context ctx;
    rf_game_init(&ctx);

    /* init: state=0, next=2. First step commits the ramp -> state=2 (map). */
    frame(&ctx, 0);
    CHECK(ctx.scene_state == 2, "starts in map state after first commit");

    /* Press START in map -> next=menu. */
    frame(&ctx, START);          /* press edge: map handler sets next=3 */
    frame(&ctx, 0);              /* ramp phase commits state 2 -> 3 */
    CHECK(ctx.scene_state == 3, "START in map transitions to menu");

    /* Menu cursor starts at 0; press DOWN -> 1. */
    frame(&ctx, 0);
    CHECK(ctx.menu_cursor == 0, "menu cursor starts at 0");
    frame(&ctx, DOWN);           /* press edge -> cursor 1 */
    frame(&ctx, 0);
    CHECK(ctx.menu_cursor == 1, "DOWN press moves cursor to 1");

    /* Press DOWN again -> 2, UP -> 1. */
    frame(&ctx, DOWN); frame(&ctx, 0);
    CHECK(ctx.menu_cursor == 2, "second DOWN moves cursor to 2");
    frame(&ctx, UP); frame(&ctx, 0);
    CHECK(ctx.menu_cursor == 1, "UP press moves cursor back to 1");

    /* Cursor clamps at 0. */
    frame(&ctx, UP); frame(&ctx, 0);
    frame(&ctx, UP); frame(&ctx, 0);
    CHECK(ctx.menu_cursor == 0, "cursor clamps at 0");

    /* SELECT in menu -> back to map. */
    frame(&ctx, SELECT);
    frame(&ctx, 0);
    CHECK(ctx.scene_state == 2, "SELECT in menu returns to map");

    if (g_fail == 0) { printf("\nALL SCENE-INPUT TESTS PASSED\n"); return 0; }
    printf("\n%d TEST(S) FAILED\n", g_fail);
    return 1;
}
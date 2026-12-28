/*
 * Entry point — Task K4: First playable scene prototype.
 *
 * Renders a BG map (ed_bg) with camera panning via arrow keys.
 * Demonstrates: asset loading, rendering, input, camera system.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "core.h"
#include "rf/pal.h"
#include "asset.h"
#include "sprite.h"
#include "triggers.h"

#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */
#define RF_WINDOW_WIDTH 256
#define RF_WINDOW_HEIGHT 192
#define RF_CAMERA_SPEED 2 /* pixels per frame */

/* Interaction callback for the trigger table (Task L4b). */
static void rf_on_trigger(uint8_t evt, uint8_t id, void *user)
{
    (void)user;
    printf("TRIGGER evt=%u id=%u\n", evt, id);
}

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

    /* Load camp_bg03 asset set (256x192 map with actual colors) */
    rf_asset_scene *scene = rf_asset_load("/home/gigabyte/Projects/rune-factory-pc/converted/camp_bg03");
    if (!scene) {
        fprintf(stderr, "rf: failed to load camp_bg03 asset\n");
        rf_pal_shutdown();
        return 1;
    }

    /* Camera position (in pixels) */
    int camera_x = 0;
    int camera_y = 0;
    int map_width = 256;   /* camp_bg02 is 256x192 */
    int map_height = 192;

    /* Allocate render buffer (window size) */
    uint8_t *render_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
    if (!render_buffer) {
        fprintf(stderr, "rf: failed to allocate render buffer\n");
        rf_asset_free(scene);
        rf_pal_shutdown();
        return 1;
    }

    /* Create player sprite (red 16x16 rectangle at center) */
    rf_sprite *player = rf_sprite_create(120, 88, 16, 16, 255, 50, 50);
    if (!player) {
        fprintf(stderr, "rf: failed to create player sprite\n");
        free(render_buffer);
        rf_asset_free(scene);
        rf_pal_shutdown();
        return 1;
    }

    /* Sample interactable trigger table (Task L4b). Mirrors the RE'd .map
     * record layout (triggers.h). Real .map loading is a follow-up once the
     * ROM/extracted data is available; terrain collision is deferred. */
    static const rf_trigger sample_triggers[] = {
        { .type = 0x01, .x = 200, .y = 90,  .w = 16, .h = 16, .evt = 1, .id = 0 }, /* warp/door */
        { .type = 0x01, .x = 60,  .y = 40,  .w = 16, .h = 16, .evt = 2, .id = 1 }, /* sign */
        { .type = 0x01, .x = 100, .y = 120, .w = 24, .h = 24, .evt = 3, .id = 2 }, /* crop */
        { .type = 0xff, .x = 30,  .y = 150, .w = 16, .h = 16, .evt = 0, .id = 3 }, /* no-interaction */
    };
    rf_triggers_set(sample_triggers, sizeof(sample_triggers) / sizeof(sample_triggers[0]),
                    rf_on_trigger, NULL);

    printf("Task L3 Prototype: Scene machine + sprite overlay\n");
    printf("Controls:\n");
    printf("  Title state (blue): Press ENTER to go to Map\n");
    printf("  Map state (camp_bg03): Arrow keys = move red sprite, BACKSPACE = Title, ENTER = Menu\n");
    printf("  Menu state: UP/DOWN = cursor (auto-repeat), BACKSPACE = Map\n");
    printf("  ESC = quit\n");
    printf("Red square is the player sprite (16x16)\n");

    /* Main event loop */
    while (!rf_pal_should_quit()) {
        /* Update input state */
        rf_pal_update_input();
        /* Update input state */
        rf_pal_update_input();

        /* Handle camera movement and sprite movement */
        uint32_t keys = rf_pal_keys_held();
        
        /* Move player sprite with arrow keys */
        int sprite_x, sprite_y;
        rf_sprite_get_pos(player, &sprite_x, &sprite_y);
        
        if (keys & RF_KEY_UP)    sprite_y -= RF_CAMERA_SPEED;
        if (keys & RF_KEY_DOWN)  sprite_y += RF_CAMERA_SPEED;
        if (keys & RF_KEY_LEFT)  sprite_x -= RF_CAMERA_SPEED;
        if (keys & RF_KEY_RIGHT) sprite_x += RF_CAMERA_SPEED;
        
        /* Clamp sprite to window bounds */
        if (sprite_x < 0) sprite_x = 0;
        if (sprite_y < 0) sprite_y = 0;
        if (sprite_x > RF_WINDOW_WIDTH - 16) sprite_x = RF_WINDOW_WIDTH - 16;
        if (sprite_y > RF_WINDOW_HEIGHT - 16) sprite_y = RF_WINDOW_HEIGHT - 16;
        
        rf_sprite_move(player, sprite_x, sprite_y);

        /* Test interactable triggers against the player rect (map state only).
         * Terrain collision is deferred (L4b). */
        if (ctx.scene_state == 2) {
            rf_triggers_update(sprite_x, sprite_y, 16, 16);
        }

        /* Clamp camera to map bounds */
        if (camera_x < 0) camera_x = 0;
        if (camera_y < 0) camera_y = 0;
        if (camera_x > map_width - RF_WINDOW_WIDTH) camera_x = map_width - RF_WINDOW_WIDTH;
        if (camera_y > map_height - RF_WINDOW_HEIGHT) camera_y = map_height - RF_WINDOW_HEIGHT;

        /* Begin frame */
        rf_render_begin(0x20, 0x20, 0x20);

        /* Game logic tick */
        rf_game_tick(&ctx);

        /* Render based on scene state */
        if (ctx.scene_state == 1 || ctx.scene_state == 5) {
            /* Title state: show solid color */
            uint8_t *title_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
            for (int i = 0; i < RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT; i++) {
                title_buffer[i * 4 + 0] = 50;   /* R - dark blue */
                title_buffer[i * 4 + 1] = 50;   /* G */
                title_buffer[i * 4 + 2] = 150;  /* B */
                title_buffer[i * 4 + 3] = 255;  /* A */
            }
            rf_render_update_texture(title_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            free(title_buffer);
        } else if (ctx.scene_state == 2) {
            /* Map state: render camp_bg03 */
            if (rf_asset_render(scene, render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT, camera_x, camera_y)) {
                rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            }
        } else {
            /* Other states: show gray */
            uint8_t *gray_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
            for (int i = 0; i < RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT; i++) {
                gray_buffer[i * 4 + 0] = 128;  /* R */
                gray_buffer[i * 4 + 1] = 128;  /* G */
                gray_buffer[i * 4 + 2] = 128;  /* B */
                gray_buffer[i * 4 + 3] = 255;  /* A */
            }
            rf_render_update_texture(gray_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            free(gray_buffer);
        }
        
        /* Render sprites on top (only in map state) */
        if (ctx.scene_state == 2) {
            rf_sprite_render_all(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
        }

        /* Present frame */
        rf_render_end();

        /* Wait for next frame */
        rf_pal_wait_frame(RF_FRAME_PERIOD_NS);
    }

    free(render_buffer);
    rf_sprite_destroy(player);
    rf_asset_free(scene);
    rf_pal_shutdown();
    return 0;
}

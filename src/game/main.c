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

#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */
#define RF_WINDOW_WIDTH 256
#define RF_WINDOW_HEIGHT 192
#define RF_CAMERA_SPEED 2 /* pixels per frame */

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

    printf("Task L2 Prototype: Scene state machine with visual feedback\n");
    printf("Controls:\n");
    printf("  Title state (blue): Press ENTER to go to Map\n");
    printf("  Map state (camp_bg03): Press BACKSPACE to go to Title\n");
    printf("  Other states: gray screen\n");
    printf("  ESC = quit\n");
    printf("Current scene state will be shown in console debug output\n");

    /* Main event loop */
    while (!rf_pal_should_quit()) {
        /* Update input state */
        rf_pal_update_input();
        /* Update input state */
        rf_pal_update_input();

        /* Handle camera movement */
        uint32_t keys = rf_pal_keys_held();
        if (keys & RF_KEY_UP)    camera_y -= RF_CAMERA_SPEED;
        if (keys & RF_KEY_DOWN)  camera_y += RF_CAMERA_SPEED;
        if (keys & RF_KEY_LEFT)  camera_x -= RF_CAMERA_SPEED;
        if (keys & RF_KEY_RIGHT) camera_x += RF_CAMERA_SPEED;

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

        /* Present frame */
        rf_render_end();

        /* Wait for next frame */
        rf_pal_wait_frame(RF_FRAME_PERIOD_NS);
    }

    free(render_buffer);
    rf_asset_free(scene);
    rf_pal_shutdown();
    return 0;
}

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

    printf("Task K4 Prototype: camp_bg03 map with camera panning\n");
    printf("Controls: Arrow keys = move camera, ESC = quit\n");
    printf("Map size: %dx%d pixels, Window: %dx%d\n", map_width, map_height, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
    printf("Note: Map fits window exactly - no panning possible (demo mode)\n");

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

        /* Render asset with camera offset */
        if (rf_asset_render(scene, render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT, camera_x, camera_y)) {
            rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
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

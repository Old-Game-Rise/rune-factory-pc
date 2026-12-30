/*
 * Map renderer — Task M2. See map_render.h.
 */
#include "map_render.h"
#include "walkability.h"

#include <string.h>

#define TILE_PX 8 /* 1 tile = 8 screen px (M1c) */

/* Colors: pass=green, block=gray (RGBA8, A=255). */
#define COLOR_PASS 0xFF208020u  /* dark green */
#define COLOR_BLOCK 0xFF404040u /* dark gray */

bool rf_map_render(const rf_map *map, uint8_t *buffer, size_t width, size_t height,
                   int camera_x, int camera_y)
{
    if (!map || !buffer || width == 0 || height == 0) {
        return false;
    }

    const rf_walkability *walk = map->walk;
    if (!walk) {
        return false;
    }

    int map_w = rf_walkability_width(walk);
    int map_h = rf_walkability_height(walk);

    /* Clear buffer to black. */
    memset(buffer, 0, width * height * 4);

    /* Render each visible tile. */
    int start_tx = camera_x / TILE_PX;
    int start_tz = camera_y / TILE_PX;
    int end_tx = start_tx + ((int)width / TILE_PX) + 1;
    int end_tz = start_tz + ((int)height / TILE_PX) + 1;

    /* Clamp to map bounds. */
    if (start_tx < 0) start_tx = 0;
    if (start_tz < 0) start_tz = 0;
    if (end_tx > map_w) end_tx = map_w;
    if (end_tz > map_h) end_tz = map_h;

    for (int tz = start_tz; tz < end_tz; tz++) {
        for (int tx = start_tx; tx < end_tx; tx++) {
            int result = rf_walkability_probe(walk, tx, tz);
            uint32_t color = (result == RF_WALK_PASS) ? COLOR_PASS : COLOR_BLOCK;

            /* Draw the 8x8 tile at the correct screen position. */
            int screen_x = tx * TILE_PX - camera_x;
            int screen_y = tz * TILE_PX - camera_y;

            /* Clamp to buffer bounds. */
            if (screen_x < 0) screen_x = 0;
            if (screen_y < 0) screen_y = 0;
            if (screen_x + TILE_PX > (int)width) continue;
            if (screen_y + TILE_PX > (int)height) continue;

            for (int dy = 0; dy < TILE_PX; dy++) {
                uint8_t *pixel = buffer + ((screen_y + dy) * width + screen_x) * 4;
                for (int dx = 0; dx < TILE_PX; dx++) {
                    pixel[0] = (color >> 16) & 0xff; /* R */
                    pixel[1] = (color >> 8) & 0xff;  /* G */
                    pixel[2] = color & 0xff;         /* B */
                    pixel[3] = 0xff;                 /* A */
                    pixel += 4;
                }
            }
        }
    }

    return true;
}

/*
 * Map renderer — Task M2.
 *
 * Renders the walkability layer as a colored grid (pass=green, block=gray).
 * This is a placeholder renderer until M3 (3D character rendering) adds the
 * real tilemap graphics. The walkability layer gives us the map structure
 * (walls, rooms, corridors) without needing the unknown .map tilemap codec.
 *
 * Each tile is 8x8 pixels. The renderer draws the visible portion of the map
 * (camera window) into the RGBA8 buffer.
 */
#ifndef RF_MAP_RENDER_H
#define RF_MAP_RENDER_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#include "map_loader.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Render the map into a RGBA8 buffer.
 * buffer: output buffer (must be width*height*4 bytes)
 * width, height: output dimensions (camera window size)
 * camera_x, camera_y: camera offset in pixels (0,0 = top-left of map)
 * Returns true on success. */
bool rf_map_render(const rf_map *map, uint8_t *buffer, size_t width, size_t height,
                   int camera_x, int camera_y);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_MAP_RENDER_H */

/*
 * Asset loader — Task K2.
 *
 * Loads converted NCGR/NCLR/NSCR JSON assets and composites them into
 * RGBA8 framebuffer for rendering.
 */
#ifndef RF_ASSET_H
#define RF_ASSET_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Opaque handle for a loaded asset scene. */
typedef struct rf_asset_scene rf_asset_scene;

/* Load an asset scene from a base name (e.g., "10th_logo").
 * Expects: <base>_tiles.json (NCGR), <base>.json (NCLR), <base>_map.json (NSCR).
 * Returns NULL on failure. */
rf_asset_scene *rf_asset_load(char const *base_name);

/* Task L6: Load an asset scene by file_id from manifest.
 * file_id: numeric ID from extracted/fs/manifest.json
 * Returns NULL on failure (not yet implemented for converted assets). */
rf_asset_scene *rf_asset_load_by_id(uint32_t file_id);

/* Free a loaded asset scene. */
void rf_asset_free(rf_asset_scene *scene);

/* Render the scene into a RGBA8 buffer.
 * buffer: output buffer (must be width*height*4 bytes)
 * width, height: output dimensions
 * camera_x, camera_y: camera offset in pixels (0,0 = top-left of map)
 * Returns true on success. */
bool rf_asset_render(rf_asset_scene *scene, uint8_t *buffer, size_t width, size_t height, int camera_x, int camera_y);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_ASSET_H */
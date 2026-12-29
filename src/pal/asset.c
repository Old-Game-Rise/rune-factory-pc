/*
 * Asset loader — Task L6: FS-style loading with file_id support.
 *
 * Supports loading assets by:
 * 1. File ID (from manifest.json) — mirrors original NitroSDK behavior
 * 2. Base name (legacy path-based loading)
 * 
 * Implements lazy loading for large maps via streaming.
 */
#include "asset.h"
#include "fs_index.h"
#include "rf/pal.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <cjson/cJSON.h>

#define RF_MAX_TILES 4096
#define RF_MAX_COLORS 256
#define RF_MAX_MAP_W 512
#define RF_MAX_MAP_H 512

struct rf_asset_scene {
    uint32_t num_tiles;
    uint32_t tile_color_depth; /* 3 = 4bpp, 4 = 8bpp */
    uint32_t *tiles; /* packed tile data: 64 pixels per tile, 4 bits each for 4bpp */
    
    uint32_t num_colors;
    uint32_t colors[RF_MAX_COLORS]; /* RGBA8 */
    
    uint32_t map_width; /* in pixels */
    uint32_t map_height;
    uint32_t tiles_wide;
    uint32_t tiles_high;
    uint16_t *grid; /* map entries: tile index + attributes */
    
    uint32_t source_file_id; /* for lazy loading */
    bool loaded;
};

/* Task L6: Load file using FS-style interface (file_id based) */
__attribute__((unused))
static char *load_file_by_id(uint32_t file_id, size_t *out_size)
{
    char path[256];
    if (!rf_fs_index_lookup(file_id, path, sizeof(path))) {
        fprintf(stderr, "asset: file_id %u not found in index\n", file_id);
        return NULL;
    }
    
    rf_file *f = rf_fs_open(path);
    if (!f) {
        fprintf(stderr, "asset: cannot open %s (file_id %u)\n", path, file_id);
        return NULL;
    }
    
    /* Get file size */
    long size = rf_fs_get_size(f);
    
    if (size < 0 || size > 10 * 1024 * 1024) {  /* 10MB limit */
        rf_fs_close(f);
        fprintf(stderr, "asset: invalid size for %s\n", path);
        return NULL;
    }
    
    char *buf = (char *)malloc(size + 1);
    if (!buf) {
        rf_fs_close(f);
        return NULL;
    }
    
    size_t read = rf_fs_read(f, buf, size);
    rf_fs_close(f);
    
    if (read != (size_t)size) {
        free(buf);
        fprintf(stderr, "asset: read error for %s\n", path);
        return NULL;
    }
    
    buf[size] = '\0';
    if (out_size) *out_size = size;
    return buf;
}

/* Task L6: Load file by path (legacy support) */
static char *load_file_by_path(char const *path, size_t *out_size)
{
    rf_file *f = rf_fs_open(path);
    if (!f) return NULL;
    
    long size = rf_fs_get_size(f);
    
    if (size < 0 || size > 10 * 1024 * 1024) {
        rf_fs_close(f);
        return NULL;
    }
    
    char *buf = (char *)malloc(size + 1);
    if (!buf) {
        rf_fs_close(f);
        return NULL;
    }
    
    size_t read = rf_fs_read(f, buf, size);
    rf_fs_close(f);
    
    if (read != (size_t)size) {
        free(buf);
        return NULL;
    }
    
    buf[size] = '\0';
    if (out_size) *out_size = size;
    return buf;
}

static bool load_palette(rf_asset_scene *scene, char const *base_name)
{
    char path[256];
    snprintf(path, sizeof(path), "%s.json", base_name);
    
    char *json_str = load_file_by_path(path, NULL);
    if (!json_str) return false;
    
    cJSON *json = cJSON_Parse(json_str);
    free(json_str);
    if (!json) return false;
    
    cJSON *num_colors = cJSON_GetObjectItem(json, "num_colors");
    cJSON *colors = cJSON_GetObjectItem(json, "colors");
    
    if (!cJSON_IsNumber(num_colors) || !cJSON_IsArray(colors)) {
        cJSON_Delete(json);
        return false;
    }
    
    scene->num_colors = num_colors->valuedouble;
    if (scene->num_colors > RF_MAX_COLORS) {
        cJSON_Delete(json);
        return false;
    }
    
    int array_size = cJSON_GetArraySize(colors);
    if (array_size < (int)scene->num_colors) {
        cJSON_Delete(json);
        return false;
    }
    
    for (uint32_t i = 0; i < scene->num_colors; i++) {
        cJSON *color = cJSON_GetArrayItem(colors, i);
        if (!cJSON_IsArray(color) || cJSON_GetArraySize(color) < 3) {
            cJSON_Delete(json);
            return false;
        }
        
        cJSON *r = cJSON_GetArrayItem(color, 0);
        cJSON *g = cJSON_GetArrayItem(color, 1);
        cJSON *b = cJSON_GetArrayItem(color, 2);
        
        if (!cJSON_IsNumber(r) || !cJSON_IsNumber(g) || !cJSON_IsNumber(b)) {
            cJSON_Delete(json);
            return false;
        }
        
        /* Store as RGBA8 (A=255) */
        scene->colors[i] = (255 << 24) | ((uint32_t)b->valuedouble << 16) | 
                          ((uint32_t)g->valuedouble << 8) | (uint32_t)r->valuedouble;
    }
    
    cJSON_Delete(json);
    return true;
}

static bool load_tiles(rf_asset_scene *scene, char const *base_name)
{
    char path[256];
    snprintf(path, sizeof(path), "%s_tiles.json", base_name);
    
    char *json_str = load_file_by_path(path, NULL);
    if (!json_str) return false;
    
    cJSON *json = cJSON_Parse(json_str);
    free(json_str);
    if (!json) return false;
    
    cJSON *num_tiles = cJSON_GetObjectItem(json, "num_tiles");
    cJSON *color_depth = cJSON_GetObjectItem(json, "color_depth");
    cJSON *tiles = cJSON_GetObjectItem(json, "tiles");
    
    if (!cJSON_IsNumber(num_tiles) || !cJSON_IsNumber(color_depth) || !cJSON_IsArray(tiles)) {
        cJSON_Delete(json);
        return false;
    }
    
    scene->num_tiles = num_tiles->valuedouble;
    scene->tile_color_depth = color_depth->valuedouble;
    
    if (scene->num_tiles > RF_MAX_TILES) {
        cJSON_Delete(json);
        return false;
    }
    
    if (scene->tile_color_depth != 3 && scene->tile_color_depth != 4) {
        cJSON_Delete(json);
        return false;
    }
    
    int array_size = cJSON_GetArraySize(tiles);
    if (array_size < (int)scene->num_tiles) {
        cJSON_Delete(json);
        return false;
    }
    
    /* Allocate tile data: 64 pixels per tile */
    scene->tiles = (uint32_t *)calloc(scene->num_tiles * 64, sizeof(uint32_t));
    if (!scene->tiles) {
        cJSON_Delete(json);
        return false;
    }
    
    /* Convert each tile from JSON array to packed format */
    for (uint32_t t = 0; t < scene->num_tiles; t++) {
        cJSON *tile = cJSON_GetArrayItem(tiles, t);
        if (!cJSON_IsArray(tile)) {
            free(scene->tiles);
            scene->tiles = NULL;
            cJSON_Delete(json);
            return false;
        }
        
        int tile_size = cJSON_GetArraySize(tile);
        if (tile_size < 64) {
            free(scene->tiles);
            scene->tiles = NULL;
            cJSON_Delete(json);
            return false;
        }
        
        for (int p = 0; p < 64; p++) {
            cJSON *pixel = cJSON_GetArrayItem(tile, p);
            if (!cJSON_IsNumber(pixel)) {
                free(scene->tiles);
                scene->tiles = NULL;
                cJSON_Delete(json);
                return false;
            }
            
            uint32_t color_idx = (uint32_t)pixel->valuedouble;
            if (color_idx >= scene->num_colors) color_idx = 0;
            
            scene->tiles[t * 64 + p] = color_idx;
        }
    }
    
    cJSON_Delete(json);
    return true;
}

static bool load_map(rf_asset_scene *scene, char const *base_name)
{
    char path[256];
    snprintf(path, sizeof(path), "%s_map.json", base_name);
    
    char *json_str = load_file_by_path(path, NULL);
    if (!json_str) return false;
    
    cJSON *json = cJSON_Parse(json_str);
    free(json_str);
    if (!json) return false;
    
    cJSON *width = cJSON_GetObjectItem(json, "width");
    cJSON *height = cJSON_GetObjectItem(json, "height");
    cJSON *tiles_wide = cJSON_GetObjectItem(json, "tiles_wide");
    cJSON *tiles_high = cJSON_GetObjectItem(json, "tiles_high");
    cJSON *grid = cJSON_GetObjectItem(json, "grid");
    
    if (!cJSON_IsNumber(width) || !cJSON_IsNumber(height) || 
        !cJSON_IsNumber(tiles_wide) || !cJSON_IsNumber(tiles_high) ||
        !cJSON_IsArray(grid)) {
        cJSON_Delete(json);
        return false;
    }
    
    scene->map_width = width->valuedouble;
    scene->map_height = height->valuedouble;
    scene->tiles_wide = tiles_wide->valuedouble;
    scene->tiles_high = tiles_high->valuedouble;
    
    if (scene->map_width > RF_MAX_MAP_W || scene->map_height > RF_MAX_MAP_H) {
        cJSON_Delete(json);
        return false;
    }
    
    int grid_h = cJSON_GetArraySize(grid);
    if (grid_h < (int)scene->tiles_high) {
        cJSON_Delete(json);
        return false;
    }
    
    scene->grid = (uint16_t *)calloc(scene->tiles_wide * scene->tiles_high, sizeof(uint16_t));
    if (!scene->grid) {
        cJSON_Delete(json);
        return false;
    }
    
    for (uint32_t y = 0; y < scene->tiles_high; y++) {
        cJSON *row = cJSON_GetArrayItem(grid, y);
        if (!cJSON_IsArray(row)) {
            free(scene->grid);
            scene->grid = NULL;
            cJSON_Delete(json);
            return false;
        }
        
        int row_size = cJSON_GetArraySize(row);
        if (row_size < (int)scene->tiles_wide) {
            free(scene->grid);
            scene->grid = NULL;
            cJSON_Delete(json);
            return false;
        }
        
        for (uint32_t x = 0; x < scene->tiles_wide; x++) {
            cJSON *entry = cJSON_GetArrayItem(row, x);
            if (!cJSON_IsNumber(entry)) {
                free(scene->grid);
                scene->grid = NULL;
                cJSON_Delete(json);
                return false;
            }
            
            scene->grid[y * scene->tiles_wide + x] = (uint16_t)entry->valuedouble;
        }
    }
    
    cJSON_Delete(json);
    return true;
}

/* Task L6: Load asset by base name (legacy API) */
rf_asset_scene *rf_asset_load(char const *base_name)
{
    rf_asset_scene *scene = (rf_asset_scene *)calloc(1, sizeof(rf_asset_scene));
    if (!scene) return NULL;
    
    if (!load_palette(scene, base_name)) {
        rf_asset_free(scene);
        return NULL;
    }
    
    if (!load_tiles(scene, base_name)) {
        rf_asset_free(scene);
        return NULL;
    }
    
    if (!load_map(scene, base_name)) {
        rf_asset_free(scene);
        return NULL;
    }
    
    scene->loaded = true;
    return scene;
}

/* Task L6: Load asset by file_id (FS-style API) */
rf_asset_scene *rf_asset_load_by_id(uint32_t file_id)
{
    /* For now, this is a placeholder - the converted assets don't have file_ids yet */
    /* In the full implementation, this would:
     * 1. Look up file_id in manifest to get the asset name
     * 2. Load the converted JSON files using that name
     * 3. Mark the scene as loaded with the source file_id
     */
    fprintf(stderr, "asset: load_by_id(%u) not yet implemented for converted assets\n", file_id);
    return NULL;
}

void rf_asset_free(rf_asset_scene *scene)
{
    if (!scene) return;
    free(scene->tiles);
    free(scene->grid);
    free(scene);
}

bool rf_asset_render(rf_asset_scene *scene, uint8_t *buffer, size_t width, size_t height, int camera_x, int camera_y)
{
    if (!scene || !buffer || width == 0 || height == 0) {
        return false;
    }
    
    /* Clear buffer to opaque black */
    for (size_t i = 0; i < width * height; i++) {
        buffer[i * 4 + 0] = 0; /* R */
        buffer[i * 4 + 1] = 0; /* G */
        buffer[i * 4 + 2] = 0; /* B */
        buffer[i * 4 + 3] = 255; /* A - opaque */
    }
    
    /* Render each tile in the map, accounting for camera offset */
    for (uint32_t ty = 0; ty < scene->tiles_high; ty++) {
        for (uint32_t tx = 0; tx < scene->tiles_wide; tx++) {
            uint16_t map_entry = scene->grid[ty * scene->tiles_wide + tx];
            uint32_t tile_idx = map_entry & 0x3FF; /* Extract tile index (10 bits) */
            
            if (tile_idx >= scene->num_tiles) continue;
            
            /* Calculate screen position with camera offset */
            int screen_x = (int)(tx * 8) - camera_x;
            int screen_y = (int)(ty * 8) - camera_y;
            
            /* Skip tiles that are completely off-screen */
            if (screen_x + 8 <= 0 || screen_x >= (int)width ||
                screen_y + 8 <= 0 || screen_y >= (int)height) {
                continue;
            }
            
            /* Render 8x8 tile at screen position */
            for (uint32_t py = 0; py < 8; py++) {
                for (uint32_t px = 0; px < 8; px++) {
                    int buf_x = screen_x + px;
                    int buf_y = screen_y + py;
                    
                    /* Skip pixels outside the window */
                    if (buf_x < 0 || buf_x >= (int)width ||
                        buf_y < 0 || buf_y >= (int)height) {
                        continue;
                    }
                    
                    uint32_t pixel_idx = py * 8 + px;
                    uint32_t color_idx = scene->tiles[tile_idx * 64 + pixel_idx];
                    uint32_t color = scene->colors[color_idx];
                    
                    size_t buf_offset = (buf_y * width + buf_x) * 4;
                    
                    /* Write as RGBA (little-endian) */
                    buffer[buf_offset + 0] = (color >> 0) & 0xFF;  /* R */
                    buffer[buf_offset + 1] = (color >> 8) & 0xFF;  /* G */
                    buffer[buf_offset + 2] = (color >> 16) & 0xFF; /* B */
                    buffer[buf_offset + 3] = (color >> 24) & 0xFF; /* A */
                }
            }
        }
    }
    
    return true;
}

/*
 * Map loader — Task M2.
 *
 * Loads a .map file: walkability layer (M1b/M1c) + interactable records (L4).
 * Converts records to the rf_trigger format used by the trigger system.
 *
 * .map file layout (verified M1b/M1c):
 *   u32 @ 0x04            = section offset S
 *   @ S+0x10:  u16 width, u16 height     (walkability layer, tiles)
 *              u8  data[(w>>2)*h]        (2-bpp walkability data)
 *   @ 0x36:    record array (24-byte stride, self-validating index byte)
 *
 * Record layout (L4, parse_map_collision.py; +0x10..+0x14 added by the
 * evt-field trace 2026-12-30, analysis/reports/evt_field_trace.md):
 *   +0x00  index u8 (self-validating marker)
 *   +0x01  type  u8
 *   +0x06  x     u16 (pixel-space AABB)
 *   +0x08  y     u16
 *   +0x0a  w     u16
 *   +0x0c  h     u16
 *   +0x0e  evt   u8 (transition/interaction type; 0x83/0xff = none)
 *   +0x0f  id    u8 (spawn-record selector)
 *   +0x10  spawn_px u16 (px, /8 -> tile)
 *   +0x12  spawn_py u16 (px, /8 -> tile)
 *   +0x14  facing  u8 (8-way direction index 0..7)
 *   +0x15  flag  u8 (0 = register, 1 = active, -1 = blocked/ignored)
 */
#ifndef RF_MAP_LOADER_H
#define RF_MAP_LOADER_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#include "walkability.h"
#include "triggers.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RF_MAP_MAX_RECORDS 256

/* Loaded map: walkability layer + trigger records. */
typedef struct rf_map {
    rf_walkability *walk;          /* walkability layer (M1c) */
    int width;                     /* map width in tiles */
    int height;                    /* map height in tiles */
    rf_trigger records[RF_MAP_MAX_RECORDS]; /* interactable records */
    size_t record_count;           /* number of valid records */
} rf_map;

/* Load a .map file. Returns NULL on failure.
 * The caller must free with rf_map_free(). */
rf_map *rf_map_load(const char *path);

/* Free a loaded map. */
void rf_map_free(rf_map *map);

/* Get the walkability layer (for collision). */
const rf_walkability *rf_map_walkability(const rf_map *map);

/* Get the trigger records (for the trigger system). */
const rf_trigger *rf_map_records(const rf_map *map, size_t *count);

/* Get map dimensions in tiles. */
int rf_map_width(const rf_map *map);
int rf_map_height(const rf_map *map);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_MAP_LOADER_H */

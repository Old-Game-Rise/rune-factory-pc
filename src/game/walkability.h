/*
 * Walkability layer loader — Task M1c.
 *
 * Ports the 2-bpp terrain walkability probe recovered in Task M1
 * (analysis/reports/m1_collision_reanchor.md §5.5 + §6):
 *
 *   .map file:
 *     u32 @ 0x04            = section offset S   (K3 "field_04")
 *     @ S+0x10:  u16 width, u16 height           (tiles)
 *                u8  data[(w>>2)*h]              ; 2-bpp, MSB-first pairs
 *
 *   probe(x, z):  byte = data[z*(w>>2) + (x>>2)]
 *                 v = (byte >> ((3-(x&3))*2)) & 3
 *                 return v == 0 ? 0 (pass) : 2 (blocked)
 *
 * Verified 172/172 maps (tools/m1b_verify_layer_formula.py); the captured house
 * layer matches FARM_ROOM01A.map @ 0x84 byte-for-byte.
 *
 * Runtime counterparts (arm9, runtime addr): layer struct {u16 w, u16 h, u32 *data}
 * at ctx+0xaf1c; probe 0x0203a6d8; wrapper 0x020826b4 (maps 0 -> 0, nonzero -> 2).
 */
#ifndef RF_WALKABILITY_H
#define RF_WALKABILITY_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Probe results (mirror the ROM gate: 0 = pass, 2 = blocked). */
#define RF_WALK_PASS     0
#define RF_WALK_BLOCKED  2

/* Loaded walkability layer. Opaque; use the accessors. */
typedef struct rf_walkability rf_walkability;

/* Load the walkability layer from a .map file. Returns NULL on failure
 * (bad header, truncated data, out-of-range section pointer). */
rf_walkability *rf_walkability_load(const char *path);

/* Free a loaded layer. */
void rf_walkability_free(rf_walkability *w);

/* Layer dimensions in tiles (0 if unloaded). */
int rf_walkability_width(const rf_walkability *w);
int rf_walkability_height(const rf_walkability *w);

/* Probe tile (x, z): returns RF_WALK_PASS (0) or RF_WALK_BLOCKED (2).
 * Coordinates are clamped to [0, w-1] / [0, h-1] like the ROM probe
 * (0x0203a6d8: cmp/movlt + subge). Out-of-bounds input is clamped, not
 * rejected — matches the ROM behaviour. */
int rf_walkability_probe(const rf_walkability *w, int x, int z);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_WALKABILITY_H */

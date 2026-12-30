/*
 * Wall collision resolver — Task M1c.
 *
 * Ports the collision chain recovered in Task M1a/M1b
 * (analysis/reports/m1_collision_reanchor.md §4.3-§4.4, §6):
 *
 *   dispatcher (0x02082584): world -> tile, clamp tile delta to +-1,
 *                            call resolver W.
 *   resolver W (0x020828b0):
 *     1. gate(next tile) — 2-bpp terrain probe; if blocked:
 *          set ent blocked flag (ent+0x10f bit1)
 *          zero each velocity component whose axis-probe returns 2:
 *            X-axis probe: gate({cur.x + sign(vx), cur.z})
 *            Z-axis probe: gate({cur.x, cur.z + sign(vz)})
 *     2. if both velocities zero -> slide probes:
 *          moving along Z: probe ({next.x - 1, next.z}), ({next.x + 1, next.z});
 *                          free axis -> velX = -/+ walk step
 *          moving along X: probe ({next.x, next.z - 1}), ({next.x, next.z + 1});
 *                          free axis -> velZ = -/+ walk step
 *     3. always velY = 0 (ent+0x1c).
 *
 *   gate (0x020826b4 -> 0x0203a6d8): 2-bpp terrain walkability;
 *          0 = pass, nonzero = blocked (mapped to 2).
 *
 * Units: the resolver works in TILE space (1 tile = 8 screen px; the ROM's
 * world unit is 1/2560 screen px, so the walk step 0x5000 = 1 tile/frame).
 * The port keeps the player position in pixels and converts at the boundary.
 */
#ifndef RF_COLLISION_H
#define RF_COLLISION_H

#include <stdbool.h>
#include <stdint.h>

#include "walkability.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Entity state for the collision resolver (tile-space subset of the ROM ent
 * struct: world X/Z at +0/+8, velocity X/Z at +0x18/+0x20, blocked flags at
 * +0x10f, vy at +0x1c). */
typedef struct rf_collision_ent {
    int32_t x;        /* tile X (ROM ent+0x00, world units / 0x5000) */
    int32_t z;        /* tile Z (ROM ent+0x08) */
    int32_t vx;       /* tile velocity X (ROM ent+0x18; 1 = 1 tile/frame) */
    int32_t vz;       /* tile velocity Z (ROM ent+0x20) */
    uint8_t blocked;  /* ROM ent+0x10f: bit1 = blocked (set by resolver) */
    int32_t vy;       /* ROM ent+0x1c; resolver forces 0 */
} rf_collision_ent;

/* Walk step in tiles per frame (ROM slide/walk velocity 0x5000 = 1 tile). */
#define RF_COLLISION_WALK_STEP 1

/* Resolve one frame of movement for `ent` against the walkability layer.
 *
 * `ent` holds the CURRENT tile position and the desired velocity (set by the
 * caller from input). On return, ent holds the resolved position/velocity:
 *   - if the next tile is passable: position += velocity (clamped +-1 tile),
 *   - if blocked: velocity components are zeroed per-axis, and a slide along
 *     the free axis is applied when fully blocked (ROM W semantics).
 *
 * Returns true if the entity was blocked this frame (ent->blocked bit1 set).
 */
bool rf_collision_resolve(rf_collision_ent *ent, const rf_walkability *w);

/* Direct gate test: 0 = pass, 2 = blocked (ROM gate G / wrapper 0x020826b4).
 * Exposed for unit tests and the 3D-object/NPC probes later (M2+). */
int rf_collision_gate(int x, int z, const rf_walkability *w);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_COLLISION_H */

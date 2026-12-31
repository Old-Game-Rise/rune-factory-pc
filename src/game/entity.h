/*
 * Entity system — Task M3e-3.
 *
 * Player and NPC entities on the M2 map scene. Each entity has:
 *   - A 3D model (.rfm) and animation clip (.rfca)
 *   - Position in tile space (x, z), facing (0..7)
 *   - Animation state (idle/walk clip, frame progression)
 *   - Collision state (rf_collision_ent for wall resolution)
 *
 * Rigid-body animation (M3e-2 decision): the entity's world transform is
 * built from position + facing; NSBCA clips drive root-bone bob for visual
 * life. No per-vertex skeletal deformation (deferred pending RE).
 */
#ifndef RF_ENTITY_H
#define RF_ENTITY_H

#include <stdbool.h>
#include <stdint.h>

#include "anim_play.h"
#include "collision.h"
#include "model_loader.h"
#include "model_math.h"
#include "model_render.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RF_ENTITY_MAX 16

/* Entity animation states. */
typedef enum {
    RF_ENTITY_ANIM_IDLE = 0,
    RF_ENTITY_ANIM_WALK,
    RF_ENTITY_ANIM_COUNT
} rf_entity_anim;

/* Entity facing directions (8-way, matching ROM record +0x14). */
typedef enum {
    RF_FACING_S = 0,  /* south (down, +Z) */
    RF_FACING_SW,
    RF_FACING_W,
    RF_FACING_NW,
    RF_FACING_N = 4,  /* north (up, -Z) */
    RF_FACING_NE,
    RF_FACING_E,
    RF_FACING_SE
} rf_facing;

/* One entity on the map. */
typedef struct {
    /* Model + animation */
    rf_model_file *model;       /* loaded .rfm (not owned if shared) */
    uint32_t model_idx;         /* model index within .rfm (usually 0) */
    rf_anim_file *clip_idle;    /* idle clip .rfca (not owned) */
    rf_anim_file *clip_walk;    /* walk clip .rfca (not owned) */
    rf_anim_state anim;         /* current playback state */
    rf_entity_anim anim_state;  /* idle or walk */

    /* Position + orientation (tile space) */
    rf_collision_ent ent;       /* collision state (x, z in tiles) */
    rf_facing facing;           /* 0..7 direction */

    /* Visual */
    float scale;                /* model scale factor (1.0 = native) */
    bool visible;               /* false = skip render */
    bool is_player;             /* true = player entity (driven by input) */
} rf_entity;

/* Global entity list. */
typedef struct {
    rf_entity entities[RF_ENTITY_MAX];
    size_t count;
} rf_entity_list;

/* Initialize an empty entity list. */
void rf_entity_list_init(rf_entity_list *list);

/* Add an entity to the list. Returns pointer to the entity, or NULL if full.
 * The caller fills in model/clip/position/facing after this. */
rf_entity *rf_entity_add(rf_entity_list *list);

/* Find an entity by is_player flag. Returns NULL if not found.
 * Returns a non-const pointer so the caller can mutate the entity. */
rf_entity *rf_entity_find_player(rf_entity_list *list);

/* Set an entity's animation state (idle or walk). Resets frame to 0 on
 * state change. */
void rf_entity_set_anim(rf_entity *e, rf_entity_anim state);

/* Update one entity's animation for the current tick. Advances the frame. */
void rf_entity_update_anim(rf_entity *e);

/* Update all entities in the list. */
void rf_entity_list_update_anim(rf_entity_list *list);

/* Build the world transform matrix for an entity (position + facing + scale).
 * Writes to `out` (rf_mat4). Returns true on success.
 * The transform is: translate(x*8, 0, z*8) * rotY(facing) * scale(scale).
 * Note: y=0 because the map is a 2D plane; the model stands on it. */
bool rf_entity_world_matrix(rf_mat4 *out, const rf_entity *e);

/* Render an entity into the frame buffer using its world transform.
 * Returns the number of triangles drawn, or -1 on error. */
int rf_entity_render(const rf_entity *e, uint8_t *buffer, int width, int height,
                     float *zbuffer, const rf_camera *cam);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_ENTITY_H */
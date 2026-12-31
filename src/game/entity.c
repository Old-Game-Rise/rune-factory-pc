/*
 * Entity system — Task M3e-3. See entity.h for the API.
 */
#include "entity.h"
#include "model_math.h"
#include "model_render.h"

#include <string.h>

void rf_entity_list_init(rf_entity_list *list)
{
    if (!list) {
        return;
    }
    memset(list, 0, sizeof(*list));
}

rf_entity *rf_entity_add(rf_entity_list *list)
{
    if (!list || list->count >= RF_ENTITY_MAX) {
        return NULL;
    }
    rf_entity *e = &list->entities[list->count];
    memset(e, 0, sizeof(*e));
    e->visible = true;
    e->scale = 1.0f;
    list->count++;
    return e;
}

rf_entity *rf_entity_find_player(rf_entity_list *list)
{
    if (!list) {
        return NULL;
    }
    for (size_t i = 0; i < list->count; i++) {
        if (list->entities[i].is_player) {
            return &list->entities[i];
        }
    }
    return NULL;
}

void rf_entity_set_anim(rf_entity *e, rf_entity_anim state)
{
    if (!e) {
        return;
    }
    if (e->anim_state == state) {
        return;
    }
    e->anim_state = state;
    /* Switch clip and reset frame. */
    const rf_anim_file *clip = (state == RF_ENTITY_ANIM_WALK) ? e->clip_walk : e->clip_idle;
    if (clip) {
        rf_anim_state_init(&e->anim, clip);
    }
}

void rf_entity_update_anim(rf_entity *e)
{
    if (!e) {
        return;
    }
    rf_anim_state_update(&e->anim);
}

void rf_entity_list_update_anim(rf_entity_list *list)
{
    if (!list) {
        return;
    }
    for (size_t i = 0; i < list->count; i++) {
        rf_entity_update_anim(&list->entities[i]);
    }
}

bool rf_entity_world_matrix(rf_mat4 *out, const rf_entity *e)
{
    if (!out || !e) {
        return false;
    }

    /* Translate to entity position (tile -> pixels: *8). */
    rf_mat4 translate;
    rf_mat4_translate(&translate, (float)e->ent.x * 8.0f, 0.0f, (float)e->ent.z * 8.0f);

    /* Rotate by facing. Each facing step is 45 degrees (PI/4 radians).
     * South (0) = +Z direction, so rotY(0) = identity.
     * The ROM uses 8-way facing; we map:
     *   S=0, SW=1, W=2, NW=3, N=4, NE=5, E=6, SE=7
     * Rotation angle = facing * PI/4. */
    rf_mat4 rot;
    float angle = (float)e->facing * (3.14159265358979323846f / 4.0f);
    rf_mat4_rot_y(&rot, angle);

    /* Scale. */
    rf_mat4 scale;
    rf_mat4_scale(&scale, e->scale, e->scale, e->scale);

    /* Composite: translate * rot * scale (apply scale first, then rot, then translate). */
    rf_mat4 tmp1;
    rf_mat4_mul(&tmp1, &rot, &scale);
    rf_mat4_mul(out, &translate, &tmp1);

    return true;
}

int rf_entity_render(const rf_entity *e, uint8_t *buffer, int width, int height,
                     float *zbuffer, const rf_camera *cam)
{
    if (!e || !e->model || !e->visible || !buffer || !cam) {
        return -1;
    }

    rf_mat4 world;
    if (!rf_entity_world_matrix(&world, e)) {
        return -1;
    }

    return rf_model_render(e->model, e->model_idx, buffer, width, height,
                           zbuffer, &world, cam);
}
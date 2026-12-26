/*
 * Sprite rendering system — Task L3.
 *
 * Simple overlay sprite rendering for entities on top of BG maps.
 * Currently supports solid colored rectangles as placeholders.
 * Future: NCER cell-based sprites, NSBMD 3D models.
 */
#ifndef RF_SPRITE_H
#define RF_SPRITE_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Sprite handle (opaque) */
typedef struct rf_sprite rf_sprite;

/* Create a new sprite with given properties */
rf_sprite *rf_sprite_create(int x, int y, int width, int height, 
                            uint8_t r, uint8_t g, uint8_t b);

/* Destroy a sprite */
void rf_sprite_destroy(rf_sprite *sprite);

/* Get sprite position */
void rf_sprite_get_pos(rf_sprite *sprite, int *x, int *y);

/* Move sprite to new position */
void rf_sprite_move(rf_sprite *sprite, int x, int y);

/* Set sprite color */
void rf_sprite_set_color(rf_sprite *sprite, uint8_t r, uint8_t g, uint8_t b);

/* Render all sprites into the buffer (call after BG render, before present) */
void rf_sprite_render_all(uint8_t *buffer, size_t width, size_t height);

/* Clear all sprites */
void rf_sprite_clear_all(void);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_SPRITE_H */
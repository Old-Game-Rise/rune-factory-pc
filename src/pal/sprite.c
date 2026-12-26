/*
 * Sprite rendering implementation — Task L3.
 */
#include "sprite.h"
#include <stdlib.h>
#include <string.h>

#define MAX_SPRITES 64

struct rf_sprite {
    int x, y;
    int width, height;
    uint8_t r, g, b;
    bool active;
};

static rf_sprite *g_sprites[MAX_SPRITES];
static int g_num_sprites = 0;

rf_sprite *rf_sprite_create(int x, int y, int width, int height,
                            uint8_t r, uint8_t g, uint8_t b)
{
    if (g_num_sprites >= MAX_SPRITES) {
        return NULL;
    }
    
    rf_sprite *sprite = (rf_sprite *)malloc(sizeof(rf_sprite));
    if (!sprite) {
        return NULL;
    }
    
    sprite->x = x;
    sprite->y = y;
    sprite->width = width;
    sprite->height = height;
    sprite->r = r;
    sprite->g = g;
    sprite->b = b;
    sprite->active = true;
    
    g_sprites[g_num_sprites++] = sprite;
    return sprite;
}

void rf_sprite_destroy(rf_sprite *sprite)
{
    if (!sprite) return;
    
    /* Find and remove from array */
    for (int i = 0; i < g_num_sprites; i++) {
        if (g_sprites[i] == sprite) {
            g_sprites[i] = g_sprites[g_num_sprites - 1];
            g_sprites[g_num_sprites - 1] = NULL;
            g_num_sprites--;
            break;
        }
    }
    
    free(sprite);
}

void rf_sprite_get_pos(rf_sprite *sprite, int *x, int *y)
{
    if (!sprite || !x || !y) return;
    *x = sprite->x;
    *y = sprite->y;
}

void rf_sprite_move(rf_sprite *sprite, int x, int y)
{
    if (!sprite) return;
    sprite->x = x;
    sprite->y = y;
}

void rf_sprite_set_color(rf_sprite *sprite, uint8_t r, uint8_t g, uint8_t b)
{
    if (!sprite) return;
    sprite->r = r;
    sprite->g = g;
    sprite->b = b;
}

void rf_sprite_render_all(uint8_t *buffer, size_t width, size_t height)
{
    if (!buffer) return;
    
    /* Render each active sprite */
    for (int i = 0; i < g_num_sprites; i++) {
        rf_sprite *sprite = g_sprites[i];
        if (!sprite || !sprite->active) continue;
        
        /* Clip to screen bounds */
        int x_start = sprite->x < 0 ? 0 : sprite->x;
        int y_start = sprite->y < 0 ? 0 : sprite->y;
        int x_end = sprite->x + sprite->width;
        int y_end = sprite->y + sprite->height;
        
        if (x_end > (int)width) x_end = width;
        if (y_end > (int)height) y_end = height;
        
        /* Fill pixels */
        for (int y = y_start; y < y_end; y++) {
            for (int x = x_start; x < x_end; x++) {
                size_t offset = (y * width + x) * 4;
                buffer[offset + 0] = sprite->r;
                buffer[offset + 1] = sprite->g;
                buffer[offset + 2] = sprite->b;
                buffer[offset + 3] = 255;  /* Opaque */
            }
        }
    }
}

void rf_sprite_clear_all(void)
{
    for (int i = 0; i < g_num_sprites; i++) {
        if (g_sprites[i]) {
            free(g_sprites[i]);
            g_sprites[i] = NULL;
        }
    }
    g_num_sprites = 0;
}
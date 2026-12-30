/*
 * Linux PAL implementation — Task J4 skeleton + Task K1 window/input backend.
 *
 * Uses SDL2 for windowing, keyboard events, and rendering (Task K1).
 * Game logic must never call these directly.
 */
#include "rf/pal.h"

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <SDL2/SDL.h>

static uint64_t g_start_ms;
static SDL_Window *g_window;
static SDL_Renderer *g_renderer;
static SDL_Texture *g_texture;
static uint32_t g_key_state;      /* currently held */
static uint32_t g_key_pressed;    /* transitioned to held since last frame */
static uint32_t g_key_released;   /* transitioned to released since last frame */
static uint32_t g_prev_key_state; /* previous frame's held state */
/* Task M2: test-only key injection. Synthetic SDL events do not reach
 * SDL_GetKeyboardState on this host (see tools/test_scene_input.c), so
 * headless tests inject the held-key mask directly. Never set by game code. */
static uint32_t g_test_key_mask;
static bool g_test_key_active;

bool rf_pal_init(char *err, size_t err_size)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        if (err) snprintf(err, err_size, "clock_gettime failed");
        return false;
    }
    g_start_ms = (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;

    if (SDL_Init(SDL_INIT_VIDEO) < 0) {
        if (err) snprintf(err, err_size, "SDL_Init failed: %s", SDL_GetError());
        return false;
    }

    /* Task L8: audio is optional — the game keeps running with audio
     * disabled if no device is available (e.g. headless CI). */
    {
        char aerr[128];
        if (!rf_audio_init(aerr, sizeof(aerr))) {
            printf("rf: audio disabled (%s)\n", aerr);
        }
    }

    g_window = SDL_CreateWindow(
        "Rune Factory PC Port",
        SDL_WINDOWPOS_CENTERED,
        SDL_WINDOWPOS_CENTERED,
        256, 192, /* NDS native resolution */
        SDL_WINDOW_SHOWN);

    if (!g_window) {
        if (err) snprintf(err, err_size, "SDL_CreateWindow failed: %s", SDL_GetError());
        SDL_Quit();
        return false;
    }

    g_renderer = SDL_CreateRenderer(g_window, -1, SDL_RENDERER_ACCELERATED);
    if (!g_renderer) {
        if (err) snprintf(err, err_size, "SDL_CreateRenderer failed: %s", SDL_GetError());
        SDL_DestroyWindow(g_window);
        SDL_Quit();
        return false;
    }

    /* Create a texture for the back buffer (RGBA8, little-endian) */
    g_texture = SDL_CreateTexture(
        g_renderer,
        SDL_PIXELFORMAT_ABGR8888, /* RGBA in memory on little-endian */
        SDL_TEXTUREACCESS_STREAMING,
        256, 192);

    if (!g_texture) {
        if (err) snprintf(err, err_size, "SDL_CreateTexture failed: %s", SDL_GetError());
        SDL_DestroyRenderer(g_renderer);
        SDL_DestroyWindow(g_window);
        SDL_Quit();
        return false;
    }

    g_key_state = 0;
    g_key_pressed = 0;
    g_key_released = 0;
    g_prev_key_state = 0;

    return true;
}

void rf_pal_shutdown(void)
{
    rf_audio_shutdown();
    if (g_texture) {
        SDL_DestroyTexture(g_texture);
        g_texture = NULL;
    }
    if (g_renderer) {
        SDL_DestroyRenderer(g_renderer);
        g_renderer = NULL;
    }
    if (g_window) {
        SDL_DestroyWindow(g_window);
        g_window = NULL;
    }
    SDL_Quit();
}

uint64_t rf_pal_time_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    uint64_t now = (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
    return now - g_start_ms;
}

bool rf_pal_wait_frame(uint64_t frame_period_ns)
{
    struct timespec ts;
    ts.tv_sec = (time_t)(frame_period_ns / 1000000000u);
    ts.tv_nsec = (long)(frame_period_ns % 1000000000u);
    return nanosleep(&ts, NULL) == 0;
}

uint32_t rf_pal_keys_held(void)
{
    return g_key_state;
}

uint32_t rf_pal_keys_pressed(void)
{
    return g_key_pressed;
}

uint32_t rf_pal_keys_released(void)
{
    return g_key_released;
}

/* Map SDL key to logical rf_key bit; returns 0 if unmapped */
static uint32_t map_sdl_key_to_rf(uint16_t keysym_sym)
{
    switch (keysym_sym) {
        case SDL_SCANCODE_X: return RF_KEY_A;
        case SDL_SCANCODE_Z: return RF_KEY_B;
        case SDL_SCANCODE_RETURN: return RF_KEY_START;
        case SDL_SCANCODE_BACKSPACE: return RF_KEY_SELECT;
        case SDL_SCANCODE_RIGHT: return RF_KEY_RIGHT;
        case SDL_SCANCODE_LEFT: return RF_KEY_LEFT;
        case SDL_SCANCODE_UP: return RF_KEY_UP;
        case SDL_SCANCODE_DOWN: return RF_KEY_DOWN;
        case SDL_SCANCODE_A: return RF_KEY_L;
        case SDL_SCANCODE_S: return RF_KEY_R;
        default: return 0;
    }
}

/* Process SDL events and update key state. Must be called once per frame. */
void rf_pal_update_input(void)
{
    SDL_Event event;
    uint32_t new_key_state = 0;

    /* Store previous state for edge detection */
    g_prev_key_state = g_key_state;

    /* Process all pending events */
    while (SDL_PollEvent(&event)) {
        if (event.type == SDL_QUIT) {
            /* Set a flag to quit the main loop */
            /* For now, we'll handle this in main.c via a separate check */
            continue;
        }

        if (event.type == SDL_KEYDOWN || event.type == SDL_KEYUP) {
            uint32_t rf_key = map_sdl_key_to_rf(event.key.keysym.sym);
            if (rf_key != 0) {
                if (event.key.type == SDL_KEYDOWN) {
                    new_key_state |= rf_key;
                }
                /* SDL_KEYUP will clear the bit below */
            }
        }
    }

    /* Update the key state based on SDL's internal keyboard state */
    const uint8_t *sdl_keys = SDL_GetKeyboardState(NULL);
    new_key_state = 0;

    /* Task M2: test injection overrides the physical keyboard state. */
    if (g_test_key_active) {
        new_key_state = g_test_key_mask;
        g_key_pressed = new_key_state & ~g_prev_key_state;
        g_key_released = g_prev_key_state & ~new_key_state;
        g_key_state = new_key_state;
        return;
    }
    
    /* Check all mapped keys */
    if (sdl_keys[SDL_SCANCODE_X]) new_key_state |= RF_KEY_A;
    if (sdl_keys[SDL_SCANCODE_Z]) new_key_state |= RF_KEY_B;
    if (sdl_keys[SDL_SCANCODE_RETURN]) new_key_state |= RF_KEY_START;
    if (sdl_keys[SDL_SCANCODE_BACKSPACE]) new_key_state |= RF_KEY_SELECT;
    if (sdl_keys[SDL_SCANCODE_RIGHT]) new_key_state |= RF_KEY_RIGHT;
    if (sdl_keys[SDL_SCANCODE_LEFT]) new_key_state |= RF_KEY_LEFT;
    if (sdl_keys[SDL_SCANCODE_UP]) new_key_state |= RF_KEY_UP;
    if (sdl_keys[SDL_SCANCODE_DOWN]) new_key_state |= RF_KEY_DOWN;
    if (sdl_keys[SDL_SCANCODE_A]) new_key_state |= RF_KEY_L;
    if (sdl_keys[SDL_SCANCODE_S]) new_key_state |= RF_KEY_R;

    /* Compute edges */
    g_key_pressed = new_key_state & ~g_prev_key_state;
    g_key_released = g_prev_key_state & ~new_key_state;
    g_key_state = new_key_state;
}

/* Task M2 (test-only): inject a held-key bitmask, overriding the physical
 * keyboard until rf_pal_test_set_keys(0) clears the override. Used by the
 * headless M2 warp test; not part of the game-facing API. */
void rf_pal_test_set_keys(uint32_t mask)
{
    g_test_key_active = (mask != 0);
    g_test_key_mask = mask;
}

/* Check if the user wants to quit (window close or ESC key) */
bool rf_pal_should_quit(void)
{
    SDL_Event event;
    while (SDL_PollEvent(&event)) {
        if (event.type == SDL_QUIT) {
            return true;
        }
        if (event.type == SDL_KEYDOWN && event.key.keysym.sym == SDLK_ESCAPE) {
            return true;
        }
    }
    return false;
}

/* Update the SDL texture with RGBA8 buffer data (Task K2). */
void rf_render_update_texture(uint8_t const *rgba_buffer, size_t width, size_t height)
{
    if (!g_texture || !rgba_buffer) return;
    
    /* Lock the texture and update it */
    void *pixels;
    int pitch;
    if (SDL_LockTexture(g_texture, NULL, &pixels, &pitch) == 0) {
        /* Copy row by row (pitch may differ from width*4) */
        for (size_t y = 0; y < height; y++) {
            memcpy((uint8_t *)pixels + y * pitch, 
                   rgba_buffer + y * width * 4, 
                   width * 4);
        }
        SDL_UnlockTexture(g_texture);
    }
    
    /* Render the texture to the screen */
    SDL_RenderCopy(g_renderer, g_texture, NULL, NULL);
}

void rf_render_begin(uint8_t r, uint8_t g, uint8_t b)
{
    /* Clear the renderer to the specified color */
    SDL_SetRenderDrawColor(g_renderer, r, g, b, 255);
    SDL_RenderClear(g_renderer);
}

void rf_render_end(void)
{
    /* Present the renderer */
    SDL_RenderPresent(g_renderer);
}

/* Task L6: Filesystem implementation for extracted ROM assets */

struct rf_file {
    FILE *fp;
    char path[512]; /* cached for debugging */
};

static char g_asset_root[512] = "extracted/fs";
static bool g_root_set = false;

bool rf_assets_set_root(char const *root)
{
    if (!root) return false;
    
    /* Check if directory exists */
    FILE *test = fopen(root, "r");
    if (test) {
        fclose(test);
    } else {
        /* Try to create it or check if it's a file */
        /* For now, just accept it */
    }
    
    strncpy(g_asset_root, root, sizeof(g_asset_root) - 1);
    g_asset_root[sizeof(g_asset_root) - 1] = '\0';
    g_root_set = true;
    return true;
}

rf_file *rf_fs_open(char const *path)
{
    if (!path || !g_root_set) return NULL;
    
    /* Build full path */
    char full_path[1024];
    snprintf(full_path, sizeof(full_path), "%s/%s", g_asset_root, path);
    
    FILE *fp = fopen(full_path, "rb");
    if (!fp) {
        return NULL;
    }
    
    rf_file *f = (rf_file *)malloc(sizeof(rf_file));
    if (!f) {
        fclose(fp);
        return NULL;
    }
    
    f->fp = fp;
    strncpy(f->path, full_path, sizeof(f->path) - 1);
    f->path[sizeof(f->path) - 1] = '\0';
    
    return f;
}

size_t rf_fs_read(rf_file *f, void *buf, size_t size)
{
    if (!f || !f->fp || !buf) return (size_t)-1;
    
    size_t bytes_read = fread(buf, 1, size, f->fp);
    return bytes_read;
}

long rf_fs_get_size(rf_file *f)
{
    if (!f || !f->fp) return 0;
    
    long current = ftell(f->fp);
    if (current < 0) return 0;
    
    if (fseek(f->fp, 0, SEEK_END) != 0) return 0;
    
    long size = ftell(f->fp);
    if (size < 0) return 0;
    
    /* Restore position */
    fseek(f->fp, current, SEEK_SET);
    
    return size;
}

void rf_fs_close(rf_file *f)
{
    if (!f) return;
    
    if (f->fp) {
        fclose(f->fp);
        f->fp = NULL;
    }
    
    free(f);
}

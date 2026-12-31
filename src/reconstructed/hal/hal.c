// hal/hal.c — PC HAL implementation (SDL2 + POSIX).
// Stubs that satisfy the N0 "compiles and links" gate; real
// behavior filled in as N1–N7 reconstruct the game.
#include "hal.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>

static SDL_Window   *g_window   = NULL;
static SDL_Renderer *g_renderer = NULL;
static uint64_t      g_frame_start_ns = 0;
static uint32_t      g_key_current = 0;
static uint32_t      g_key_prev    = 0;

// ---------------------------------------------------------------- init/quit

int hal_init(void)
{
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO | SDL_INIT_EVENTS) != 0) {
        fprintf(stderr, "hal_init: SDL_Init failed: %s\n", SDL_GetError());
        return -1;
    }
    return 0;
}

void hal_quit(void)
{
    hal_window_close();
    SDL_Quit();
}

// ---------------------------------------------------------------- window

int hal_window_init(const char *title, int width, int height)
{
    g_window = SDL_CreateWindow(title,
                                SDL_WINDOWPOS_CENTERED,
                                SDL_WINDOWPOS_CENTERED,
                                width, height,
                                SDL_WINDOW_SHOWN);
    if (!g_window) {
        fprintf(stderr, "hal_window_init: %s\n", SDL_GetError());
        return -1;
    }
    g_renderer = SDL_CreateRenderer(g_window, -1,
                                    SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC);
    if (!g_renderer) {
        // Fall back to software renderer without vsync.
        g_renderer = SDL_CreateRenderer(g_window, -1, SDL_RENDERER_SOFTWARE);
    }
    if (!g_renderer) {
        fprintf(stderr, "hal_window_init: renderer: %s\n", SDL_GetError());
        return -1;
    }
    return 0;
}

void hal_window_close(void)
{
    if (g_renderer) { SDL_DestroyRenderer(g_renderer); g_renderer = NULL; }
    if (g_window)   { SDL_DestroyWindow(g_window);     g_window   = NULL; }
}

void hal_begin_frame(void)
{
    g_frame_start_ns = hal_time_ns();
    g_key_prev = g_key_current;
    g_key_current = 0;

    SDL_Event ev;
    while (SDL_PollEvent(&ev)) {
        if (ev.type == SDL_QUIT) {
            hal_quit();
            exit(0);
        }
        if (ev.type == SDL_KEYDOWN) {
            switch (ev.key.keysym.sym) {
            case SDLK_z: case SDLK_LCTRL:  g_key_current |= HAL_KEY_A; break;
            case SDLK_x: case SDLK_LALT:   g_key_current |= HAL_KEY_B; break;
            case SDLK_RETURN:              g_key_current |= HAL_KEY_START; break;
            case SDLK_BACKSPACE:           g_key_current |= HAL_KEY_SELECT; break;
            case SDLK_RIGHT:               g_key_current |= HAL_KEY_RIGHT; break;
            case SDLK_LEFT:                g_key_current |= HAL_KEY_LEFT; break;
            case SDLK_UP:                  g_key_current |= HAL_KEY_UP; break;
            case SDLK_DOWN:                g_key_current |= HAL_KEY_DOWN; break;
            case SDLK_a:                   g_key_current |= HAL_KEY_L; break;
            case SDLK_s:                   g_key_current |= HAL_KEY_R; break;
            default: break;
            }
        }
    }
}

void hal_end_frame(void)
{
    SDL_RenderPresent(g_renderer);

    // Pace to ~60 Hz (NDS frame rate) when vsync unavailable.
    uint64_t elapsed = hal_time_ns() - g_frame_start_ns;
    uint64_t target  = 1000000000ull / 60;  // 16.67 ms
    if (elapsed < target) {
        uint64_t rem = target - elapsed;
        struct timespec ts;
        ts.tv_sec  = (time_t)(rem / 1000000000ull);
        ts.tv_nsec = (long)(rem % 1000000000ull);
        nanosleep(&ts, NULL);
    }
}

void hal_wait_vblank(void)
{
    // With SDL_RENDERER_PRESENTVSYNC the present call already paces us.
    // Without it, hal_end_frame sleeps. Nothing extra needed here.
}

// ---------------------------------------------------------------- input

int hal_key_held(uint32_t keymask)
{
    return (g_key_current & keymask) != 0;
}

int hal_key_pressed(uint32_t keymask)
{
    return (g_key_current & keymask & ~g_key_prev) != 0;
}

// ---------------------------------------------------------------- timing

uint64_t hal_time_ns(void)
{
    return SDL_GetPerformanceCounter() * 1000000000ull / SDL_GetPerformanceFrequency();
}

void hal_sleep_ms(uint32_t ms)
{
    struct timespec ts;
    ts.tv_sec  = (time_t)(ms / 1000);
    ts.tv_nsec = (long)((ms % 1000) * 1000000);
    nanosleep(&ts, NULL);
}

// ---------------------------------------------------------------- file system (stubs)

int hal_fs_open(const char *path)
{
    return open(path, O_RDONLY);
}

int hal_fs_read(int fd, void *buf, int len)
{
    return (int)read(fd, buf, (size_t)len);
}

void hal_fs_close(int fd)
{
    if (fd >= 0) close(fd);
}

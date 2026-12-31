// hal/hal.h — Hardware Abstraction Layer for the PC port.
// Maps NitroSDK OS/GX/MX calls to SDL2 + POSIX equivalents.
// The reconstructed game code includes <nitro/os.h> etc. as-is;
// this header provides the PC-side implementations.
#ifndef RF_HAL_H
#define RF_HAL_H

#include <SDL2/SDL.h>
#include <stdint.h>

// --- OS init/terminate ---
// NDS: OS_Init(), OS_Quit()
// PC:  SDL_Init(SDL_INIT_VIDEO|SDL_INIT_AUDIO), SDL_Quit()
int  hal_init(void);
void hal_quit(void);

// --- Window / display ---
// NDS: GX_Beg(), GX_End(), GX_WaitForVBlank()
// PC:  SDL window + renderer, frame pacing at 60 Hz
int  hal_window_init(const char *title, int width, int height);
void hal_window_close(void);
void hal_begin_frame(void);   // GX_Beg equivalent
void hal_end_frame(void);     // GX_End + swap + vblank wait
void hal_wait_vblank(void);   // GX_WaitForVBlank equivalent

// --- Input ---
// NDS: KEYCNT / KEY_INPUT registers
// PC:  SDL keyboard state
int  hal_key_held(uint32_t keymask);   // bitwise OR of HAL_KEY_*
int  hal_key_pressed(uint32_t keymask); // edge-triggered

#define HAL_KEY_A       (1u << 0)
#define HAL_KEY_B       (1u << 1)
#define HAL_KEY_SELECT  (1u << 2)
#define HAL_KEY_START   (1u << 3)
#define HAL_KEY_RIGHT   (1u << 4)
#define HAL_KEY_LEFT    (1u << 5)
#define HAL_KEY_UP      (1u << 6)
#define HAL_KEY_DOWN    (1u << 7)
#define HAL_KEY_R       (1u << 8)
#define HAL_KEY_L       (1u << 9)

// --- Timing ---
// NDS: OS_GetTime(), OS_CalcTimeout()
// PC:  SDL_GetPerformanceCounter()
uint64_t hal_time_ns(void);
void     hal_sleep_ms(uint32_t ms);

// --- File system ---
// NDS: FS_OpenFileFast(), FS_ReadFile(), FS_Close()
// PC:  POSIX open/read/close (extracted/fs/ directory)
// Stubs for now; real implementation in N3+.
int  hal_fs_open(const char *path);
int  hal_fs_read(int fd, void *buf, int len);
void hal_fs_close(int fd);

#endif // RF_HAL_H

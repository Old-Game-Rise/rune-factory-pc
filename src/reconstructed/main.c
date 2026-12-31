// src/reconstructed/main.c — N0 stub entry point.
// Placeholder for the reconstructed main loop (arm9 0x02001368).
// N0 gate: compiles, links against SDL2, opens a window, prints frame count.
#include <stdio.h>
#include "hal/hal.h"

int main(int argc, char **argv)
{
    (void)argc; (void)argv;

    if (hal_init() != 0) return 1;
    if (hal_window_init("Rune Factory PC (reconstructed)", 512, 256) != 0) {
        hal_quit();
        return 1;
    }

    printf("N0 stub: HAL initialized, window open. Running 120 frames then exiting.\n");

    unsigned int frames = 0;
    while (frames < 120) {
        hal_begin_frame();
        hal_end_frame();
        frames++;
    }

    printf("N0 stub: %u frames rendered.\n", frames);
    hal_quit();
    return 0;
}

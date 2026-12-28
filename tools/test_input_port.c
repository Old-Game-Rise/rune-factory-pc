/*
 * Unit test for the ported keypad input (Task L5).
 *
 * Verifies src/core/input.c against the ROM behaviour traced in
 * analysis/reports/input_port.md (scanner 0x02013e90, edge 0x02013fb8,
 * repeat 0x02013f30). Synthetic key sequences only — no hardware.
 *
 * Build & run (from project root):
 *   gcc -O2 -Wall -Wextra -Isrc/core tools/test_input_port.c \
 *       src/core/input.c -o /tmp/test_input_port && /tmp/test_input_port
 */
#include <assert.h>
#include <stdio.h>
#include "input.h"

#define UP    0x40u
#define DOWN  0x80u
#define LEFT  0x20u
#define RIGHT 0x10u
#define START 0x08u

static int g_fail;
#define CHECK(cond, msg) do { \
    if (!(cond)) { printf("FAIL: %s (line %d)\n", msg, __LINE__); g_fail++; } \
    else { printf("ok: %s\n", msg); } \
} while (0)

int main(void)
{
    rf_key_state s;

    /* --- 1. Press edge + held snapshot --- */
    rf_input_init(&s, 24, 30);
    rf_input_scan(&s, UP);
    CHECK(rf_input_pressed(&s) == UP,   "frame 1: pressed == UP");
    CHECK(rf_input_held(&s) == UP,      "frame 1: held == UP");
    CHECK(rf_input_repeat(&s) == UP,    "frame 1: repeat_out == UP (press frame)");

    /* --- 2. Held without repeat (frames 2..24) --- */
    for (int f = 2; f <= 24; f++) {
        rf_input_scan(&s, UP);
        if (f == 2) {
            CHECK(rf_input_pressed(&s) == 0,  "frame 2: pressed cleared");
            CHECK(rf_input_repeat(&s) == 0,   "frame 2: no repeat yet");
        }
    }
    CHECK(rf_input_held(&s) == UP, "frame 24: still held");

    /* --- 3. First auto-repeat tick at frame 25 (ctr reaches delay=24) --- */
    rf_input_scan(&s, UP); /* frame 25 */
    CHECK(rf_input_repeat(&s) == UP, "frame 25: first repeat tick");

    /* --- 4. No tick on frames 26..30, tick again at frame 31 (period 6) --- */
    for (int f = 26; f <= 30; f++) rf_input_scan(&s, UP);
    CHECK(rf_input_repeat(&s) == 0, "frame 30: no repeat between ticks");
    rf_input_scan(&s, UP); /* frame 31 */
    CHECK(rf_input_repeat(&s) == UP, "frame 31: second repeat tick (period 6)");

    /* --- 5. Release clears held/pressed --- */
    rf_input_scan(&s, 0);
    CHECK(rf_input_pressed(&s) == 0, "release: pressed == 0");
    CHECK(rf_input_held(&s) == 0,    "release: held == 0");

    /* --- 6. Buttons do NOT auto-repeat (only 0xff0 bits) --- */
    rf_input_init(&s, 24, 30);
    rf_input_scan(&s, START);
    for (int f = 2; f <= 40; f++) rf_input_scan(&s, START);
    CHECK(rf_input_repeat(&s) == 0, "START held 40 frames: no repeat (button)");

    /* --- 7. Directional exclusion: LEFT+RIGHT cancel in held --- */
    rf_input_init(&s, 24, 30);
    rf_input_scan(&s, LEFT | RIGHT);
    CHECK(rf_input_held(&s) == 0,     "LEFT|RIGHT: held cancels to 0");
    CHECK(rf_input_pressed(&s) == 0,  "LEFT|RIGHT: pressed cancels to 0");

    /* --- 8. UP+DOWN cancel --- */
    rf_input_init(&s, 24, 30);
    rf_input_scan(&s, UP | DOWN);
    CHECK(rf_input_held(&s) == 0, "UP|DOWN: held cancels to 0");

    /* --- 9. scan_gate reset path zeroes state --- */
    rf_input_init(&s, 24, 30);
    rf_input_scan(&s, UP);
    s.scan_gate = 1;
    rf_input_scan(&s, UP);
    CHECK(rf_input_held(&s) == 0 && rf_input_pressed(&s) == 0 &&
          rf_input_repeat(&s) == 0, "scan_gate: state reset");
    CHECK(s.repeat_delay == 24 && s.repeat_rate == 30,
          "scan_gate: thresholds preserved");

    if (g_fail == 0) {
        printf("\nALL TESTS PASSED\n");
        return 0;
    }
    printf("\n%d TEST(S) FAILED\n", g_fail);
    return 1;
}
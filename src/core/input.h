/*
 * Input key-state tracker — ported from ROM (Task L5).
 *
 * Faithful C port of the NDS keypad scan/state tracker:
 *   scanner  ROM 0x02013e90  (per-frame entry, reads KEY_INPUT 0x04000130)
 *   edge     ROM 0x02013fb8  (pressed/released accumulation + d-pad exclusion)
 *   repeat   ROM 0x02013f30  (auto-repeat counter, delay/rate thresholds)
 *   init     ROM 0x020140d8  (thresholds + zero state)
 *
 * Struct layout mirrors the ROM key-state struct field-for-field (see
 * analysis/reports/input_port.md §2). Field offsets are preserved so the
 * port can be diffed against the ROM logic line by line.
 *
 * The NDS keypad word is active-low; the ROM inverts it (XOR 0x2fff) and
 * masks to 0x2fff. On PC the PAL supplies the final active-high key state,
 * so rf_input_scan() takes raw active-high keys and applies the mask only.
 */
#ifndef RF_INPUT_H
#define RF_INPUT_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Auto-repeat thresholds used by the original game (init call at ROM
 * 0x02025814: delay=0x18, rate=0x30... actually rate=0x1e=30). At 60 Hz:
 * first repeat 24 frames (~400 ms) after press, then every 6 frames (~100 ms).
 * Only bits 4..11 (d-pad + L/R) auto-repeat; A/B/SELECT/START do not. */
#define RF_INPUT_REPEAT_DELAY_DEFAULT 24u
#define RF_INPUT_REPEAT_RATE_DEFAULT  30u

/* Key-state struct — offsets match the ROM struct (input_port.md §2). */
typedef struct rf_key_state {
    uint32_t keys;         /* +0x00 current-frame keys, active-high, &0x2fff */
    uint32_t prev_keys;    /* +0x04 previous-frame keys */
    uint32_t held;         /* +0x08 held accumulator (internal) */
    uint32_t pressed;      /* +0x0c pressed accumulator (internal) */
    uint32_t released;     /* +0x10 released accumulator (internal, discarded) */
    uint32_t repeat_ctr;   /* +0x14 auto-repeat counter */
    uint32_t repeat_delay; /* +0x18 repeat delay threshold */
    uint32_t repeat_rate;  /* +0x1c repeat rate threshold */
    uint32_t pressed_out;  /* +0x20 pressed snapshot (output) */
    uint32_t held_out;     /* +0x24 held snapshot (output) */
    uint32_t repeat_out;   /* +0x28 repeat indicator (output) */
    uint32_t scan_gate;    /* +0x2c nonzero -> reset path (zero state) */
} rf_key_state;

/* Initialize key state with auto-repeat thresholds (frames).
 * Mirrors ROM 0x020140d8 (minus the redundant second scan). */
void rf_input_init(rf_key_state *s, uint32_t delay, uint32_t rate);

/* Scan one frame. raw_keys = current held keys, active-high (from PAL).
 * Reproduces ROM 0x02013e90 + 0x02013fb8 + 0x02013f30. After the call,
 * read pressed_out / held_out / repeat_out. */
void rf_input_scan(rf_key_state *s, uint32_t raw_keys);

/* Output accessors (ROM snapshot fields). */
static inline uint32_t rf_input_pressed(const rf_key_state *s) { return s->pressed_out; }
static inline uint32_t rf_input_held(const rf_key_state *s)     { return s->held_out; }
static inline uint32_t rf_input_repeat(const rf_key_state *s)   { return s->repeat_out; }

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_INPUT_H */
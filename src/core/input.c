/*
 * Input key-state tracker — ported from ROM (Task L5).
 * See input.h and analysis/reports/input_port.md for the ROM evidence.
 */
#include "input.h"

/* Directional exclusion from ROM 0x02013fb8: when a direction bit is present
 * in `edge`, clear its opposite from the accumulator. Pairs: LEFT(0x20)<->
 * RIGHT(0x10), DOWN(0x40)<->UP(0x80). Applied to held, pressed and released. */
static void dir_exclusion(uint32_t *acc, uint32_t edge)
{
    if (edge & 0x20u) *acc &= ~0x10u; /* LEFT  -> clear RIGHT */
    if (edge & 0x10u) *acc &= ~0x20u; /* RIGHT -> clear LEFT  */
    if (edge & 0x40u) *acc &= ~0x80u; /* UP    -> clear DOWN  */
    if (edge & 0x80u) *acc &= ~0x40u; /* DOWN  -> clear UP    */
}

void rf_input_init(rf_key_state *s, uint32_t delay, uint32_t rate)
{
    s->repeat_delay = delay;
    s->repeat_rate  = rate;
    s->keys        = 0;
    s->prev_keys   = 0;
    s->held        = 0;
    s->pressed     = 0;
    s->released    = 0;
    s->repeat_ctr  = 0;
    s->pressed_out = 0;
    s->held_out    = 0;
    s->repeat_out  = 0;
    s->scan_gate   = 0;
}

/* Edge detection — ROM 0x02013fb8. */
static void edge_detect(rf_key_state *s)
{
    uint32_t cur  = s->keys;
    uint32_t prev = s->prev_keys;

    /* Held accumulator + directional exclusion. */
    s->held |= cur;
    dir_exclusion(&s->held, cur);

    /* Pressed accumulator: cur & ~prev. */
    uint32_t edge = cur & (prev ^ cur);
    s->pressed |= edge;
    dir_exclusion(&s->pressed, edge);

    /* Released accumulator: prev & ~cur. (Computed and discarded by the ROM
     * each frame — kept for fidelity; not exposed as an output.) */
    uint32_t rel = prev & (prev ^ cur);
    s->released |= rel;
    dir_exclusion(&s->released, rel);

    /* Save current as previous for the next frame. */
    s->prev_keys = cur;
}

/* Auto-repeat — ROM 0x02013f30. */
static void auto_repeat(rf_key_state *s)
{
    s->repeat_out = s->pressed;
    s->repeat_ctr++;

    /* Reset the counter if the held key set changed since last frame. */
    if ((s->held_out & 0xff0u) != (s->held & 0xff0u)) {
        s->repeat_ctr = 0;
    }

    /* Repeat tick: first when ctr == delay, then every (rate - delay) frames.
     * Only directional/shoulder bits (0xff0) repeat. */
    if (s->repeat_ctr == s->repeat_delay) {
        s->repeat_ctr = s->repeat_delay;
        s->repeat_out = s->held & 0xff0u;
    } else if (s->repeat_ctr >= s->repeat_rate) {
        s->repeat_ctr = s->repeat_delay;
        s->repeat_out = s->held & 0xff0u;
    }

    /* Snapshot outputs; clear accumulators for the next frame. */
    s->held_out    = s->held;
    s->pressed_out = s->pressed;
    s->released    = 0;
    s->held        = 0;
    s->pressed     = 0;
}

void rf_input_scan(rf_key_state *s, uint32_t raw_keys)
{
    if (s->scan_gate != 0) {
        /* Reset path — ROM 0x02013ea4: zero all state (thresholds kept). */
        s->keys        = 0;
        s->prev_keys   = 0;
        s->held        = 0;
        s->pressed     = 0;
        s->released    = 0;
        s->repeat_ctr  = 0;
        s->pressed_out = 0;
        s->held_out    = 0;
        s->repeat_out  = 0;
        return;
    }

    /* Scan path — ROM 0x02013ee8. The ROM reads KEY_INPUT (active-low) OR'd
     * with a shared-work word (0x027fffa8, role HYPOTHESIS), XOR 0x2fff to
     * invert to active-high, and masks 0x2fff. The PAL already provides
     * active-high keys, so only the mask is applied here. */
    s->keys = raw_keys & 0x2fffu;

    edge_detect(s);
    auto_repeat(s);
}
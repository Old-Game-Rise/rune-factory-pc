/*
 * Interactable trigger system — Task L4b (prototype). See triggers.h.
 * Platform-independent: no PAL calls; interaction is reported via callback.
 */
#include "triggers.h"

static const rf_trigger *g_records;
static size_t g_count;
static rf_trigger_cb g_cb;
static void *g_user;
static bool g_inside[RF_TRIGGERS_MAX];

void rf_triggers_set(const rf_trigger *records, size_t count,
                     rf_trigger_cb cb, void *user)
{
    g_records = records;
    g_count = count;
    if (g_count > RF_TRIGGERS_MAX) {
        g_count = RF_TRIGGERS_MAX;
    }
    g_cb = cb;
    g_user = user;
    rf_triggers_reset();
}

void rf_triggers_reset(void)
{
    for (size_t i = 0; i < RF_TRIGGERS_MAX; i++) {
        g_inside[i] = false;
    }
    /* NOTE: we do not clear the record `touched` latch here because the table
     * is a const reference; the latch is informational only in this prototype.
     * Real .map loading would reset it per scene load (mirrors the runtime
     * 0x00 -> 0x01 touch latch observed in Phase 2b/2c). */
}

static bool aabb_overlap(int px, int py, int pw, int ph,
                         const rf_trigger *t)
{
    return px < (int)t->x + (int)t->w && px + pw > (int)t->x &&
           py < (int)t->y + (int)t->h && py + ph > (int)t->y;
}

void rf_triggers_update(int px, int py, int pw, int ph)
{
    if (!g_records || !g_cb) {
        return;
    }
    for (size_t i = 0; i < g_count; i++) {
        const rf_trigger *t = &g_records[i];
        bool now = aabb_overlap(px, py, pw, ph, t);
        /* Fire on the entering edge (false -> true) for records with an
         * interaction id; mirror the touch latch on the record. */
        if (now && !g_inside[i]) {
            if (t->evt != 0) {
                g_cb(t->evt, t->id, g_user);
            }
        }
        g_inside[i] = now;
    }
}

size_t rf_triggers_count(void)
{
    return g_count;
}

void rf_triggers_get_latches(uint8_t *out, size_t max)
{
    if (!out) return;
    for (size_t i = 0; i < max; i++) {
        out[i] = (i < g_count && g_inside[i]) ? 1 : 0;
    }
}

void rf_triggers_set_latches(const uint8_t *in, size_t count)
{
    for (size_t i = 0; i < RF_TRIGGERS_MAX; i++) {
        g_inside[i] = (in && i < count) ? (in[i] != 0) : false;
    }
}
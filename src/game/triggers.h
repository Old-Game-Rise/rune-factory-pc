/*
 * Interactable trigger system — Task L4b (prototype).
 *
 * Reimplements the record-table hit-test recovered in Task L4
 * (analysis/reports/map_collision_re.md): the 24-byte record array in each
 * .map file is an INTERACTABLE/trigger table (doors, signs, crops, warps),
 * NOT terrain collision. The ROM hit-test FUN_02043290 is a point-in-AABB
 * containment test over records with this layout:
 *
 *   +0x01  type  u8
 *   +0x06  x     u16   (pixel-space AABB)
 *   +0x08  y     u16
 *   +0x0a  w     u16
 *   +0x0c  h     u16
 *   +0x0e  evt   u8    interaction id (0 = none; 1..3 branch scene type)
 *   +0x0f  id    u8
 *   +0x15  flag  u8    runtime "touched" latch
 *
 * This module keeps the same record shape and AABB overlap semantics so the
 * recovered logic ports unchanged. Terrain (wall) collision is a SEPARATE,
 * still-unresolved system and is deliberately NOT implemented here (deferred).
 */
#ifndef RF_TRIGGERS_H
#define RF_TRIGGERS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RF_TRIGGERS_MAX 256

/* One interactable record (mirrors the 24-byte .map record fields).
 * evt/id semantics traced 2026-12-30 (analysis/reports/evt_field_trace.md):
 *   evt = transition/interaction type; id selects the spawn record in the
 *   destination map (spawn_px/spawn_py/facing). 0x83/0xff = no-interaction. */
typedef struct rf_trigger {
    uint8_t  type;    /* +0x01 */
    uint16_t x, y;    /* +0x06, +0x08 */
    uint16_t w, h;    /* +0x0a, +0x0c */
    uint8_t  evt;     /* +0x0e transition/interaction type (0x83/0xff = none) */
    uint8_t  id;      /* +0x0f spawn-record selector */
    uint16_t spawn_px; /* +0x10 spawn x (px, /8 -> tile) */
    uint16_t spawn_py; /* +0x12 spawn y (px, /8 -> tile) */
    uint8_t  facing;  /* +0x14 8-way direction index 0..7 */
    uint8_t  touched; /* +0x15 runtime latch (set on contact) */
} rf_trigger;

/* Interaction callback fired when the player rect newly overlaps a record
 * with evt != 0. */
typedef void (*rf_trigger_cb)(uint8_t evt, uint8_t id, void *user);

/* Install a trigger table (copied reference; caller keeps it alive). */
void rf_triggers_set(const rf_trigger *records, size_t count,
                     rf_trigger_cb cb, void *user);

/* Clear all touched latches / overlap state (e.g. on scene change). */
void rf_triggers_reset(void);

/* Test the player rectangle (px,py,pw,ph) against the table; fire callbacks on
 * new overlaps. Call once per frame in map state. */
void rf_triggers_update(int px, int py, int pw, int ph);

size_t rf_triggers_count(void);

/* Task L7 (save/load): copy the per-record overlap latches (g_inside, as
 * 0/1) into `out` (up to `max` entries, rest zeroed) and restore them. */
void rf_triggers_get_latches(uint8_t *out, size_t max);
void rf_triggers_set_latches(const uint8_t *in, size_t count);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_TRIGGERS_H */
/*
 * Save/load system — Task L7.
 *
 * NEW save format (the original DS card-save layout has not been reversed;
 * see analysis/reports/save_system.md for the rationale and full layout).
 * Binary, little-endian, with magic + version + length + FNV-1a checksum so
 * corrupt/truncated files are rejected on load.
 *
 * Platform-independent: plain stdio I/O; the caller decides the path.
 */
#ifndef RF_SAVEGAME_H
#define RF_SAVEGAME_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RF_SAVEGAME_VERSION 1
#define RF_SAVE_INVENTORY_MAX 64
#define RF_SAVE_LATCH_MAX 256 /* matches RF_TRIGGERS_MAX */
#define RF_SAVEGAME_PATH_DEFAULT "saves/rf1_save.dat"

/* One inventory entry (prototype field; no inventory system exists yet). */
typedef struct rf_save_item {
    uint16_t item_id;
    uint16_t count;
} rf_save_item;

/* Full persistent state snapshot. */
typedef struct rf_save_data {
    /* Scene machine (core.h / ROM ctx+4/+5). */
    int8_t scene_state;
    int8_t scene_next;
    int16_t ramp_current;
    int16_t ramp_target;
    int32_t menu_cursor;
    uint64_t frame_count;

    /* Player state. */
    int32_t player_x;
    int32_t player_y;

    /* Map progress. */
    uint16_t map_id;
    uint32_t trigger_count;                  /* latches stored below */
    uint8_t trigger_latches[RF_SAVE_LATCH_MAX];

    /* Inventory (prototype). */
    uint32_t inventory_count;
    rf_save_item inventory[RF_SAVE_INVENTORY_MAX];
} rf_save_data;

/* Serialize + write `data` to `path`. Returns false on I/O error. */
bool rf_savegame_save(const rf_save_data *data, char const *path);

/* Read + validate + deserialize `path` into `data`. Returns false if the
 * file is missing, truncated, wrong magic/version, or fails the checksum. */
bool rf_savegame_load(rf_save_data *data, char const *path);

/* True if a save file exists at `path`. */
bool rf_savegame_exists(char const *path);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_SAVEGAME_H */

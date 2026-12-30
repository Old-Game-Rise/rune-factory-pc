/*
 * Map loader — Task M2. See map_loader.h for the format spec.
 */
#include "map_loader.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RECORD_OFFSET 0x36
#define RECORD_STRIDE 0x18

rf_map *rf_map_load(const char *path)
{
    if (!path) {
        return NULL;
    }

    /* Load the walkability layer (M1c). */
    rf_walkability *walk = rf_walkability_load(path);
    if (!walk) {
        return NULL;
    }

    rf_map *map = (rf_map *)calloc(1, sizeof(*map));
    if (!map) {
        rf_walkability_free(walk);
        return NULL;
    }
    map->walk = walk;
    map->width = rf_walkability_width(walk);
    map->height = rf_walkability_height(walk);

    /* Read the file for record parsing. */
    FILE *f = fopen(path, "rb");
    if (!f) {
        rf_map_free(map);
        return NULL;
    }
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    rewind(f);
    if (size < RECORD_OFFSET) {
        fclose(f);
        rf_map_free(map);
        return NULL;
    }
    uint8_t *buf = (uint8_t *)malloc((size_t)size);
    if (!buf) {
        fclose(f);
        rf_map_free(map);
        return NULL;
    }
    if (fread(buf, 1, (size_t)size, f) != (size_t)size) {
        free(buf);
        fclose(f);
        rf_map_free(map);
        return NULL;
    }
    fclose(f);

    /* Parse records (L4 format). */
    size_t count = 0;
    for (size_t i = 0; i < RF_MAP_MAX_RECORDS; i++) {
        size_t off = RECORD_OFFSET + i * RECORD_STRIDE;
        if (off + RECORD_STRIDE > (size_t)size) {
            break;
        }
        /* Self-validating marker: byte 0 holds the record index (u8 wrapping). */
        if (buf[off] != (uint8_t)(i & 0xff)) {
            break;
        }
        uint8_t type = buf[off + 1];
        uint16_t x = (uint16_t)(buf[off + 6] | (buf[off + 7] << 8));
        uint16_t y = (uint16_t)(buf[off + 8] | (buf[off + 9] << 8));
        uint16_t w = (uint16_t)(buf[off + 10] | (buf[off + 11] << 8));
        uint16_t h = (uint16_t)(buf[off + 12] | (buf[off + 13] << 8));
        uint8_t evt = buf[off + 0x0e];  /* transition/interaction type (evt_field_trace.md) */
        uint8_t id = buf[off + 0x0f];   /* spawn-record selector */
        uint16_t spawn_px = (uint16_t)(buf[off + 0x10] | (buf[off + 0x11] << 8));
        uint16_t spawn_py = (uint16_t)(buf[off + 0x12] | (buf[off + 0x13] << 8));
        uint8_t facing = buf[off + 0x14]; /* 8-way direction index */
        uint8_t flag = buf[off + 0x15];

        /* Skip records with flag == -1 (blocked/ignored per L4). */
        if (flag == 0xff) {
            continue;
        }

        map->records[count].type = type;
        map->records[count].x = x;
        map->records[count].y = y;
        map->records[count].w = w;
        map->records[count].h = h;
        map->records[count].evt = evt;
        map->records[count].id = id;
        map->records[count].spawn_px = spawn_px;
        map->records[count].spawn_py = spawn_py;
        map->records[count].facing = facing;
        map->records[count].touched = 0;
        count++;
    }
    map->record_count = count;

    free(buf);
    return map;
}

void rf_map_free(rf_map *map)
{
    if (!map) {
        return;
    }
    rf_walkability_free(map->walk);
    free(map);
}

const rf_walkability *rf_map_walkability(const rf_map *map)
{
    return map ? map->walk : NULL;
}

const rf_trigger *rf_map_records(const rf_map *map, size_t *count)
{
    if (!map) {
        return NULL;
    }
    if (count) {
        *count = map->record_count;
    }
    return map->records;
}

int rf_map_width(const rf_map *map)
{
    return map ? map->width : 0;
}

int rf_map_height(const rf_map *map)
{
    return map ? map->height : 0;
}

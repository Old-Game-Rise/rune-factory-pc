/*
 * Save/load implementation — Task L7. See savegame.h for the format.
 *
 * File layout (all little-endian):
 *   +0x00 u32 magic 'R','F','S','V'
 *   +0x04 u16 version (RF_SAVEGAME_VERSION)
 *   +0x06 u16 flags (reserved, 0)
 *   +0x08 u32 payload_size
 *   +0x0C payload (rf_save_data fields, fixed order)
 *   +N    u32 FNV-1a-32 checksum over bytes [0, N)
 */
#include "savegame.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RF_SAVE_MAGIC 0x56534652u /* 'R','F','S','V' as LE u32 */
#define RF_SAVE_HEADER_SIZE 12u
#define RF_SAVE_CHECKSUM_SIZE 4u

/* Payload fixed part (before the variable arrays):
 * 1+1+2+2+4+8+4+4+2+2+4+4 = 38 bytes. */
#define RF_SAVE_FIXED_SIZE 38u

static uint32_t fnv1a_32(const uint8_t *p, size_t n)
{
    uint32_t h = 2166136261u;
    for (size_t i = 0; i < n; i++) {
        h ^= p[i];
        h *= 16777619u;
    }
    return h;
}

/* --- little-endian write cursor --- */
typedef struct {
    uint8_t *buf;
    size_t cap;
    size_t off;
    bool ok;
} wr;

static void wr_init(wr *w, uint8_t *buf, size_t cap)
{
    w->buf = buf;
    w->cap = cap;
    w->off = 0;
    w->ok = true;
}

static void wr_u8(wr *w, uint8_t v)
{
    if (w->off + 1 > w->cap) { w->ok = false; return; }
    w->buf[w->off++] = v;
}

static void wr_u16(wr *w, uint16_t v)
{
    if (w->off + 2 > w->cap) { w->ok = false; return; }
    w->buf[w->off++] = (uint8_t)(v & 0xFF);
    w->buf[w->off++] = (uint8_t)(v >> 8);
}

static void wr_u32(wr *w, uint32_t v)
{
    if (w->off + 4 > w->cap) { w->ok = false; return; }
    w->buf[w->off++] = (uint8_t)(v & 0xFF);
    w->buf[w->off++] = (uint8_t)((v >> 8) & 0xFF);
    w->buf[w->off++] = (uint8_t)((v >> 16) & 0xFF);
    w->buf[w->off++] = (uint8_t)((v >> 24) & 0xFF);
}

static void wr_u64(wr *w, uint64_t v)
{
    wr_u32(w, (uint32_t)(v & 0xFFFFFFFFu));
    wr_u32(w, (uint32_t)(v >> 32));
}

static void wr_i8(wr *w, int8_t v) { wr_u8(w, (uint8_t)v); }
static void wr_i16(wr *w, int16_t v) { wr_u16(w, (uint16_t)v); }
static void wr_i32(wr *w, int32_t v) { wr_u32(w, (uint32_t)v); }

/* --- little-endian read cursor --- */
typedef struct {
    const uint8_t *buf;
    size_t len;
    size_t off;
    bool ok;
} rd;

static void rd_init(rd *r, const uint8_t *buf, size_t len)
{
    r->buf = buf;
    r->len = len;
    r->off = 0;
    r->ok = true;
}

static uint8_t rd_u8(rd *r)
{
    if (r->off + 1 > r->len) { r->ok = false; return 0; }
    return r->buf[r->off++];
}

static uint16_t rd_u16(rd *r)
{
    if (r->off + 2 > r->len) { r->ok = false; return 0; }
    uint16_t v = (uint16_t)(r->buf[r->off] | ((uint16_t)r->buf[r->off + 1] << 8));
    r->off += 2;
    return v;
}

static uint32_t rd_u32(rd *r)
{
    if (r->off + 4 > r->len) { r->ok = false; return 0; }
    uint32_t v = (uint32_t)r->buf[r->off] |
                 ((uint32_t)r->buf[r->off + 1] << 8) |
                 ((uint32_t)r->buf[r->off + 2] << 16) |
                 ((uint32_t)r->buf[r->off + 3] << 24);
    r->off += 4;
    return v;
}

static uint64_t rd_u64(rd *r)
{
    uint64_t lo = rd_u32(r);
    uint64_t hi = rd_u32(r);
    return lo | (hi << 32);
}

static int8_t rd_i8(rd *r) { return (int8_t)rd_u8(r); }
static int16_t rd_i16(rd *r) { return (int16_t)rd_u16(r); }
static int32_t rd_i32(rd *r) { return (int32_t)rd_u32(r); }

static size_t payload_size(const rf_save_data *data)
{
    return RF_SAVE_FIXED_SIZE +
           (size_t)data->inventory_count * sizeof(rf_save_item) +
           (size_t)data->trigger_count;
}

bool rf_savegame_save(const rf_save_data *data, char const *path)
{
    if (!data || !path) return false;
    if (data->inventory_count > RF_SAVE_INVENTORY_MAX) return false;
    if (data->trigger_count > RF_SAVE_LATCH_MAX) return false;

    size_t ps = payload_size(data);
    size_t total = RF_SAVE_HEADER_SIZE + ps + RF_SAVE_CHECKSUM_SIZE;
    uint8_t *buf = (uint8_t *)malloc(total);
    if (!buf) return false;

    wr w;
    wr_init(&w, buf, total);
    wr_u32(&w, RF_SAVE_MAGIC);
    wr_u16(&w, RF_SAVEGAME_VERSION);
    wr_u16(&w, 0); /* flags */
    wr_u32(&w, (uint32_t)ps);

    wr_i8(&w, data->scene_state);
    wr_i8(&w, data->scene_next);
    wr_i16(&w, data->ramp_current);
    wr_i16(&w, data->ramp_target);
    wr_i32(&w, data->menu_cursor);
    wr_u64(&w, data->frame_count);
    wr_i32(&w, data->player_x);
    wr_i32(&w, data->player_y);
    wr_u16(&w, data->map_id);
    wr_u16(&w, 0); /* reserved */
    wr_u32(&w, data->inventory_count);
    for (uint32_t i = 0; i < data->inventory_count; i++) {
        wr_u16(&w, data->inventory[i].item_id);
        wr_u16(&w, data->inventory[i].count);
    }
    wr_u32(&w, data->trigger_count);
    for (uint32_t i = 0; i < data->trigger_count; i++) {
        wr_u8(&w, data->trigger_latches[i]);
    }

    if (!w.ok || w.off != total - RF_SAVE_CHECKSUM_SIZE) {
        free(buf);
        return false;
    }

    uint32_t sum = fnv1a_32(buf, total - RF_SAVE_CHECKSUM_SIZE);
    wr_u32(&w, sum);

    FILE *f = fopen(path, "wb");
    if (!f) {
        free(buf);
        return false;
    }
    size_t written = fwrite(buf, 1, total, f);
    fclose(f);
    free(buf);
    return written == total;
}

bool rf_savegame_load(rf_save_data *data, char const *path)
{
    if (!data || !path) return false;

    FILE *f = fopen(path, "rb");
    if (!f) return false;

    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return false; }
    long fsz = ftell(f);
    if (fsz < 0 || (long)(RF_SAVE_HEADER_SIZE + RF_SAVE_CHECKSUM_SIZE) > fsz) {
        fclose(f);
        return false;
    }
    if (fseek(f, 0, SEEK_SET) != 0) { fclose(f); return false; }
    size_t size = (size_t)fsz;
    uint8_t *buf = (uint8_t *)malloc(size);
    if (!buf) { fclose(f); return false; }
    if (fread(buf, 1, size, f) != size) {
        free(buf);
        fclose(f);
        return false;
    }
    fclose(f);

    bool ok = false;
    rd r;
    rd_init(&r, buf, size);

    uint32_t magic = rd_u32(&r);
    uint16_t version = rd_u16(&r);
    /* uint16_t flags = */ rd_u16(&r);
    uint32_t ps = rd_u32(&r);

    if (r.ok && magic == RF_SAVE_MAGIC && version == RF_SAVEGAME_VERSION &&
        ps == size - RF_SAVE_HEADER_SIZE - RF_SAVE_CHECKSUM_SIZE) {
        /* Checksum lives at the END of the file, not after the header. */
        const uint8_t *sum_p = buf + size - RF_SAVE_CHECKSUM_SIZE;
        uint32_t stored_sum = (uint32_t)sum_p[0] |
                              ((uint32_t)sum_p[1] << 8) |
                              ((uint32_t)sum_p[2] << 16) |
                              ((uint32_t)sum_p[3] << 24);
        if (r.ok && stored_sum == fnv1a_32(buf, size - RF_SAVE_CHECKSUM_SIZE)) {
            rf_save_data out;
            memset(&out, 0, sizeof(out));
            out.scene_state = rd_i8(&r);
            out.scene_next = rd_i8(&r);
            out.ramp_current = rd_i16(&r);
            out.ramp_target = rd_i16(&r);
            out.menu_cursor = rd_i32(&r);
            out.frame_count = rd_u64(&r);
            out.player_x = rd_i32(&r);
            out.player_y = rd_i32(&r);
            out.map_id = rd_u16(&r);
            /* reserved u16 */ rd_u16(&r);
            out.inventory_count = rd_u32(&r);
            if (r.ok && out.inventory_count <= RF_SAVE_INVENTORY_MAX) {
                for (uint32_t i = 0; i < out.inventory_count; i++) {
                    out.inventory[i].item_id = rd_u16(&r);
                    out.inventory[i].count = rd_u16(&r);
                }
                out.trigger_count = rd_u32(&r);
                if (r.ok && out.trigger_count <= RF_SAVE_LATCH_MAX) {
                    for (uint32_t i = 0; i < out.trigger_count; i++) {
                        out.trigger_latches[i] = rd_u8(&r);
                    }
                    if (r.ok) {
                        *data = out;
                        ok = true;
                    }
                }
            }
        }
    }

    free(buf);
    return ok;
}

bool rf_savegame_exists(char const *path)
{
    if (!path) return false;
    FILE *f = fopen(path, "rb");
    if (!f) return false;
    fclose(f);
    return true;
}

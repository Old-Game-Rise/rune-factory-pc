/*
 * Walkability layer loader — Task M1c. See walkability.h for the format spec
 * and the RE evidence (m1_collision_reanchor.md §5.5).
 */
#include "walkability.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct rf_walkability {
    int width;   /* tiles */
    int height;  /* tiles */
    uint8_t *data; /* (width>>2)*height bytes, 2-bpp */
};

rf_walkability *rf_walkability_load(const char *path)
{
    if (!path) {
        return NULL;
    }
    FILE *f = fopen(path, "rb");
    if (!f) {
        return NULL;
    }

    /* Read the whole file (maps are <= ~1 MB). */
    if (fseek(f, 0, SEEK_END) != 0) {
        fclose(f);
        return NULL;
    }
    long size = ftell(f);
    if (size < 0) {
        fclose(f);
        return NULL;
    }
    rewind(f);
    uint8_t *buf = (uint8_t *)malloc((size_t)size);
    if (!buf) {
        fclose(f);
        return NULL;
    }
    if (fread(buf, 1, (size_t)size, f) != (size_t)size) {
        free(buf);
        fclose(f);
        return NULL;
    }
    fclose(f);

    /* u32 @ 0x04 = section offset S; layer header at S+0x10. */
    if (size < 8) {
        free(buf);
        return NULL;
    }
    uint32_t s = (uint32_t)buf[4] | ((uint32_t)buf[5] << 8) |
                 ((uint32_t)buf[6] << 16) | ((uint32_t)buf[7] << 24);
    size_t hdr = (size_t)s + 0x10;
    if (hdr + 4 > (size_t)size) {
        free(buf);
        return NULL;
    }
    int w = (int)(buf[hdr] | (buf[hdr + 1] << 8));
    int h = (int)(buf[hdr + 2] | (buf[hdr + 3] << 8));
    if (w <= 0 || h <= 0 || (w & 3) != 0) {
        free(buf);
        return NULL;
    }
    size_t data_size = (size_t)(w >> 2) * (size_t)h;
    if (hdr + 4 + data_size > (size_t)size) {
        free(buf);
        return NULL;
    }

    rf_walkability *wl = (rf_walkability *)calloc(1, sizeof(*wl));
    if (!wl) {
        free(buf);
        return NULL;
    }
    wl->width = w;
    wl->height = h;
    wl->data = (uint8_t *)malloc(data_size);
    if (!wl->data) {
        free(wl);
        free(buf);
        return NULL;
    }
    memcpy(wl->data, buf + hdr + 4, data_size);
    free(buf);
    return wl;
}

void rf_walkability_free(rf_walkability *w)
{
    if (!w) {
        return;
    }
    free(w->data);
    free(w);
}

int rf_walkability_width(const rf_walkability *w)
{
    return w ? w->width : 0;
}

int rf_walkability_height(const rf_walkability *w)
{
    return w ? w->height : 0;
}

int rf_walkability_probe(const rf_walkability *w, int x, int z)
{
    if (!w || !w->data) {
        return RF_WALK_BLOCKED; /* fail closed: no layer = solid */
    }
    /* Clamp like the ROM probe (0x0203a6d8). */
    if (x < 0) {
        x = 0;
    } else if (x >= w->width) {
        x = w->width - 1;
    }
    if (z < 0) {
        z = 0;
    } else if (z >= w->height) {
        z = w->height - 1;
    }
    int cols = w->width >> 2;
    uint8_t byte = w->data[z * cols + (x >> 2)];
    int v = (byte >> ((3 - (x & 3)) * 2)) & 3;
    return v == 0 ? RF_WALK_PASS : RF_WALK_BLOCKED;
}

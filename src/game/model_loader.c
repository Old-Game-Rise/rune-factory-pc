/*
 * NSBMD model loader — Task M3d-1. See model_loader.h for the format spec.
 *
 * The .rfm sidecar is produced by tools/pack_nsbmd.py from the validated
 * NSBMD JSON (Task M3b). All record offsets in the file are absolute; the
 * loader validates the header and section bounds once, then hands out
 * pointers directly into the owned buffer.
 */
#include "model_loader.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RFM_MAGIC 0x314D4652u /* "RFM1" little-endian */
#define RFM_VERSION 1
#define RFM_HEADER_SIZE 52

struct rf_model_file {
    uint8_t *buf;
    size_t size;
    uint32_t version;
    uint32_t n_models;
    uint32_t n_textures;
    uint32_t n_palettes;
    uint32_t n_strings;
    uint32_t models_off;
    uint32_t tex_off;
    uint32_t pal_off;
    uint32_t str_off;
    uint32_t data_off;
    uint32_t data_size;
};

static void set_err(char *err, size_t err_size, const char *msg)
{
    if (err && err_size) {
        snprintf(err, err_size, "%s", msg);
    }
}

/* Read a little-endian u32 from the buffer (bounds-checked by caller). */
static uint32_t rd_u32(const uint8_t *buf, size_t off)
{
    uint32_t v;
    memcpy(&v, buf + off, sizeof(v));
    return v;
}

rf_model_file *rf_model_file_load(const char *path, char *err, size_t err_size)
{
    if (err && err_size) {
        err[0] = '\0';
    }
    if (!path) {
        set_err(err, err_size, "null path");
        return NULL;
    }

    FILE *fp = fopen(path, "rb");
    if (!fp) {
        set_err(err, err_size, "cannot open file");
        return NULL;
    }
    if (fseek(fp, 0, SEEK_END) != 0) {
        fclose(fp);
        set_err(err, err_size, "seek failed");
        return NULL;
    }
    long size_l = ftell(fp);
    if (size_l < 0) {
        fclose(fp);
        set_err(err, err_size, "ftell failed");
        return NULL;
    }
    rewind(fp);
    size_t size = (size_t)size_l;

    if (size < RFM_HEADER_SIZE) {
        fclose(fp);
        set_err(err, err_size, "file smaller than header");
        return NULL;
    }

    uint8_t *buf = (uint8_t *)malloc(size);
    if (!buf) {
        fclose(fp);
        set_err(err, err_size, "out of memory");
        return NULL;
    }
    if (fread(buf, 1, size, fp) != size) {
        free(buf);
        fclose(fp);
        set_err(err, err_size, "short read");
        return NULL;
    }
    fclose(fp);

    /* Validate magic + version. */
    if (rd_u32(buf, 0) != RFM_MAGIC) {
        free(buf);
        set_err(err, err_size, "bad magic (not RFM1)");
        return NULL;
    }
    uint32_t version = rd_u32(buf, 4);
    if (version != RFM_VERSION) {
        free(buf);
        set_err(err, err_size, "unsupported version");
        return NULL;
    }

    rf_model_file *f = (rf_model_file *)calloc(1, sizeof(*f));
    if (!f) {
        free(buf);
        set_err(err, err_size, "out of memory");
        return NULL;
    }
    f->buf = buf;
    f->size = size;
    f->version = version;
    f->n_models = rd_u32(buf, 8);
    f->n_textures = rd_u32(buf, 12);
    f->n_palettes = rd_u32(buf, 16);
    f->n_strings = rd_u32(buf, 20);
    f->models_off = rd_u32(buf, 24);
    f->tex_off = rd_u32(buf, 28);
    f->pal_off = rd_u32(buf, 32);
    f->str_off = rd_u32(buf, 36);
    f->data_off = rd_u32(buf, 40);
    f->data_size = rd_u32(buf, 44);

    /* Validate section bounds + alignment. All record offsets are 4-byte
     * aligned (the packer pads the string table), so every section start and
     * every record/blob offset must be 4-aligned and within the file. */
    #define CHECK_OFF(off, need) \
        ((off) % 4 != 0 || (size_t)(off) + (need) > size)

    if (CHECK_OFF(f->models_off, (size_t)f->n_models * sizeof(rfm_model)) ||
        CHECK_OFF(f->tex_off, (size_t)f->n_textures * sizeof(rfm_texture)) ||
        CHECK_OFF(f->pal_off, (size_t)f->n_palettes * sizeof(rfm_palette)) ||
        CHECK_OFF(f->str_off, 1) ||
        CHECK_OFF(f->data_off, f->data_size)) {
        free(buf);
        free(f);
        set_err(err, err_size, "section out of range or misaligned");
        return NULL;
    }

    /* String table must be NUL-terminated within the file. */
    if (f->n_strings > 0) {
        size_t p = f->str_off;
        for (uint32_t i = 0; i < f->n_strings; i++) {
            while (p < size && buf[p] != '\0') {
                p++;
            }
            if (p >= size) {
                free(buf);
                free(f);
                set_err(err, err_size, "string table not NUL-terminated");
                return NULL;
            }
            p++; /* skip NUL */
        }
    }

    return f;
    #undef CHECK_OFF
}

void rf_model_file_free(rf_model_file *f)
{
    if (!f) {
        return;
    }
    free(f->buf);
    free(f);
}

uint32_t rf_model_file_model_count(const rf_model_file *f)
{
    return f ? f->n_models : 0;
}

uint32_t rf_model_file_texture_count(const rf_model_file *f)
{
    return f ? f->n_textures : 0;
}

uint32_t rf_model_file_palette_count(const rf_model_file *f)
{
    return f ? f->n_palettes : 0;
}

/* Resolve the byte offset of string `idx` by walking NUL-terminated entries.
 * The packer stores strings consecutively (padded to 4 B after the last), so
 * this is O(idx); model files are small (tens of names) and names are only
 * read at load/debug time, never per-vertex. */
static uint32_t string_offset(const rf_model_file *f, uint32_t idx)
{
    uint32_t off = f->str_off;
    for (uint32_t i = 0; i < idx; i++) {
        while (off < f->size && f->buf[off] != '\0') {
            off++;
        }
        off++; /* skip NUL */
    }
    return off;
}

const char *rf_model_file_string(const rf_model_file *f, uint32_t idx)
{
    if (!f || idx >= f->n_strings) {
        return NULL;
    }
    return (const char *)f->buf + string_offset(f, idx);
}

const rfm_model *rf_model_file_model(const rf_model_file *f, uint32_t i)
{
    if (!f || i >= f->n_models) {
        return NULL;
    }
    return (const rfm_model *)(f->buf + f->models_off) + i;
}

const rfm_bone *rf_model_file_bones(const rf_model_file *f, const rfm_model *m)
{
    if (!f || !m) {
        return NULL;
    }
    return (const rfm_bone *)(f->buf + m->bones_off);
}

const rfm_material *rf_model_file_materials(const rf_model_file *f,
                                            const rfm_model *m)
{
    if (!f || !m) {
        return NULL;
    }
    return (const rfm_material *)(f->buf + m->mats_off);
}

const rfm_mesh *rf_model_file_meshes(const rf_model_file *f, const rfm_model *m)
{
    if (!f || !m) {
        return NULL;
    }
    return (const rfm_mesh *)(f->buf + m->meshes_off);
}

const rfm_vlist *rf_model_file_vlists(const rf_model_file *f, const rfm_mesh *mesh)
{
    if (!f || !mesh) {
        return NULL;
    }
    return (const rfm_vlist *)(f->buf + mesh->lists_off);
}

const rfm_vertex *rf_model_file_vertices(const rf_model_file *f,
                                         const rfm_vlist *vl)
{
    if (!f || !vl) {
        return NULL;
    }
    return (const rfm_vertex *)(f->buf + vl->verts_off);
}

const rfm_texture *rf_model_file_texture(const rf_model_file *f, uint32_t i)
{
    if (!f || i >= f->n_textures) {
        return NULL;
    }
    return (const rfm_texture *)(f->buf + f->tex_off) + i;
}

const rfm_palette *rf_model_file_palette(const rf_model_file *f, uint32_t i)
{
    if (!f || i >= f->n_palettes) {
        return NULL;
    }
    return (const rfm_palette *)(f->buf + f->pal_off) + i;
}

const uint8_t *rf_model_file_texture_pixels(const rf_model_file *f,
                                            const rfm_texture *t)
{
    if (!f || !t || t->pixels_size == 0) {
        return NULL;
    }
    return f->buf + t->pixels_off;
}

const uint8_t *rf_model_file_palette_colors(const rf_model_file *f,
                                            const rfm_palette *p)
{
    if (!f || !p || p->color_count == 0) {
        return NULL;
    }
    return f->buf + p->colors_off;
}

const rfm_texture *rf_model_file_find_texture(const rf_model_file *f,
                                              uint32_t tex_idx)
{
    if (!f || tex_idx == RFM_NONE) {
        return NULL;
    }
    for (uint32_t i = 0; i < f->n_textures; i++) {
        const rfm_texture *t = rf_model_file_texture(f, i);
        if (t->name_idx == tex_idx) {
            return t;
        }
    }
    return NULL;
}

const rfm_palette *rf_model_file_find_palette(const rf_model_file *f,
                                              uint32_t pal_idx)
{
    if (!f || pal_idx == RFM_NONE) {
        return NULL;
    }
    for (uint32_t i = 0; i < f->n_palettes; i++) {
        const rfm_palette *p = rf_model_file_palette(f, i);
        if (p->name_idx == pal_idx) {
            return p;
        }
    }
    return NULL;
}
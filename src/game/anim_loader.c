/*
 * NSBCA animation loader — Task M3e-1. See anim_loader.h for the format spec.
 *
 * The .rfca sidecar is produced by tools/pack_nsca.py from the validated
 * NSBCA JSON (Task M3c). All record offsets in the file are absolute; the
 * loader validates the header and section bounds once, then hands out
 * pointers directly into the owned buffer. Poses are pre-resolved by the
 * packer (curves + pivot/basis matrices flattened), so sampling is O(1).
 */
#include "anim_loader.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RFCA_MAGIC 0x41434652u /* "RFCA" little-endian */
#define RFCA_VERSION 1
#define RFCA_HEADER_SIZE 48

struct rf_anim_file {
    uint8_t *buf;
    size_t size;
    uint32_t version;
    uint32_t n_joints;
    uint32_t n_tracks;
    uint32_t n_frames;
    uint32_t n_strings;
    uint32_t str_off;
    uint32_t joints_off;
    uint32_t tracks_off;
    uint32_t pose_off;
    uint32_t pose_size;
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

rf_anim_file *rf_anim_file_load(const char *path, char *err, size_t err_size)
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

    if (size < RFCA_HEADER_SIZE) {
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
    if (rd_u32(buf, 0) != RFCA_MAGIC) {
        free(buf);
        set_err(err, err_size, "bad magic (not RFCA)");
        return NULL;
    }
    uint32_t version = rd_u32(buf, 4);
    if (version != RFCA_VERSION) {
        free(buf);
        set_err(err, err_size, "unsupported version");
        return NULL;
    }

    rf_anim_file *f = (rf_anim_file *)calloc(1, sizeof(*f));
    if (!f) {
        free(buf);
        set_err(err, err_size, "out of memory");
        return NULL;
    }
    f->buf = buf;
    f->size = size;
    f->version = version;
    f->n_joints = rd_u32(buf, 8);
    f->n_tracks = rd_u32(buf, 12);
    f->n_frames = rd_u32(buf, 16);
    f->str_off = rd_u32(buf, 20);
    uint32_t str_size = rd_u32(buf, 24);
    f->joints_off = rd_u32(buf, 28);
    f->tracks_off = rd_u32(buf, 32);
    uint32_t tracks_n = rd_u32(buf, 36);
    f->pose_off = rd_u32(buf, 40);
    f->pose_size = rd_u32(buf, 44);

    /* The header stores n_tracks and a separate tracks_n; they must agree. */
    if (tracks_n != f->n_tracks) {
        free(buf);
        free(f);
        set_err(err, err_size, "track count mismatch");
        return NULL;
    }

    /* Validate section bounds + alignment. All record offsets are 4-byte
     * aligned (the packer pads the string table), so every section start and
     * every record/blob offset must be 4-aligned and within the file. */
    #define CHECK_OFF(off, need) \
        ((off) % 4 != 0 || (size_t)(off) + (need) > size)

    if (CHECK_OFF(f->str_off, str_size) ||
        CHECK_OFF(f->joints_off, (size_t)f->n_joints * sizeof(rfca_joint)) ||
        CHECK_OFF(f->tracks_off, (size_t)f->n_tracks * sizeof(rfca_track)) ||
        CHECK_OFF(f->pose_off, f->pose_size)) {
        free(buf);
        free(f);
        set_err(err, err_size, "section out of range or misaligned");
        return NULL;
    }

    /* String table must be NUL-terminated within the file. */
    if (str_size > 0) {
        size_t p = f->str_off;
        size_t end = f->str_off + str_size;
        while (p < end) {
            if (buf[p] == '\0') {
                p++;
                continue;
            }
            while (p < end && buf[p] != '\0') {
                p++;
            }
            if (p >= end) {
                free(buf);
                free(f);
                set_err(err, err_size, "string table not NUL-terminated");
                return NULL;
            }
            p++; /* skip NUL */
        }
    }

    /* n_strings is not stored in the header; count NUL-terminated entries in
     * the string table (joint names only — few per file). */
    uint32_t n_strings = 0;
    if (str_size > 0) {
        size_t p = f->str_off;
        size_t end = f->str_off + str_size;
        while (p < end) {
            if (buf[p] == '\0') {
                n_strings++;
            }
            p++;
        }
    }
    f->n_strings = n_strings;

    return f;
    #undef CHECK_OFF
}

void rf_anim_file_free(rf_anim_file *f)
{
    if (!f) {
        return;
    }
    free(f->buf);
    free(f);
}

uint32_t rf_anim_file_joint_count(const rf_anim_file *f)
{
    return f ? f->n_joints : 0;
}

uint32_t rf_anim_file_track_count(const rf_anim_file *f)
{
    return f ? f->n_tracks : 0;
}

uint32_t rf_anim_file_frame_count(const rf_anim_file *f)
{
    return f ? f->n_frames : 0;
}

/* Resolve the byte offset of string `idx` by walking NUL-terminated entries.
 * The packer stores strings consecutively (padded to 4 B after the last), so
 * this is O(idx); animation files are small and names are only read at
 * load/debug time, never per-frame. */
static uint32_t string_offset(const rf_anim_file *f, uint32_t idx)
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

const char *rf_anim_file_string(const rf_anim_file *f, uint32_t idx)
{
    if (!f || idx >= f->n_strings) {
        return NULL;
    }
    return (const char *)f->buf + string_offset(f, idx);
}

const rfca_joint *rf_anim_file_joint(const rf_anim_file *f, uint32_t i)
{
    if (!f || i >= f->n_joints) {
        return NULL;
    }
    return (const rfca_joint *)(f->buf + f->joints_off) + i;
}

const rfca_track *rf_anim_file_tracks(const rf_anim_file *f,
                                      const rfca_joint *j)
{
    if (!f || !j) {
        return NULL;
    }
    return (const rfca_track *)(f->buf + f->tracks_off) + j->tracks_off;
}

const rfca_pose *rf_anim_file_pose(const rf_anim_file *f, uint32_t track_idx,
                                   uint32_t frame)
{
    if (!f || track_idx >= f->n_tracks) {
        return NULL;
    }
    const rfca_track *t = (const rfca_track *)(f->buf + f->tracks_off) + track_idx;
    /* Frame wraps modulo the file's frame count (all joints share in
     * practice; per-joint frames are in the joint record). */
    uint32_t nf = f->n_frames;
    if (nf == 0) {
        return NULL;
    }
    uint32_t fidx = frame % nf;
    return (const rfca_pose *)(f->buf + f->pose_off + t->pose_off) + fidx;
}
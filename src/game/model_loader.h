/*
 * NSBMD model loader — Task M3d-1.
 *
 * Loads the binary .rfm sidecar produced by tools/pack_nsbmd.py from the
 * validated NSBMD JSON (converted/nsbmd, Task M3b). The runtime never parses
 * JSON or base64: the packer decodes texture pixels to RGBA8 once and
 * writes a fixed-layout little-endian binary (format "RFM1", documented in
 * tools/pack_nsbmd.py and analysis/reports/nsbmd_runtime.md).
 *
 * The loader validates the header once at load time; accessors then return
 * pointers directly into the owned buffer (no per-access re-validation).
 *
 * Format records (all LE, absolute file offsets):
 *   rfm_model    64 B   rfm_bone     76 B   rfm_material 36 B
 *   rfm_mesh     16 B   rfm_vlist    12 B   rfm_vertex   36 B
 *   rfm_texture  24 B   rfm_palette  12 B
 */
#ifndef RF_MODEL_LOADER_H
#define RF_MODEL_LOADER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---- RFM1 binary records (must match tools/pack_nsbmd.py exactly) ---- */

#pragma pack(push, 1)

typedef struct {
    uint32_t name_idx;
    uint32_t bone_count;
    uint32_t mat_count;
    uint32_t mesh_count;
    uint32_t vert_count;
    uint32_t tri_count;
    uint32_t quad_count;
    float bbox_origin[3];
    float bbox_size[3];
    uint32_t bones_off;   /* absolute file offset of bone array */
    uint32_t mats_off;    /* absolute file offset of material array */
    uint32_t meshes_off;  /* absolute file offset of mesh array */
} rfm_model; /* 64 B */

typedef struct {
    uint32_t name_idx;
    uint32_t flags;          /* original NSBMD BoneMatrix flags */
    uint8_t disable_trans;
    uint8_t disable_rot;
    uint8_t disable_scale;
    uint8_t pivot;
    float trans[3];          /* zero if disable_trans */
    float rot[9];            /* zero if disable_rot */
    int16_t pivot_ab[2];     /* zero if not pivot */
    float scale[3];          /* zero if disable_scale */
} rfm_bone; /* 76 B */

typedef struct {
    uint32_t name_idx;
    uint32_t poly_attr;
    uint32_t poly_attr_mask;
    uint32_t teximage_params;
    uint32_t dif_amb;
    uint32_t spe_emi;
    uint16_t tex_w;
    uint16_t tex_h;
    uint32_t tex_idx;  /* string idx of texture name, RFM_NONE if none */
    uint32_t pal_idx;  /* string idx of palette name, RFM_NONE if none */
} rfm_material; /* 36 B */

typedef struct {
    uint32_t name_idx;
    uint32_t vert_count;
    uint32_t list_count;
    uint32_t lists_off;  /* absolute file offset of vertex-list array */
} rfm_mesh; /* 16 B */

typedef struct {
    uint32_t prim;        /* 0=sep tris, 1=sep quads, 2=tri-strip, 3=quad-strip */
    uint32_t vert_count;
    uint32_t verts_off;   /* absolute file offset of vertex array */
} rfm_vlist; /* 12 B */

typedef struct {
    float x, y, z;
    float s, t;
    float nx, ny, nz;
    uint8_t r, g, b;
    uint8_t pad;
} rfm_vertex; /* 36 B */

typedef struct {
    uint32_t name_idx;
    uint32_t format;      /* NSBMD TEXIMAGE_PARAM format (1,2,3,4,6,7 decoded) */
    uint32_t width;
    uint32_t height;
    uint32_t pixels_off;  /* absolute file offset of RGBA8 pixels */
    uint32_t pixels_size; /* width*height*4 */
} rfm_texture; /* 24 B */

typedef struct {
    uint32_t name_idx;
    uint32_t color_count;
    uint32_t colors_off;  /* absolute file offset of RGB888 colors */
} rfm_palette; /* 12 B */

#pragma pack(pop)

/* Sentinel for "no texture/palette/string". */
#define RFM_NONE 0xFFFFFFFFu

/* Static layout checks (catch packer/loader drift at compile time). */
_Static_assert(sizeof(rfm_model) == 64, "rfm_model must be 64 B");
_Static_assert(sizeof(rfm_bone) == 76, "rfm_bone must be 76 B");
_Static_assert(sizeof(rfm_material) == 36, "rfm_material must be 36 B");
_Static_assert(sizeof(rfm_mesh) == 16, "rfm_mesh must be 16 B");
_Static_assert(sizeof(rfm_vlist) == 12, "rfm_vlist must be 12 B");
_Static_assert(sizeof(rfm_vertex) == 36, "rfm_vertex must be 36 B");
_Static_assert(sizeof(rfm_texture) == 24, "rfm_texture must be 24 B");
_Static_assert(sizeof(rfm_palette) == 12, "rfm_palette must be 12 B");

/* ---- Loaded model file ---- */

typedef struct rf_model_file rf_model_file;

/* Load a .rfm sidecar. Returns NULL on failure (bad magic/version, truncated
 * file, out-of-range offsets). *err receives a short message on failure. */
rf_model_file *rf_model_file_load(const char *path, char *err, size_t err_size);

/* Free a loaded file. */
void rf_model_file_free(rf_model_file *f);

/* Number of NSBMD models / textures / palettes in the file. */
uint32_t rf_model_file_model_count(const rf_model_file *f);
uint32_t rf_model_file_texture_count(const rf_model_file *f);
uint32_t rf_model_file_palette_count(const rf_model_file *f);

/* String-table access (idx < n_strings; NULL otherwise). */
const char *rf_model_file_string(const rf_model_file *f, uint32_t idx);

/* Model i (i < model_count; NULL otherwise). */
const rfm_model *rf_model_file_model(const rf_model_file *f, uint32_t i);

/* Bone / material / mesh arrays for a model (NULL if out of range). */
const rfm_bone *rf_model_file_bones(const rf_model_file *f, const rfm_model *m);
const rfm_material *rf_model_file_materials(const rf_model_file *f,
                                            const rfm_model *m);
const rfm_mesh *rf_model_file_meshes(const rf_model_file *f, const rfm_model *m);

/* Vertex-list array + vertex array for a mesh / vertex list. */
const rfm_vlist *rf_model_file_vlists(const rf_model_file *f, const rfm_mesh *mesh);
const rfm_vertex *rf_model_file_vertices(const rf_model_file *f,
                                         const rfm_vlist *vl);

/* Texture i / palette i (NULL if out of range). */
const rfm_texture *rf_model_file_texture(const rf_model_file *f, uint32_t i);
const rfm_palette *rf_model_file_palette(const rf_model_file *f, uint32_t i);

/* Texture RGBA8 pixels / palette RGB888 colors (NULL if none). */
const uint8_t *rf_model_file_texture_pixels(const rf_model_file *f,
                                            const rfm_texture *t);
const uint8_t *rf_model_file_palette_colors(const rf_model_file *f,
                                            const rfm_palette *p);

/* Resolve a material's texture/palette by string index (linear scan; models
 * have few textures). Returns NULL when tex_idx/pal_idx is RFM_NONE or no
 * record matches. */
const rfm_texture *rf_model_file_find_texture(const rf_model_file *f,
                                              uint32_t tex_idx);
const rfm_palette *rf_model_file_find_palette(const rf_model_file *f,
                                              uint32_t pal_idx);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_MODEL_LOADER_H */
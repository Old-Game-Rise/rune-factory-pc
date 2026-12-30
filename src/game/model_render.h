/*
 * NSBMD software renderer — Task M3d-3 (skinning) + M3d-4 (rasterizer) +
 * M3d-5 (camera). Renders a loaded .rfm model (see model_loader.h) into the
 * existing RGBA8 frame buffer with a float z-buffer, matching the port's
 * RGBA8 compositing path (no new deps).
 *
 * Skinning decision (M3d-3): the corpus-verified GXFIFO decode (M3b) found NO
 * per-vertex bone indices/weights in the mesh data, and the model vertices are
 * empirically in a single coherent space (vertex extents form a box = 2x the
 * parsed bbox; bone translations do not offset them). Per the M3d plan ("a
 * simpler path may suffice; document which"), the STATIC bind-pose render uses
 * a RIGID world transform (one matrix for all vertices). Per-bone skinning
 * (needed for M3e animation) would require parsing the RenderCommandList and a
 * per-vertex bone assignment that is not present in the mesh — deferred and
 * documented in analysis/reports/nsbmd_runtime.md. rf_bone_matrix() is
 * provided for that future work.
 *
 * Conventions (resolved by test-render, M3d-6):
 *   - Matrices column-major (model_math.h); transform = proj * view * world.
 *   - Texture coords S,T are in TEXEL units (board s in [0,32] for a 32px
 *     texture; RAGNA s in [0,64] for 64px) — sampled nearest with wrap.
 *   - Backface culling from material poly_attr bit6 (back-surface, 0=hide) /
 *     bit7 (front-surface); front winding is a camera/convention flag.
 */
#ifndef RF_MODEL_RENDER_H
#define RF_MODEL_RENDER_H

#include <stdbool.h>
#include <stdint.h>

#include "model_loader.h"
#include "model_math.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Camera: eye/target/up + perspective params. */
typedef struct {
    float eye[3];
    float target[3];
    float up[3];
    float fovy_deg;
    float aspect;   /* width / height */
    float near_z;
    float far_z;
} rf_camera;

/* Build a default 3/4-view camera that frames a model's vertex bounds.
 * Computes the vertex AABB across all meshes, places the camera back along
 * +Z/-Z and above, looking at the center. center/extent receive the bounds
 * (for diagnostics). Returns a camera ready for rf_model_render. */
rf_camera rf_camera_frame_model(const rf_model_file *f, uint32_t model_idx,
                                int width, int height,
                                float *center, float *extent);

/* Assemble a bone's local matrix T(trans) * R(rot) * S(scale) from an NSBMD
 * bone record. R uses rot[9] (row-major 3x3) when present (!disable_rot and
 * not pivot-mode); pivot-mode bones and disabled rotations yield identity R
 * (pivot_ab semantics are an open HYPOTHESIS — see report). Provided for the
 * M3e animation/skinning path; the static M3d render is rigid. */
void rf_bone_matrix(rf_mat4 *out, const rfm_bone *b);

/* Render model `model_idx` of file `f` into `buffer` (RGBA8, width*height*4)
 * with depth test against `zbuffer` (width*height floats). The zbuffer is
 * cleared to 1.0 (far) at the start. `world` (may be NULL = identity) is the
 * model->world transform applied before view/projection. Returns the number
 * of triangles drawn (>=0), or -1 on bad args. */
int rf_model_render(const rf_model_file *f, uint32_t model_idx,
                    uint8_t *buffer, int width, int height,
                    float *zbuffer, const rf_mat4 *world,
                    const rf_camera *cam);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_MODEL_RENDER_H */
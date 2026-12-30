/*
 * 3D math for the NSBMD software renderer — Task M3d-2.
 *
 * Pure, platform-independent math (no SDL, no file I/O) so it can be unit
 * tested headlessly (tools/test_m3d_math.py). Convention decisions (resolved
 * by test-render per the M3d plan; GBATEK ds3dmatrixloadmultiply.md flags the
 * a/b/c row/column ambiguity):
 *
 *   - Matrices are COLUMN-MAJOR: m[col*4 + row]. A matrix transforms a column
 *     vector: v' = M * v. Composite transforms read left-to-right as
 *     "apply rightmost first": (A * B) * v applies B then A.
 *   - rf_mat3 (bone rotation) is stored ROW-MAJOR (r0c0,r0c1,r0c2, r1c0, ...)
 *     as decoded by tools/convert_nsbmd.py; rf_mat4_from_mat3 lifts it into the
 *     upper-left of a column-major 4x4. (HYPOTHESIS: row-major; flip if the
 *     test-render mirrors.)
 *   - NDC: after projection + viewport the renderer works in screen pixels with
 *     a +Z-into-screen depth range [0,1] (z-buffer compares <).
 */
#ifndef RF_MODEL_MATH_H
#define RF_MODEL_MATH_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Column-major 4x4 matrix (OpenGL layout): m[c*4 + r]. */
typedef struct {
    float m[16];
} rf_mat4;

/* Row-major 3x3 (bone rotation as stored in NSBMD rot[9]). */
typedef struct {
    float r[9];
} rf_mat3;

/* ---- construction ---- */
void rf_mat4_identity(rf_mat4 *out);
void rf_mat4_from_mat3(rf_mat4 *out, const rf_mat3 *src);
void rf_mat4_translate(rf_mat4 *out, float x, float y, float z);
void rf_mat4_scale(rf_mat4 *out, float x, float y, float z);
/* Right-handed rotation about X/Y/Z axis (radians). */
void rf_mat4_rot_x(rf_mat4 *out, float rad);
void rf_mat4_rot_y(rf_mat4 *out, float rad);
void rf_mat4_rot_z(rf_mat4 *out, float rad);

/* ---- operations ---- */
/* out = a * b (apply b first, then a). out may alias a or b. */
void rf_mat4_mul(rf_mat4 *out, const rf_mat4 *a, const rf_mat4 *b);
/* Transform a point (w=1): out = M * [p,1]. */
void rf_mat4_xform_point(float out[3], const rf_mat4 *M, const float p[3]);
/* Transform a direction (w=0): out = M * [d,0] (ignores translation). */
void rf_mat4_xform_dir(float out[3], const rf_mat4 *M, const float d[3]);

/* ---- projections ---- */
/* Right-handed perspective, fovy in degrees, aspect = width/height, clip
 * z in [near, far] mapped to NDC [-1,1]. out is column-major. */
void rf_mat4_perspective(rf_mat4 *out, float fovy_deg, float aspect,
                         float near_z, float far_z);
/* Right-handed orthographic box [l,r]x[b,t]x[n,f] -> NDC [-1,1]^3. */
void rf_mat4_ortho(rf_mat4 *out, float l, float r, float b, float t,
                   float n, float f);

/* ---- view ---- */
/* Build a view matrix (world -> camera) looking from eye at target with the
 * given up vector. Right-handed: camera looks down -Z in view space. */
void rf_mat4_look_at(rf_mat4 *out, const float eye[3], const float target[3],
                     const float up[3]);

/* ---- viewport ---- */
/* Map NDC (x,y in [-1,1], z in [-1,1]) to screen pixels. sx/sy are the pixel
 * center offset; depth out is in [0,1] (0 = near). Writes screen_x/screen_y
 * (float, pixel coords) and *depth (0..1). */
void rf_viewport(float *screen_x, float *screen_y, float *depth,
                 const float ndc[3], int width, int height);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_MODEL_MATH_H */
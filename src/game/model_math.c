/*
 * 3D math for the NSBMD software renderer — Task M3d-2. See model_math.h.
 */
#include "model_math.h"

#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

void rf_mat4_identity(rf_mat4 *out)
{
    for (int i = 0; i < 16; i++) {
        out->m[i] = 0.0f;
    }
    out->m[0] = out->m[5] = out->m[10] = out->m[15] = 1.0f;
}

void rf_mat4_from_mat3(rf_mat4 *out, const rf_mat3 *src)
{
    rf_mat4_identity(out);
    /* src is row-major: src->r[i*3+j] = R(i,j). The column-major 4x4 stores
     * element (row r, col c) at m[c*4+r]; to represent the same linear map we
     * need 4x4(r,c) = R(r,c), i.e. m[c*4+r] = src->r[r*3+c] (NO transpose). */
    for (int c = 0; c < 3; c++) {
        for (int r = 0; r < 3; r++) {
            out->m[c * 4 + r] = src->r[r * 3 + c];
        }
    }
}

void rf_mat4_translate(rf_mat4 *out, float x, float y, float z)
{
    rf_mat4_identity(out);
    out->m[12] = x;
    out->m[13] = y;
    out->m[14] = z;
}

void rf_mat4_scale(rf_mat4 *out, float x, float y, float z)
{
    for (int i = 0; i < 16; i++) {
        out->m[i] = 0.0f;
    }
    out->m[0] = x;
    out->m[5] = y;
    out->m[10] = z;
    out->m[15] = 1.0f;
}

static void rot_axis(rf_mat4 *out, int axis, float c, float s)
{
    rf_mat4_identity(out);
    if (axis == 0) { /* X */
        out->m[5] = c;  out->m[6] = -s;
        out->m[9] = s;  out->m[10] = c;
    } else if (axis == 1) { /* Y */
        out->m[0] = c;  out->m[2] = s;
        out->m[8] = -s; out->m[10] = c;
    } else { /* Z */
        out->m[0] = c;  out->m[1] = -s;
        out->m[4] = s;  out->m[5] = c;
    }
}

void rf_mat4_rot_x(rf_mat4 *out, float rad)
{
    rot_axis(out, 0, cosf(rad), sinf(rad));
}

void rf_mat4_rot_y(rf_mat4 *out, float rad)
{
    rot_axis(out, 1, cosf(rad), sinf(rad));
}

void rf_mat4_rot_z(rf_mat4 *out, float rad)
{
    rot_axis(out, 2, cosf(rad), sinf(rad));
}

void rf_mat4_mul(rf_mat4 *out, const rf_mat4 *a, const rf_mat4 *b)
{
    float t[16];
    for (int c = 0; c < 4; c++) {
        for (int r = 0; r < 4; r++) {
            float sum = 0.0f;
            for (int k = 0; k < 4; k++) {
                sum += a->m[k * 4 + r] * b->m[c * 4 + k];
            }
            t[c * 4 + r] = sum;
        }
    }
    for (int i = 0; i < 16; i++) {
        out->m[i] = t[i];
    }
}

void rf_mat4_xform_point(float out[3], const rf_mat4 *M, const float p[3])
{
    float x = M->m[0] * p[0] + M->m[4] * p[1] + M->m[8] * p[2] + M->m[12];
    float y = M->m[1] * p[0] + M->m[5] * p[1] + M->m[9] * p[2] + M->m[13];
    float z = M->m[2] * p[0] + M->m[6] * p[1] + M->m[10] * p[2] + M->m[14];
    out[0] = x;
    out[1] = y;
    out[2] = z;
}

void rf_mat4_xform_dir(float out[3], const rf_mat4 *M, const float d[3])
{
    float x = M->m[0] * d[0] + M->m[4] * d[1] + M->m[8] * d[2];
    float y = M->m[1] * d[0] + M->m[5] * d[1] + M->m[9] * d[2];
    float z = M->m[2] * d[0] + M->m[6] * d[1] + M->m[10] * d[2];
    out[0] = x;
    out[1] = y;
    out[2] = z;
}

void rf_mat4_perspective(rf_mat4 *out, float fovy_deg, float aspect,
                         float near_z, float far_z)
{
    float f = 1.0f / tanf(fovy_deg * 0.5f * (float)(M_PI / 180.0));
    for (int i = 0; i < 16; i++) {
        out->m[i] = 0.0f;
    }
    out->m[0] = f / aspect;
    out->m[5] = f;
    out->m[10] = (far_z + near_z) / (near_z - far_z);
    out->m[11] = -1.0f;
    out->m[14] = (2.0f * far_z * near_z) / (near_z - far_z);
}

void rf_mat4_ortho(rf_mat4 *out, float l, float r, float b, float t,
                   float n, float f)
{
    for (int i = 0; i < 16; i++) {
        out->m[i] = 0.0f;
    }
    out->m[0] = 2.0f / (r - l);
    out->m[5] = 2.0f / (t - b);
    out->m[10] = -2.0f / (f - n);
    out->m[12] = -(r + l) / (r - l);
    out->m[13] = -(t + b) / (t - b);
    out->m[14] = -(f + n) / (f - n);
    out->m[15] = 1.0f;
}

void rf_mat4_look_at(rf_mat4 *out, const float eye[3], const float target[3],
                     const float up[3])
{
    /* Forward (camera looks down -Z in view space): f = normalize(target-eye). */
    float fx = target[0] - eye[0];
    float fy = target[1] - eye[1];
    float fz = target[2] - eye[2];
    float fl = sqrtf(fx * fx + fy * fy + fz * fz);
    if (fl > 0.0f) { fx /= fl; fy /= fl; fz /= fl; }

    /* s = normalize(f x up) */
    float sx = fy * up[2] - fz * up[1];
    float sy = fz * up[0] - fx * up[2];
    float sz = fx * up[1] - fy * up[0];
    float sl = sqrtf(sx * sx + sy * sy + sz * sz);
    if (sl > 0.0f) { sx /= sl; sy /= sl; sz /= sl; }

    /* u = s x f */
    float ux = sy * fz - sz * fy;
    float uy = sz * fx - sx * fz;
    float uz = sx * fy - sy * fx;

    rf_mat4_identity(out);
    /* Column-major view matrix. */
    out->m[0] = sx;  out->m[4] = sy;  out->m[8] = sz;
    out->m[1] = ux;  out->m[5] = uy;  out->m[9] = uz;
    out->m[2] = -fx; out->m[6] = -fy; out->m[10] = -fz;
    out->m[12] = -(sx * eye[0] + sy * eye[1] + sz * eye[2]);
    out->m[13] = -(ux * eye[0] + uy * eye[1] + uz * eye[2]);
    out->m[14] = (fx * eye[0] + fy * eye[1] + fz * eye[2]);
}

void rf_viewport(float *screen_x, float *screen_y, float *depth,
                 const float ndc[3], int width, int height)
{
    *screen_x = (ndc[0] * 0.5f + 0.5f) * (float)width;
    *screen_y = (1.0f - (ndc[1] * 0.5f + 0.5f)) * (float)height; /* y flip */
    *depth = ndc[2] * 0.5f + 0.5f; /* [-1,1] -> [0,1] */
}
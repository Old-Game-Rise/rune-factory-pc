/*
 * NSBMD software renderer — Task M3d-3 (skinning) + M3d-4 (rasterizer) +
 * M3d-5 (camera). See model_render.h.
 */
#include "model_render.h"
#include "model_math.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* ---- bone matrix (M3e skinning path; static M3d render is rigid) ---- */
void rf_bone_matrix(rf_mat4 *out, const rfm_bone *b)
{
    rf_mat4 T, R, S, tmp;
    rf_mat4_identity(out);

    /* Scale */
    rf_mat4_scale(&S, b->scale[0], b->scale[1], b->scale[2]);
    /* Rotation: rot[9] row-major 3x3 when present (not disabled, not pivot).
     * Pivot-mode / disabled rotations -> identity R (pivot_ab open HYPOTHESIS). */
    rf_mat4_identity(&R);
    if (!b->disable_rot && !b->pivot) {
        rf_mat3 r3;
        for (int i = 0; i < 9; i++) {
            r3.r[i] = b->rot[i];
        }
        rf_mat4_from_mat3(&R, &r3);
    }
    /* Translation */
    rf_mat4_translate(&T, b->trans[0], b->trans[1], b->trans[2]);

    /* out = T * R * S (apply scale, then rotate, then translate) */
    rf_mat4_mul(&tmp, &R, &S);
    rf_mat4_mul(out, &T, &tmp);
}

/* ---- camera framing ---- */
rf_camera rf_camera_frame_model(const rf_model_file *f, uint32_t model_idx,
                                int width, int height,
                                float *center, float *extent)
{
    rf_camera cam;
    cam.fovy_deg = 45.0f;
    cam.aspect = (height > 0) ? (float)width / (float)height : 1.0f;
    cam.near_z = 0.1f;
    cam.far_z = 1000.0f;
    cam.up[0] = 0; cam.up[1] = 1; cam.up[2] = 0;

    /* Vertex AABB across all meshes of the model. */
    float mn[3] = {1e30f, 1e30f, 1e30f};
    float mx[3] = {-1e30f, -1e30f, -1e30f};
    const rfm_model *m = rf_model_file_model(f, model_idx);
    if (m) {
        const rfm_mesh *meshes = rf_model_file_meshes(f, m);
        for (uint32_t mi = 0; mi < m->mesh_count; mi++) {
            const rfm_vlist *vls = rf_model_file_vlists(f, &meshes[mi]);
            for (uint32_t li = 0; li < meshes[mi].list_count; li++) {
                const rfm_vertex *vs = rf_model_file_vertices(f, &vls[li]);
                for (uint32_t vi = 0; vi < vls[li].vert_count; vi++) {
                    float p[3] = {vs[vi].x, vs[vi].y, vs[vi].z};
                    for (int k = 0; k < 3; k++) {
                        if (p[k] < mn[k]) mn[k] = p[k];
                        if (p[k] > mx[k]) mx[k] = p[k];
                    }
                }
            }
        }
    }
    if (mn[0] > mx[0]) { /* no verts: degenerate */
        mn[0] = mn[1] = mn[2] = -1;
        mx[0] = mx[1] = mx[2] = 1;
    }
    for (int k = 0; k < 3; k++) {
        if (center) center[k] = (mn[k] + mx[k]) * 0.5f;
        if (extent) extent[k] = (mx[k] - mn[k]) * 0.5f;
    }
    float cx = (mn[0] + mx[0]) * 0.5f;
    float cy = (mn[1] + mx[1]) * 0.5f;
    float cz = (mn[2] + mx[2]) * 0.5f;
    float radius = 0.0f;
    for (int k = 0; k < 3; k++) {
        float e = (mx[k] - mn[k]) * 0.5f;
        if (e > radius) radius = e;
    }
    if (radius < 1e-3f) radius = 1.0f;

    /* 3/4 view: camera back along a (right, up, forward) direction. */
    float dist = radius / tanf(cam.fovy_deg * 0.5f * (float)(M_PI / 180.0)) * 1.6f;
    float dx = 0.45f, dy = 0.40f, dz = 1.0f;
    float dl = sqrtf(dx * dx + dy * dy + dz * dz);
    dx /= dl; dy /= dl; dz /= dl;
    cam.target[0] = cx; cam.target[1] = cy; cam.target[2] = cz;
    cam.eye[0] = cx + dx * dist;
    cam.eye[1] = cy + dy * dist;
    cam.eye[2] = cz + dz * dist;
    return cam;
}

/* ---- rasterizer internals ---- */

typedef struct {
    float sx, sy, depth; /* screen x, y, depth [0,1] */
    float u, v;          /* texel-space uv */
    float r, g, b;       /* vertex color 0..255 */
} rf_sv; /* shader vertex (post viewport) */

static void xform_vertex(rf_sv *out, bool *ok, const rfm_vertex *v,
                         const rf_mat4 *mvp, int width, int height)
{
    float p[3] = {v->x, v->y, v->z};
    float clip[4];
    /* Column-major m[c*4+r]: clip[r] = row r of M dotted with [p,1].
     * Row r elements are m[0*4+r], m[1*4+r], m[2*4+r], m[3*4+r]. */
    for (int r = 0; r < 4; r++) {
        clip[r] = mvp->m[0 * 4 + r] * p[0] + mvp->m[1 * 4 + r] * p[1]
                + mvp->m[2 * 4 + r] * p[2] + mvp->m[3 * 4 + r];
    }
    if (clip[3] <= 1e-6f) { *ok = false; return; } /* behind camera */
    float ndc[3] = {clip[0] / clip[3], clip[1] / clip[3], clip[2] / clip[3]};
    rf_viewport(&out->sx, &out->sy, &out->depth, ndc, width, height);
    out->u = v->s;
    out->v = v->t;
    out->r = v->r;
    out->g = v->g;
    out->b = v->b;
    *ok = true;
}

/* Sample RGBA8 texture at texel (u,v) with wrap; u,v in texel units. */
static void sample_tex(uint32_t *rgba, const uint8_t *pixels, int w, int h,
                       float u, float v)
{
    int ix = (int)floorf(u);
    int iy = (int)floorf(v);
    ix %= w; if (ix < 0) ix += w;
    iy %= h; if (iy < 0) iy += h;
    const uint8_t *px = pixels + (iy * w + ix) * 4;
    rgba[0] = px[0];
    rgba[1] = px[1];
    rgba[2] = px[2];
    rgba[3] = 255;
}

/* Rasterize one triangle with z-test + texture (or vertex color). */
static void raster_tri(uint8_t *buffer, int width, int height, float *zbuf,
                       const rf_sv *a, const rf_sv *b, const rf_sv *c,
                       const uint8_t *tex, int tex_w, int tex_h,
                       bool use_tex)
{
    /* Bounding box. */
    float minx = fminf(a->sx, fminf(b->sx, c->sx));
    float maxx = fmaxf(a->sx, fmaxf(b->sx, c->sx));
    float miny = fminf(a->sy, fminf(b->sy, c->sy));
    float maxy = fmaxf(a->sy, fmaxf(b->sy, c->sy));
    int x0 = (int)floorf(minx), x1 = (int)ceilf(maxx);
    int y0 = (int)floorf(miny), y1 = (int)ceilf(maxy);
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 >= width) x1 = width - 1;
    if (y1 >= height) y1 = height - 1;
    if (x0 > x1 || y0 > y1) return;

    /* Edge-function denominator (2x signed area). */
    float denom = (b->sx - a->sx) * (c->sy - a->sy)
                - (b->sy - a->sy) * (c->sx - a->sx);
    if (fabsf(denom) < 1e-9f) return; /* degenerate */
    float inv = 1.0f / denom;

    for (int py = y0; py <= y1; py++) {
        float fcy = py + 0.5f;
        for (int px = x0; px <= x1; px++) {
            float fcx = px + 0.5f;
            /* Barycentric via edge functions. */
            float E0 = (c->sx - b->sx) * (fcy - b->sy) - (c->sy - b->sy) * (fcx - b->sx);
            float E1 = (a->sx - c->sx) * (fcy - c->sy) - (a->sy - c->sy) * (fcx - c->sx);
            float E2 = (b->sx - a->sx) * (fcy - a->sy) - (b->sy - a->sy) * (fcx - a->sx);
            float l0 = E0 * inv;
            float l1 = E1 * inv;
            float l2 = E2 * inv;
            bool inside = (l0 >= 0 && l1 >= 0 && l2 >= 0)
                       || (l0 <= 0 && l1 <= 0 && l2 <= 0);
            if (!inside) continue;
            float depth = l0 * a->depth + l1 * b->depth + l2 * c->depth;
            int idx = py * width + px;
            if (depth >= zbuf[idx]) continue; /* behind existing */
            zbuf[idx] = depth;

            float u = l0 * a->u + l1 * b->u + l2 * c->u;
            float v = l0 * a->v + l1 * b->v + l2 * c->v;
            uint8_t *dst = buffer + idx * 4;
            if (use_tex && tex) {
                uint32_t rgba;
                sample_tex(&rgba, tex, tex_w, tex_h, u, v);
                /* modulation by vertex color (NDS mode 0) */
                dst[0] = (uint8_t)(((rgba >> 0) & 0xff) * a->r / 255.0f);
                dst[1] = (uint8_t)(((rgba >> 8) & 0xff) * a->g / 255.0f);
                dst[2] = (uint8_t)(((rgba >> 16) & 0xff) * a->b / 255.0f);
                dst[3] = 255;
            } else {
                dst[0] = (uint8_t)a->r;
                dst[1] = (uint8_t)a->g;
                dst[2] = (uint8_t)a->b;
                dst[3] = 255;
            }
        }
    }
}

/* ---- model render ---- */

/* Face normal of triangle (p0,p1,p2) in model space, normalized. Returns
 * false for degenerate triangles. Used for backface culling: the screen-space
 * signed area is NOT a reliable front/back test here because the vertex
 * winding in the decoded data is not consistently CCW-front (verified by
 * test-render: board front-facing tris have negative screen area). The
 * world-space normal dotted with the view direction is unambiguous. */
static bool face_normal(float out[3], const float p0[3], const float p1[3],
                        const float p2[3])
{
    float e1[3] = {p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]};
    float e2[3] = {p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]};
    float n[3] = {e1[1] * e2[2] - e1[2] * e2[1],
                  e1[2] * e2[0] - e1[0] * e2[2],
                  e1[0] * e2[1] - e1[1] * e2[0]};
    float nl = sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]);
    if (nl < 1e-9f) {
        return false;
    }
    out[0] = n[0] / nl;
    out[1] = n[1] / nl;
    out[2] = n[2] / nl;
    return true;
}

/* True when triangle (p0,p1,p2) should be drawn given the cull flags.
 * front = normal points toward the camera (dot with view-dir > 0). */
static bool tri_visible(const float p0[3], const float p1[3], const float p2[3],
                        const float eye[3], bool cull_back, bool cull_front)
{
    float n[3];
    if (!face_normal(n, p0, p1, p2)) {
        return false; /* degenerate */
    }
    float cx = (p0[0] + p1[0] + p2[0]) / 3.0f;
    float cy = (p0[1] + p1[1] + p2[1]) / 3.0f;
    float cz = (p0[2] + p1[2] + p2[2]) / 3.0f;
    float vd[3] = {eye[0] - cx, eye[1] - cy, eye[2] - cz};
    float vdl = sqrtf(vd[0] * vd[0] + vd[1] * vd[1] + vd[2] * vd[2]);
    if (vdl < 1e-9f) {
        return false;
    }
    vd[0] /= vdl; vd[1] /= vdl; vd[2] /= vdl;
    float dot = n[0] * vd[0] + n[1] * vd[1] + n[2] * vd[2];
    bool front = dot > 0.0f;
    if (cull_front && !front) {
        return false;
    }
    if (cull_back && front) {
        return false;
    }
    return true;
}

int rf_model_render(const rf_model_file *f, uint32_t model_idx,
                    uint8_t *buffer, int width, int height,
                    float *zbuffer, const rf_mat4 *world,
                    const rf_camera *cam)
{
    if (!f || !buffer || !zbuffer || !cam || width <= 0 || height <= 0) {
        return -1;
    }
    const rfm_model *m = rf_model_file_model(f, model_idx);
    if (!m) {
        return -1;
    }

    /* Clear z-buffer to far. */
    int npix = width * height;
    for (int i = 0; i < npix; i++) {
        zbuffer[i] = 1.0f;
    }

    /* Build mvp = proj * view * world (world NULL => identity). */
    rf_mat4 world_m, view_m, proj_m, view_proj, mvp;
    if (world) {
        world_m = *world;
    } else {
        rf_mat4_identity(&world_m);
    }
    rf_mat4_look_at(&view_m, cam->eye, cam->target, cam->up);
    rf_mat4_perspective(&proj_m, cam->fovy_deg, cam->aspect,
                        cam->near_z, cam->far_z);
    rf_mat4_mul(&view_proj, &proj_m, &view_m);
    rf_mat4_mul(&mvp, &view_proj, &world_m);

    const rfm_mesh *meshes = rf_model_file_meshes(f, m);
    const rfm_material *mats = rf_model_file_materials(f, m);

    int tri_count = 0;

    for (uint32_t mi = 0; mi < m->mesh_count; mi++) {
        const rfm_mesh *mesh = &meshes[mi];
        const rfm_vlist *vls = rf_model_file_vlists(f, mesh);

        for (uint32_t li = 0; li < mesh->list_count; li++) {
            const rfm_vlist *vl = &vls[li];
            const rfm_vertex *vs = rf_model_file_vertices(f, vl);
            uint32_t nv = vl->vert_count;

            /* Material: pick the first material that has a texture; fall back
             * to mats[0]. (Proper per-mesh/per-primitive material assignment
             * needs RenderCommandList parsing — M3e scope. RAGNA's mats[0] is
             * a textureless dummy_material, so scanning is required.) */
            const rfm_material *mat = NULL;
            const rfm_texture *tex = NULL;
            for (uint32_t k = 0; k < m->mat_count; k++) {
                const rfm_texture *t = rf_model_file_find_texture(f, mats[k].tex_idx);
                if (t) {
                    mat = &mats[k];
                    tex = t;
                    break;
                }
            }
            if (!mat && m->mat_count > 0) {
                mat = &mats[0];
            }

            bool use_tex = (tex != NULL);
            const uint8_t *tex_pixels = use_tex ? rf_model_file_texture_pixels(f, tex) : NULL;
            int tex_w = use_tex ? (int)tex->width : 0;
            int tex_h = use_tex ? (int)tex->height : 0;

            /* POLYGON_ATTR culling: bit6 = back surface (0=hide), bit7 = front
             * surface (0=hide). board poly_attr = 0x1F0081 => front drawn,
             * back culled. */
            bool cull_back = mat && !((mat->poly_attr >> 6) & 1);
            bool cull_front = mat && !((mat->poly_attr >> 7) & 1);

            /* Transform all vertices for this vertex list. */
            rf_sv *svs = (rf_sv *)malloc(nv * sizeof(rf_sv));
            bool *valid = (bool *)malloc(nv * sizeof(bool));
            for (uint32_t vi = 0; vi < nv; vi++) {
                xform_vertex(&svs[vi], &valid[vi], &vs[vi], &mvp, width, height);
            }

            /* Decompose primitives. Culling uses the world-space face normal
             * dotted with the view direction (see tri_visible). */
            if (vl->prim == 0) {
                /* Separate triangles: 3 verts each. */
                for (uint32_t i = 0; i + 2 < nv; i += 3) {
                    if (!valid[i] || !valid[i+1] || !valid[i+2]) continue;
                    float p0[3] = {vs[i].x, vs[i].y, vs[i].z};
                    float p1[3] = {vs[i+1].x, vs[i+1].y, vs[i+1].z};
                    float p2[3] = {vs[i+2].x, vs[i+2].y, vs[i+2].z};
                    if (!tri_visible(p0, p1, p2, cam->eye, cull_back, cull_front)) {
                        continue;
                    }
                    raster_tri(buffer, width, height, zbuffer,
                               &svs[i], &svs[i+1], &svs[i+2],
                               tex_pixels, tex_w, tex_h, use_tex);
                    tri_count++;
                }
            } else if (vl->prim == 1) {
                /* Separate quads: 4 verts each -> split (a,b,c)+(a,c,d). */
                for (uint32_t i = 0; i + 3 < nv; i += 4) {
                    if (!valid[i] || !valid[i+1] || !valid[i+2] || !valid[i+3]) continue;
                    float q[4][3] = {{vs[i].x, vs[i].y, vs[i].z},
                                     {vs[i+1].x, vs[i+1].y, vs[i+1].z},
                                     {vs[i+2].x, vs[i+2].y, vs[i+2].z},
                                     {vs[i+3].x, vs[i+3].y, vs[i+3].z}};
                    /* Tri 1: (a,b,c) */
                    if (tri_visible(q[0], q[1], q[2], cam->eye, cull_back, cull_front)) {
                        raster_tri(buffer, width, height, zbuffer,
                                   &svs[i], &svs[i+1], &svs[i+2],
                                   tex_pixels, tex_w, tex_h, use_tex);
                        tri_count++;
                    }
                    /* Tri 2: (a,c,d) */
                    if (tri_visible(q[0], q[2], q[3], cam->eye, cull_back, cull_front)) {
                        raster_tri(buffer, width, height, zbuffer,
                                   &svs[i], &svs[i+2], &svs[i+3],
                                   tex_pixels, tex_w, tex_h, use_tex);
                        tri_count++;
                    }
                }
            } else if (vl->prim == 2) {
                /* Triangle strip: N = n-2 triangles; every second is CW. */
                for (uint32_t i = 0; i + 2 < nv; i++) {
                    if (!valid[i] || !valid[i+1] || !valid[i+2]) continue;
                    /* Alternate winding: even i = CCW, odd i = CW. */
                    bool flip = (i & 1) != 0;
                    uint32_t j1 = flip ? i + 2 : i + 1;
                    uint32_t j2 = flip ? i + 1 : i + 2;
                    float p0[3] = {vs[i].x, vs[i].y, vs[i].z};
                    float p1[3] = {vs[j1].x, vs[j1].y, vs[j1].z};
                    float p2[3] = {vs[j2].x, vs[j2].y, vs[j2].z};
                    if (!tri_visible(p0, p1, p2, cam->eye, cull_back, cull_front)) {
                        continue;
                    }
                    raster_tri(buffer, width, height, zbuffer,
                               &svs[i], &svs[j1], &svs[j2],
                               tex_pixels, tex_w, tex_h, use_tex);
                    tri_count++;
                }
            } else if (vl->prim == 3) {
                /* Quad strip: N = (n-2)/2 quads; 4+(N-1)*2 verts.
                 * GBATEK: quad strips are "up-down" arranged. Verify vertex
                 * order visually; a wrong order yields crossed/bowtie quads. */
                uint32_t nquads = (nv >= 4) ? (nv - 2) / 2 : 0;
                for (uint32_t q = 0; q < nquads; q++) {
                    uint32_t base = q * 2;
                    if (base + 3 >= nv) break;
                    if (!valid[base] || !valid[base+1] || !valid[base+2] || !valid[base+3])
                        continue;
                    /* Quad: (base, base+1, base+3, base+2) — up-down order.
                     * HYPOTHESIS: verify by test-render; bowtie = wrong order. */
                    float qa[3] = {vs[base].x, vs[base].y, vs[base].z};
                    float qb[3] = {vs[base+1].x, vs[base+1].y, vs[base+1].z};
                    float qc[3] = {vs[base+3].x, vs[base+3].y, vs[base+3].z};
                    float qd[3] = {vs[base+2].x, vs[base+2].y, vs[base+2].z};
                    /* Tri 1: (a,b,c) */
                    if (tri_visible(qa, qb, qc, cam->eye, cull_back, cull_front)) {
                        raster_tri(buffer, width, height, zbuffer,
                                   &svs[base], &svs[base+1], &svs[base+3],
                                   tex_pixels, tex_w, tex_h, use_tex);
                        tri_count++;
                    }
                    /* Tri 2: (a,c,d) */
                    if (tri_visible(qa, qc, qd, cam->eye, cull_back, cull_front)) {
                        raster_tri(buffer, width, height, zbuffer,
                                   &svs[base], &svs[base+3], &svs[base+2],
                                   tex_pixels, tex_w, tex_h, use_tex);
                        tri_count++;
                    }
                }
            }

            free(svs);
            free(valid);
        }
    }

    return tri_count;
}
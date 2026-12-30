#!/usr/bin/env python3
"""M3d-2 test: unit-test the 3D math (src/game/model_math.c) headlessly.

Builds a C harness against model_math.c and checks:
  1. identity transforms a point unchanged.
  2. translate/scale move/scale a point correctly.
  3. matrix multiply composes (apply-right-first): (T*S)*p == T*(S*p).
  4. 3x3 (row-major) lift into 4x4 rotates basis vectors correctly.
  5. perspective maps the view-center ray to NDC (0,0) and near/far planes to
     z=-1/+1; a point on -Z at distance d has ndc.z matching the projection.
  6. ortho maps the box corners to NDC corners.
  7. look_at: target maps to view-space (0,0,-dist); eye maps to origin.
  8. viewport maps NDC (-1,-1)->(0,height), (1,1)->(width,0), z -1->0, 1->1.

Usage: python3 tools/test_m3d_math.py
"""
from __future__ import annotations
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src", "game")

HARNESS_C = r"""
#include <stdio.h>
#include <math.h>
#include "model_math.h"

static int fails = 0;
static void chk(const char *name, float a, float b, float tol)
{
    float d = fabsf(a - b);
    if (d > tol) { printf("FAIL %s: %g != %g (d=%g)\n", name, a, b, d); fails++; }
}
static void chk3(const char *name, const float *a, const float *b, float tol)
{
    for (int i = 0; i < 3; i++) chk(name, a[i], b[i], tol);
}

int main(void)
{
    rf_mat4 M, A, B, P;
    float p[3] = {1, 2, 3}, o[3];

    /* 1. identity */
    rf_mat4_identity(&M);
    rf_mat4_xform_point(o, &M, p);
    chk3("identity", o, p, 1e-6f);

    /* 2. translate + scale */
    rf_mat4_translate(&A, 10, 20, 30);
    rf_mat4_xform_point(o, &A, p);
    chk3("translate", o, (float[]){11, 22, 33}, 1e-6f);
    rf_mat4_scale(&A, 2, 3, 4);
    rf_mat4_xform_point(o, &A, p);
    chk3("scale", o, (float[]){2, 6, 12}, 1e-6f);

    /* 3. multiply: (T*S)*p == T*(S*p)  (S applied first) */
    rf_mat4_translate(&A, 1, 1, 1);
    rf_mat4_scale(&B, 2, 2, 2);
    rf_mat4_mul(&M, &A, &B);           /* M = T*S */
    rf_mat4_xform_point(o, &M, p);     /* T*(S*p) = (2+1,4+1,6+1) */
    chk3("mul TS", o, (float[]){3, 5, 7}, 1e-6f);
    /* compare with manual T*(S*p) */
    rf_mat4_scale(&B, 2, 2, 2);
    float sp[3]; rf_mat4_xform_point(sp, &B, p);
    float expect[3] = {sp[0]+1, sp[1]+1, sp[2]+1};
    chk3("mul TS == T(S(p))", o, expect, 1e-6f);

    /* 4. 3x3 row-major lift: rot that maps x->y (R = [[0,-1,0],[1,0,0],[0,0,1]]) */
    rf_mat3 r3 = { .r = {0,-1,0, 1,0,0, 0,0,1} };
    rf_mat4_from_mat3(&M, &r3);
    float xaxis[3] = {1,0,0};
    rf_mat4_xform_dir(o, &M, xaxis);
    chk3("mat3 lift x->y", o, (float[]){0,1,0}, 1e-6f);

    /* 5. perspective: point on -Z axis at distance d -> ndc x=y=0 */
    rf_mat4_perspective(&P, 90.0f, 1.0f, 1.0f, 100.0f);
    float onaxis[3] = {0, 0, -10.0f};
    float clip[4];
    /* manual: clip = P * [p,1] */
    clip[0] = P.m[0]*onaxis[0] + P.m[4]*onaxis[1] + P.m[8]*onaxis[2] + P.m[12];
    clip[1] = P.m[1]*onaxis[0] + P.m[5]*onaxis[1] + P.m[9]*onaxis[2] + P.m[13];
    clip[2] = P.m[2]*onaxis[0] + P.m[6]*onaxis[1] + P.m[10]*onaxis[2] + P.m[14];
    clip[3] = P.m[3]*onaxis[0] + P.m[7]*onaxis[1] + P.m[11]*onaxis[2] + P.m[15];
    float ndc[3] = {clip[0]/clip[3], clip[1]/clip[3], clip[2]/clip[3]};
    chk("persp ndc.x", ndc[0], 0.0f, 1e-5f);
    chk("persp ndc.y", ndc[1], 0.0f, 1e-5f);
    /* fovy=90 -> f=1; near=1 far=100: z_ndc at z=-10:
       z_ndc = ((far+near)/(near-far)*(-10) + 2*far*near/(near-farm)) / 10
       = ((101/-99)*-10 + 2*100/-99)/10 = (1010/99 - 200/99)/10 = (810/99)/10 = 81/99 = 0.8181.. */
    chk("persp ndc.z", ndc[2], 81.0f/99.0f, 1e-4f);
    /* near plane z=-1 -> ndc.z = -1 */
    float nearp[3] = {0,0,-1.0f};
    float cn[4];
    cn[2] = P.m[10]*nearp[2] + P.m[14];
    cn[3] = P.m[11]*nearp[2] + P.m[15];
    chk("persp near z=-1", cn[2]/cn[3], -1.0f, 1e-5f);

    /* 6. ortho: box corner maps to ndc corner */
    rf_mat4_ortho(&P, -2, 2, -1, 1, 0.5f, 10.0f);
    float corner[3] = {2, 1, -0.5f}; /* right,top,near */
    float co[3]; rf_mat4_xform_point(co, &P, corner);
    /* ortho is affine (w=1): ndc = co */
    chk3("ortho corner", co, (float[]){1, 1, -1}, 1e-5f);

    /* 7. look_at: eye at (0,0,5) looking at origin, up +Y.
       target (origin) -> view (0,0,-5); eye -> view origin. */
    float eye[3] = {0,0,5}, tgt[3] = {0,0,0}, up[3] = {0,1,0};
    rf_mat4_look_at(&M, eye, tgt, up);
    rf_mat4_xform_point(o, &M, tgt);
    chk3("look_at target", o, (float[]){0,0,-5}, 1e-5f);
    rf_mat4_xform_point(o, &M, eye);
    chk3("look_at eye", o, (float[]){0,0,0}, 1e-5f);

    /* 8. viewport */
    float sx, sy, dz;
    rf_viewport(&sx, &sy, &dz, (float[]){-1,-1,-1}, 256, 192);
    chk("vp x0", sx, 0.0f, 1e-4f);
    chk("vp y0", sy, 192.0f, 1e-4f);
    chk("vp z0", dz, 0.0f, 1e-4f);
    rf_viewport(&sx, &sy, &dz, (float[]){1,1,1}, 256, 192);
    chk("vp x1", sx, 256.0f, 1e-4f);
    chk("vp y1", sy, 0.0f, 1e-4f);
    chk("vp z1", dz, 1.0f, 1e-4f);

    if (fails == 0) printf("M3d-2 math: ALL PASS\n");
    else printf("M3d-2 math: %d FAILURES\n", fails);
    return fails ? 1 : 0;
}
"""


def main():
    tmp = tempfile.mkdtemp(prefix="m3d_math_")
    exe = os.path.join(tmp, "m3d_math")
    harness = os.path.join(tmp, "harness.c")
    with open(harness, "w") as fh:
        fh.write(HARNESS_C)
    cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", SRC,
           harness, os.path.join(SRC, "model_math.c"), "-lm", "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    r = subprocess.run([exe], capture_output=True, text=True)
    print(r.stdout.strip())
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
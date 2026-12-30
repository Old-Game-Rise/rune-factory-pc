#!/usr/bin/env python3
"""M3d-4/5 test: render an .rfm model to a BMP for visual verification.

Builds a small C harness against src/game/model_{loader,math,render}.c, loads
the .rfm sidecar, frames the model with rf_camera_frame_model, renders it into
a 256x192 RGBA8 buffer with a float z-buffer, and writes a 24-bit BMP.

Usage: python3 tools/test_m3d_render.py [name ...]   (default: board RAGNA)

Writes analysis/reports/m3d_render_<name>.bmp. Inspect visually to resolve the
open conventions (row-major 3x3 lift mirroring, quad-strip vertex order /
bowtie, front-back winding, vertex-color scaling).
"""
from __future__ import annotations
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RFM_DIR = os.path.join(ROOT, "converted", "models")
REPORT_DIR = os.path.join(ROOT, "analysis", "reports")
SRC = os.path.join(ROOT, "src", "game")

HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "model_loader.h"
#include "model_math.h"
#include "model_render.h"

static int write_bmp(const char *path, const uint8_t *buf, int w, int h)
{
    /* 24-bit BMP, bottom-up rows, no compression. buf is RGBA8 (R at byte 0). */
    int row_bytes = ((w * 3 + 3) / 4) * 4;
    int data_size = row_bytes * h;
    int file_size = 14 + 40 + data_size;
    unsigned char hdr[14] = {0};
    unsigned char dhdr[40] = {0};
    unsigned char *data = (unsigned char *)malloc(data_size);
    if (!data) return -1;
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            const uint8_t *px = buf + ((h - 1 - y) * w + x) * 4;
            unsigned char *dst = data + y * row_bytes + x * 3;
            dst[0] = px[2]; /* B */
            dst[1] = px[1]; /* G */
            dst[2] = px[0]; /* R */
        }
    }
    hdr[0] = 'B'; hdr[1] = 'M';
    hdr[2] = file_size & 0xff; hdr[3] = (file_size >> 8) & 0xff;
    hdr[4] = (file_size >> 16) & 0xff; hdr[5] = (file_size >> 24) & 0xff;
    hdr[6] = 0; hdr[7] = 0; hdr[8] = 0; hdr[9] = 0;
    hdr[10] = 14 + 40;
    dhdr[0] = 40;
    dhdr[4] = w & 0xff; dhdr[5] = (w >> 8) & 0xff;
    dhdr[6] = (w >> 16) & 0xff; dhdr[7] = (w >> 24) & 0xff;
    dhdr[8] = h & 0xff; dhdr[9] = (h >> 8) & 0xff;
    dhdr[10] = (h >> 16) & 0xff; dhdr[11] = (h >> 24) & 0xff;
    dhdr[12] = 1; /* planes */
    dhdr[14] = 24; /* bpp */
    FILE *fp = fopen(path, "wb");
    if (!fp) { free(data); return -1; }
    fwrite(hdr, 1, 14, fp);
    fwrite(dhdr, 1, 40, fp);
    fwrite(data, 1, data_size, fp);
    fclose(fp);
    free(data);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s file.rfm out.bmp [model_idx] [yaw_deg]\n", argv[0]);
        return 2;
    }
    const char *rfm_path = argv[1];
    const char *bmp_path = argv[2];
    uint32_t model_idx = (argc > 3) ? (uint32_t)atoi(argv[3]) : 0;
    float yaw = (argc > 4) ? (float)atof(argv[4]) : 0.0f;

    char err[128];
    rf_model_file *f = rf_model_file_load(rfm_path, err, sizeof(err));
    if (!f) { fprintf(stderr, "LOAD FAIL: %s\n", err); return 1; }

    const int W = 256, H = 192;
    uint8_t *buf = (uint8_t *)calloc(W * H * 4, 1);
    float *zbuf = (float *)malloc(W * H * sizeof(float));
    if (!buf || !zbuf) { fprintf(stderr, "OOM\n"); return 1; }

    rf_camera cam = rf_camera_frame_model(f, model_idx, W, H, NULL, NULL);
    rf_mat4 world;
    rf_mat4_identity(&world);
    if (yaw != 0.0f) {
        rf_mat4 ym;
        rf_mat4_rot_y(&ym, yaw * (float)(3.14159265358979323846 / 180.0));
        rf_mat4_mul(&world, &ym, &world);
    }

    /* Clear background to a mid-gray so the silhouette is visible. */
    for (int i = 0; i < W * H; i++) {
        buf[i * 4 + 0] = 60; buf[i * 4 + 1] = 60; buf[i * 4 + 2] = 60;
        buf[i * 4 + 3] = 255;
    }

    int tris = rf_model_render(f, model_idx, buf, W, H, zbuf, &world, &cam);
    printf("RENDER model=%u tris=%d eye=%g,%g,%g target=%g,%g,%g\n",
           model_idx, tris, cam.eye[0], cam.eye[1], cam.eye[2],
           cam.target[0], cam.target[1], cam.target[2]);

    if (write_bmp(bmp_path, buf, W, H) != 0) {
        fprintf(stderr, "BMP write fail\n");
        rf_model_file_free(f);
        return 1;
    }
    printf("WROTE %s\n", bmp_path);
    rf_model_file_free(f);
    free(buf);
    free(zbuf);
    return 0;
}
"""


def build_harness():
    tmp = tempfile.mkdtemp(prefix="m3d_render_")
    exe = os.path.join(tmp, "m3d_render")
    harness = os.path.join(tmp, "harness.c")
    with open(harness, "w") as fh:
        fh.write(HARNESS_C)
    cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", SRC,
           harness,
           os.path.join(SRC, "model_loader.c"),
           os.path.join(SRC, "model_math.c"),
           os.path.join(SRC, "model_render.c"),
           "-lm", "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    return exe


def main():
    names = sys.argv[1:] or ["board", "RAGNA"]
    os.makedirs(REPORT_DIR, exist_ok=True)
    exe = build_harness()
    rc = 0
    for name in names:
        rfm = os.path.join(RFM_DIR, name + ".rfm")
        if not os.path.exists(rfm):
            print("SKIP %s (no %s)" % (name, rfm))
            rc = 1
            continue
        # Default view + a 90-degree yaw to check winding/mirroring.
        for tag, yaw in (("", 0.0), ("_yaw90", 90.0)):
            bmp = os.path.join(REPORT_DIR, "m3d_render_%s%s.bmp" % (name, tag))
            r = subprocess.run([exe, rfm, bmp, "0", str(yaw)],
                               capture_output=True, text=True)
            sys.stdout.write(r.stdout)
            sys.stderr.write(r.stderr)
            if r.returncode != 0:
                rc = r.returncode
    sys.exit(rc)


if __name__ == "__main__":
    main()
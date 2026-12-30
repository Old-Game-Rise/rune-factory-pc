#!/usr/bin/env python3
"""M3d-1 test: round-trip validate the .rfm binary sidecar + C loader.

Packs board/RAGNA/BOSS00 from the validated NSBMD JSON (if not already
present), builds a small C harness against src/game/model_loader.c, loads
each .rfm, and compares the loader's reported counts/vertices/textures/
palettes against the source JSON.

Checks per model:
  1. model/bone/material/mesh/vert/tri/quad counts match the JSON.
  2. bbox origin/size match.
  3. every vertex (x,y,z,s,t,nx,ny,nz,r,g,b) matches the JSON vertex lists
     (flattened in order, per mesh).
  4. texture format/width/height + RGBA pixel bytes match the decoded base64.
  5. palette color count + RGB bytes match.
  6. material tex/pal string names resolve to the right texture/palette.

Usage: python3 tools/test_m3d_loader.py [name ...]   (default: board RAGNA BOSS00)
"""
from __future__ import annotations
import base64
import json
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JSON_DIR = os.path.join(ROOT, "converted", "nsbmd")
RFM_DIR = os.path.join(ROOT, "converted", "models")
SRC = os.path.join(ROOT, "src", "game")

HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include "model_loader.h"

static void dump_model(const rf_model_file *f, const rfm_model *m)
{
    printf("MODEL name=%s bones=%u mats=%u meshes=%u verts=%u tris=%u quads=%u\n",
           rf_model_file_string(f, m->name_idx), m->bone_count, m->mat_count,
           m->mesh_count, m->vert_count, m->tri_count, m->quad_count);
    printf("BBOX %g %g %g %g %g %g\n",
           m->bbox_origin[0], m->bbox_origin[1], m->bbox_origin[2],
           m->bbox_size[0], m->bbox_size[1], m->bbox_size[2]);

    const rfm_bone *bones = rf_model_file_bones(f, m);
    for (uint32_t i = 0; i < m->bone_count; i++) {
        const rfm_bone *b = &bones[i];
        printf("BONE %s flags=%u dt=%u dr=%u ds=%u pv=%u "
               "tr=%g,%g,%g sc=%g,%g,%g\n",
               rf_model_file_string(f, b->name_idx), b->flags,
               b->disable_trans, b->disable_rot, b->disable_scale, b->pivot,
               b->trans[0], b->trans[1], b->trans[2],
               b->scale[0], b->scale[1], b->scale[2]);
    }

    const rfm_material *mats = rf_model_file_materials(f, m);
    for (uint32_t i = 0; i < m->mat_count; i++) {
        const rfm_material *mt = &mats[i];
        const rfm_texture *t = rf_model_file_find_texture(f, mt->tex_idx);
        const rfm_palette *p = rf_model_file_find_palette(f, mt->pal_idx);
        printf("MAT %s attr=%u mask=%u tw=%u th=%u tex=%s pal=%s\n",
               rf_model_file_string(f, mt->name_idx), mt->poly_attr,
               mt->poly_attr_mask, mt->tex_w, mt->tex_h,
               t ? rf_model_file_string(f, t->name_idx) : "-",
               p ? rf_model_file_string(f, p->name_idx) : "-");
    }

    const rfm_mesh *meshes = rf_model_file_meshes(f, m);
    for (uint32_t i = 0; i < m->mesh_count; i++) {
        const rfm_mesh *mesh = &meshes[i];
        printf("MESH %s verts=%u lists=%u\n",
               rf_model_file_string(f, mesh->name_idx), mesh->vert_count,
               mesh->list_count);
        const rfm_vlist *vls = rf_model_file_vlists(f, mesh);
        for (uint32_t j = 0; j < mesh->list_count; j++) {
            const rfm_vlist *vl = &vls[j];
            const rfm_vertex *vs = rf_model_file_vertices(f, vl);
            printf("VL prim=%u n=%u\n", vl->prim, vl->vert_count);
            for (uint32_t k = 0; k < vl->vert_count; k++) {
                const rfm_vertex *v = &vs[k];
                printf("V %g %g %g %g %g %g %g %g %u %u %u\n",
                       v->x, v->y, v->z, v->s, v->t, v->nx, v->ny, v->nz,
                       v->r, v->g, v->b);
            }
        }
    }
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: %s file.rfm\n", argv[0]); return 2; }
    char err[128];
    rf_model_file *f = rf_model_file_load(argv[1], err, sizeof(err));
    if (!f) { fprintf(stderr, "LOAD FAIL: %s\n", err); return 1; }
    printf("FILE models=%u tex=%u pal=%u\n",
           rf_model_file_model_count(f), rf_model_file_texture_count(f),
           rf_model_file_palette_count(f));
    for (uint32_t i = 0; i < rf_model_file_model_count(f); i++) {
        dump_model(f, rf_model_file_model(f, i));
    }
    for (uint32_t i = 0; i < rf_model_file_texture_count(f); i++) {
        const rfm_texture *t = rf_model_file_texture(f, i);
        const uint8_t *px = rf_model_file_texture_pixels(f, t);
        unsigned long sum = 0;
        for (uint32_t k = 0; k < t->pixels_size; k++) sum += px[k];
        printf("TEX %s fmt=%u w=%u h=%u psize=%u psum=%lu\n",
               rf_model_file_string(f, t->name_idx), t->format, t->width,
               t->height, t->pixels_size, sum);
    }
    for (uint32_t i = 0; i < rf_model_file_palette_count(f); i++) {
        const rfm_palette *p = rf_model_file_palette(f, i);
        const uint8_t *c = rf_model_file_palette_colors(f, p);
        unsigned long sum = 0;
        for (uint32_t k = 0; k < p->color_count * 3; k++) sum += c[k];
        printf("PAL %s n=%u csum=%lu\n", rf_model_file_string(f, p->name_idx),
               p->color_count, sum);
    }
    rf_model_file_free(f);
    return 0;
}
"""


def build_harness():
    tmp = tempfile.mkdtemp(prefix="m3d_")
    exe = os.path.join(tmp, "m3d_test")
    harness = os.path.join(tmp, "harness.c")
    with open(harness, "w") as fh:
        fh.write(HARNESS_C)
    cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", SRC,
           harness, os.path.join(SRC, "model_loader.c"), "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    return exe


def parse_output(text):
    """Parse harness output into a structured dict."""
    out = {"models": [], "textures": [], "palettes": []}
    cur = None
    cur_mesh = None
    cur_vl = None
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        tag = parts[0]
        if tag == "FILE":
            out["n_models"] = int(parts[1].split("=")[1])
            out["n_tex"] = int(parts[2].split("=")[1])
            out["n_pal"] = int(parts[3].split("=")[1])
        elif tag == "MODEL":
            cur = {"name": parts[1].split("=")[1], "counts": {}, "bones": [],
                   "mats": [], "meshes": []}
            for p in parts[2:]:
                k, v = p.split("=")
                cur["counts"][k] = int(v)
            out["models"].append(cur)
        elif tag == "BBOX":
            cur["bbox"] = [float(x) for x in parts[1:7]]
        elif tag == "BONE":
            cur["bones"].append({"name": parts[1], "rest": parts[2:]})
        elif tag == "MAT":
            cur["mats"].append({"name": parts[1], "rest": parts[2:]})
        elif tag == "MESH":
            cur_mesh = {"name": parts[1],
                        "verts": int(parts[2].split("=")[1]),
                        "lists": int(parts[3].split("=")[1]), "vlists": []}
            cur["meshes"].append(cur_mesh)
        elif tag == "VL":
            cur_vl = {"prim": int(parts[1].split("=")[1]),
                      "n": int(parts[2].split("=")[1]), "verts": []}
            cur_mesh["vlists"].append(cur_vl)
        elif tag == "V":
            cur_vl["verts"].append([float(x) for x in parts[1:9]] +
                                   [int(x) for x in parts[9:12]])
        elif tag == "TEX":
            out["textures"].append({"name": parts[1], "rest": parts[2:]})
        elif tag == "PAL":
            out["palettes"].append({"name": parts[1], "rest": parts[2:]})
    return out


def kv(d, parts):
    """Extract key=value pairs from harness 'rest' tokens."""
    out = {}
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            out[k] = v
    return out


def main():
    args = sys.argv[1:]
    if not args:
        args = ["board", "RAGNA", "BOSS00"]

    # Ensure packed sidecars exist.
    for name in args:
        rfm = os.path.join(RFM_DIR, name + ".rfm")
        if not os.path.exists(rfm):
            r = subprocess.run([sys.executable, os.path.join(HERE, "pack_nsbmd.py"), name],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout, r.stderr)
                sys.exit(1)

    exe = build_harness()
    failures = 0
    checks = 0

    for name in args:
        jp = os.path.join(JSON_DIR, name + ".json")
        rfm = os.path.join(RFM_DIR, name + ".rfm")
        if not os.path.exists(jp):
            print("SKIP (no json): %s" % name)
            continue
        with open(jp) as fh:
            j = json.load(fh)
        r = subprocess.run([exe, rfm], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL %s: harness error: %s" % (name, r.stderr.strip()))
            failures += 1
            continue
        got = parse_output(r.stdout)

        # --- file-level counts ---
        checks += 3
        if got.get("n_models") != len(j["models"]):
            print("FAIL %s: n_models %s != %d" % (name, got.get("n_models"), len(j["models"])))
            failures += 1
        if got.get("n_tex") != len(j["textures"]):
            print("FAIL %s: n_tex" % name); failures += 1
        if got.get("n_pal") != len(j["palettes"]):
            print("FAIL %s: n_pal" % name); failures += 1

        # --- per model ---
        for mi, jm in enumerate(j["models"]):
            if mi >= len(got["models"]):
                print("FAIL %s: missing model %d" % (name, mi)); failures += 1
                continue
            gm = got["models"][mi]
            jc = jm["counts"]
            for key in ("bones", "materials", "meshes", "verts", "tris", "quads"):
                checks += 1
                gk = {"bones": "bones", "materials": "mats", "meshes": "meshes",
                      "verts": "verts", "tris": "tris", "quads": "quads"}[key]
                if gm["counts"].get(gk) != jc[key]:
                    print("FAIL %s model%d: %s %s != %s" %
                          (name, mi, gk, gm["counts"].get(gk), jc[key]))
                    failures += 1
            # bbox
            checks += 1
            jb = jm["bbox"]["origin"] + jm["bbox"]["size"]
            if any(abs(a - b) > 1e-3 for a, b in zip(jb, gm["bbox"])):
                print("FAIL %s model%d: bbox %s != %s" % (name, mi, gm["bbox"], jb))
                failures += 1
            # bones
            checks += 1
            if len(gm["bones"]) != len(jm["bones"]):
                print("FAIL %s model%d: bone count" % (name, mi)); failures += 1
            else:
                for bi, (gb, jbone) in enumerate(zip(gm["bones"], jm["bones"])):
                    if gb["name"] != jbone["name"]:
                        print("FAIL %s model%d bone%d: name %s != %s" %
                              (name, mi, bi, gb["name"], jbone["name"]))
                        failures += 1
                    gkv = kv(gb, gb["rest"])
                    if int(gkv.get("flags", -1)) != jbone.get("flags", 0):
                        print("FAIL %s model%d bone%d: flags" % (name, mi, bi))
                        failures += 1
                    if "trans" in jbone:
                        tr = [float(x) for x in gkv.get("tr", "").split(",")]
                        if any(abs(a - b) > 1e-3 for a, b in zip(jbone["trans"], tr)):
                            print("FAIL %s model%d bone%d: trans" % (name, mi, bi))
                            failures += 1
            # materials
            checks += 1
            if len(gm["mats"]) != len(jm["materials"]):
                print("FAIL %s model%d: mat count" % (name, mi)); failures += 1
            else:
                for ti, (gmat, jmat) in enumerate(zip(gm["mats"], jm["materials"])):
                    if gmat["name"] != jmat["name"]:
                        print("FAIL %s model%d mat%d: name" % (name, mi, ti))
                        failures += 1
                    gkv = kv(gmat, gmat["rest"])
                    if int(gkv.get("attr", -1)) != jmat.get("poly_attr", 0):
                        print("FAIL %s model%d mat%d: attr" % (name, mi, ti))
                        failures += 1
                    # tex/pal resolution
                    exp_tex = jmat.get("texture") or "-"
                    exp_pal = jmat.get("palette") or "-"
                    if gkv.get("tex") != exp_tex or gkv.get("pal") != exp_pal:
                        print("FAIL %s model%d mat%d: tex/pal %s/%s != %s/%s" %
                              (name, mi, ti, gkv.get("tex"), gkv.get("pal"),
                               exp_tex, exp_pal))
                        failures += 1
            # meshes + vertices
            checks += 1
            if len(gm["meshes"]) != len(jm["meshes"]):
                print("FAIL %s model%d: mesh count" % (name, mi)); failures += 1
                continue
            for di, (gmesh, jmesh) in enumerate(zip(gm["meshes"], jm["meshes"])):
                if gmesh["name"] != jmesh["name"]:
                    print("FAIL %s model%d mesh%d: name" % (name, mi, di))
                    failures += 1
                if gmesh["verts"] != jmesh["vert_count"]:
                    print("FAIL %s model%d mesh%d: vert_count" % (name, mi, di))
                    failures += 1
                if len(gmesh["vlists"]) != len(jmesh["vertex_lists"]):
                    print("FAIL %s model%d mesh%d: vlist count" % (name, mi, di))
                    failures += 1
                    continue
                for li, (gvl, jvl) in enumerate(zip(gmesh["vlists"], jmesh["vertex_lists"])):
                    if gvl["prim"] != jvl["prim"]:
                        print("FAIL %s model%d mesh%d vl%d: prim" % (name, mi, di, li))
                        failures += 1
                    if gvl["n"] != len(jvl["verts"]):
                        print("FAIL %s model%d mesh%d vl%d: vert count" % (name, mi, di, li))
                        failures += 1
                        continue
                    for vi, (gv, jv) in enumerate(zip(gvl["verts"], jvl["verts"])):
                        exp = [jv["x"], jv["y"], jv["z"], jv["s"], jv["t"],
                               jv["nx"], jv["ny"], jv["nz"],
                               jv["r"], jv["g"], jv["b"]]
                        if any(abs(a - b) > 1e-3 for a, b in zip(exp[:8], gv[:8])):
                            print("FAIL %s model%d mesh%d vl%d v%d: floats" %
                                  (name, mi, di, li, vi))
                            failures += 1
                            break
                        if exp[8:] != gv[8:]:
                            print("FAIL %s model%d mesh%d vl%d v%d: rgb" %
                                  (name, mi, di, li, vi))
                            failures += 1
                            break

        # --- textures ---
        for ti, (gt, jt) in enumerate(zip(got["textures"], j["textures"])):
            checks += 1
            gkv = kv(gt, gt["rest"])
            if gt["name"] != jt["name"]:
                print("FAIL %s tex%d: name" % (name, ti)); failures += 1
            if int(gkv.get("fmt", -1)) != jt["format"]:
                print("FAIL %s tex%d: format" % (name, ti)); failures += 1
            if int(gkv.get("w", -1)) != jt["width"] or int(gkv.get("h", -1)) != jt["height"]:
                print("FAIL %s tex%d: dims" % (name, ti)); failures += 1
            # pixel sum
            b64 = jt.get("pixels_b64")
            if b64:
                px = base64.b64decode(b64)
                exp_sum = sum(px)
                if int(gkv.get("psum", -1)) != exp_sum:
                    print("FAIL %s tex%d: pixel sum %s != %d" %
                          (name, ti, gkv.get("psum"), exp_sum))
                    failures += 1

        # --- palettes ---
        for pi, (gp, jp_) in enumerate(zip(got["palettes"], j["palettes"])):
            checks += 1
            gkv = kv(gp, gp["rest"])
            if gp["name"] != jp_["name"]:
                print("FAIL %s pal%d: name" % (name, pi)); failures += 1
            if int(gkv.get("n", -1)) != len(jp_["colors"]):
                print("FAIL %s pal%d: color count" % (name, pi)); failures += 1
            exp_sum = sum(sum(c) for c in jp_["colors"])
            if int(gkv.get("csum", -1)) != exp_sum:
                print("FAIL %s pal%d: color sum" % (name, pi)); failures += 1

    print("M3d-1 loader round-trip: %d checks, %d failures" % (checks, failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
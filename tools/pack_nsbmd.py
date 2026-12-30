#!/usr/bin/env python3
"""M3d-1: pack converted NSBMD JSON -> compact binary .rfm sidecar.

Reads `converted/nsbmd/<name>.json` (validated by M3b, 804/804) and writes
`converted/models/<name>.rfm` — a fixed-layout little-endian binary consumed
by the C runtime loader (`src/game/model_loader.c`). The runtime never parses
JSON or base64; the packer decodes the base64 texture pixels once.

Decision (M3d-1): binary sidecar over JSON-in-C. cjson is already linked in
rf_pal but unused; a purpose-built binary keeps the game runtime free of a
JSON parser + base64 decoder and is round-trip validated (see
tools/test_m3d_loader.py). Recorded in analysis/reports/nsbmd_runtime.md.

Format "RFM1" (all little-endian, absolute file offsets):

  header (52 B):
    [0x00] char magic[4]   = "RFM1"
    [0x04] u32  version    = 1
    [0x08] u32  n_models
    [0x0C] u32  n_textures
    [0x10] u32  n_palettes
    [0x14] u32  n_strings
    [0x18] u32  models_off      (-> model record array)
    [0x1C] u32  tex_off         (-> texture record array)
    [0x20] u32  pal_off         (-> palette record array)
    [0x24] u32  str_off         (-> string table)
    [0x28] u32  data_off        (-> data blob)
    [0x2C] u32  data_size
    [0x30] u32  header_size     = 52

  string table: n_strings NUL-terminated UTF-8 strings.

  model record (64 B):
    [0x00] u32 name_idx
    [0x04] u32 bone_count
    [0x08] u32 mat_count
    [0x0C] u32 mesh_count
    [0x10] u32 vert_count
    [0x14] u32 tri_count
    [0x18] u32 quad_count
    [0x1C] f32 bbox_origin[3]
    [0x28] f32 bbox_size[3]
    [0x34] u32 bones_off     (absolute, into data blob)
    [0x38] u32 mats_off
    [0x3C] u32 meshes_off

  bone record (76 B):
    [0x00] u32 name_idx
    [0x04] u32 flags          (original NSBMD BoneMatrix flags)
    [0x08] u8  disable_trans
    [0x09] u8  disable_rot
    [0x0A] u8  disable_scale
    [0x0B] u8  pivot
    [0x0C] f32 trans[3]       (zero if disable_trans)
    [0x18] f32 rot[9]         (zero if disable_rot)
    [0x3C] i16 pivot_ab[2]    (zero if not pivot)
    [0x40] f32 scale[3]       (zero if disable_scale)

  material record (36 B):
    [0x00] u32 name_idx
    [0x04] u32 poly_attr
    [0x08] u32 poly_attr_mask
    [0x0C] u32 teximage_params
    [0x10] u32 dif_amb
    [0x14] u32 spe_emi
    [0x18] u16 tex_w
    [0x1A] u16 tex_h
    [0x1C] u32 tex_idx        (string idx, 0xFFFFFFFF = none)
    [0x20] u32 pal_idx        (string idx, 0xFFFFFFFF = none)

  mesh record (16 B):
    [0x00] u32 name_idx
    [0x04] u32 vert_count
    [0x08] u32 list_count
    [0x0C] u32 lists_off      (absolute, into data blob)

  vertex-list record (12 B):
    [0x00] u32 prim           (0=sep tris, 1=sep quads, 2=tri-strip, 3=quad-strip)
    [0x04] u32 vert_count
    [0x08] u32 verts_off      (absolute, into data blob)

  vertex (36 B):
    [0x00] f32 x   [0x04] f32 y   [0x08] f32 z
    [0x0C] f32 s   [0x10] f32 t
    [0x14] f32 nx  [0x18] f32 ny  [0x1C] f32 nz
    [0x20] u8 r    [0x21] u8 g    [0x22] u8 b    [0x23] u8 pad

  texture record (24 B):
    [0x00] u32 name_idx
    [0x04] u32 format
    [0x08] u32 width
    [0x0C] u32 height
    [0x10] u32 pixels_off     (absolute; RGBA8, width*height*4 bytes)
    [0x14] u32 pixels_size

  palette record (12 B):
    [0x00] u32 name_idx
    [0x04] u32 color_count
    [0x08] u32 colors_off     (absolute; RGB888, color_count*3 bytes)

Data blob layout (in order): per-model bones, materials, meshes; then per-mesh
vertex lists + vertices; then texture pixels; then palette colors.

Usage: python3 tools/pack_nsbmd.py [name ...] | --all
       (default: board RAGNA BOSS00)
"""
import base64
import glob
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JSON_DIR = os.path.join(ROOT, "converted", "nsbmd")
OUT_DIR = os.path.join(ROOT, "converted", "models")

RFM_MAGIC = b"RFM1"
RFM_VERSION = 1
HEADER_SIZE = 52
NONE_IDX = 0xFFFFFFFF


class Packer:
    def __init__(self):
        self.strings = []
        self.str_idx = {}
        self.data = bytearray()

    def intern(self, s):
        if s is None:
            return NONE_IDX
        if s not in self.str_idx:
            self.str_idx[s] = len(self.strings)
            self.strings.append(s)
        return self.str_idx[s]

    def build_string_table(self):
        out = bytearray()
        for s in self.strings:
            out += s.encode("utf-8")
            out += b"\x00"
        # Pad to a 4-byte boundary so every following section (and all
        # record/blob offsets derived from it) stays 4-byte aligned.
        while len(out) % 4:
            out += b"\x00"
        return bytes(out)


def pack(json_path, out_path):
    with open(json_path) as fh:
        d = json.load(fh)

    pk = Packer()

    # ---- pass 1: intern every name ----
    pk.intern(d.get("name"))
    for m in d.get("models", []):
        pk.intern(m.get("name"))
        for b in m.get("bones", []):
            pk.intern(b.get("name"))
        for mat in m.get("materials", []):
            pk.intern(mat.get("name"))
            pk.intern(mat.get("texture"))
            pk.intern(mat.get("palette"))
        for mesh in m.get("meshes", []):
            pk.intern(mesh.get("name"))
    for t in d.get("textures", []):
        pk.intern(t.get("name"))
    for p in d.get("palettes", []):
        pk.intern(p.get("name"))

    str_table = pk.build_string_table()

    n_models = len(d.get("models", []))
    n_textures = len(d.get("textures", []))
    n_palettes = len(d.get("palettes", []))
    n_strings = len(pk.strings)

    models_off = HEADER_SIZE + len(str_table)
    tex_off = models_off + n_models * 64
    pal_off = tex_off + n_textures * 24
    str_off = HEADER_SIZE
    data_off = pal_off + n_palettes * 12

    # ---- data blob (single buffer, running cursor; all offsets absolute) ----
    data = bytearray()

    # Phase A: per-model bones, materials, meshes.
    model_recs = []
    mesh_rec_offsets = []  # absolute offset of each mesh record (for patching)
    for m in d.get("models", []):
        bones = m.get("bones", [])
        mats = m.get("materials", [])
        meshes = m.get("meshes", [])

        bones_off = data_off + len(data)
        for b in bones:
            trans = b.get("trans") or [0.0, 0.0, 0.0]
            rot = b.get("rot") or [0.0] * 9
            piv = b.get("pivot_ab") or [0, 0]
            scale = b.get("scale") or [0.0, 0.0, 0.0]
            rec = struct.pack(
                "<IIBBBB" "fff" "fffffffff" "hh" "fff",
                pk.intern(b.get("name")),
                b.get("flags", 0),
                b.get("disable_trans", 0), b.get("disable_rot", 0),
                b.get("disable_scale", 0), b.get("pivot", 0),
                trans[0], trans[1], trans[2],
                rot[0], rot[1], rot[2], rot[3], rot[4], rot[5],
                rot[6], rot[7], rot[8],
                piv[0], piv[1],
                scale[0], scale[1], scale[2],
            )
            assert len(rec) == 76, len(rec)
            data.extend(rec)

        mats_off = data_off + len(data)
        for mat in mats:
            rec = struct.pack(
                "<IIIIII" "HH" "II",
                pk.intern(mat.get("name")),
                mat.get("poly_attr", 0), mat.get("poly_attr_mask", 0),
                mat.get("teximage_params", 0),
                mat.get("dif_amb", 0), mat.get("spe_emi", 0),
                mat.get("tex_w", 0), mat.get("tex_h", 0),
                pk.intern(mat.get("texture")),
                pk.intern(mat.get("palette")),
            )
            assert len(rec) == 36, len(rec)
            data.extend(rec)

        meshes_off = data_off + len(data)
        for mesh in meshes:
            # record the mesh record's position WITHIN data (relative) for
            # later lists_off patching; the stored lists_off value is absolute.
            mesh_rec_offsets.append(len(data))
            rec = struct.pack("<IIII", pk.intern(mesh.get("name")),
                              mesh.get("vert_count", 0),
                              len(mesh.get("vertex_lists", [])), 0)
            assert len(rec) == 16, len(rec)
            data.extend(rec)

        model_recs.append({
            "name_idx": pk.intern(m.get("name")),
            "bone_count": len(bones), "mat_count": len(mats),
            "mesh_count": len(meshes),
            "vert_count": m.get("counts", {}).get("verts", 0),
            "tri_count": m.get("counts", {}).get("tris", 0),
            "quad_count": m.get("counts", {}).get("quads", 0),
            "bbox_origin": m.get("bbox", {}).get("origin", [0, 0, 0]),
            "bbox_size": m.get("bbox", {}).get("size", [0, 0, 0]),
            "bones_off": bones_off, "mats_off": mats_off,
            "meshes_off": meshes_off,
        })

    # Phase B1: emit all vertex-list records contiguously (the loader indexes
    # them as a 12 B array at mesh->lists_off), patching each mesh's lists_off.
    # Vertex data is emitted in B2 (after all records), so each vlist's
    # verts_off is patched there.
    vlist_entries = []  # (relative vrec pos, verts list)
    mesh_idx = 0
    for m in d.get("models", []):
        for mesh in m.get("meshes", []):
            lists_off = data_off + len(data)  # absolute offset of this mesh's vlists
            # patch the mesh record's lists_off field (bytes 12..16, relative pos)
            base = mesh_rec_offsets[mesh_idx]
            data[base + 12:base + 16] = struct.pack("<I", lists_off)
            mesh_idx += 1
            for vl in mesh.get("vertex_lists", []):
                vrec_pos = len(data)
                vrec = struct.pack("<III", vl.get("prim", 0),
                                   len(vl.get("verts", [])), 0)
                assert len(vrec) == 12, len(vrec)
                data.extend(vrec)
                vlist_entries.append((vrec_pos, vl.get("verts", [])))

    # Phase B2: emit vertex data, patching each vlist's verts_off.
    for (vrec_pos, verts) in vlist_entries:
        verts_off = data_off + len(data)
        data[vrec_pos + 8:vrec_pos + 12] = struct.pack("<I", verts_off)
        for v in verts:
            vrec = struct.pack(
                "<ffffffff",
                v.get("x", 0), v.get("y", 0), v.get("z", 0),
                v.get("s", 0), v.get("t", 0),
                v.get("nx", 0), v.get("ny", 0), v.get("nz", 0),
            )
            vrec += bytes([v.get("r", 255), v.get("g", 255),
                           v.get("b", 255), 0])
            assert len(vrec) == 36, len(vrec)
            data.extend(vrec)

    # Phase C: texture pixels.
    tex_recs = []
    for t in d.get("textures", []):
        w, h = t.get("width", 0), t.get("height", 0)
        b64 = t.get("pixels_b64")
        pixels = base64.b64decode(b64) if b64 else bytes(w * h * 4)
        pixels_off = data_off + len(data)
        data.extend(pixels)
        rec = struct.pack("<IIIIII",
                          pk.intern(t.get("name")), t.get("format", 0),
                          w, h, pixels_off, len(pixels))
        assert len(rec) == 24, len(rec)
        tex_recs.append(rec)

    # Phase D: palette colors.
    pal_recs = []
    for p in d.get("palettes", []):
        colors = p.get("colors", [])
        colors_off = data_off + len(data)
        for c in colors:
            data.extend(bytes([c[0], c[1], c[2]]))
        rec = struct.pack("<III", pk.intern(p.get("name")),
                          len(colors), colors_off)
        assert len(rec) == 12, len(rec)
        pal_recs.append(rec)

    # ---- assemble ----
    out = bytearray()
    out += RFM_MAGIC
    out += struct.pack("<I", RFM_VERSION)
    out += struct.pack("<IIII", n_models, n_textures, n_palettes, n_strings)
    out += struct.pack("<IIII", models_off, tex_off, pal_off, str_off)
    out += struct.pack("<II", data_off, len(data))
    out += struct.pack("<I", HEADER_SIZE)
    assert len(out) == HEADER_SIZE, len(out)

    out += str_table
    assert len(out) == models_off, (len(out), models_off)

    for mr in model_recs:
        rec = struct.pack("<IIIIIII",
                          mr["name_idx"], mr["bone_count"], mr["mat_count"],
                          mr["mesh_count"], mr["vert_count"],
                          mr["tri_count"], mr["quad_count"])
        rec += struct.pack("<fff", *mr["bbox_origin"])
        rec += struct.pack("<fff", *mr["bbox_size"])
        rec += struct.pack("<III", mr["bones_off"], mr["mats_off"],
                           mr["meshes_off"])
        assert len(rec) == 64, len(rec)
        out += rec
    assert len(out) == tex_off, (len(out), tex_off)

    for rec in tex_recs:
        out += rec
    assert len(out) == pal_off, (len(out), pal_off)

    for rec in pal_recs:
        out += rec
    assert len(out) == data_off, (len(out), data_off)

    out += data

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(bytes(out))
    return out_path


def main():
    args = sys.argv[1:]
    if not args:
        args = ["board", "RAGNA", "BOSS00"]
    elif args[0] == "--all":
        args = [os.path.basename(p)[:-5]
                for p in sorted(glob.glob(os.path.join(JSON_DIR, "*.json")))]
    for name in args:
        jp = os.path.join(JSON_DIR, name + ".json")
        if not os.path.exists(jp):
            print("SKIP (missing): %s" % jp)
            continue
        try:
            out = pack(jp, os.path.join(OUT_DIR, name + ".rfm"))
            print("  -> %s (%d bytes)" % (out, os.path.getsize(out)))
        except Exception as e:
            print("  ERROR %s: %s" % (name, e))


if __name__ == "__main__":
    main()
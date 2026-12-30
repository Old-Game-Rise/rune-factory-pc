#!/usr/bin/env python3
"""Task M3b: NSBMD (.nsbmd) -> JSON converter.

Parses BMD0/MDL0/Dict/Model/Material/Bone/Mesh, decodes each mesh's GXFIFO
vertex blob (packed geometry commands), parses TEX0 textures + palettes, links
materials to textures/palettes, and writes a JSON model to converted/nsbmd/.

Specs: GBATEK dsfiles3dvideobmd0nsbmdmodeldata.md, dsfiles3dvideo.md (Dict),
dsfiles3dvideobtx0nsbtxtexturedata.md (TEX0), ds3dgeometrycommands.md,
ds3dpolygondefinitionsbyvertices.md, ds3dtextureformats.md.
Validated: vertex counts match Model headers on all 804 NSBMD in FS
(tools/test_gxfifo_decode.py).

Run from repo root:
    python3 tools/convert_nsbmd.py extracted/fs/res/RAGNA.nsbmd
    python3 tools/convert_nsbmd.py            # default sample set
    python3 tools/convert_nsbmd.py --all      # every *.nsbmd in extracted/fs
"""
import struct
import sys
import os
import glob
import json
import base64

# ---------------------------------------------------------------- GXFIFO cmds
# cmd id -> (name, n_params). Param counts per GBATEK ds3diomap.md table.
PARAMS = {
    0x00: ("NOP", 0),
    0x10: ("MTX_MODE", 1), 0x11: ("MTX_PUSH", 0), 0x12: ("MTX_POP", 1),
    0x13: ("MTX_STORE", 1), 0x14: ("MTX_RESTORE", 1), 0x15: ("MTX_IDENTITY", 0),
    0x16: ("MTX_LOAD_4x4", 16), 0x17: ("MTX_LOAD_4x3", 12),
    0x18: ("MTX_MULT_4x4", 16), 0x19: ("MTX_MULT_4x3", 12),
    0x1A: ("MTX_MULT_3x3", 9), 0x1B: ("MTX_SCALE", 3), 0x1C: ("MTX_TRANS", 3),
    0x20: ("COLOR", 1), 0x21: ("NORMAL", 1), 0x22: ("TEXCOORD", 1),
    0x23: ("VTX_16", 2), 0x24: ("VTX_10", 1), 0x25: ("VTX_XY", 1),
    0x26: ("VTX_XZ", 1), 0x27: ("VTX_YZ", 1), 0x28: ("VTX_DIFF", 1),
    0x29: ("POLYGON_ATTR", 1), 0x2A: ("TEXIMAGE_PARAM", 1), 0x2B: ("PLTT_BASE", 1),
    0x30: ("DIF_AMB", 1), 0x31: ("SPE_EMI", 1), 0x32: ("LIGHT_VECTOR", 1),
    0x33: ("LIGHT_COLOR", 1), 0x34: ("SHININESS", 32),
    0x40: ("BEGIN_VTXS", 1), 0x41: ("END_VTXS", 0),
    0x50: ("SWAP_BUFFERS", 1), 0x60: ("VIEWPORT", 1),
}
PRIM_NAMES = ["tri", "quad", "tri_strip", "quad_strip"]


def u8(d, o): return d[o]
def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]
def i16(d, o): return struct.unpack_from("<h", d, o)[0]
def i32(d, o): return struct.unpack_from("<i", d, o)[0]
def s16(v): return v - 0x10000 if v & 0x8000 else v
def s10(v): return v - 0x400 if v & 0x200 else v
def fx12(v): return v / 4096.0


def parse_dict(d, base):
    """Nitro Dict at d[base:]. Returns list of (name, value, data_abs_off)."""
    n = u8(d, base + 1)
    data_off = u16(d, base + 6)
    ent_size = u16(d, base + data_off)
    data_start = base + data_off + 4
    names_start = data_start + n * ent_size
    out = []
    for i in range(n):
        nm = d[names_start + i * 16: names_start + (i + 1) * 16]
        nm = nm.split(b"\x00")[0].decode("ascii", "replace")
        if ent_size == 4:
            val = u32(d, data_start + i * 4)
        elif ent_size == 8:
            val = struct.unpack_from("<Q", d, data_start + i * 8)[0]
        else:
            val = 0
        out.append((nm, val, data_start + i * ent_size))
    return out


def decode_gxfifo(words):
    """Decode GXFIFO word list -> list of vertex lists {prim, verts:[...]}.
    Packed commands: command1 = low byte; count from highest non-zero byte."""
    vertex_lists = []
    cur = None
    vx = vy = vz = 0
    s = t = 0
    nx = ny = nz = 0
    cr = cg = cb = 255
    i = 0
    n = len(words)
    while i < n:
        w = words[i]; i += 1
        nc = 4 if (w & 0xFF000000) else (3 if (w & 0x00FF0000) else 2)
        for k in range(nc):
            cmd = (w >> (8 * k)) & 0xFF
            name, np = PARAMS.get(cmd, (None, 0))
            if name is None:
                raise ValueError("unknown GX cmd 0x%02X" % cmd)
            if i + np > n:
                raise ValueError("truncated params for %s" % name)
            p = words[i:i + np]; i += np
            if cmd == 0x40:
                cur = {"prim": p[0] & 3, "verts": []}
                vertex_lists.append(cur); vx = vy = vz = 0
            elif cmd == 0x41:
                cur = None
            elif cmd == 0x22:
                s = s16(p[0] & 0xFFFF); t = s16(p[0] >> 16)
            elif cmd == 0x21:
                nx = s10(p[0] & 0x3FF); ny = s10((p[0] >> 10) & 0x3FF)
                nz = s10((p[0] >> 20) & 0x3FF)
            elif cmd == 0x20:
                cr = p[0] & 0x1F; cg = (p[0] >> 5) & 0x1F; cb = (p[0] >> 10) & 0x1F
            elif cmd == 0x23:
                vx = s16(p[0] & 0xFFFF); vy = s16(p[0] >> 16); vz = s16(p[1] & 0xFFFF)
            elif cmd == 0x24:
                vx = s10(p[0] & 0x3FF); vy = s10((p[0] >> 10) & 0x3FF)
                vz = s10((p[0] >> 20) & 0x3FF)
            elif cmd == 0x25:
                vx = s16(p[0] & 0xFFFF); vy = s16(p[0] >> 16)
            elif cmd == 0x26:
                vx = s16(p[0] & 0xFFFF); vz = s16(p[0] >> 16)
            elif cmd == 0x27:
                vy = s16(p[0] & 0xFFFF); vz = s16(p[0] >> 16)
            elif cmd == 0x28:
                vx += s10(p[0] & 0x3FF) * 8
                vy += s10((p[0] >> 10) & 0x3FF) * 8
                vz += s10((p[0] >> 20) & 0x3FF) * 8
            if cur is not None and cmd in (0x23, 0x24, 0x25, 0x26, 0x27, 0x28):
                cur["verts"].append({
                    "x": vx / 4096.0, "y": vy / 4096.0, "z": vz / 4096.0,
                    "s": s / 16.0, "t": t / 16.0,
                    "nx": nx / 512.0, "ny": ny / 512.0, "nz": nz / 512.0,
                    "r": cr, "g": cg, "b": cb,
                })
    return vertex_lists


def parse_material(d, o):
    return {
        "size": u16(d, o + 2),
        "dif_amb": u32(d, o + 4), "spe_emi": u32(d, o + 8),
        "poly_attr": u32(d, o + 0xC), "poly_attr_mask": u32(d, o + 0x10),
        "teximage_params": u32(d, o + 0x14),
        "tex_w": u16(d, o + 0x20), "tex_h": u16(d, o + 0x22),
    }


def parse_bone(d, o):
    flags = u16(d, o)
    b = {"flags": flags,
         "disable_trans": flags & 1, "disable_rot": (flags >> 1) & 1,
         "disable_scale": (flags >> 2) & 1, "pivot": (flags >> 3) & 1}
    p = o + 2
    p += 2  # rot m0 alignment
    if not (flags & 1):
        b["trans"] = [fx12(i32(d, p)), fx12(i32(d, p + 4)), fx12(i32(d, p + 8))]
        p += 12
    if not (flags & 8) and not (flags & 2):
        b["rot"] = [fx12(i16(d, p + 2 * i)) for i in range(9)]; p += 18
    elif (flags & 8) and not (flags & 2):
        b["pivot_ab"] = [i16(d, p), i16(d, p + 2)]; p += 4
    if not (flags & 4):
        b["scale"] = [fx12(i32(d, p)), fx12(i32(d, p + 4)), fx12(i32(d, p + 8))]
        p += 12
    return b


def bgr555_to_rgb(c):
    r = (c >> 10) & 31; g = (c >> 5) & 31; b = c & 31
    return [r * 255 // 31, g * 255 // 31, b * 255 // 31]


def decode_texture_pixels(d, data_off, fmt, w, h, palette):
    """Decode texel data to RGBA8 bytes. palette = list of [r,g,b]."""
    n = w * h
    out = bytearray(n * 4)
    if fmt == 4:  # 256-color 8bpp
        for i in range(n):
            idx = d[data_off + i] if data_off + i < len(d) else 0
            c = palette[idx] if idx < len(palette) else [0, 0, 0]
            out[i*4:i*4+4] = bytes([c[0], c[1], c[2], 255])
    elif fmt == 3:  # 16-color 4bpp, LSB first
        for i in range(n):
            byte = d[data_off + i // 2] if data_off + i // 2 < len(d) else 0
            idx = (byte >> (4 * (i & 1))) & 0xF
            c = palette[idx] if idx < len(palette) else [0, 0, 0]
            out[i*4:i*4+4] = bytes([c[0], c[1], c[2], 255])
    elif fmt == 2:  # 4-color 2bpp, LSB first
        for i in range(n):
            byte = d[data_off + i // 4] if data_off + i // 4 < len(d) else 0
            idx = (byte >> (2 * (i & 3))) & 3
            c = palette[idx] if idx < len(palette) else [0, 0, 0]
            out[i*4:i*4+4] = bytes([c[0], c[1], c[2], 255])
    elif fmt == 6:  # A5I3: bits0-2 idx, bits3-7 alpha
        for i in range(n):
            byte = d[data_off + i] if data_off + i < len(d) else 0
            idx = byte & 7; a = (byte >> 3) & 31
            c = palette[idx] if idx < len(palette) else [0, 0, 0]
            out[i*4:i*4+4] = bytes([c[0], c[1], c[2], a * 8])
    elif fmt == 1:  # A3I5: bits0-4 idx, bits5-7 alpha
        for i in range(n):
            byte = d[data_off + i] if data_off + i < len(d) else 0
            idx = byte & 0x1F; a = (byte >> 5) & 7
            c = palette[idx] if idx < len(palette) else [0, 0, 0]
            out[i*4:i*4+4] = bytes([c[0], c[1], c[2], a * 36])
    elif fmt == 7:  # direct 16bpp RGB555 + alpha
        for i in range(n):
            o2 = data_off + i * 2
            c = struct.unpack_from("<H", d, o2)[0] if o2 + 2 <= len(d) else 0
            r = (c >> 10) & 31; g = (c >> 5) & 31; b = c & 31
            a = 31 if (c & 0x8000) else 0
            out[i*4:i*4+4] = bytes([r*255//31, g*255//31, b*255//31, a*255//31])
    else:  # fmt 0 or 5 (compressed): leave raw
        return None
    return bytes(out)


def parse_tex0(d, tex0_off, file_len):
    """Parse TEX0 chunk -> (textures, palettes). textures/palettes are dicts."""
    texdata_off = tex0_off + u32(d, tex0_off + 0x14)
    paldata_off = tex0_off + u32(d, tex0_off + 0x38)
    # Texture dict (8-byte entries)
    textures = {}
    td = tex0_off + u16(d, tex0_off + 0xE)
    for nm, val, doff in parse_dict(d, td):
        texparam = u32(d, doff)
        wh = u32(d, doff + 4)
        w = wh & 0x7FF; h = (wh >> 11) & 0x7FF
        fmt = (texparam >> 26) & 7
        dataoff = (texparam & 0xFFFF) * 8
        textures[nm] = {"format": fmt, "width": w, "height": h,
                        "data_abs": texdata_off + dataoff, "pixels_b64": None}
    # Palette dict (4-byte entries)
    palettes = {}
    pd = tex0_off + u32(d, tex0_off + 0x34)
    for nm, val, doff in parse_dict(d, pd):
        pltt = u16(d, doff)
        palettes[nm] = {"pltt": pltt, "data_abs": paldata_off + pltt * 8,
                        "colors": None}
    # Decode palette colors (BGR555), up to 256, bounded by file length
    for nm, p in palettes.items():
        cols = []
        o = p["data_abs"]
        while len(cols) < 256 and o + 2 <= file_len:
            cols.append(bgr555_to_rgb(u16(d, o))); o += 2
        p["colors"] = cols
    # Decode texture pixels using the (single) palette if format needs one
    for nm, t in textures.items():
        if t["format"] in (1, 2, 3, 4, 6):
            # use first palette (RAGNA-style 1:1); refine via pairing in M3d
            pal = next(iter(palettes.values()))["colors"] if palettes else []
            px = decode_texture_pixels(d, t["data_abs"], t["format"],
                                       t["width"], t["height"], pal)
            if px is not None:
                t["pixels_b64"] = base64.b64encode(px).decode("ascii")
    return textures, palettes


def parse_nsbmd(path):
    d = open(path, "rb").read()
    flen = len(d)
    assert d[0:4] == b"BMD0", "not NSBMD"
    filesize = u32(d, 8)
    nchunks = u16(d, 0xE)
    mdl0_off = u32(d, 0x10)
    tex0_off = u32(d, 0x14) if nchunks >= 2 else None

    result = {"name": os.path.basename(path)[:-6], "filesize": filesize,
              "version": u16(d, 6), "models": [], "textures": [], "palettes": []}

    # TEX0
    if tex0_off is not None and d[tex0_off:tex0_off+4] == b"TEX0":
        textures, palettes = parse_tex0(d, tex0_off, flen)
        # assign texture/palette names into lists (link by name later)
        result["_tex"] = textures
        result["_pal"] = palettes

    # Models
    for nm, val, doff in parse_dict(d, mdl0_off + 8):
        mo = mdl0_off + val
        m_size = u32(d, mo)
        rc_off = u32(d, mo + 4)
        matinfo_off = u32(d, mo + 8)
        meshdict_off = u32(d, mo + 0xC)
        invbind_off = u32(d, mo + 0x10)
        n_bones = u8(d, mo + 0x17)
        n_mats = u8(d, mo + 0x18)
        n_meshes = u8(d, mo + 0x19)
        n_verts = u16(d, mo + 0x24)
        n_polys = u16(d, mo + 0x26)
        n_tris = u16(d, mo + 0x28)
        n_quads = u16(d, mo + 0x2A)
        bbox_o = [i16(d, mo + 0x2C + 2*i) for i in range(3)]
        bbox_s = [u16(d, mo + 0x32 + 2*i) for i in range(3)]

        model = {"name": nm, "offset": mo, "size": m_size,
                 "counts": {"bones": n_bones, "materials": n_mats,
                            "meshes": n_meshes, "verts": n_verts,
                            "polys": n_polys, "tris": n_tris, "quads": n_quads},
                 "bbox": {"origin": [fx12(v) for v in bbox_o],
                          "size": [fx12(v) for v in bbox_s]}}

        # Bones
        bones = []
        for bnm, bval, _ in parse_dict(d, mo + 0x40):
            b = parse_bone(d, mo + 0x40 + bval)
            b["name"] = bnm
            bones.append(b)
        model["bones"] = bones

        # Material info
        mi = mo + matinfo_off
        tex_pair_off = u16(d, mi)
        pal_pair_off = u16(d, mi + 2)
        materials = []
        for mnm, mval, _ in parse_dict(d, mi + 4):
            mat = parse_material(d, mi + mval)
            mat["name"] = mnm
            materials.append(mat)
        # pairings: texture name -> list of material indices
        tex_of_mat = {}
        pal_of_mat = {}
        if tex_pair_off:
            for tnm, tval, _ in parse_dict(d, mi + tex_pair_off):
                lst_off = tval & 0xFFFF
                cnt = (tval >> 16) & 0xFF
                for j in range(cnt):
                    midx = u8(d, mi + lst_off + j)
                    tex_of_mat[midx] = tnm
        if pal_pair_off:
            for pnm, pval, _ in parse_dict(d, mi + pal_pair_off):
                lst_off = pval & 0xFFFF
                cnt = (pval >> 16) & 0xFF
                for j in range(cnt):
                    midx = u8(d, mi + lst_off + j)
                    pal_of_mat[midx] = pnm
        for i, mat in enumerate(materials):
            mat["texture"] = tex_of_mat.get(i)
            mat["palette"] = pal_of_mat.get(i)
        model["materials"] = materials

        # Meshes (decode GXFIFO)
        meshes = []
        decoded_verts = 0
        derived_tris = 0
        derived_quads = 0
        for meshnm, mval, _ in parse_dict(d, mo + meshdict_off):
            mesh_o = mo + meshdict_off + mval
            gxf_off = u32(d, mesh_o + 8)
            gxf_size = u32(d, mesh_o + 0xC)
            gxf = mesh_o + gxf_off
            nwords = gxf_size // 4
            words = struct.unpack_from("<%dI" % nwords, d, gxf)
            vlists = decode_gxfifo(words)
            nv = sum(len(v["verts"]) for v in vlists)
            decoded_verts += nv
            for v in vlists:
                nvv = len(v["verts"])
                if v["prim"] == 0:
                    derived_tris += nvv // 3
                elif v["prim"] == 1:
                    derived_quads += nvv // 4
                elif v["prim"] == 2:
                    derived_tris += max(0, nvv - 2)
                elif v["prim"] == 3:
                    derived_quads += max(0, (nvv - 2) // 2)
            meshes.append({"name": meshnm, "gxfifo_off": gxf_off,
                           "gxfifo_size": gxf_size, "vert_count": nv,
                           "vertex_lists": vlists})
        model["meshes"] = meshes
        model["derived"] = {"verts": decoded_verts, "tris": derived_tris,
                            "quads": derived_quads}
        result["models"].append(model)

    # Flatten textures/palettes into lists with names
    if "_tex" in result:
        for tnm, t in result["_tex"].items():
            result["textures"].append({"name": tnm, "format": t["format"],
                                       "width": t["width"], "height": t["height"],
                                       "pixels_b64": t["pixels_b64"]})
        for pnm, p in result["_pal"].items():
            result["palettes"].append({"name": pnm, "colors": p["colors"]})
        del result["_tex"]; del result["_pal"]
    return result


def convert(path, outdir="converted/nsbmd"):
    res = parse_nsbmd(path)
    os.makedirs(outdir, exist_ok=True)
    outpath = os.path.join(outdir, res["name"] + ".json")
    with open(outpath, "w") as fh:
        json.dump(res, fh)
    # validation summary
    for m in res["models"]:
        c = m["counts"]; dv = m["derived"]
        vstat = "OK" if dv["verts"] == c["verts"] else "MISMATCH"
        print("  %-16s verts %d/%d [%s]  polys %d (tri %d+%d, quad %d+%d)  "
              "bones %d mats %d meshes %d  tex %d pal %d"
              % (res["name"], dv["verts"], c["verts"], vstat,
                 c["polys"], c["tris"], dv["tris"], c["quads"], dv["quads"],
                 c["bones"], c["materials"], c["meshes"],
                 len(res["textures"]), len(res["palettes"])))
    return outpath


def main():
    args = sys.argv[1:]
    if not args:
        args = ["extracted/fs/res/RAGNA.nsbmd", "extracted/fs/res/board.nsbmd",
                "extracted/fs/res/BOSS00.nsbmd"]
    elif args[0] == "--all":
        args = sorted(glob.glob("extracted/fs/**/*.nsbmd", recursive=True))
    for p in args:
        if not os.path.exists(p):
            print("SKIP (missing): %s" % p); continue
        try:
            out = convert(p)
            print("  -> %s" % out)
        except Exception as e:
            print("  ERROR %s: %s" % (p, e))


if __name__ == "__main__":
    main()

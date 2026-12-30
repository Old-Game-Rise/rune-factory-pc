#!/usr/bin/env python3
"""Task M3a: probe/parse NSBMD (.nsbmd) 3D model files per GBATEK.

Parses BMD0 header -> MDL0 chunk -> Model Dict -> Model structs (counts,
bbox), Material info (pairing dicts + Materials Dict + Materials), Bone
Matrices Dict + entries, Mesh Dict + entries (GXFIFO offset/size + command
histogram), InvBindMatrices.

Spec: docs/reference/raw/gbatek/dsfiles3dvideobmd0nsbmdmodeldata.md
J5 prior findings: analysis/reports/asset_converters.md (board.nsbmd).

Run from repo root:
    python3 tools/probe_nsbmd.py extracted/fs/res/board.nsbmd
    python3 tools/probe_nsbmd.py            # default: board + RAGNA
"""
import struct
import sys
import collections
import os

DEFAULT_FILES = [
    "extracted/fs/res/board.nsbmd",
    "extracted/fs/res/RAGNA.nsbmd",
]

# GBATEK geometry-command IDs seen inside VertexMesh GXFIFO blobs
GXFIFO_CMDS = {
    0x00: "NOP", 0x14: "MTX_RESTORE", 0x1B: "MTX_SCALE",
    0x40: "BEGIN_VTXS", 0x41: "END_VTXS",
    0x20: "COLOR", 0x21: "NORMAL", 0x22: "TEXCOORD",
    0x23: "VTX_16", 0x24: "VTX_10", 0x25: "VTX_XY", 0x26: "VTX_XZ",
    0x27: "VTX_YZ", 0x28: "VTX_DIFF",
}


def u8(d, o):
    return d[o]


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def i16(d, o):
    return struct.unpack_from("<h", d, o)[0]


def i32(d, o):
    return struct.unpack_from("<i", d, o)[0]


def fx12(v):
    """1.3.12 / 1.19.12 fixed point -> float (v is signed int)."""
    return v / 4096.0


def parse_dict(d, base, label, indent=""):
    """Parse a Nitro Dict (Patricia tree + data + names) at d[base:].

    Returns (entries, raw) where entries = list of (name, data_offset_abs).
    Dict layout (GBATEK dsfiles3dvideo.md):
      +0x00 dummy u8, +0x01 N u8, +0x02 size u16, +0x04 tree_off u16 (8),
      +0x06 data_off u16 (0x0C + X*4), tree at +0x08 (root 4B + X*4B),
      then u16 entry_size, u16 data_info_size, N*entry_size data, N*16 names.
    """
    dummy = u8(d, base)
    n = u8(d, base + 1)
    size = u16(d, base + 2)
    tree_off = u16(d, base + 4)
    data_off = u16(d, base + 6)
    # Patricia tree: root entry (4B) at tree_off, then X entries (4B each).
    # X is not stored directly; derive from data_off: data_off = 0x0C + X*4.
    x = (data_off - 0x0C) // 4
    ent_size = u16(d, base + data_off)
    info_size = u16(d, base + data_off + 2)
    data_start = base + data_off + 4
    names_start = data_start + n * ent_size

    entries = []
    for i in range(n):
        name = d[names_start + i * 16: names_start + (i + 1) * 16]
        name = name.split(b"\x00")[0].decode("ascii", errors="replace")
        if ent_size == 4:
            val = u32(d, data_start + i * 4)
        elif ent_size == 8:
            val = struct.unpack_from("<Q", d, data_start + i * 8)[0]
        else:
            val = None
        entries.append((name, val, data_start + i * ent_size))
    return {
        "label": label, "base": base, "n": n, "size": size,
        "tree_off": tree_off, "data_off": data_off, "x_tree": x,
        "ent_size": ent_size, "info_size": info_size,
        "entries": entries,
    }


def parse_bone_matrix(d, o, idx):
    """BoneMatrix per GBATEK: flags u16, then rot m0 (u16 for alignment),
    translation XYZ (3xi32 if flags.bit0==0), rotation 3x3 (9xi16 if
    flags.bit3==0 and bit1==0) or pivot A/B, scale XYZ (3xi32 if bit2==0)."""
    flags = u16(d, o)
    dis_t = flags & 1
    dis_r = (flags >> 1) & 1
    dis_s = (flags >> 2) & 1
    piv = (flags >> 3) & 1
    out = {"idx": idx, "off": o, "flags": flags,
           "disable_trans": dis_t, "disable_rot": dis_r,
           "disable_scale": dis_s, "pivot_form": piv}
    p = o + 2
    m0 = i16(d, p); p += 2
    out["rot_m0"] = fx12(m0)
    if not dis_t:
        out["trans"] = [fx12(i32(d, p)), fx12(i32(d, p + 4)), fx12(i32(d, p + 8))]
        p += 12
    else:
        out["trans"] = None
    if not piv and not dis_r:
        rot = [i16(d, p + 2 * i) for i in range(9)]
        out["rot"] = [fx12(v) for v in rot]
        p += 18
    elif piv and not dis_r:
        out["pivot_ab"] = [i16(d, p), i16(d, p + 2)]
        p += 4
    else:
        out["rot"] = None
    if not dis_s:
        out["scale"] = [fx12(i32(d, p)), fx12(i32(d, p + 4)), fx12(i32(d, p + 8))]
        p += 12
    else:
        out["scale"] = None
    out["end"] = p
    return out


def parse_material(d, o, idx):
    """Material per GBATEK: dummy u16, size u16, dif_amb, spe_emi,
    poly_attr, poly_attr_mask, teximage_params, unk x2, tex w/h, unk x2."""
    dummy = u16(d, o)
    size = u16(d, o + 2)
    mat = {
        "idx": idx, "off": o, "dummy": dummy, "size": size,
        "dif_amb": "0x%08X" % u32(d, o + 4),
        "spe_emi": "0x%08X" % u32(d, o + 8),
        "poly_attr": "0x%08X" % u32(d, o + 0xC),
        "poly_attr_mask": "0x%08X" % u32(d, o + 0x10),
        "teximage_params": "0x%08X" % u32(d, o + 0x14),
        "unk18": "0x%08X" % u32(d, o + 0x18),
        "unk1C": "0x%08X" % u32(d, o + 0x1C),
        "tex_w": u16(d, o + 0x20),
        "tex_h": u16(d, o + 0x22),
        "unk24": "0x%08X" % u32(d, o + 0x24),
        "unk28": "0x%08X" % u32(d, o + 0x28),
    }
    mat["end"] = o + size
    return mat


def gxfifo_histogram(d, o, size):
    """Scan a GXFIFO blob for known geometry command IDs (byte-aligned scan;
    parameters may contain false positives — histogram only)."""
    hist = collections.Counter()
    end = min(o + size, len(d))
    i = o
    while i < end:
        b = d[i]
        if b in GXFIFO_CMDS:
            hist[GXFIFO_CMDS[b]] += 1
        i += 1
    return hist


def parse_nsbmd(path):
    with open(path, "rb") as fh:
        d = fh.read()
    print("=" * 72)
    print("NSBMD probe: %s (%d bytes)" % (path, len(d)))
    print("=" * 72)

    # --- BMD0 header ---
    magic = d[0:4]
    byte_order = u16(d, 4)
    version = u16(d, 6)
    filesize = u32(d, 8)
    hdr_size = u16(d, 0xC)
    num_chunks = u16(d, 0xE)
    mdl0_off = u32(d, 0x10)
    tex0_off = u32(d, 0x14) if num_chunks >= 2 else None
    print("BMD0: magic=%r byte_order=0x%04X version=%d filesize=%d "
          "hdr_size=0x%X chunks=%d" % (magic, byte_order, version,
                                       filesize, hdr_size, num_chunks))
    print("  MDL0 @ 0x%X" % mdl0_off)
    if tex0_off is not None:
        print("  TEX0 @ 0x%X" % tex0_off)
    assert magic == b"BMD0", "not an NSBMD file"
    assert filesize == len(d), "filesize field %d != actual %d" % (filesize, len(d))

    # --- MDL0 chunk ---
    mdl0_id = d[mdl0_off:mdl0_off + 4]
    mdl0_size = u32(d, mdl0_off + 4)
    print("MDL0: id=%r size=0x%X" % (mdl0_id, mdl0_size))
    assert mdl0_id == b"MDL0"

    # --- Model Dict at MDL0+8 ---
    md = parse_dict(d, mdl0_off + 8, "ModelDict")
    print("ModelDict: N=%d size=0x%X tree_off=0x%X data_off=0x%X "
          "X_tree=%d ent_size=%d info_size=%d"
          % (md["n"], md["size"], md["tree_off"], md["data_off"],
             md["x_tree"], md["ent_size"], md["info_size"]))
    for name, val, doff in md["entries"]:
        print("  model %-16r data_off=0x%X -> Model @ 0x%X"
              % (name, val, mdl0_off + val))

    # --- Each Model ---
    for name, model_rel, _ in md["entries"]:
        mo = mdl0_off + model_rel
        m_size = u32(d, mo)
        rc_off = u32(d, mo + 4)
        matinfo_off = u32(d, mo + 8)
        meshdict_off = u32(d, mo + 0xC)
        invbind_off = u32(d, mo + 0x10)
        unk14 = u8(d, mo + 0x14)
        unk15 = u8(d, mo + 0x15)
        unk16 = u8(d, mo + 0x16)
        n_bones = u8(d, mo + 0x17)
        n_mats = u8(d, mo + 0x18)
        n_meshes = u8(d, mo + 0x19)
        unk1A = u16(d, mo + 0x1A)
        scale_up = u32(d, mo + 0x1C)
        scale_down = u32(d, mo + 0x20)
        n_verts = u16(d, mo + 0x24)
        n_polys = u16(d, mo + 0x26)
        n_tris = u16(d, mo + 0x28)
        n_quads = u16(d, mo + 0x2A)
        bbox = [u16(d, mo + 0x2C + 2 * i) for i in range(6)]
        print("Model %r @ 0x%X:" % (name, mo))
        print("  size=0x%X rc=0x%X matinfo=0x%X meshdict=0x%X invbind=0x%X"
              % (m_size, rc_off, matinfo_off, meshdict_off, invbind_off))
        print("  unk14=0x%02X unk15=0x%02X unk16=0x%02X" % (unk14, unk15, unk16))
        print("  bones=%d mats=%d meshes=%d unk1A=0x%04X" % (n_bones, n_mats, n_meshes, unk1A))
        print("  scale_up=0x%08X scale_down=0x%08X" % (scale_up, scale_down))
        print("  verts=%d polys=%d (tris=%d quads=%d)" % (n_verts, n_polys, n_tris, n_quads))
        bbox_origin = [i16(d, mo + 0x2C + 2 * i) for i in range(3)]
        bbox_size = [u16(d, mo + 0x32 + 2 * i) for i in range(3)]
        raw = ["0x%04X" % (v & 0xFFFF) for v in bbox_origin + bbox_size]
        print("  bbox raw=%s -> origin [%.3f %.3f %.3f] size [%.3f %.3f %.3f]"
              % (raw,
                 fx12(bbox_origin[0]), fx12(bbox_origin[1]), fx12(bbox_origin[2]),
                 fx12(bbox_size[0]), fx12(bbox_size[1]), fx12(bbox_size[2])))

        # --- Material info at model+8 ---
        # Layout (J5 + verified): {u16 tex_pair_off, u16 pal_pair_off}
        # (both relative to mi), then Materials Dict starts at mi+4.
        # Materials Dict data offsets are relative to mi (model+8), NOT the
        # Dict base (GBATEK errata + J5 finding).
        mi = mo + matinfo_off
        tex_pair_off = u16(d, mi)
        pal_pair_off = u16(d, mi + 2)
        print("  MaterialInfo @ 0x%X: tex_pair=0x%X pal_pair=0x%X "
              "(Materials Dict @ mi+4)" % (mi, tex_pair_off, pal_pair_off))
        # Materials Dict at mi+4; entry offsets relative to mi.
        matd = parse_dict(d, mi + 4, "MaterialsDict")
        print("  MaterialsDict: N=%d ent_size=%d" % (matd["n"], matd["ent_size"]))
        for mname, mval, _ in matd["entries"]:
            mat = parse_material(d, mi + mval, 0)
            print("    material %-20r @ 0x%X size=0x%X dif_amb=%s "
                  "poly_attr=%s mask=%s tex=%dx%d"
                  % (mname, mi + mval, mat["size"], mat["dif_amb"],
                     mat["poly_attr"], mat["poly_attr_mask"],
                     mat["tex_w"], mat["tex_h"]))
        # Pairing dicts (texture/palette) at model+8.
        # Each pairing Dict entry is 4 bytes: {u16 offset, u8 count, u8 dummy}
        # where offset is relative to mi (model+8) and points to a list of
        # `count` 8-bit material indices (GBATEK + verified on board.nsbmd).
        if tex_pair_off:
            tp = parse_dict(d, mi + tex_pair_off, "TexPairDict")
            print("  TexPairDict: N=%d ent_size=%d" % (tp["n"], tp["ent_size"]))
            for tname, tval, _ in tp["entries"]:
                # tval = u32 {u16 list_off (rel. to mi), u8 count, u8 dummy}
                lst_off = tval & 0xFFFF
                cnt = (tval >> 16) & 0xFF
                lst = [u8(d, mi + lst_off + i) for i in range(cnt)]
                print("    tex-pair %-16r -> materials %s (list @ mi+0x%X)"
                      % (tname, lst, lst_off))
        if pal_pair_off:
            pp = parse_dict(d, mi + pal_pair_off, "PalPairDict")
            print("  PalPairDict: N=%d ent_size=%d" % (pp["n"], pp["ent_size"]))
            for pname, pval, _ in pp["entries"]:
                lst_off = pval & 0xFFFF
                cnt = (pval >> 16) & 0xFF
                lst = [u8(d, mi + lst_off + i) for i in range(cnt)]
                print("    pal-pair %-16r -> materials %s (list @ mi+0x%X)"
                      % (pname, lst, lst_off))

        # --- Bone Matrices Dict at model+0x40 ---
        bd = parse_dict(d, mo + 0x40, "BoneMatricesDict")
        print("  BoneMatricesDict: N=%d ent_size=%d" % (bd["n"], bd["ent_size"]))
        for bname, bval, _ in bd["entries"]:
            bm = parse_bone_matrix(d, mo + 0x40 + bval, 0)
            print("    bone %-16r @ 0x%X flags=0x%04X trans=%s scale=%s"
                  % (bname, mo + 0x40 + bval, bm["flags"],
                     bm["trans"], bm["scale"]))

        # --- Mesh Dict at model+0xC ---
        meshd = parse_dict(d, mo + meshdict_off, "MeshDict")
        print("  MeshDict: N=%d ent_size=%d" % (meshd["n"], meshd["ent_size"]))
        for mname, mval, _ in meshd["entries"]:
            mesh_o = mo + meshdict_off + mval
            dummy = u16(d, mesh_o)
            unk = u16(d, mesh_o + 2)
            unk4 = u32(d, mesh_o + 4)
            gxfifo_off = u32(d, mesh_o + 8)
            gxfifo_size = u32(d, mesh_o + 0xC)
            print("    mesh %-16r @ 0x%X dummy=0x%04X unk=0x%04X unk4=0x%08X"
                  % (mname, mesh_o, dummy, unk, unk4))
            print("      GXFIFO off=0x%X size=0x%X" % (gxfifo_off, gxfifo_size))
            hist = gxfifo_histogram(d, mesh_o + gxfifo_off, gxfifo_size)
            print("      GXFIFO cmds: %s" % dict(hist))

        # --- InvBindMatrices at model+0x10 ---
        # Only present if invbind_off < model size (offset==size => absent).
        if invbind_off and invbind_off < m_size:
            ib = mo + invbind_off
            print("  InvBindMatrices @ 0x%X (each 0x54 B, %d expected)" % (ib, n_bones))
            for i in range(min(n_bones, 4)):
                e = ib + i * 0x54
                pos = [fx12(u32(d, e + 4 * j)) for j in range(12)]
                print("    invbind[%d] pos-row0=%s" % (i, ["%.3f" % v for v in pos[:4]]))
        else:
            print("  InvBindMatrices: absent (off=0x%X >= size=0x%X)" % (invbind_off, m_size))
    print()


def main():
    files = sys.argv[1:] or DEFAULT_FILES
    for p in files:
        if not os.path.exists(p):
            print("SKIP (missing): %s" % p)
            continue
        parse_nsbmd(p)


if __name__ == "__main__":
    main()

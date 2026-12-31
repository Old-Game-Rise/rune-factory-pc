#!/usr/bin/env python3
"""Dump the NSBMD RenderCommandList (M3e skinning investigation).

Parses BMD0 -> MDL0 -> ModelDict -> Model, then decodes the RenderCommandList
(cmd bytes + params, terminated by 01h) per GBATEK
`dsfiles3dvideobmd0nsbmdmodeldata.md` (RenderCommandList section).

Commands (GBATEK):
  00h/40h/80h Nop | 01h End
  02h (2p) Node ID, Visibility
  03h (1p) Load Matrix from Stack (StackIndex)
  04h/24h/44h (1p) Bind Material (MaterialIndex)
  05h (1p) Draw VertexMesh (VertexMeshIndex)
  06h (3p) Multiply Matrix by BoneMatrix (bone_idx, parent_idx, unknown)
  26h (4p) ... and Store Matrix to Stack (+stack_idx)
  46h (4p) ... and Load Matrix from Stack (+stack_idx)
  66h (5p) ... and Load/Store from/to Stack (+stack_idx, +stack_idx2)
  07h (1p) Unknown | 08h (1p) Unknown
  09h (var) Calculate Skinning Equation (store_idx, num_terms, then
            num_terms * (stack_idx, invbind_idx, weight))
  0Bh Scale Up (Model[01Ch]) | 2Bh Scale Down (Model[020h])
  0Ch (2p) Unknown | 0Dh (2p) Unknown

Usage: python3 tools/dump_rendercmd.py <model.nsbmd> [--all]
"""
import struct
import sys


def u8(d, o):
    return d[o]


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def parse_dict(d, base):
    """Parse a Nitro Dict (Patricia tree) at base; return list of (name, value, data_off).

    Layout (probe_nsbmd.py): +0x01 N, +0x02 size, +0x04 tree_off, +0x06 data_off,
    tree @ +0x08 (root + X*4B, X=(data_off-0x0C)//4), then ent_size u16,
    info_size u16, N*ent_size data, N*16 names."""
    n = u8(d, base + 1)
    data_off = u16(d, base + 6)
    x_tree = (data_off - 0x0C) // 4
    ent_size = u16(d, base + data_off)
    data_start = base + data_off + 4
    names_start = data_start + n * ent_size
    entries = []
    for i in range(n):
        raw = d[names_start + i * 16: names_start + (i + 1) * 16]
        name = raw.split(b"\x00")[0].decode("ascii", "replace")
        val = u32(d, data_start + i * ent_size)
        entries.append((name, val, data_start + i * ent_size))
    return n, entries


def decode_rc(d, rc_off, m_size, model_name, bone_names, mesh_names, mat_names):
    """Decode the RenderCommandList at rc_off (relative to model start)."""
    print("--- RenderCommandList (model %r) ---" % model_name)
    o = rc_off
    end = m_size  # RC runs until 01h terminator or model end
    cmds = []
    while o < end:
        cmd = u8(d, o)
        o += 1
        base = cmd & 0x1F
        hi = (cmd >> 5) & 7  # upper 3 bits affect behavior
        desc = "?"
        params = []
        if base in (0x00, 0x01, 0x0B, 0x2B):
            desc = {0: "NOP", 1: "END", 0x0B: "SCALE_UP", 0x2B: "SCALE_DOWN"}[base]
        elif base == 0x02:
            p = (u8(d, o), u8(d, o + 1))
            o += 2
            params = list(p)
            desc = "NODE_VIS node=%d vis=%d" % p
        elif base == 0x03:
            p = u8(d, o)
            o += 1
            params = [p]
            desc = "LOAD_STACK idx=%d" % p
        elif base in (0x04, 0x24, 0x44):
            p = u8(d, o)
            o += 1
            params = [p]
            desc = "BIND_MAT idx=%d (%s)" % (p, mat_names[p] if p < len(mat_names) else "?")
        elif base == 0x05:
            p = u8(d, o)
            o += 1
            params = [p]
            desc = "DRAW_MESH idx=%d (%s)" % (p, mesh_names[p] if p < len(mesh_names) else "?")
        elif base == 0x06:
            p = (u8(d, o), u8(d, o + 1), u8(d, o + 2))
            o += 3
            params = list(p)
            bn = bone_names[p[0]] if p[0] < len(bone_names) else "?"
            desc = "MUL_BONE bone=%d (%s) parent=%d unk=%d" % (p[0], bn, p[1], p[2])
        elif base == 0x26:
            p = (u8(d, o), u8(d, o + 1), u8(d, o + 2), u8(d, o + 3))
            o += 4
            params = list(p)
            bn = bone_names[p[0]] if p[0] < len(bone_names) else "?"
            desc = "MUL_BONE_STORE bone=%d (%s) parent=%d unk=%d stack=%d" % (p[0], bn, p[1], p[2], p[3])
        elif base == 0x46:
            p = (u8(d, o), u8(d, o + 1), u8(d, o + 2), u8(d, o + 3))
            o += 4
            params = list(p)
            bn = bone_names[p[0]] if p[0] < len(bone_names) else "?"
            desc = "MUL_BONE_LOAD bone=%d (%s) parent=%d unk=%d stack=%d" % (p[0], bn, p[1], p[2], p[3])
        elif base == 0x66:
            p = (u8(d, o), u8(d, o + 1), u8(d, o + 2), u8(d, o + 3), u8(d, o + 4))
            o += 5
            params = list(p)
            bn = bone_names[p[0]] if p[0] < len(bone_names) else "?"
            desc = "MUL_BONE_LS bone=%d (%s) parent=%d unk=%d stack=%d stack2=%d" % (
                p[0], bn, p[1], p[2], p[3], p[4])
        elif base == 0x07:
            p = u8(d, o)
            o += 1
            params = [p]
            desc = "UNK_07 p=%d" % p
        elif base == 0x08:
            p = u8(d, o)
            o += 1
            params = [p]
            desc = "UNK_08 p=%d" % p
        elif base == 0x09:
            store_idx = u8(d, o)
            num_terms = u8(d, o + 1)
            o += 2
            terms = []
            for _ in range(num_terms):
                t = (u8(d, o), u8(d, o + 1), u8(d, o + 2))
                o += 3
                terms.append(t)
            params = [store_idx, num_terms] + [list(t) for t in terms]
            desc = "SKIN_EQ store=%d terms=%d %s" % (
                store_idx, num_terms,
                " ".join("(stack=%d invbind=%d w=%d/256)" % t for t in terms))
        elif base == 0x0C:
            p = (u8(d, o), u8(d, o + 1))
            o += 2
            params = list(p)
            desc = "UNK_0C p=%d,%d" % p
        elif base == 0x0D:
            p = (u8(d, o), u8(d, o + 1))
            o += 2
            params = list(p)
            desc = "UNK_0D p=%d,%d" % p
        else:
            desc = "UNKNOWN_CMD 0x%02X" % cmd
        cmds.append((o - 1, cmd, hi, desc, params))
        if base == 0x01:
            break
    print("  %d commands, terminated at 0x%X (model size 0x%X)" % (len(cmds), o, end))
    for addr, cmd, hi, desc, params in cmds:
        print("  0x%04X cmd=0x%02X hi=%d %s" % (addr, cmd, hi, desc))
    return cmds


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    all_flag = "--all" in sys.argv
    if not args:
        print(__doc__)
        sys.exit(1)
    for path in args:
        with open(path, "rb") as fh:
            d = fh.read()
        if d[0:4] != b"BMD0":
            print("skip %s (not BMD0)" % path)
            continue
        mdl0_off = u32(d, 0x10)
        n_models, model_entries = parse_dict(d, mdl0_off + 8)
        print("=" * 72)
        print("NSBMD %s: %d models" % (path, n_models))
        for name, model_rel, _ in model_entries:
            mo = mdl0_off + model_rel
            m_size = u32(d, mo)
            rc_off = u32(d, mo + 4)
            n_bones = u8(d, mo + 0x17)
            n_mats = u8(d, mo + 0x18)
            n_meshes = u8(d, mo + 0x19)
            print("-" * 72)
            print("Model %r @ 0x%X size=0x%X rc_off=0x%X bones=%d mats=%d meshes=%d"
                  % (name, mo, m_size, rc_off, n_bones, n_mats, n_meshes))
            # Bone names (BoneMatrix Dict at model+0x40, names via dict? No —
            # bones live in the model's own dict? Use model dict entry names?
            # For simplicity: bone names come from the NSBMD dict entries if
            # present; otherwise use index. We only need indices here.
            bone_names = ["bone%d" % i for i in range(n_bones)]
            mesh_names = ["mesh%d" % i for i in range(n_meshes)]
            mat_names = ["mat%d" % i for i in range(n_mats)]
            decode_rc(d, rc_off, m_size, name, bone_names, mesh_names, mat_names)


if __name__ == "__main__":
    main()
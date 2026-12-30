#!/usr/bin/env python3
"""M3b test: decode GXFIFO vertex blobs from NSBMD meshes; validate vertex
counts against the Model header's declared vert count.

Packed-command decoding (GBATEK dsfiles3dvideo.md / ds3dgeometrycommands.md):
a 32-bit word packs up to 4 geometry commands, command1 = LOW byte. Command
count from the highest non-zero byte:
  bits24-31 != 0 -> 4 cmds; elif bits16-23 != 0 -> 3; else -> 2.
Dropped top commands are always 0x00 (NOP, 0 params), so parameter consumption
is unaffected. Each command is followed by its parameter words.

Run: python3 tools/test_gxfifo_decode.py [file.nsbmd ...]
"""
import struct
import sys

# cmd id -> (name, n_params)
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


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s10(v):
    return v - 0x400 if v & 0x200 else v


def decode_gxfifo(words):
    """Decode a GXFIFO word list -> list of vertex lists.

    Each vertex list = {'prim': type, 'verts': [ {x,y,z,s,t,nx,ny,nz,r,g,b} ]}.
    Returns (vertex_lists, cmd_counts, errors).
    """
    vertex_lists = []
    cmd_counts = {}
    errors = []
    cur = None          # current vertex list being built
    vx = vy = vz = 0    # current vertex (12-bit-fraction ints)
    s = t = 0
    nx = ny = nz = 0
    cr = cg = cb = 255
    i = 0
    n = len(words)
    while i < n:
        w = words[i]
        i += 1
        if w & 0xFF000000:
            nc = 4
        elif w & 0x00FF0000:
            nc = 3
        else:
            nc = 2
        cmds = [(w >> (8 * k)) & 0xFF for k in range(nc)]
        for cmd in cmds:
            name, np = PARAMS.get(cmd, ("?", 0))
            if name == "?":
                errors.append("unknown cmd 0x%02X at word %d" % (cmd, i))
                # cannot know param count; bail
                return vertex_lists, cmd_counts, errors
            if i + np > n:
                errors.append("truncated params for %s" % name)
                return vertex_lists, cmd_counts, errors
            params = words[i:i + np]
            i += np
            cmd_counts[name] = cmd_counts.get(name, 0) + 1

            if cmd == 0x40:  # BEGIN_VTXS
                cur = {"prim": params[0] & 3, "verts": []}
                vertex_lists.append(cur)
                vx = vy = vz = 0
            elif cmd == 0x41:  # END_VTXS
                cur = None
            elif cmd == 0x22:  # TEXCOORD
                s = s16(params[0] & 0xFFFF)
                t = s16(params[0] >> 16)
            elif cmd == 0x21:  # NORMAL
                nx = s10(params[0] & 0x3FF)
                ny = s10((params[0] >> 10) & 0x3FF)
                nz = s10((params[0] >> 20) & 0x3FF)
            elif cmd == 0x20:  # COLOR
                cr = params[0] & 0x1F
                cg = (params[0] >> 5) & 0x1F
                cb = (params[0] >> 10) & 0x1F
            elif cmd == 0x23:  # VTX_16
                vx = s16(params[0] & 0xFFFF)
                vy = s16(params[0] >> 16)
                vz = s16(params[1] & 0xFFFF)
            elif cmd == 0x24:  # VTX_10
                vx = s10(params[0] & 0x3FF)
                vy = s10((params[0] >> 10) & 0x3FF)
                vz = s10((params[0] >> 20) & 0x3FF)
            elif cmd == 0x25:  # VTX_XY
                vx = s16(params[0] & 0xFFFF)
                vy = s16(params[0] >> 16)
            elif cmd == 0x26:  # VTX_XZ
                vx = s16(params[0] & 0xFFFF)
                vz = s16(params[0] >> 16)
            elif cmd == 0x27:  # VTX_YZ
                vy = s16(params[0] & 0xFFFF)
                vz = s16(params[0] >> 16)
            elif cmd == 0x28:  # VTX_DIFF
                vx += s10(params[0] & 0x3FF) * 8
                vy += s10((params[0] >> 10) & 0x3FF) * 8
                vz += s10((params[0] >> 20) & 0x3FF) * 8
            # matrix/material/light cmds: params already consumed, no vertex effect

            if cur is not None and cmd in (0x23, 0x24, 0x25, 0x26, 0x27, 0x28):
                cur["verts"].append({
                    "x": vx / 4096.0, "y": vy / 4096.0, "z": vz / 4096.0,
                    "s": s / 16.0, "t": t / 16.0,
                    "nx": nx / 512.0, "ny": ny / 512.0, "nz": nz / 512.0,
                    "r": cr, "g": cg, "b": cb,
                })
    return vertex_lists, cmd_counts, errors


def parse_mesh_gxfifo(data, mesh_o):
    gxf_off = struct.unpack_from("<I", data, mesh_o + 8)[0]
    gxf_size = struct.unpack_from("<I", data, mesh_o + 0xC)[0]
    gxf = mesh_o + gxf_off
    nwords = gxf_size // 4
    words = struct.unpack_from("<%dI" % nwords, data, gxf)
    return words


def model_info(data):
    """Return (mdl0_off, [ (model_name, model_off, n_verts, n_polys, n_tris,
    n_quads, meshdict_off, mo) ])."""
    mdl0 = struct.unpack_from("<I", data, 0x10)[0]
    # Model dict at mdl0+8
    md = mdl0 + 8
    n = data[md + 1]
    data_off = struct.unpack_from("<H", data, md + 6)[0]
    ent_size = struct.unpack_from("<H", data, md + data_off)[0]
    ds = md + data_off + 4
    names = ds + n * ent_size
    out = []
    for i in range(n):
        name = data[names + i * 16: names + i * 16 + 16].split(b"\0")[0].decode()
        mo = mdl0 + struct.unpack_from("<I", data, ds + i * 4)[0]
        n_verts = struct.unpack_from("<H", data, mo + 0x24)[0]
        n_polys = struct.unpack_from("<H", data, mo + 0x26)[0]
        n_tris = struct.unpack_from("<H", data, mo + 0x28)[0]
        n_quads = struct.unpack_from("<H", data, mo + 0x2A)[0]
        meshdict_off = struct.unpack_from("<I", data, mo + 0xC)[0]
        out.append((name, mo, n_verts, n_polys, n_tris, n_quads,
                    mo + meshdict_off))
    return mdl0, out


def mesh_entries(data, meshdict_o):
    n = data[meshdict_o + 1]
    data_off = struct.unpack_from("<H", data, meshdict_o + 6)[0]
    ent_size = struct.unpack_from("<H", data, meshdict_o + data_off)[0]
    ds = meshdict_o + data_off + 4
    names = ds + n * ent_size
    out = []
    for i in range(n):
        name = data[names + i * 16: names + i * 16 + 16].split(b"\0")[0].decode()
        mo = meshdict_o + struct.unpack_from("<I", data, ds + i * 4)[0]
        out.append((name, mo))
    return out


def main():
    files = sys.argv[1:] or ["extracted/fs/res/RAGNA.nsbmd"]
    for path in files:
        data = open(path, "rb").read()
        mdl0, models = model_info(data)
        print("=" * 70)
        print(path)
        for (mname, mo, n_verts, n_polys, n_tris, n_quads, md) in models:
            meshes = mesh_entries(data, md)
            total_verts = 0
            print("  model %r: declares verts=%d polys=%d (tri=%d quad=%d), %d meshes"
                  % (mname, n_verts, n_polys, n_tris, n_quads, len(meshes)))
            for (meshname, mesh_o) in meshes:
                words = parse_mesh_gxfifo(data, mesh_o)
                vlists, cmds, errs = decode_gxfifo(words)
                nv = sum(len(v["verts"]) for v in vlists)
                total_verts += nv
                print("    mesh %-16r words=%d vertex_lists=%d verts=%d %s"
                      % (meshname, len(words), len(vlists), nv,
                         ("ERRORS: %s" % errs) if errs else ""))
                if vlists:
                    prim = vlists[0]["prim"]
                    print("      prim=%s first_vert=%s" %
                          (["tri", "quad", "tri_strip", "quad_strip"][prim],
                           {k: round(v, 3) for k, v in vlists[0]["verts"][0].items()}))
            status = "OK" if total_verts == n_verts else "MISMATCH"
            print("    -> total decoded verts=%d vs declared=%d  [%s]"
                  % (total_verts, n_verts, status))


if __name__ == "__main__":
    main()

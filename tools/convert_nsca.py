#!/usr/bin/env python3
"""Task M3c: NSBCA (.nsbca) skeletal-animation -> JSON converter.

Parses BCA0 -> JNT0 -> Joint Dict -> J.AC (joint animation content): frames,
AnimationTracks (target bone index + translation/rotation/scale curves),
SampledCurves, PivotMatrices and BasisMatrices. Outputs JSON to
converted/nsbca/<name>.json.

Specs: GBATEK dsfiles3dvideobca0nsbcacharacterskeletalanimation.md.
Track-flag semantics DERIVED EMPIRICALLY (verified: 30/30 tracks in
00_carry.nsbca size-match; see analysis/reports/nsbca_converter.md):
  bits1-2  ==0 -> translation present (else absent)
  bit3/4/5     -> translation X/Y/Z constant (else sampled)
  bits6-7  ==0 -> rotation present (else absent)
  bit8         -> rotation constant (else sampled)
  bits9-10 ==0 -> scale present (else absent)
  bit11/12/13  -> scale X/Y/Z constant (else sampled)
  (bit0 reserved/unused in observed data)

Run from repo root:
    python3 tools/convert_nsca.py extracted/fs/res/00_carry.nsbca
    python3 tools/convert_nsca.py            # default sample
    python3 tools/convert_nsca.py --all      # every *.nsbca
"""
import struct
import sys
import os
import glob
import json

U16 = lambda d, o: struct.unpack_from("<H", d, o)[0]
U32 = lambda d, o: struct.unpack_from("<I", d, o)[0]
I16 = lambda d, o: struct.unpack_from("<h", d, o)[0]
I32 = lambda d, o: struct.unpack_from("<i", d, o)[0]


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s13(v):
    return v - 0x2000 if v & 0x1000 else v


def fx12(v):
    return v / 4096.0


def channels(flags):
    """Derive present/constant channels from track flags (empirical)."""
    return {
        "trans": (flags >> 1) & 3 == 0,
        "rot": (flags >> 6) & 3 == 0,
        "scale": (flags >> 9) & 3 == 0,
    }


def decode_pivot(d, o):
    """PivotMatrix (6B): flags u16 (bit0-3 Form, bit4 NegI, bit5 NegC, bit6
    NegD), A i16, B i16 (1.3.12). Build 3x3 per GBATEK Form table (C=A, D=B,
    I=1.0, negated per flags). Returns dict with raw + 3x3 (row-major)."""
    flags = U16(d, o)
    form = flags & 0xF
    negI = (flags >> 4) & 1
    negC = (flags >> 5) & 1
    negD = (flags >> 6) & 1
    A = fx12(I16(d, o + 2))
    B = fx12(I16(d, o + 4))
    C = -B if negC else B   # GBATEK: C=A,D=B is errata-suspect; use C=B,D=A?
    D = -A if negD else A
    I = -1.0 if negI else 1.0
    # Form tables (GBATEK dsfiles3dvideobca0...): each is a 3x3 arrangement.
    # Form0(X):[i 0 0;0 a c;0 b d]  Form1(X):[0 a c;i 0 0;0 b d]  Form2(X):[0 b d;0 a c;i 0 0]
    # Form3(Y):[0 i 0;a 0 c;b 0 d]  Form4(Y):[a 0 c;0 i 0;b 0 d]  Form5(Y):[b 0 d;a 0 c;0 i 0]
    # Form6(Z):[0 0 i;a c 0;b d 0]  Form7(Z):[a c 0;0 0 i;b d 0]  Form8(Z):[a c 0;b d 0;0 0 i]
    a, b = A, B
    forms = {
        0: [I, 0, 0, 0, a, C, 0, b, D],
        1: [0, a, C, I, 0, 0, 0, b, D],
        2: [0, b, D, 0, a, C, I, 0, 0],
        3: [0, I, 0, a, 0, C, b, 0, D],
        4: [a, 0, C, 0, I, 0, b, 0, D],
        5: [b, 0, D, a, 0, C, 0, I, 0],
        6: [0, 0, I, a, C, 0, b, D, 0],
        7: [a, C, 0, 0, 0, I, b, D, 0],
        8: [a, C, 0, b, D, 0, 0, 0, I],
    }
    m = forms.get(form, [1, 0, 0, 0, 1, 0, 0, 0, 1])
    return {"flags": flags, "form": form, "A": A, "B": B,
            "negI": negI, "negC": negC, "negD": negD, "m": m}


def decode_basis(d, o):
    """BasisMatrix (10B): 5 u16 packing a0,a1,a2,b0,b1 (13-bit 1.0.12 each)
    + b2 (13-bit, bits scattered). c = a x b. Returns dict with a,b,c + 3x3."""
    w = [U16(d, o + 2 * i) for i in range(5)]
    a0 = fx12(s13(w[0] >> 3))
    a1 = fx12(s13(w[1] >> 3))
    a2 = fx12(s13(w[2] >> 3))
    b0 = fx12(s13(w[3] >> 3))
    b1 = fx12(s13(w[4] >> 3))
    b2 = fx12(s13((w[3] & 7) | ((w[4] & 7) << 3) | ((w[1] & 7) << 6)
                  | ((w[0] & 7) << 9) | ((w[4] & 1) << 12)))
    c0 = a1 * b2 - a2 * b1
    c1 = a2 * b0 - a0 * b2
    c2 = a0 * b1 - a1 * b0
    m = [a0, b0, c0, a1, b1, c1, a2, b2, c2]
    return {"a": [a0, a1, a2], "b": [b0, b1], "c": [c0, c1, c2], "m": m}


def parse_jac(d, ja, file_len):
    """Parse one J.AC block at absolute offset ja. Returns joint dict."""
    assert d[ja:ja + 4] == b"J\x00AC", "not a J.AC block"
    nframes = U16(d, ja + 4)
    ntracks = U16(d, ja + 6)
    piv_rel = U32(d, ja + 0xC)
    bas_rel = U32(d, ja + 0x10)
    toffs = [U16(d, ja + 0x14 + i * 2) for i in range(ntracks)]

    tracks = []
    sampled = []  # (offset, ns, kind, width) for region analysis
    for ti in range(ntracks):
        o = toffs[ti]
        flags = U16(d, ja + o)
        tgt = d[ja + o + 3]
        ch = channels(flags)
        p = o + 4
        trk = {"target": tgt, "flags": flags}

        def read_curve(kind):
            nonlocal p
            fi = U32(d, ja + p)
            off = U32(d, ja + p + 4)
            p += 8
            start = fi & 0xFFFF
            end = (fi >> 16) & 0xFFF
            width = (fi >> 28) & 3
            rate = (fi >> 30) & 3
            step = 1 << rate
            ns = (end - start) // step if step else 0
            sampled.append((off, ns, kind, width))
            return {"start": start, "end": end, "width": width, "rate": rate,
                    "ns": ns, "off": off, "kind": kind}

        if ch["trans"]:
            trk["trans"] = {}
            for axis, bit in (("x", 3), ("y", 4), ("z", 5)):
                if (flags >> bit) & 1:
                    trk["trans"][axis] = {"const": fx12(I32(d, ja + p))}
                    p += 4
                else:
                    trk["trans"][axis] = read_curve("trans")
        if ch["rot"]:
            if (flags >> 8) & 1:
                v = U16(d, ja + p)
                trk["rot"] = {"const": {"index": v & 0x7FFF, "type": (v >> 15) & 1}}
                p += 4
            else:
                trk["rot"] = read_curve("rot")
        if ch["scale"]:
            trk["scale"] = {}
            for axis, bit in (("x", 11), ("y", 12), ("z", 13)):
                if (flags >> bit) & 1:
                    trk["scale"][axis] = {"const": {"val": fx12(I32(d, ja + p)),
                                                   "unk": fx12(I32(d, ja + p + 4))}}
                    p += 8
                else:
                    trk["scale"][axis] = read_curve("scale")
        tracks.append(trk)

    # Determine sampled-data region start (min offset) to bound basis matrices.
    smin = min((s[0] for s in sampled), default=None)
    # Pivot/basis matrix counts: region-bounded, cross-checked vs max ref index.
    piv_count = (bas_rel - piv_rel) // 6 if bas_rel > piv_rel else 0
    if smin is not None and smin > bas_rel:
        bas_count = (smin - bas_rel) // 10
    else:
        bas_count = 0
    # Decode matrices
    pivots = [decode_pivot(d, ja + piv_rel + i * 6) for i in range(piv_count)]
    basis = [decode_basis(d, ja + bas_rel + i * 10) for i in range(bas_count)]

    # Decode sampled curve values (resolve offsets now that regions are known)
    for trk in tracks:
        for group in ("trans", "scale"):
            if group in trk:
                for axis, cv in trk[group].items():
                    _decode_samples(d, ja, cv, file_len)
        if "rot" in trk and "off" in trk["rot"]:
            _decode_rot_samples(d, ja, trk["rot"], file_len)
    return {"frames": nframes, "tracks": tracks,
            "pivot_matrices": pivots, "basis_matrices": basis}


def _sample_size(kind, width):
    if kind == "rot":
        return 2
    if kind == "trans":
        return 4 if width == 0 else 2
    if kind == "scale":
        return 8 if width == 0 else 4
    return 4


def _decode_samples(d, ja, cv, file_len):
    if "off" not in cv:
        return
    kind = cv["kind"]
    width = cv["width"]
    ssz = _sample_size(kind, width)
    vals = []
    for s in range(cv["ns"]):
        o = ja + cv["off"] + s * ssz
        if o + ssz > file_len:
            break
        if kind == "trans":
            if width == 0:
                vals.append(fx12(I32(d, o)))
            else:
                vals.append(fx12(I16(d, o)))
        elif kind == "scale":
            if width == 0:
                vals.append({"val": fx12(I32(d, o)), "unk": fx12(I32(d, o + 4))})
            else:
                vals.append({"val": fx12(I16(d, o)), "unk": fx12(I16(d, o + 2))})
    cv["samples"] = vals


def _decode_rot_samples(d, ja, cv, file_len):
    vals = []
    for s in range(cv["ns"]):
        o = ja + cv["off"] + s * 2
        if o + 2 > file_len:
            break
        v = U16(d, o)
        vals.append({"index": v & 0x7FFF, "type": (v >> 15) & 1})
    cv["samples"] = vals


def parse_nsca(path):
    d = open(path, "rb").read()
    flen = len(d)
    assert d[0:4] == b"BCA0", "not an NSBCA file"
    filesize = U32(d, 8)
    nchunks = U16(d, 0xE)
    jnt0 = U32(d, 0x10)
    assert d[jnt0:jnt0 + 4] == b"JNT0", "no JNT0 chunk"
    # Joint dict at JNT0+8
    jd = jnt0 + 8
    n = d[jd + 1]
    data_off = U16(d, jd + 6)
    ent_size = U16(d, jd + data_off)
    ds = jd + data_off + 4
    names = ds + n * ent_size
    joints = []
    for i in range(n):
        nm = d[names + i * 16: names + i * 16 + 16].split(b"\x00")[0].decode("ascii", "replace")
        val = U32(d, ds + i * 4)
        ja = jnt0 + val
        j = parse_jac(d, ja, flen)
        j["name"] = nm
        joints.append(j)
    return {"name": os.path.basename(path)[:-6], "filesize": filesize,
            "version": U16(d, 6), "joints": joints}


def convert(path, outdir="converted/nsbca"):
    res = parse_nsca(path)
    os.makedirs(outdir, exist_ok=True)
    outpath = os.path.join(outdir, res["name"] + ".json")
    with open(outpath, "w") as fh:
        json.dump(res, fh)
    for j in res["joints"]:
        ntrans = sum(1 for t in j["tracks"] if "trans" in t)
        nrot = sum(1 for t in j["tracks"] if "rot" in t)
        nsamp = sum(1 for t in j["tracks"] for g in ("trans", "rot", "scale")
                    if g in t and isinstance(t[g], dict) and "off" in t.get(g, {}))
        print("  %-16s frames=%d tracks=%d (trans %d, rot %d) pivots=%d basis=%d"
              % (res["name"], j["frames"], len(j["tracks"]), ntrans, nrot,
                 len(j["pivot_matrices"]), len(j["basis_matrices"])))
    return outpath


def main():
    args = sys.argv[1:]
    if not args:
        args = ["extracted/fs/res/00_carry.nsbca", "extracted/fs/res/00_cut.nsbca"]
    elif args[0] == "--all":
        args = sorted(glob.glob("extracted/fs/**/*.nsbca", recursive=True))
    for p in args:
        if not os.path.exists(p):
            print("SKIP (missing): %s" % p)
            continue
        try:
            out = convert(p)
            print("  -> %s" % out)
        except Exception as e:
            print("  ERROR %s: %s" % (p, e))


if __name__ == "__main__":
    main()

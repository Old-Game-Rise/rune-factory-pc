#!/usr/bin/env python3
"""Task M3e-1: NSBCA JSON -> RFCA binary sidecar packer.

Converts `converted/nsbca/*.json` (M3c converter output) into a fixed-layout
little-endian binary `converted/animations/*.rfca` for the C runtime loader
(`src/game/anim_loader.c`). Mirrors the M3d-1 `pack_nsbmd.py` pattern.

Design decision — precompute per-frame poses:
  The NSBCA JSON stores curves (sampled or constant) + pivot/basis rotation
  matrices, with rot samples indirection ({index, type} -> matrix lookup).
  Resolving all that per-frame in C would duplicate the converter's logic.
  Instead the packer resolves, for every track and every frame, a flat pose:
      trans[3] (float), rot[9] (3x3 row-major float), scale[3] (float)
  so the C loader only indexes `pose[track*n_frames + frame]`. This keeps the
  runtime free of curve/matrix logic and makes sampling O(1).

RFCA1 format (all LE, 4-byte aligned):
  Header (48 B):
    +0x00 magic 'RFCA' (4)
    +0x04 u32 version (=1)
    +0x08 u32 n_joints
    +0x0C u32 n_tracks          (total across joints)
    +0x10 u32 n_frames          (frames of joint 0; all joints share in practice)
    +0x14 u32 str_off           (string table offset)
    +0x18 u32 str_size
    +0x1C u32 joints_off        (joint record array)
    +0x20 u32 tracks_off        (track record array)
    +0x24 u32 tracks_n          (= n_tracks)
    +0x28 u32 pose_off          (pose data blob)
    +0x2C u32 pose_size
  String table: NUL-terminated joint names, padded to 4 B.
  Joint records (20 B each):
    +0x00 u32 name_idx   (string table index)
    +0x04 u32 frames
    +0x08 u32 tracks_off (index into track array, first track of this joint)
    +0x0C u32 tracks_n   (track count for this joint)
    +0x10 u32 pad
  Track records (24 B each):
    +0x00 u32 target     (bone index this track drives)
    +0x04 u32 flags      (NSBCA track flags, for diagnostics)
    +0x08 u32 pose_off   (byte offset of this track's pose array in pose blob)
    +0x0C u32 pad
    +0x10 u64 reserved   (8 B: curve meta kept for future per-frame stepping)
  Pose data: per track, `frames` poses of 60 B each:
    trans[3] f32 | rot[9] f32 (row-major 3x3) | scale[3] f32

Pose resolution rules (from M3c converter semantics):
  - trans/scale axis: sampled curve -> samples[frame]; const -> the const value.
  - rot: sampled -> sample {index, type}; type 0 = basis_matrices[index],
    type 1 = pivot_matrices[index]; the matrix `m` (9 floats, row-major) is the
    rotation. const -> same lookup with the const {index, type}.
  - Missing component (track has no trans/rot/scale) -> identity/zero:
    trans=(0,0,0), rot=identity, scale=(1,1,1).

Run from repo root:
    python3 tools/pack_nsca.py 00_carry 00_walk        # named clips
    python3 tools/pack_nsca.py --all                   # every converted/nsbca/*.json
"""
import struct
import sys
import os
import glob
import json

HEADER_SIZE = 48
JOINT_REC = 20
TRACK_REC = 24
POSE_SIZE = 60  # 3+9+3 floats


def ident3():
    return [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]


def resolve_track(track, joint, n_frames):
    """Return a list of n_frames poses (each 15 floats: trans3, rot9, scale3)."""
    pivots = joint.get("pivot_matrices", [])
    basis = joint.get("basis_matrices", [])
    frames = joint.get("frames", n_frames)

    def _scalar(v):
        """Extract a float from a sample/const value: plain float, or a dict
        {'val': f, 'unk': f} (effect-clip scale encoding, M3c: val + 1/val)."""
        if isinstance(v, dict):
            return v.get("val")
        return v

    def sample_or_const(comp, frame):
        """comp is a curve dict or {'const': val}. Return float or None.

        Const/samples may be a plain float (trans/rot) or a dict
        {'val': f, 'unk': f} (scale in effect clips, per M3c converter:
        scale = i32 val + i32 unk where unk ≈ 1/val). Use 'val'."""
        if comp is None:
            return None
        if "samples" in comp:
            samples = comp["samples"]
            if not samples:
                return None
            # curves span start..end with rate; ns samples. Index by frame
            # modulo ns (loops) — all sampled curves here span the full clip.
            idx = frame % len(samples)
            return _scalar(samples[idx])
        return _scalar(comp.get("const"))

    def resolve_rot(comp, frame):
        """Return 9-float row-major rotation matrix for this frame."""
        if comp is None:
            return ident3()
        if "samples" in comp:
            samples = comp["samples"]
            if not samples:
                return ident3()
            s = samples[frame % len(samples)]
        else:
            s = comp.get("const")
        if s is None:
            return ident3()
        idx = s.get("index", 0)
        typ = s.get("type", 0)
        mat = None
        if typ == 0:  # basis
            if 0 <= idx < len(basis):
                mat = basis[idx].get("m")
        else:  # pivot (type 1)
            if 0 <= idx < len(pivots):
                mat = pivots[idx].get("m")
        if mat is None or len(mat) != 9:
            return ident3()
        return [float(v) for v in mat]

    trans = track.get("trans")
    rot = track.get("rot")
    scale = track.get("scale")

    # Axis curves: trans/scale are {x,y,z} each a curve or const; rot is one curve.
    def axis_value(comp, ax, frame):
        if comp is None:
            return None
        c = comp.get(ax)
        return sample_or_const(c, frame)

    poses = []
    for frame in range(n_frames):
        tx = axis_value(trans, "x", frame)
        ty = axis_value(trans, "y", frame)
        tz = axis_value(trans, "z", frame)
        trans_v = [
            float(tx) if tx is not None else 0.0,
            float(ty) if ty is not None else 0.0,
            float(tz) if tz is not None else 0.0,
        ]
        rot_v = resolve_rot(rot, frame)
        sx = axis_value(scale, "x", frame)
        sy = axis_value(scale, "y", frame)
        sz = axis_value(scale, "z", frame)
        scale_v = [
            float(sx) if sx is not None else 1.0,
            float(sy) if sy is not None else 1.0,
            float(sz) if sz is not None else 1.0,
        ]
        poses.append(trans_v + rot_v + scale_v)
    return poses


def pack_one(json_path, out_path):
    with open(json_path) as fh:
        j = json.load(fh)
    name = j.get("name", os.path.basename(json_path))
    joints = j.get("joints", [])
    if not joints:
        raise ValueError("%s: no joints" % json_path)
    n_joints = len(joints)
    n_frames = joints[0].get("frames", 0)

    # Build string table (joint names) + joint/track records + pose blob.
    strings = bytearray()
    str_index = {}

    def add_string(s):
        if s in str_index:
            return str_index[s]
        idx = len(strings)
        strings.extend(s.encode("ascii", "replace") + b"\x00")
        str_index[s] = idx
        return idx

    joint_recs = []
    track_recs = []
    pose_blob = bytearray()
    n_tracks = 0

    for ji, joint in enumerate(joints):
        jname = joint.get("name", "joint%d" % ji)
        name_idx = add_string(jname)
        jframes = joint.get("frames", n_frames)
        tracks = joint.get("tracks", [])
        tracks_off = n_tracks
        # Per-track pose arrays.
        for t in tracks:
            target = t.get("target", 0)
            flags = t.get("flags", 0)
            poses = resolve_track(t, joint, jframes)
            pose_off = len(pose_blob)
            for p in poses:
                assert len(p) == 15, "pose must be 15 floats, got %d" % len(p)
                pose_blob.extend(struct.pack("<15f", *p))
            track_recs.append(struct.pack("<IIII8s", target, flags, pose_off, 0, b"\x00" * 8))
            n_tracks += 1
        joint_recs.append(struct.pack("<IIII I", name_idx, jframes, tracks_off, len(tracks), 0))

    # Pad string table to 4 bytes.
    while len(strings) % 4:
        strings.append(0)

    str_off = HEADER_SIZE
    joints_off = str_off + len(strings)
    tracks_off = joints_off + len(joint_recs) * JOINT_REC
    pose_off = tracks_off + len(track_recs) * TRACK_REC
    pose_size = len(pose_blob)
    total = pose_off + pose_size

    out = bytearray()
    out.extend(struct.pack("<4sIIIIIIIIIII",
                           b"RFCA", 1, n_joints, n_tracks, n_frames,
                           str_off, len(strings),
                           joints_off,
                           tracks_off, n_tracks,
                           pose_off, pose_size))
    assert len(out) == HEADER_SIZE, "header must be %d, got %d" % (HEADER_SIZE, len(out))
    out.extend(strings)
    for r in joint_recs:
        out.extend(r)
    for r in track_recs:
        out.extend(r)
    out.extend(pose_blob)
    assert len(out) == total, "size mismatch %d != %d" % (len(out), total)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(out)
    return {"name": name, "n_joints": n_joints, "n_tracks": n_tracks,
            "n_frames": n_frames, "size": total}


def main():
    all_flag = "--all" in sys.argv[1:]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args and not all_flag:
        print(__doc__)
        sys.exit(1)
    if all_flag:
        paths = sorted(glob.glob("converted/nsbca/*.json"))
    else:
        paths = []
        for a in args:
            p = "converted/nsbca/%s.json" % a
            if not os.path.exists(p):
                p = a
            paths.append(p)
    ok = 0
    fail = 0
    for p in paths:
        base = os.path.splitext(os.path.basename(p))[0]
        out = "converted/animations/%s.rfca" % base
        try:
            info = pack_one(p, out)
            ok += 1
            if ok <= 5 or fail:
                print("packed %s: joints=%d tracks=%d frames=%d size=%d"
                      % (base, info["n_joints"], info["n_tracks"],
                         info["n_frames"], info["size"]))
        except Exception as e:
            fail += 1
            print("FAIL %s: %s" % (p, e))
    print("packed %d, failed %d" % (ok, fail))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
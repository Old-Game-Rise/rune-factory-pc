#!/usr/bin/env python3
"""M3e-1 test: round-trip validate the .rfca binary sidecar + C loader.

Packs a set of NSBCA animations from the validated JSON (if not already
present), builds a small C harness against src/game/anim_loader.c, loads each
.rfca, and compares the loader's reported counts/tracks/poses against the
source JSON (re-resolving curves + pivot/basis matrices in Python the same
way tools/pack_nsca.py does).

Checks per animation:
  1. joint/track/frame counts match the JSON.
  2. every track's target + flags match.
  3. every pose (trans[3], rot[9], scale[3]) for every frame matches the
     Python-resolved value (float compare with tolerance).

Usage: python3 tools/test_m3e_loader.py [name ...]
       (default: a representative set incl. player actions + effects)
"""
from __future__ import annotations
import json
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
JSON_DIR = os.path.join(ROOT, "converted", "nsbca")
RFCA_DIR = os.path.join(ROOT, "converted", "animations")
SRC = os.path.join(ROOT, "src", "game")

HARNESS_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include "anim_loader.h"

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: %s <file.rfca>\n", argv[0]);
        return 2;
    }
    char err[256];
    rf_anim_file *f = rf_anim_file_load(argv[1], err, sizeof(err));
    if (!f) {
        fprintf(stderr, "load failed: %s\n", err);
        return 1;
    }
    printf("JOINTS %u\nTRACKS %u\nFRAMES %u\n",
           rf_anim_file_joint_count(f), rf_anim_file_track_count(f),
           rf_anim_file_frame_count(f));
    for (uint32_t ji = 0; ji < rf_anim_file_joint_count(f); ji++) {
        const rfca_joint *j = rf_anim_file_joint(f, ji);
        printf("JOINT name=%s frames=%u tracks=%u\n",
               rf_anim_file_string(f, j->name_idx), j->frames, j->tracks_n);
        const rfca_track *tracks = rf_anim_file_tracks(f, j);
        for (uint32_t ti = 0; ti < j->tracks_n; ti++) {
            const rfca_track *t = &tracks[ti];
            printf("TRACK target=%u flags=%u\n", t->target, t->flags);
            for (uint32_t fr = 0; fr < j->frames; fr++) {
                const rfca_pose *p = rf_anim_file_pose(f, j->tracks_off + ti, fr);
                printf("POSE %u", fr);
                for (int k = 0; k < 15; k++) {
                    printf(" %.9g", ((const float *)p)[k]);
                }
                printf("\n");
            }
        }
    }
    rf_anim_file_free(f);
    return 0;
}
"""


def build_harness():
    fd, cpath = tempfile.mkstemp(suffix=".c")
    with os.fdopen(fd, "w") as fh:
        fh.write(HARNESS_C)
    exe = os.path.join(tempfile.gettempdir(), "test_m3e_loader")
    cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror",
           "-I", SRC, cpath, os.path.join(SRC, "anim_loader.c"),
           "-lm", "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("harness build failed:\n" + r.stderr)
        sys.exit(1)
    os.unlink(cpath)
    return exe


def resolve_pose(track, joint, frame):
    """Mirror tools/pack_nsca.py resolve_track for one frame."""
    pivots = joint.get("pivot_matrices", [])
    basis = joint.get("basis_matrices", [])

    def scalar(v):
        if isinstance(v, dict):
            return v.get("val")
        return v

    def sample_or_const(comp, frame):
        if comp is None:
            return None
        if "samples" in comp:
            s = comp["samples"]
            if not s:
                return None
            return scalar(s[frame % len(s)])
        return scalar(comp.get("const"))

    def axis(comp, ax, frame):
        if comp is None:
            return None
        return sample_or_const(comp.get(ax), frame)

    def resolve_rot(comp, frame):
        ident = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        if comp is None:
            return ident
        if "samples" in comp:
            s = comp["samples"]
            if not s:
                return ident
            samp = s[frame % len(s)]
        else:
            samp = comp.get("const")
        if samp is None:
            return ident
        idx = samp.get("index", 0)
        typ = samp.get("type", 0)
        mat = None
        if typ == 0:
            if 0 <= idx < len(basis):
                mat = basis[idx].get("m")
        else:
            if 0 <= idx < len(pivots):
                mat = pivots[idx].get("m")
        if mat is None or len(mat) != 9:
            return ident
        return [float(v) for v in mat]

    trans = track.get("trans")
    rot = track.get("rot")
    scale = track.get("scale")
    tx, ty, tz = axis(trans, "x", frame), axis(trans, "y", frame), axis(trans, "z", frame)
    trans_v = [float(tx) if tx is not None else 0.0,
               float(ty) if ty is not None else 0.0,
               float(tz) if tz is not None else 0.0]
    rot_v = resolve_rot(rot, frame)
    sx, sy, sz = axis(scale, "x", frame), axis(scale, "y", frame), axis(scale, "z", frame)
    scale_v = [float(sx) if sx is not None else 1.0,
               float(sy) if sy is not None else 1.0,
               float(sz) if sz is not None else 1.0]
    return trans_v + rot_v + scale_v


def run_one(exe, json_path, rfca_path):
    with open(json_path) as fh:
        j = json.load(fh)
    joints = j["joints"]
    r = subprocess.run([exe, rfca_path], capture_output=True, text=True)
    if r.returncode != 0:
        return False, "loader failed: %s" % r.stderr.strip()
    lines = r.stdout.splitlines()
    # Parse loader output.
    li = 0
    def expect(prefix):
        nonlocal li
        if li >= len(lines) or not lines[li].startswith(prefix):
            return False, "expected %s, got %r" % (prefix, lines[li] if li < len(lines) else None)
        line = lines[li]
        li += 1
        return True, line
    ok, line = expect("JOINTS ")
    if not ok:
        return False, line
    n_joints = int(line.split()[1])
    ok, line = expect("TRACKS ")
    if not ok:
        return False, line
    n_tracks = int(line.split()[1])
    ok, line = expect("FRAMES ")
    if not ok:
        return False, line
    n_frames = int(line.split()[1])
    if n_joints != len(joints):
        return False, "joint count %d != %d" % (n_joints, len(joints))
    total_tracks = sum(len(jt["tracks"]) for jt in joints)
    if n_tracks != total_tracks:
        return False, "track count %d != %d" % (n_tracks, total_tracks)
    if n_frames != joints[0]["frames"]:
        return False, "frame count %d != %d" % (n_frames, joints[0]["frames"])

    checks = 0
    for ji, joint in enumerate(joints):
        ok, line = expect("JOINT ")
        if not ok:
            return False, line
        # name/frames/tracks not cross-checked here (name is a string idx);
        # frames/tracks are validated via the pose loop below.
        for ti, track in enumerate(joint["tracks"]):
            ok, line = expect("TRACK ")
            if not ok:
                return False, line
            parts = line.split()
            tgt = int(parts[1].split("=")[1])
            flg = int(parts[2].split("=")[1])
            if tgt != track["target"]:
                return False, "track %d target %d != %d" % (ti, tgt, track["target"])
            if flg != track["flags"]:
                return False, "track %d flags %d != %d" % (ti, flg, track["flags"])
            for fr in range(joint["frames"]):
                ok, line = expect("POSE ")
                if not ok:
                    return False, line
                vals = [float(x) for x in line.split()[2:]]
                if len(vals) != 15:
                    return False, "pose %d has %d floats" % (fr, len(vals))
                exp = resolve_pose(track, joint, fr)
                for k in range(15):
                    if abs(vals[k] - exp[k]) > 1e-4:
                        return False, ("track %d frame %d comp %d: %g != %g"
                                       % (ti, fr, k, vals[k], exp[k]))
                    checks += 1
    return True, "%d checks" % checks


def main():
    args = sys.argv[1:]
    if not args:
        args = ["00_carry", "00_walk", "00_cut", "00_jump", "efc_02_action02",
                "efc_cureA", "save_point", "board"]
    exe = build_harness()
    ok_n = 0
    fail_n = 0
    for name in args:
        jp = os.path.join(JSON_DIR, name + ".json")
        rp = os.path.join(RFCA_DIR, name + ".rfca")
        if not os.path.exists(jp):
            print("SKIP %s (no JSON)" % name)
            continue
        if not os.path.exists(rp):
            # pack on demand
            subprocess.run(["python3", os.path.join(HERE, "pack_nsca.py"), name],
                           capture_output=True)
        if not os.path.exists(rp):
            print("SKIP %s (pack failed)" % name)
            continue
        ok, msg = run_one(exe, jp, rp)
        if ok:
            ok_n += 1
            print("PASS %s (%s)" % (name, msg))
        else:
            fail_n += 1
            print("FAIL %s: %s" % (name, msg))
    print("M3e-1 loader round-trip: %d pass, %d fail" % (ok_n, fail_n))
    sys.exit(1 if fail_n else 0)


if __name__ == "__main__":
    main()
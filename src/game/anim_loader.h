/*
 * NSBCA animation loader — Task M3e-1.
 *
 * Loads the binary .rfca sidecar produced by tools/pack_nsca.py from the
 * validated NSBCA JSON (converted/nsbca, Task M3c). The runtime never parses
 * JSON: the packer resolves curves (sampled/const) + pivot/basis rotation
 * matrices into flat per-frame poses, so sampling is a simple array index.
 *
 * Format "RFCA1" (documented in tools/pack_nsca.py):
 *   header 48 B + string table + joint records (20 B) + track records (24 B)
 *   + pose blob (per track: frames × 60 B = trans[3] + rot[9] + scale[3]).
 *
 * A pose is the bone's local transform for one frame: translation (3 floats),
 * rotation as a row-major 3×3 matrix (9 floats), scale (3 floats). The bone
 * hierarchy world matrix is accumulated from these in the animation runtime
 * (M3e-2), not here.
 */
#ifndef RF_ANIM_LOADER_H
#define RF_ANIM_LOADER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---- RFCA1 binary records (must match tools/pack_nsca.py exactly) ---- */

#pragma pack(push, 1)

typedef struct {
    uint32_t name_idx;   /* string table index of joint name */
    uint32_t frames;     /* frame count of this joint */
    uint32_t tracks_off; /* index of first track in the track array */
    uint32_t tracks_n;   /* track count for this joint */
    uint32_t pad;
} rfca_joint; /* 20 B */

typedef struct {
    uint32_t target;   /* bone index this track drives */
    uint32_t flags;    /* original NSBCA track flags (diagnostics) */
    uint32_t pose_off; /* byte offset of this track's pose array in pose blob */
    uint32_t pad;
    uint8_t reserved[8];
} rfca_track; /* 24 B */

#pragma pack(pop)

/* Static layout checks (catch packer/loader drift at compile time). */
_Static_assert(sizeof(rfca_joint) == 20, "rfca_joint must be 20 B");
_Static_assert(sizeof(rfca_track) == 24, "rfca_track must be 24 B");

/* Pose: 15 floats = trans[3] + rot[9] (row-major 3×3) + scale[3]. */
#define RFCA_POSE_FLOATS 15
typedef struct {
    float trans[3];
    float rot[9]; /* row-major 3×3 */
    float scale[3];
} rfca_pose; /* 60 B */

_Static_assert(sizeof(rfca_pose) == 60, "rfca_pose must be 60 B");

/* ---- Loaded animation file ---- */

typedef struct rf_anim_file rf_anim_file;

/* Load a .rfca sidecar. Returns NULL on failure (bad magic/version, truncated
 * file, out-of-range offsets). *err receives a short message on failure. */
rf_anim_file *rf_anim_file_load(const char *path, char *err, size_t err_size);

/* Free a loaded file. */
void rf_anim_file_free(rf_anim_file *f);

/* Number of joints / tracks / frames in the file. */
uint32_t rf_anim_file_joint_count(const rf_anim_file *f);
uint32_t rf_anim_file_track_count(const rf_anim_file *f);
uint32_t rf_anim_file_frame_count(const rf_anim_file *f);

/* String-table access (idx < n_strings; NULL otherwise). */
const char *rf_anim_file_string(const rf_anim_file *f, uint32_t idx);

/* Joint i (i < joint_count; NULL otherwise). */
const rfca_joint *rf_anim_file_joint(const rf_anim_file *f, uint32_t i);

/* Track array for a joint (NULL if out of range). */
const rfca_track *rf_anim_file_tracks(const rf_anim_file *f,
                                      const rfca_joint *j);

/* Pose for track t at frame frame (frame wraps modulo the joint's frame
 * count). Returns NULL if t is out of range for the file. */
const rfca_pose *rf_anim_file_pose(const rf_anim_file *f, uint32_t track_idx,
                                   uint32_t frame);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_ANIM_LOADER_H */
/*
 * Animation playback runtime — Task M3e-2.
 *
 * Wraps an .rfca animation file (anim_loader.h) with per-clip playback state:
 * current frame, loop mode, speed. Provides per-frame bone pose sampling
 * (track 0 = root bone) for rigid-body entity animation.
 *
 * Rigid-body decision (M3e-2, user-approved): entities move/turn on the map;
 * NSBCA clips drive whole-model motion (root-bone bob / frame timing); no
 * per-vertex skeletal deformation. Full skeletal animation deferred pending
 * RE of the game's model renderer (analysis/reports/nsbmd_runtime.md §M3e-2).
 */
#ifndef RF_ANIM_PLAY_H
#define RF_ANIM_PLAY_H

#include <stdbool.h>
#include <stdint.h>

#include "anim_loader.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Animation state for one entity. */
typedef struct {
    const rf_anim_file *file;   /* loaded .rfca (not owned) */
    uint32_t frame;             /* current frame index */
    uint32_t speed;             /* frames per tick (1 = normal) */
    bool loop;                  /* true = wrap, false = clamp at last frame */
    bool playing;               /* false = frozen on current frame */
} rf_anim_state;

/* Initialize an anim state for clip `file`. frame=0, speed=1, loop=true,
 * playing=true. Returns true on success. */
bool rf_anim_state_init(rf_anim_state *s, const rf_anim_file *file);

/* Advance the animation by one tick. Returns the current frame after update.
 * If playing and speed>0, frame advances by speed; wraps or clamps per loop.
 * If not playing, frame is unchanged. */
uint32_t rf_anim_state_update(rf_anim_state *s);

/* Set the frame explicitly (clamped/wrapped). */
void rf_anim_state_set_frame(rf_anim_state *s, uint32_t frame);

/* Get the pose for track `track_idx` at the current frame.
 * Returns NULL if file is NULL or track out of range. */
const rfca_pose *rf_anim_state_pose(const rf_anim_state *s, uint32_t track_idx);

/* Get the root-bone (track 0) translation at the current frame.
 * Writes trans[3] and returns true on success, false if unavailable. */
bool rf_anim_state_root_trans(const rf_anim_state *s, float trans[3]);

/* Get the root-bone (track 0) rotation at the current frame.
 * Writes rot[9] (row-major 3x3) and returns true on success. */
bool rf_anim_state_root_rot(const rf_anim_state *s, float rot[9]);

/* Number of frames in the clip (0 if no file). */
uint32_t rf_anim_state_frame_count(const rf_anim_state *s);

/* Number of tracks in the clip (0 if no file). */
uint32_t rf_anim_state_track_count(const rf_anim_state *s);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_ANIM_PLAY_H */
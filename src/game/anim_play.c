/*
 * Animation playback runtime — Task M3e-2. See anim_play.h for the API.
 */
#include "anim_play.h"

bool rf_anim_state_init(rf_anim_state *s, const rf_anim_file *file)
{
    if (!s) {
        return false;
    }
    s->file = file;
    s->frame = 0;
    s->speed = 1;
    s->loop = true;
    s->playing = true;
    return true;
}

uint32_t rf_anim_state_update(rf_anim_state *s)
{
    if (!s || !s->file) {
        return 0;
    }
    uint32_t nf = rf_anim_file_frame_count(s->file);
    if (nf == 0) {
        return 0;
    }
    if (s->playing && s->speed > 0) {
        s->frame += s->speed;
        if (s->loop) {
            s->frame %= nf;
        } else {
            if (s->frame >= nf) {
                s->frame = nf - 1;
            }
        }
    }
    return s->frame;
}

void rf_anim_state_set_frame(rf_anim_state *s, uint32_t frame)
{
    if (!s || !s->file) {
        return;
    }
    uint32_t nf = rf_anim_file_frame_count(s->file);
    if (nf == 0) {
        s->frame = 0;
        return;
    }
    if (s->loop) {
        s->frame = frame % nf;
    } else {
        s->frame = frame < nf ? frame : nf - 1;
    }
}

const rfca_pose *rf_anim_state_pose(const rf_anim_state *s, uint32_t track_idx)
{
    if (!s || !s->file) {
        return NULL;
    }
    return rf_anim_file_pose(s->file, track_idx, s->frame);
}

bool rf_anim_state_root_trans(const rf_anim_state *s, float trans[3])
{
    if (!s || !trans) {
        return false;
    }
    const rfca_pose *p = rf_anim_state_pose(s, 0);
    if (!p) {
        return false;
    }
    trans[0] = p->trans[0];
    trans[1] = p->trans[1];
    trans[2] = p->trans[2];
    return true;
}

bool rf_anim_state_root_rot(const rf_anim_state *s, float rot[9])
{
    if (!s || !rot) {
        return false;
    }
    const rfca_pose *p = rf_anim_state_pose(s, 0);
    if (!p) {
        return false;
    }
    for (int i = 0; i < 9; i++) {
        rot[i] = p->rot[i];
    }
    return true;
}

uint32_t rf_anim_state_frame_count(const rf_anim_state *s)
{
    if (!s || !s->file) {
        return 0;
    }
    return rf_anim_file_frame_count(s->file);
}

uint32_t rf_anim_state_track_count(const rf_anim_state *s)
{
    if (!s || !s->file) {
        return 0;
    }
    return rf_anim_file_track_count(s->file);
}
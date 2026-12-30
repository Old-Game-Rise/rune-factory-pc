/*
 * Wall collision resolver — Task M1c. See collision.h for the RE evidence.
 */
#include "collision.h"

int rf_collision_gate(int x, int z, const rf_walkability *w)
{
    return rf_walkability_probe(w, x, z);
}

bool rf_collision_resolve(rf_collision_ent *ent, const rf_walkability *w)
{
    if (!ent) {
        return false;
    }
    ent->blocked &= (uint8_t)~0x02; /* clear bit1 (ROM: bic r3,#2 at 0x020825c0) */

    int cx = ent->x;
    int cz = ent->z;
    int vx = ent->vx;
    int vz = ent->vz;

    /* Clamp the tile delta to +-1 (ROM dispatcher 0x02082660..0x02082690). */
    int dx = vx;
    if (dx > 1) dx = 1;
    if (dx < -1) dx = -1;
    int dz = vz;
    if (dz > 1) dz = 1;
    if (dz < -1) dz = -1;

    int nx = cx + dx;
    int nz = cz + dz;

    /* Step 1: gate the next tile (ROM W: bl 0x020826b4 at 0x020828c8). */
    if (rf_collision_gate(nx, nz, w) != RF_WALK_PASS) {
        ent->blocked |= 0x02; /* ROM: orr r2,#2; strb [sb,#0x10f] */

        /* Axis probes: X = gate({cx + sign(vx), cz}), Z = gate({cx, cz + sign(vz)}).
         * ROM builds these from the current tile + velocity sign (0x02082934..
         * 0x02082994) and probes via the wrapper loop (0x020829cc..0x020829f4). */
        int ax = cx + (vx > 0 ? 1 : (vx < 0 ? -1 : 0));
        int az = cz + (vz > 0 ? 1 : (vz < 0 ? -1 : 0));
        if (rf_collision_gate(ax, cz, w) == RF_WALK_BLOCKED) {
            vx = 0; /* ROM: streq r0,[sb,#0x18] */
        }
        if (rf_collision_gate(cx, az, w) == RF_WALK_BLOCKED) {
            vz = 0; /* ROM: streq r0,[sb,#0x20] */
        }

        /* Step 2: fully blocked -> slide along the free axis (ROM slide cases
         * 0x02082a4c / 0x02082ad4; slide vel = +-0x5000 = 1 tile). */
        if (vx == 0 && vz == 0) {
            if (dz != 0) {
                /* Moving along Z: probe (nx-1, nz) and (nx+1, nz). */
                if (rf_collision_gate(nx - 1, nz, w) != RF_WALK_BLOCKED) {
                    vx = -RF_COLLISION_WALK_STEP;
                } else if (rf_collision_gate(nx + 1, nz, w) != RF_WALK_BLOCKED) {
                    vx = RF_COLLISION_WALK_STEP;
                }
            } else if (dx != 0) {
                /* Moving along X: probe (nx, nz-1) and (nx, nz+1). */
                if (rf_collision_gate(nx, nz - 1, w) != RF_WALK_BLOCKED) {
                    vz = -RF_COLLISION_WALK_STEP;
                } else if (rf_collision_gate(nx, nz + 1, w) != RF_WALK_BLOCKED) {
                    vz = RF_COLLISION_WALK_STEP;
                }
            }
        }
    }

    /* Step 3: always vy = 0 (ROM 0x02082b58: str r0,[sb,#0x1c]). */
    ent->vy = 0;

    /* Integrate with the RESOLVED velocity (ROM ent-writer 0x020820fc:
     * ent[0]+=ent[0x18], ent[8]+=ent[0x20]). The resolver has already zeroed
     * the blocked-axis components, so a blocked entity does not move. */
    ent->x = cx + vx;
    ent->z = cz + vz;
    ent->vx = vx;
    ent->vz = vz;
    return (ent->blocked & 0x02) != 0;
}

// frame_tick.c — reconstructed arm9 FUN_02024824 (frame tick / top-level
// state machine). Source: Ghidra decompile of 0x02024824 (body 0x2024824-
// 0x202532b), see analysis/reports/n1_boot_region_decomp.c and the MCP
// decompile captured in docs/STATE.md / n1_main_loop_findings.md.
//
// FIDELITY: control flow mirrors the original 1:1. Callee bodies are stubs
// (declared in frame_tick_stubs.h) until their own tasks reconstruct them.
// Offsets/semantics: see game_ctx.h.
#include "game_ctx.h"
#include "frame_tick_stubs.h"

// The frame tick operates on the game context (arm9 global 0x0211b3d4).
// In the original this is a fixed global; here we pass a pointer so the
// harness can own it.
void frame_tick(GameCtx *ctx)
{
    uint8_t cur  = ctx_u8(ctx, CTX_CUR_STATE);
    uint8_t next = ctx_u8(ctx, CTX_NEXT_STATE);

    // NOTE: the original also runs a transition-ramp block before the
    // next-state switch (compares/increments two u16 fields at context
    // offsets stored in Ghidra literal-pool slots DAT_0202532c/330) and a
    // second ramp block after it. Faithful translation of those offsets is
    // deferred to N2 (scene-machine struct layout). The skeleton below
    // preserves the state machine's control flow.

    switch (cur) {
    case CTX_STATE_0:
        break;
    case CTX_STATE_1:
        // Boot/intro: call the boot machine, then commit to state 2.
        stub_boot_intro(ctx);
        ctx_set_u8(ctx, CTX_NEXT_STATE, CTX_STATE_2);
        ctx_set_u16(ctx, 0x2c, 0);
        ctx_set_u32(ctx, CTX_TIMER_20, 0);
        break;
    case CTX_STATE_2:
        // Main gameplay: update map/entities/interaction, advance scene SM.
        stub_map_update(ctx);
        stub_scene_machine(ctx);
        break;
    case CTX_STATE_3:
    case CTX_STATE_4:
    case CTX_STATE_6:
    case CTX_STATE_9:
        // Sub-states that run the shared "scene teardown/update" block then
        // dispatch to a state-specific tail (FUN_0202c924 / FUN_020770d8 /
        // FUN_0209c8bc / FUN_020de308 respectively in the original).
        stub_scene_update_block(ctx);
        if (cur == CTX_STATE_3) stub_tail_3(ctx);
        else if (cur == CTX_STATE_4) stub_tail_4(ctx);
        else if (cur == CTX_STATE_6) stub_tail_6(ctx);
        else stub_tail_9(ctx);
        ctx_set_u16(ctx, 0x2c, 0xfff0);
        ctx_set_u32(ctx, CTX_TIMER_20, 0);
        break;
    case CTX_STATE_5:
        stub_boot_intro(ctx);
        ctx_set_u16(ctx, 0x2c, 0);
        break;
    case CTX_STATE_7:
        // Transition executor (FUN_020242a8): map load / entity spawn / camera / BGM.
        stub_transition(ctx);
        break;
    case CTX_STATE_8:
        stub_state8(ctx);
        break;
    case CTX_STATE_10:
        ctx_set_u16(ctx, 0x2c, 0);
        stub_state10(ctx);
        break;
    default:
        break;
    }

    // Commit: original sets (param+4) = (param+5) and (param+8) = 1 at the
    // end of the next-state switch.
    ctx_set_u8(ctx, CTX_CUR_STATE, next);
    ctx_set_u32(ctx, CTX_COMMIT_FLAG, 1);
}

// game_ctx.h — reconstructed game-context accessor (arm9 global 0x0211b3d4).
//
// The original context is a large opaque structure; Ghidra only recovers the
// offsets that are actually referenced. Rather than a fragile packed struct,
// we expose typed accessors at the observed offsets. Field semantics are
// HYPOTHESIS until confirmed — see analysis/reports/n1_main_loop_findings.md.
//
// Observed offsets (from FUN_02024824 / FUN_02024024 decompile):
//   +0x04  u8   current frame-tick state
//   +0x05  u8   next frame-tick state
//   +0x08  u32  state-commit flag (set to 1 when a state transition lands)
//   +0x20  u32  transition timer / counter (set to 0 on transition)
//   +0xaf10 u32 (read in states 3/9)
//   +0xaf14 u32 (read in state 2)
//   +0xaf34 u32 (read in state 2)
//   +0xaf38 u16 (read in state 2)
//   +0xbf90 u8  (read in state 2)
//   +0xc32c u8  (read in state 2)
//   +0x28   ptr (sub-context, read in state 2)
#ifndef RF_GAME_CTX_H
#define RF_GAME_CTX_H

#include <stdint.h>

// Frame-tick states (context +0x04 current / +0x05 next), observed in
// FUN_02024824's two switches.
enum CtxState {
    CTX_STATE_0  = 0,
    CTX_STATE_1  = 1,
    CTX_STATE_2  = 2,   // main gameplay
    CTX_STATE_3  = 3,
    CTX_STATE_4  = 4,
    CTX_STATE_5  = 5,
    CTX_STATE_6  = 6,
    CTX_STATE_7  = 7,   // transition executor
    CTX_STATE_8  = 8,
    CTX_STATE_9  = 9,
    CTX_STATE_10 = 10,
};

// The context is modeled as an opaque byte blob sized to the largest observed
// offset + 1. Accessors below give typed reads/writes at verified offsets.
#define GAME_CTX_SIZE 0xc32d

typedef struct GameCtx {
    uint8_t raw[GAME_CTX_SIZE];
} GameCtx;

static inline uint8_t  ctx_u8 (const GameCtx *c, uint32_t off) { return c->raw[off]; }
static inline void     ctx_set_u8(GameCtx *c, uint32_t off, uint8_t v) { c->raw[off] = v; }
static inline uint16_t ctx_u16(const GameCtx *c, uint32_t off) { return (uint16_t)(c->raw[off] | (c->raw[off+1] << 8)); }
static inline void     ctx_set_u16(GameCtx *c, uint32_t off, uint16_t v) { c->raw[off] = (uint8_t)v; c->raw[off+1] = (uint8_t)(v >> 8); }
static inline uint32_t ctx_u32(const GameCtx *c, uint32_t off) {
    return (uint32_t)c->raw[off] | ((uint32_t)c->raw[off+1] << 8) |
           ((uint32_t)c->raw[off+2] << 16) | ((uint32_t)c->raw[off+3] << 24);
}
static inline void ctx_set_u32(GameCtx *c, uint32_t off, uint32_t v) {
    c->raw[off]   = (uint8_t)v;
    c->raw[off+1] = (uint8_t)(v >> 8);
    c->raw[off+2] = (uint8_t)(v >> 16);
    c->raw[off+3] = (uint8_t)(v >> 24);
}

// Named-offset accessors (offsets verified against decompile).
#define CTX_CUR_STATE   0x04u
#define CTX_NEXT_STATE  0x05u
#define CTX_COMMIT_FLAG 0x08u
#define CTX_TIMER_20    0x20u
#define CTX_SUBCTX_28   0x28u   // pointer-sized on NDS; here stored as u32 low bits
#define CTX_F_AF10      0xaf10u
#define CTX_F_AF14      0xaf14u
#define CTX_F_AF34      0xaf34u
#define CTX_F_AF38      0xaf38u
#define CTX_F_BF90      0xbf90u
#define CTX_F_C32C      0xc32cu

#endif // RF_GAME_CTX_H

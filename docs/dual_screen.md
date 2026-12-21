# Dual-Screen Display Strategy (PC Port)

Design note, 2026-12-22. The NDS has two screens (256x192 each); the PC port
must decide how to present them. Key points:

## What the ROM provides
- ARM9 renders into two linear framebuffer regions in main RAM (top/bottom
  screens). The game code does not "know" about two physical screens — it is
  just memory writes.
- ARM7 handles sound/IPC and mostly does not touch video.
- The framebuffer addresses, palette/tiling setup, and display init are NOT
  yet documented — that is Phase H (entry point / main loop / scene machine)
  and the graphics code. Until then, framebuffer layout stays UNKNOWN.

## Display options (increasing polish)
1. **Two windows / split window** (recommended starting point): render each
   framebuffer to its own surface (e.g., SDL2, two windows or one vertically
   split window). Desktop OS handles placement; users can move/resize each
   screen independently. Simplest and most faithful.
2. **Single window, emulator-style layout**: draw both screen buffers into one
   window (DeSmuME dual-screen style), optionally with a bezel. More work,
   feels like a real DS app.
3. **Multi-monitor support** (later, optional): let the user place each screen
   on a different monitor. Nearly free with SDL2 multi-window.

## Notes
- Fixed resolution 256x192 per screen; upscaling via shaders is a later option.
- Touch/rotation input mapping (mouse/keyboard) is a later concern.
- No special "two-screen" engineering is needed up front: document the
  framebuffer layout when we reach the video code (Phase H), and the port
  layer decides 1 window vs 2.
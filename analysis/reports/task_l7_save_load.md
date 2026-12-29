# Task L7: Save/Load System — Implementation Report

**Date**: 2026-12-29  
**Status**: ✅ COMPLETE  
**Task**: Add save/load system for player state, map progress, and inventory

## Summary

Successfully implemented a complete save/load system with a new binary format, validation, and integration into the scene machine menu system.

## Implementation Details

### 1. Save Format Design (`src/game/savegame.{h,c}`)

**Format**: Binary, little-endian, with magic + version + length + FNV-1a checksum

**Rationale for NEW format**: The original DS card-save layout has not been reverse-engineered (no RE task for saves in STATE.md). A new format with validation is simpler and more robust for the PC port.

**File Layout**:
```
+0x00  u32   magic 'R','F','S','V' (0x56534652)
+0x04  u16   version (1)
+0x06  u16   flags (reserved, 0)
+0x08  u32   payload_size
+0x0C  payload (38 bytes fixed + variable arrays)
+N     u32   FNV-1a-32 checksum over [0, N)
```

**Payload Structure** (38 bytes fixed):
- Scene state: `scene_state`, `scene_next`, `ramp_current`, `ramp_target`
- Menu cursor: `menu_cursor` (i32)
- Frame count: `frame_count` (u64)
- Player position: `player_x`, `player_y` (i32 each)
- Map progress: `map_id` (u16), `trigger_count` (u32), `trigger_latches[256]`
- Inventory: `inventory_count` (u32), `inventory[64]` (item_id u16, count u16)

**Validation**:
- Magic check
- Version check
- Payload size consistency
- FNV-1a checksum over entire file (except checksum itself)
- Bounds checking on inventory_count and trigger_count

### 2. API (`src/game/savegame.h`)

```c
bool rf_savegame_save(const rf_save_data *data, char const *path);
bool rf_savegame_load(rf_save_data *data, char const *path);
bool rf_savegame_exists(char const *path);
```

**Key Features**:
- Platform-independent (plain stdio I/O)
- Caller decides the path
- Full validation on load (rejects corrupt/truncated/wrong-version files)
- Round-trip tested: save → load → compare all fields

### 3. Integration with Scene Machine

**Menu Action Hook** (`src/core/core.h`):
- Added `menu_action` callback to `rf_game_context`
- Invoked on A press in MENU state with cursor item index
- App (main.c) sets the hook to wire save/load without core depending on game modules

**Menu Items**:
- 0: Save → writes current state to `saves/rf1_save.dat`
- 1: Load → restores state from save file
- 2: Options (stub)
- 3: Exit → transition to map

**Wiring** (`src/game/main.c`):
- `rf_on_menu_action()` callback handles save/load/exit
- Saves: scene state, player position, inventory, trigger latches
- Loads: restores all state + moves player sprite + restores trigger latches
- Creates `saves/` directory on startup

### 4. Trigger Latch Persistence (`src/game/triggers.{h,c}`)

Added API to save/restore the per-record overlap latches (`g_inside` array):
```c
void rf_triggers_get_latches(uint8_t *out, size_t max);
void rf_triggers_set_latches(const uint8_t *in, size_t count);
```

This preserves "map progress" — which triggers the player has already entered.

### 5. Inventory System (Prototype)

**Status**: Prototype field (no inventory system exists yet in the port)

**Implementation**:
- `rf_save_item` struct: `{item_id u16, count u16}`
- Max 64 items per save
- Seeded with 3 sample items in main.c (turnip seeds, watering can, bread)
- Saved/loaded as part of the save data

**Future Work**: Real inventory system would replace the prototype globals.

## Testing

### Test Suite (`tools/test_savegame.c`)

**Results**: ✅ 21/21 PASS

**Test Coverage**:
1. **Round-trip**: Save → load → compare all fields (15 checks)
   - Scene state, ramp counters, menu cursor, frame count
   - Player position, map ID
   - Inventory (3 items with IDs and counts)
   - Trigger latches (10 entries)

2. **Corrupt file rejection**: Flip a byte in payload → load fails ✓
3. **Truncated file rejection**: Write partial file → load fails ✓
4. **Wrong version rejection**: Change version byte → load fails ✓
5. **Missing file handling**: Load non-existent file → returns false ✓
6. **exists() check**: Returns false for missing file ✓

### Build Verification

- Full project builds clean with `-Wall -Wextra -Werror`
- No warnings or errors
- Executable `build/src/game/rf` links successfully

## Architecture

```
┌─────────────────────────────────────────┐
│  main.c (app layer)                    │
│  - rf_on_menu_action() callback        │
│  - Builds rf_save_data from ctx +      │
│    player + inventory + latches        │
└────────────────┬────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────┐
│  savegame.c (save/load module)         │
│  - rf_savegame_save()                  │
│  - rf_savegame_load()                  │
│  - Format: magic + version + payload   │
│    + FNV-1a checksum                   │
└────────────────┬────────────────────────┘
                 │
                 ↓
┌─────────────────────────────────────────┐
│  File I/O (stdio)                      │
│  saves/rf1_save.dat                    │
└─────────────────────────────────────────┘
```

**Layering**:
- `savegame.c` is platform-independent (no PAL calls)
- `main.c` builds the save data from game context + globals
- `core.h` provides the menu action hook (no dependency on savegame)
- `triggers.c` provides latch accessors for map progress

## Files Modified

**New Files**:
- `src/game/savegame.h` — Save/load API
- `src/game/savegame.c` — Implementation
- `tools/test_savegame.c` — Test suite

**Modified Files**:
- `src/core/core.h` — Added `menu_action` callback to context
- `src/core/core.c` — Initialize menu_action to NULL
- `src/core/scene_machine.c` — Invoke menu_action on A press in MENU
- `src/game/main.c` — Wire save/load callback, player position tracking, inventory seed
- `src/game/triggers.h` — Added latch accessors
- `src/game/triggers.c` — Implemented latch get/set
- `src/game/CMakeLists.txt` — Added savegame.c
- `src/pal/asset.c` — Marked unused function to fix warning

## Usage

### In-Game
1. Press START in map → enter MENU
2. UP/DOWN → move cursor (auto-repeat)
3. A on item 0 → Save game
4. A on item 1 → Load game
5. A on item 3 → Exit to map

### Save File Location
`saves/rf1_save.dat` (relative to working directory)

### Programmatic API
```c
rf_save_data data = {0};
// ... fill data ...
rf_savegame_save(&data, "path/to/save.dat");

rf_save_data loaded;
if (rf_savegame_load(&loaded, "path/to/save.dat")) {
    // ... apply loaded state ...
}
```

## Future Work

1. **Real inventory system**: Replace prototype globals with actual inventory management
2. **Multiple save slots**: Extend format to support slot selection
3. **Save compression**: Add optional zlib compression for large saves
4. **Save encryption**: Optional obfuscation/encryption for anti-cheat
5. **Cloud saves**: Integrate with platform save systems (Steam, etc.)
6. **Original format compatibility**: If the DS save format is ever reversed, add a converter

## Compliance

✅ **No destructive actions** — Only added new files and modified existing code  
✅ **No installations** — Used existing build tools  
✅ **Tests pass** — 21/21 tests passing  
✅ **Builds clean** — No warnings with `-Wall -Wextra -Werror`  
✅ **Documented** — This report + inline code comments + STATE.md/TASKS.md updates

## Conclusion

Task L7 is **COMPLETE**. The save/load system is fully functional, tested, and integrated into the scene machine menu. The new format is robust (checksum validation), the API is clean, and the architecture respects layering (core doesn't depend on game modules). The system is ready for future enhancements like multiple save slots or compression.

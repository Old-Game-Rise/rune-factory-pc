/*
 * Entry point — Task K4: First playable scene prototype.
 *
 * Renders a BG map (ed_bg) with camera panning via arrow keys.
 * Demonstrates: asset loading, rendering, input, camera system.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "core.h"
#include "rf/pal.h"
#include "asset.h"
#include "sprite.h"
#include "triggers.h"
#include "savegame.h"
#include "walkability.h"
#include "collision.h"
#include "map_loader.h"
#include "map_render.h"
#include "model_loader.h"
#include "model_render.h"

#include <sys/stat.h>
#include <sys/types.h>

#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */
#define RF_WINDOW_WIDTH 256
#define RF_WINDOW_HEIGHT 192
#define RF_CAMERA_SPEED 2 /* pixels per frame */
#define RF_TILE_PX 8 /* 1 tile = 8 screen px (record AABB granularity, §13.4) */

/* Task M2: loaded map (walkability + records). NULL when data is absent. */
static rf_map *g_map;
/* Task M2: farm start tile (60,40) — central open-farm area, marked
 * "S=start" in analysis/reports/farm_map_evt2.txt; passability confirmed by
 * tools/verify_m2_warps.py against walkability.c's 2-bpp formula. */
static rf_collision_ent g_ent = { .x = 60, .z = 40, .vx = 0, .vz = 0 };

/* Task M2: path of the currently loaded map (for diagnostics on warp). */
static const char *g_map_path;

/* Clamp a tile coordinate into [0, max-1] (spawn-tile safety). */
static int rf_clamp_tile(int v, int max)
{
    if (v < 0) return 0;
    if (v > max - 1) return max - 1;
    return v;
}

/* Task L8: menu cursor SFX — play a short UI sound on cursor move. */
static void rf_on_menu_cursor_move(int from_item, int to_item, void *user)
{
    (void)from_item; (void)to_item; (void)user;
    rf_audio_play_sfx("converted/audio/STRM_FISH_HIT.wav");
}

/* Task M2: data-driven warp table. Maps (source .map path, evt) ->
 * destination .map path. Only CONFIRMED warps are listed: the destination
 * map file_id is NOT stored in the .map record (the ROM computes it at
 * runtime via the registry 0x020425f8, which has no static consumer —
 * evt_field_trace.md §8.2), so warps cannot be derived from record data
 * alone. This table encodes the mapping confirmed by dynamic trace
 * (evt_field_trace.md §8.6: the farm->house front-door transition loads
 * FARM_ROOM01A, file_id 954). House->farm is NOT record-driven
 * (FARM_ROOM01A has no walkable trigger record — its rec1 is a degenerate
 * spawn marker) and is deferred to event-system RE (M4). */
typedef struct {
    const char *map;  /* source .map path (must match g_map_path exactly) */
    uint8_t evt;      /* trigger evt value on the source map */
    const char *dest; /* destination .map path */
} rf_warp;

static const rf_warp g_warps[] = {
    { "extracted/fs/res/FARM_01_SPRING.map", 2,
      "extracted/fs/res/FARM_ROOM01A.map" },
};

/* Look up the destination for (map_path, evt); NULL if no confirmed warp. */
static const char *rf_warp_lookup(const char *map_path, uint8_t evt)
{
    if (!map_path) {
        return NULL;
    }
    for (size_t i = 0; i < sizeof(g_warps) / sizeof(g_warps[0]); i++) {
        if (strcmp(map_path, g_warps[i].map) == 0 && g_warps[i].evt == evt) {
            return g_warps[i].dest;
        }
    }
    return NULL;
}

/* Interaction callback for the trigger table (Task L4b + M2 warps). */
static void rf_on_trigger(uint8_t evt, uint8_t id, void *user)
{
    (void)user;
    printf("TRIGGER evt=%u id=%u\n", evt, id);
    /* Task L8: play a hit SFX when a trigger fires (event sounds). */
    rf_audio_play_sfx("converted/audio/STRM_FISH_HIT.wav");

    /* Task M2: data-driven warp. Look up (current map, evt) in the warp
     * table (g_warps); only CONFIRMED warps are listed (the destination
     * file_id is not stored in the .map record — evt_field_trace.md §8.2).
     * A trigger with no table entry is a non-warp interaction (sign, crop,
     * ...) or an unconfirmed warp — nothing to do yet (events are M4). */
    const char *dest = rf_warp_lookup(g_map_path, evt);
    if (dest) {
        printf("M2: warp (map=%s evt=%u) -> %s\n", g_map_path, evt, dest);
        rf_map *new_map = rf_map_load(dest);
        if (new_map) {
            rf_map_free(g_map);
            g_map = new_map;
            g_map_path = dest;
            /* Spawn placement (evt_field_trace.md §2.2): the ROM indexes the
             * destination map's record table by the trigger's id and reads
             * spawn_px/spawn_py (/8 -> tile) + facing. Mirror that here; fall
             * back to a passable tile when the record has no spawn data. */
            int sx = 89, sz = 53; /* fallback: passable house-corridor tile */
            for (size_t i = 0; i < g_map->record_count; i++) {
                if (g_map->records[i].id == id &&
                    g_map->records[i].spawn_px && g_map->records[i].spawn_py) {
                    sx = (int)(g_map->records[i].spawn_px / 8);
                    sz = (int)(g_map->records[i].spawn_py / 8);
                    break;
                }
            }
            g_ent.x = rf_clamp_tile(sx, rf_map_width(g_map));
            g_ent.z = rf_clamp_tile(sz, rf_map_height(g_map));
            g_ent.vx = 0;
            g_ent.vz = 0;
            /* Re-wire triggers for the new map (rf_triggers_set also resets
             * the overlap latches, so the farm warp re-fires on re-entry). */
            if (g_map->record_count > 0) {
                rf_triggers_set(g_map->records, g_map->record_count,
                                rf_on_trigger, NULL);
            }
            printf("M2: warped to %s (%dx%d tiles, %zu records, spawn %d,%d)\n",
                   dest, rf_map_width(g_map), rf_map_height(g_map),
                   g_map->record_count, g_ent.x, g_ent.z);
        } else {
            printf("M2: warp failed (%s not found)\n", dest);
        }
    }
}

/* Task L7: persisted player/inventory state (prototype globals; the real
 * game would keep these in the game-context subsystem blocks). */
static int g_player_x = 120;
static int g_player_y = 88;
static rf_sprite *g_player;
static uint32_t g_inventory_count = 3;
static rf_save_item g_inventory[RF_SAVE_INVENTORY_MAX] = {
    { .item_id = 1, .count = 5 },  /* turnip seeds */
    { .item_id = 2, .count = 1 },  /* watering can */
    { .item_id = 7, .count = 2 },  /* bread */
};

/* Task L7: menu action hook — item 0 = Save, 1 = Load, 3 = Exit to map.
 * Item 2 (Options) is a stub. */
static void rf_on_menu_action(rf_game_context *ctx, int item, void *user)
{
    (void)user;
    switch (item) {
    case 0: { /* Save */
        rf_save_data d;
        memset(&d, 0, sizeof(d));
        d.scene_state = ctx->scene_state;
        d.scene_next = ctx->scene_next;
        d.ramp_current = ctx->ramp_current;
        d.ramp_target = ctx->ramp_target;
        d.menu_cursor = ctx->menu_cursor;
        d.frame_count = ctx->frame_count;
        d.player_x = g_player_x;
        d.player_y = g_player_y;
        d.map_id = 0; /* prototype: single map */
        d.inventory_count = g_inventory_count;
        memcpy(d.inventory, g_inventory,
               g_inventory_count * sizeof(rf_save_item));
        d.trigger_count = RF_TRIGGERS_MAX;
        rf_triggers_get_latches(d.trigger_latches, RF_SAVE_LATCH_MAX);
        if (rf_savegame_save(&d, RF_SAVEGAME_PATH_DEFAULT)) {
            printf("SAVE: wrote %s\n", RF_SAVEGAME_PATH_DEFAULT);
        } else {
            printf("SAVE: failed to write %s\n", RF_SAVEGAME_PATH_DEFAULT);
        }
        break;
    }
    case 1: { /* Load */
        rf_save_data d;
        if (!rf_savegame_load(&d, RF_SAVEGAME_PATH_DEFAULT)) {
            printf("LOAD: no valid save at %s\n", RF_SAVEGAME_PATH_DEFAULT);
            break;
        }
        ctx->scene_state = d.scene_state;
        ctx->scene_next = d.scene_next;
        ctx->ramp_current = d.ramp_current;
        ctx->ramp_target = d.ramp_target;
        ctx->menu_cursor = d.menu_cursor;
        ctx->frame_count = d.frame_count;
        g_player_x = d.player_x;
        g_player_y = d.player_y;
        g_inventory_count = d.inventory_count;
        memcpy(g_inventory, d.inventory,
               g_inventory_count * sizeof(rf_save_item));
        rf_triggers_set_latches(d.trigger_latches, d.trigger_count);
        if (g_player) {
            rf_sprite_move(g_player, g_player_x, g_player_y);
        }
        printf("LOAD: restored state (scene=%d, player=%d,%d, items=%u)\n",
               d.scene_state, d.player_x, d.player_y, d.inventory_count);
        break;
    }
    case 3: /* Exit to map */
        ctx->scene_next = 2; /* SCENE_STATE_MAP */
        ctx->ramp_target = 0;
        break;
    default:
        printf("MENU: item %d (stub)\n", item);
        break;
    }
}

int main(int argc, char **argv)
{
    (void)argc;
    (void)argv;

    char err[128];
    if (!rf_pal_init(err, sizeof(err))) {
        fprintf(stderr, "rf: PAL init failed: %s\n", err);
        return 1;
    }

    rf_game_context ctx;
    if (!rf_game_init(&ctx)) {
        fprintf(stderr, "rf: game init failed\n");
        rf_pal_shutdown();
        return 1;
    }

    /* Task L7: wire the menu action hook (save/load/exit) and make sure the
     * save directory exists. */
    ctx.menu_action = rf_on_menu_action;
    ctx.menu_action_user = NULL;
    ctx.menu_cursor_move = rf_on_menu_cursor_move;
    ctx.menu_cursor_move_user = NULL;
    mkdir("saves", 0755); /* ignore error if it already exists */

    /* Task L8: play the map-area BGM once audio is available. If no audio
     * device exists the game keeps running silently. */
    {
        static char const *bgm_paths[] = {
            "converted/audio/Bgm_MAIN_ARC_001.wav",
            "converted/audio/Bgm_MAIN_ARC_000.wav",
        };
        for (size_t i = 0; i < sizeof(bgm_paths) / sizeof(bgm_paths[0]); i++) {
            if (rf_audio_enabled() && rf_audio_play_bgm(bgm_paths[i])) {
                printf("AUDIO: BGM playing (%s)\n", bgm_paths[i]);
                break;
            }
        }
    }

    /* Task L6/L7: Set asset root to project directory and use relative path */
    rf_assets_set_root(".");
    
    /* Load camp_bg03 asset set (256x192 map with actual colors) */
    rf_asset_scene *scene = rf_asset_load("converted/camp_bg03");
    if (!scene) {
        fprintf(stderr, "rf: failed to load camp_bg03 asset\n");
        rf_pal_shutdown();
        return 1;
    }

    /* Camera position (in pixels) */
    int camera_x = 0;
    int camera_y = 0;
    int map_width = 256;   /* camp_bg02 is 256x192 */
    int map_height = 192;

    /* Allocate render buffer (window size) */
    uint8_t *render_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
    if (!render_buffer) {
        fprintf(stderr, "rf: failed to allocate render buffer\n");
        rf_asset_free(scene);
        rf_pal_shutdown();
        return 1;
    }

    /* Task M3d-6: debug 3D model overlay. Loaded lazily on first toggle so a
     * missing/invalid .rfm never blocks the normal game. zbuffer parallels the
     * render buffer (float per pixel). */
    rf_model_file *g_model = NULL;
    float *model_zbuf = (float *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT *
                                        sizeof(float));
    if (!model_zbuf) {
        fprintf(stderr, "rf: failed to allocate model zbuffer\n");
        free(render_buffer);
        rf_asset_free(scene);
        rf_pal_shutdown();
        return 1;
    }
    int model_loaded = 0;

    /* Create player sprite (red 16x16 rectangle at center) */
    rf_sprite *player = rf_sprite_create(g_player_x, g_player_y, 16, 16, 255, 50, 50);
    if (!player) {
        fprintf(stderr, "rf: failed to create player sprite\n");
        free(render_buffer);
        rf_asset_free(scene);
        rf_pal_shutdown();
        return 1;
    }
    g_player = player;

    /* NOTE: sample_triggers removed — real trigger records are wired from the
     * loaded map below (g_map->records). The legacy sample table was a placeholder
     * during Task L4b prototyping. */

    /* Task M2: load a real map (FARM_01_SPRING) with walkability + records.
     * Falls back to the house map if the farm map is missing. */
    const char *map_paths[] = {
        "extracted/fs/res/FARM_01_SPRING.map",
        "extracted/fs/res/FARM_ROOM01A.map",
    };
    for (size_t i = 0; i < sizeof(map_paths) / sizeof(map_paths[0]); i++) {
        g_map = rf_map_load(map_paths[i]);
        if (g_map) {
            g_map_path = map_paths[i];
            printf("M2: loaded map %s (%dx%d tiles, %zu records)\n",
                   map_paths[i], rf_map_width(g_map), rf_map_height(g_map),
                   g_map->record_count);
            break;
        }
    }
    if (!g_map) {
        printf("M2: no map data (extracted/ missing?) — collision/render off\n");
    }

    /* Task M2: wire the real trigger records from the map. */
    if (g_map && g_map->record_count > 0) {
        rf_triggers_set(g_map->records, g_map->record_count, rf_on_trigger, NULL);
        printf("M2: %zu interactable records loaded\n", g_map->record_count);
    }

    printf("Task L3 Prototype: Scene machine + sprite overlay\n");
    printf("Controls:\n");
    printf("  Title state (blue): Press ENTER to go to Map\n");
    printf("  Map state (camp_bg03): Arrow keys = move red sprite, BACKSPACE = Title, ENTER = Menu\n");
    printf("  Menu state: UP/DOWN = cursor (auto-repeat), A = run item "
           "(0=Save, 1=Load, 2=Options, 3=Exit), BACKSPACE = Map\n");
    printf("  ESC = quit\n");
    printf("Red square is the player sprite (16x16)\n");

    /* Main event loop */
    while (!rf_pal_should_quit()) {
        /* Update input state */
        rf_pal_update_input();
        /* Update input state */
        rf_pal_update_input();

        /* Handle camera movement and sprite movement */
        uint32_t keys = rf_pal_keys_held();

        /* Task M3d-6: toggle the debug 3D model overlay with the R key. */
        if (rf_pal_keys_pressed() & RF_KEY_R) {
            if (!model_loaded) {
                char err[128];
                g_model = rf_model_file_load("converted/models/RAGNA.rfm",
                                             err, sizeof(err));
                if (g_model) {
                    model_loaded = 1;
                    printf("M3d-6: loaded RAGNA.rfm (press R to toggle)\n");
                } else {
                    printf("M3d-6: model load failed: %s\n", err);
                }
            } else {
                rf_model_file_free(g_model);
                g_model = NULL;
                model_loaded = 0;
            }
        }
        /* Move player sprite with arrow keys. Task M2: when a map is loaded,
         * movement goes through the collision resolver in tile space (1 tile = 8 px);
         * otherwise the old px clamp applies. */
        int sprite_x, sprite_y;
        rf_sprite_get_pos(player, &sprite_x, &sprite_y);

        if (g_map && ctx.scene_state == 2) {
            /* Build the desired velocity from held keys (±1 tile/frame). */
            g_ent.vx = 0;
            g_ent.vz = 0;
            if (keys & RF_KEY_UP)    g_ent.vz -= 1;
            if (keys & RF_KEY_DOWN)  g_ent.vz += 1;
            if (keys & RF_KEY_LEFT)  g_ent.vx -= 1;
            if (keys & RF_KEY_RIGHT) g_ent.vx += 1;
            rf_collision_resolve(&g_ent, g_map->walk);
            sprite_x = g_ent.x * RF_TILE_PX;
            sprite_y = g_ent.z * RF_TILE_PX;
            g_player_x = sprite_x;
            g_player_y = sprite_y;

            /* Task M2: camera follows the player (centered, clamped to map). */
            int map_px_w = rf_map_width(g_map) * RF_TILE_PX;
            int map_px_h = rf_map_height(g_map) * RF_TILE_PX;
            camera_x = sprite_x - RF_WINDOW_WIDTH / 2;
            camera_y = sprite_y - RF_WINDOW_HEIGHT / 2;
            if (camera_x < 0) camera_x = 0;
            if (camera_y < 0) camera_y = 0;
            if (camera_x > map_px_w - RF_WINDOW_WIDTH) camera_x = map_px_w - RF_WINDOW_WIDTH;
            if (camera_y > map_px_h - RF_WINDOW_HEIGHT) camera_y = map_px_h - RF_WINDOW_HEIGHT;
        } else {
            if (keys & RF_KEY_UP)    sprite_y -= RF_CAMERA_SPEED;
            if (keys & RF_KEY_DOWN)  sprite_y += RF_CAMERA_SPEED;
            if (keys & RF_KEY_LEFT)  sprite_x -= RF_CAMERA_SPEED;
            if (keys & RF_KEY_RIGHT) sprite_x += RF_CAMERA_SPEED;

            /* Clamp sprite to window bounds */
            if (sprite_x < 0) sprite_x = 0;
            if (sprite_y < 0) sprite_y = 0;
            if (sprite_x > RF_WINDOW_WIDTH - 16) sprite_x = RF_WINDOW_WIDTH - 16;
            if (sprite_y > RF_WINDOW_HEIGHT - 16) sprite_y = RF_WINDOW_HEIGHT - 16;

            g_player_x = sprite_x;
            g_player_y = sprite_y;
        }

        rf_sprite_move(player, sprite_x, sprite_y);

        /* Test interactable triggers against the player rect (map state only).
         * Terrain collision is deferred (L4b). */
        if (ctx.scene_state == 2) {
            rf_triggers_update(sprite_x, sprite_y, 16, 16);
        }

        /* Clamp camera to map bounds (map-aware). When a map is loaded, use its
         * dimensions; otherwise fall back to the hardcoded camp_bg03 256×192. */
        {
            int clamp_w = g_map ? rf_map_width(g_map) * RF_TILE_PX : map_width;
            int clamp_h = g_map ? rf_map_height(g_map) * RF_TILE_PX : map_height;
            if (camera_x < 0) camera_x = 0;
            if (camera_y < 0) camera_y = 0;
            if (camera_x > clamp_w - RF_WINDOW_WIDTH) camera_x = clamp_w - RF_WINDOW_WIDTH;
            if (camera_y > clamp_h - RF_WINDOW_HEIGHT) camera_y = clamp_h - RF_WINDOW_HEIGHT;
        }

        /* Begin frame */
        rf_render_begin(0x20, 0x20, 0x20);

        /* Game logic tick */
        rf_game_tick(&ctx);

        /* Render based on scene state */
        if (ctx.scene_state == 1 || ctx.scene_state == 5) {
            /* Title state: show solid color */
            uint8_t *title_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
            for (int i = 0; i < RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT; i++) {
                title_buffer[i * 4 + 0] = 50;   /* R - dark blue */
                title_buffer[i * 4 + 1] = 50;   /* G */
                title_buffer[i * 4 + 2] = 150;  /* B */
                title_buffer[i * 4 + 3] = 255;  /* A */
            }
            rf_render_update_texture(title_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            free(title_buffer);
        } else if (ctx.scene_state == 2) {
            /* Map state: Task M2 — render the real map (walkability grid).
             * Falls back to camp_bg03 if no map data. */
            if (g_map) {
                if (rf_map_render(g_map, render_buffer, RF_WINDOW_WIDTH,
                                  RF_WINDOW_HEIGHT, camera_x, camera_y)) {
                    rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
                }
            } else if (rf_asset_render(scene, render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT, camera_x, camera_y)) {
                rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            }
            /* Task M3d-6: debug 3D model overlay (R to toggle). Renders into
             * the same render_buffer after the map, so the model appears on
             * top of the 2D scene. */
            if (model_loaded && g_model) {
                rf_camera cam = rf_camera_frame_model(g_model, 0,
                                                      RF_WINDOW_WIDTH,
                                                      RF_WINDOW_HEIGHT,
                                                      NULL, NULL);
                rf_model_render(g_model, 0, render_buffer, RF_WINDOW_WIDTH,
                                RF_WINDOW_HEIGHT, model_zbuf, NULL, &cam);
                rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH,
                                         RF_WINDOW_HEIGHT);
            }
        } else {
            /* Other states: show gray */
            uint8_t *gray_buffer = (uint8_t *)malloc(RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT * 4);
            for (int i = 0; i < RF_WINDOW_WIDTH * RF_WINDOW_HEIGHT; i++) {
                gray_buffer[i * 4 + 0] = 128;  /* R */
                gray_buffer[i * 4 + 1] = 128;  /* G */
                gray_buffer[i * 4 + 2] = 128;  /* B */
                gray_buffer[i * 4 + 3] = 255;  /* A */
            }
            rf_render_update_texture(gray_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            free(gray_buffer);
        }
        
        /* Render sprites on top (only in map state) */
        if (ctx.scene_state == 2) {
            rf_sprite_render_all(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
            rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
        }

        /* Present frame */
        rf_render_end();

        /* Wait for next frame */
        rf_pal_wait_frame(RF_FRAME_PERIOD_NS);
    }

    free(render_buffer);
    free(model_zbuf);
    if (g_model) {
        rf_model_file_free(g_model);
    }
    rf_sprite_destroy(player);
    rf_asset_free(scene);
    rf_map_free(g_map);
    rf_pal_shutdown();
    return 0;
}

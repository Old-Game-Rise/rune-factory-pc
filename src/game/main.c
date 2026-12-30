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

#include <sys/stat.h>
#include <sys/types.h>

#define RF_FRAME_PERIOD_NS (1000000000ull / 60) /* 60 Hz target */
#define RF_WINDOW_WIDTH 256
#define RF_WINDOW_HEIGHT 192
#define RF_CAMERA_SPEED 2 /* pixels per frame */

/* Task L8: menu cursor SFX — play a short UI sound on cursor move. */
static void rf_on_menu_cursor_move(int from_item, int to_item, void *user)
{
    (void)from_item; (void)to_item; (void)user;
    rf_audio_play_sfx("converted/audio/STRM_FISH_HIT.wav");
}

/* Interaction callback for the trigger table (Task L4b). */
static void rf_on_trigger(uint8_t evt, uint8_t id, void *user)
{
    (void)user;
    printf("TRIGGER evt=%u id=%u\n", evt, id);
    /* Task L8: play a hit SFX when a trigger fires (event sounds). */
    rf_audio_play_sfx("converted/audio/STRM_FISH_HIT.wav");
}

/* Task M1c: terrain walkability layer (the house map FARM_ROOM01A) + the
 * collision resolver. Loaded once; NULL when the data dir is absent. */
static rf_walkability *g_walk;
static rf_collision_ent g_ent = { .x = 82, .z = 55, .vx = 0, .vz = -1 };
#define RF_TILE_PX 8 /* 1 tile = 8 screen px (record AABB granularity, §13.4) */

/* Task M1c: overlay the walkability layer as a semi-transparent tint so the
 * collision geometry is visible: blocked tiles red, passable tiles green.
 * Renders in map state on top of the camp_bg03 backdrop (the house layer is
 * 128x64 tiles = 1024x512 px, larger than the 256x192 window; the camera
 * offset selects the visible region). */
static void rf_render_walkability(uint8_t *buffer, size_t width, size_t height,
                                  int camera_x, int camera_y)
{
    if (!g_walk || !buffer) {
        return;
    }
    int lw = rf_walkability_width(g_walk);
    int lh = rf_walkability_height(g_walk);
    (void)lw; (void)lh; /* dims available for future camera clamping */
    int tx0 = camera_x / RF_TILE_PX;
    int ty0 = camera_y / RF_TILE_PX;
    int tx1 = tx0 + (int)(width / RF_TILE_PX) + 1;
    int ty1 = ty0 + (int)(height / RF_TILE_PX) + 1;
    for (int ty = ty0; ty < ty1; ty++) {
        for (int tx = tx0; tx < tx1; tx++) {
            int pass = rf_walkability_probe(g_walk, tx, ty) == RF_WALK_PASS;
            uint8_t r = pass ? 0 : 200;
            uint8_t g = pass ? 200 : 0;
            uint8_t b = 0;
            int sx = tx * RF_TILE_PX - camera_x;
            int sy = ty * RF_TILE_PX - camera_y;
            for (int py = 0; py < RF_TILE_PX; py++) {
                for (int px = 0; px < RF_TILE_PX; px++) {
                    int bx = sx + px;
                    int by = sy + py;
                    if (bx < 0 || bx >= (int)width ||
                        by < 0 || by >= (int)height) {
                        continue;
                    }
                    size_t off = ((size_t)by * width + bx) * 4;
                    buffer[off + 0] = (buffer[off + 0] + r) / 2;
                    buffer[off + 1] = (buffer[off + 1] + g) / 2;
                    buffer[off + 2] = (buffer[off + 2] + b) / 2;
                }
            }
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

    /* Sample interactable trigger table (Task L4b). Mirrors the RE'd .map
     * record layout (triggers.h). Real .map loading is a follow-up once the
     * ROM/extracted data is available; terrain collision is deferred. */
    static const rf_trigger sample_triggers[] = {
        { .type = 0x01, .x = 200, .y = 90,  .w = 16, .h = 16, .evt = 1, .id = 0 }, /* warp/door */
        { .type = 0x01, .x = 60,  .y = 40,  .w = 16, .h = 16, .evt = 2, .id = 1 }, /* sign */
        { .type = 0x01, .x = 100, .y = 120, .w = 24, .h = 24, .evt = 3, .id = 2 }, /* crop */
        { .type = 0xff, .x = 30,  .y = 150, .w = 16, .h = 16, .evt = 0, .id = 3 }, /* no-interaction */
    };
    rf_triggers_set(sample_triggers, sizeof(sample_triggers) / sizeof(sample_triggers[0]),
                    rf_on_trigger, NULL);

    /* Task M1c: load the real walkability layer (house map). Optional: the
     * game still runs without the extracted data (collision disabled). */
    g_walk = rf_walkability_load("extracted/fs/res/FARM_ROOM01A.map");
    if (g_walk) {
        printf("M1c: walkability layer loaded (%dx%d tiles)\n",
               rf_walkability_width(g_walk), rf_walkability_height(g_walk));
    } else {
        printf("M1c: no walkability layer (extracted/ missing?) — collision off\n");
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
        
        /* Move player sprite with arrow keys. Task M1c: when the walkability
         * layer is loaded, movement goes through the collision resolver in
         * tile space (1 tile = 8 px); otherwise the old px clamp applies. */
        int sprite_x, sprite_y;
        rf_sprite_get_pos(player, &sprite_x, &sprite_y);

        if (g_walk && ctx.scene_state == 2) {
            /* Build the desired velocity from held keys (±1 tile/frame). */
            g_ent.vx = 0;
            g_ent.vz = 0;
            if (keys & RF_KEY_UP)    g_ent.vz -= 1;
            if (keys & RF_KEY_DOWN)  g_ent.vz += 1;
            if (keys & RF_KEY_LEFT)  g_ent.vx -= 1;
            if (keys & RF_KEY_RIGHT) g_ent.vx += 1;
            rf_collision_resolve(&g_ent, g_walk);
            sprite_x = g_ent.x * RF_TILE_PX;
            sprite_y = g_ent.z * RF_TILE_PX;
            g_player_x = sprite_x;
            g_player_y = sprite_y;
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

        /* Clamp camera to map bounds */
        if (camera_x < 0) camera_x = 0;
        if (camera_y < 0) camera_y = 0;
        if (camera_x > map_width - RF_WINDOW_WIDTH) camera_x = map_width - RF_WINDOW_WIDTH;
        if (camera_y > map_height - RF_WINDOW_HEIGHT) camera_y = map_height - RF_WINDOW_HEIGHT;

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
            /* Map state: render camp_bg03 */
            if (rf_asset_render(scene, render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT, camera_x, camera_y)) {
                /* Task M1c: tint the walkability layer over the backdrop. */
                rf_render_walkability(render_buffer, RF_WINDOW_WIDTH,
                                      RF_WINDOW_HEIGHT, camera_x, camera_y);
                rf_render_update_texture(render_buffer, RF_WINDOW_WIDTH, RF_WINDOW_HEIGHT);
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
    rf_sprite_destroy(player);
    rf_asset_free(scene);
    rf_walkability_free(g_walk);
    rf_pal_shutdown();
    return 0;
}

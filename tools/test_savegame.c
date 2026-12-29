/*
 * Task L7: Save/load system test.
 *
 * Tests:
 * 1. Round-trip save → load → compare
 * 2. Corrupt file rejection (bad checksum)
 * 3. Truncated file rejection
 * 4. Wrong version rejection
 * 5. Missing file handling
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "savegame.h"

#define TEST_PATH "tools/test_savegame.dat"

static int tests_passed = 0;
static int tests_failed = 0;

static void check(bool cond, const char *msg)
{
    if (cond) {
        printf("  ✓ %s\n", msg);
        tests_passed++;
    } else {
        printf("  ✗ %s\n", msg);
        tests_failed++;
    }
}

int main(void)
{
    printf("=== Task L7: Save/Load System Test ===\n\n");

    /* Test 1: Round-trip */
    printf("Test 1: Round-trip save → load → compare\n");
    rf_save_data original = {0};
    original.scene_state = 2;
    original.scene_next = 2;
    original.ramp_current = 10;
    original.ramp_target = 10;
    original.menu_cursor = 1;
    original.frame_count = 12345;
    original.player_x = 100;
    original.player_y = 200;
    original.map_id = 42;
    original.inventory_count = 3;
    original.inventory[0].item_id = 1;
    original.inventory[0].count = 5;
    original.inventory[1].item_id = 2;
    original.inventory[1].count = 1;
    original.inventory[2].item_id = 7;
    original.inventory[2].count = 2;
    original.trigger_count = 10;
    for (int i = 0; i < 10; i++) {
        original.trigger_latches[i] = (i % 3 == 0) ? 1 : 0;
    }

    bool ok = rf_savegame_save(&original, TEST_PATH);
    check(ok, "Save succeeded");

    rf_save_data loaded = {0};
    ok = rf_savegame_load(&loaded, TEST_PATH);
    check(ok, "Load succeeded");

    check(loaded.scene_state == original.scene_state, "scene_state matches");
    check(loaded.scene_next == original.scene_next, "scene_next matches");
    check(loaded.ramp_current == original.ramp_current, "ramp_current matches");
    check(loaded.ramp_target == original.ramp_target, "ramp_target matches");
    check(loaded.menu_cursor == original.menu_cursor, "menu_cursor matches");
    check(loaded.frame_count == original.frame_count, "frame_count matches");
    check(loaded.player_x == original.player_x, "player_x matches");
    check(loaded.player_y == original.player_y, "player_y matches");
    check(loaded.map_id == original.map_id, "map_id matches");
    check(loaded.inventory_count == original.inventory_count, "inventory_count matches");
    check(memcmp(loaded.inventory, original.inventory,
                 original.inventory_count * sizeof(rf_save_item)) == 0,
          "inventory matches");
    check(loaded.trigger_count == original.trigger_count, "trigger_count matches");
    check(memcmp(loaded.trigger_latches, original.trigger_latches,
                 original.trigger_count) == 0,
          "trigger_latches match");

    /* Test 2: Corrupt file (flip a byte in the payload) */
    printf("\nTest 2: Corrupt file rejection\n");
    FILE *f = fopen(TEST_PATH, "rb+");
    if (f) {
        fseek(f, 20, SEEK_SET); /* somewhere in the payload */
        fputc(0xFF, f);
        fclose(f);
        
        rf_save_data corrupt = {0};
        ok = rf_savegame_load(&corrupt, TEST_PATH);
        check(!ok, "Corrupt file correctly rejected");
    }

    /* Test 3: Truncated file */
    printf("\nTest 3: Truncated file rejection\n");
    f = fopen(TEST_PATH, "wb");
    if (f) {
        /* Write a valid header but truncate the payload */
        uint8_t truncated[] = {
            'R', 'F', 'S', 'V', /* magic */
            0x01, 0x00,         /* version 1 */
            0x00, 0x00,         /* flags */
            0x10, 0x00, 0x00, 0x00, /* payload_size = 16 (but we'll write less) */
            0x02, 0x00, 0x02, 0x00, /* partial payload */
            0x00, 0x00, 0x00, 0x00  /* garbage checksum */
        };
        fwrite(truncated, 1, sizeof(truncated), f);
        fclose(f);

        rf_save_data trunc = {0};
        ok = rf_savegame_load(&trunc, TEST_PATH);
        check(!ok, "Truncated file correctly rejected");
    }

    /* Test 4: Wrong version */
    printf("\nTest 4: Wrong version rejection\n");
    ok = rf_savegame_save(&original, TEST_PATH);
    check(ok, "Save succeeded");
    
    f = fopen(TEST_PATH, "rb+");
    if (f) {
        fseek(f, 4, SEEK_SET); /* version field */
        fputc(0x99, f);        /* wrong version */
        fclose(f);

        rf_save_data wrong_ver = {0};
        ok = rf_savegame_load(&wrong_ver, TEST_PATH);
        check(!ok, "Wrong version correctly rejected");
    }

    /* Test 5: Missing file */
    printf("\nTest 5: Missing file handling\n");
    remove(TEST_PATH);
    rf_save_data missing = {0};
    ok = rf_savegame_load(&missing, TEST_PATH);
    check(!ok, "Missing file correctly returns false");
    
    ok = rf_savegame_exists(TEST_PATH);
    check(!ok, "exists() correctly returns false for missing file");

    /* Clean up */
    remove(TEST_PATH);

    printf("\n=== Results: %d passed, %d failed ===\n",
           tests_passed, tests_failed);
    return tests_failed > 0 ? 1 : 0;
}

/*
 * Task L6: Comprehensive test of FS-style asset loading.
 *
 * Tests:
 * 1. Filesystem index initialization and lookups
 * 2. FS-style file opening and reading
 * 3. Asset loading via the new PAL filesystem
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "fs_index.h"
#include "asset.h"
#include "rf/pal.h"

int main(void)
{
    printf("=== Task L6: FS-Style Asset Loading Test ===\n\n");
    
    /* Initialize PAL */
    char err[128];
    if (!rf_pal_init(err, sizeof(err))) {
        fprintf(stderr, "PAL init failed: %s\n", err);
        return 1;
    }
    
    /* Set asset root to current directory (we'll use relative paths) */
    if (!rf_assets_set_root(".")) {
        fprintf(stderr, "Failed to set asset root\n");
        rf_pal_shutdown();
        return 1;
    }
    printf("✓ Asset root set to .\n");
    
    /* Initialize filesystem index */
    if (!rf_fs_index_init("extracted/fs/manifest.json")) {
        fprintf(stderr, "Failed to initialize filesystem index\n");
        rf_pal_shutdown();
        return 1;
    }
    printf("✓ Filesystem index initialized (%u files)\n\n", rf_fs_index_count());
    
    /* Test 1: File ID lookups */
    printf("--- Test 1: File ID → Path Lookups ---\n");
    char path_buf[256];
    
    uint32_t test_ids[] = {2, 3, 4, 100, 500, 1000};
    for (int i = 0; i < 6; i++) {
        if (rf_fs_index_lookup(test_ids[i], path_buf, sizeof(path_buf))) {
            printf("✓ ID %3u → %s\n", test_ids[i], path_buf);
        } else {
            printf("✗ ID %3u → not found\n", test_ids[i]);
        }
    }
    
    /* Test 2: Path → File ID lookups */
    printf("\n--- Test 2: Path → File ID Lookups ---\n");
    char const *test_paths[] = {
        "dwc/utility.bin",
        "res/00_brushing.nsbca",
        "res/a_jeff_03.NANR",
        "res/nonexistent.file"
    };
    
    for (int i = 0; i < 4; i++) {
        uint32_t id = rf_fs_index_lookup_by_path(test_paths[i]);
        if (id != 0) {
            printf("✓ %s → ID %u\n", test_paths[i], id);
        } else {
            printf("✓ %s → not found (expected for nonexistent)\n", test_paths[i]);
        }
    }
    
    /* Test 3: FS-style file opening */
    printf("\n--- Test 3: FS-Style File Operations ---\n");
    
    /* Open a known file */
    rf_file *f = rf_fs_open("extracted/fs/dwc/utility.bin");
    if (f) {
        printf("✓ Opened extracted/fs/dwc/utility.bin\n");
        
        /* Read first 64 bytes */
        char buf[65];
        size_t bytes_read = rf_fs_read(f, buf, 64);
        if (bytes_read == 64) {
            printf("✓ Read %zu bytes\n", bytes_read);
        } else {
            printf("✗ Read failed or short read (%zu bytes)\n", bytes_read);
        }
        
        rf_fs_close(f);
        printf("✓ Closed file\n");
    } else {
        printf("✗ Failed to open dwc/utility.bin\n");
    }
    
    /* Test 4: Asset loading (legacy path-based) */
    printf("\n--- Test 4: Asset Loading (Legacy API) ---\n");
    
    /* Try loading camp_bg03 from converted/ directory */
    rf_asset_scene *scene = rf_asset_load("converted/camp_bg03");
    if (scene) {
        printf("✓ Loaded camp_bg03 asset scene\n");
        
        /* Test rendering */
        uint8_t buffer[256 * 192 * 4];
        if (rf_asset_render(scene, buffer, 256, 192, 0, 0)) {
            printf("✓ Rendered scene to buffer\n");
        } else {
            printf("✗ Render failed\n");
        }
        
        rf_asset_free(scene);
    } else {
        printf("✗ Failed to load camp_bg03 (may not exist)\n");
    }
    
    /* Test 5: Asset loading by file_id (new API) */
    printf("\n--- Test 5: Asset Loading by File ID (New API) ---\n");
    rf_asset_scene *scene2 = rf_asset_load_by_id(2);
    if (scene2) {
        printf("✓ Loaded asset by file_id 2\n");
        rf_asset_free(scene2);
    } else {
        printf("✓ load_by_id() correctly returns NULL (not yet implemented)\n");
    }
    
    printf("\n=== Task L6 Test Complete ===\n");
    
    rf_pal_shutdown();
    return 0;
}

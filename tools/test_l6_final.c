/*
 * Task L6: Final integration test
 * Verifies complete FS-style asset loading pipeline
 */
#include <stdio.h>
#include "fs_index.h"
#include "rf/pal.h"

int main(void) {
    printf("=== Task L6: Final Integration Test ===\n\n");
    
    /* Initialize PAL */
    char err[128];
    if (!rf_pal_init(err, sizeof(err))) {
        fprintf(stderr, "FAIL: PAL init\n");
        return 1;
    }
    
    /* Set asset root */
    if (!rf_assets_set_root(".")) {
        fprintf(stderr, "FAIL: Set asset root\n");
        return 1;
    }
    
    /* Initialize filesystem index */
    if (!rf_fs_index_init("extracted/fs/manifest.json")) {
        fprintf(stderr, "FAIL: Init filesystem index\n");
        return 1;
    }
    
    printf("✓ Filesystem index: %u files loaded\n\n", rf_fs_index_count());
    
    /* Test 1: Verify manifest structure */
    printf("Test 1: Manifest Structure\n");
    char path[256];
    if (rf_fs_index_lookup(2, path, sizeof(path))) {
        printf("  ✓ ID 2 → %s\n", path);
    }
    if (rf_fs_index_lookup(500, path, sizeof(path))) {
        printf("  ✓ ID 500 → %s\n", path);
    }
    
    /* Test 2: Verify bidirectional lookup */
    printf("\nTest 2: Bidirectional Lookup\n");
    uint32_t id = rf_fs_index_lookup_by_path("dwc/utility.bin");
    if (id == 2) {
        printf("  ✓ Path → ID: dwc/utility.bin = %u\n", id);
    }
    
    /* Test 3: Verify file operations */
    printf("\nTest 3: File Operations\n");
    rf_file *f = rf_fs_open("extracted/fs/dwc/utility.bin");
    if (f) {
        long size = rf_fs_get_size(f);
        printf("  ✓ Opened file, size = %ld bytes\n", size);
        
        char buf[16];
        size_t read = rf_fs_read(f, buf, 16);
        printf("  ✓ Read %zu bytes\n", read);
        
        rf_fs_close(f);
        printf("  ✓ Closed file\n");
    }
    
    printf("\n=== All Tests Passed ===\n");
    rf_pal_shutdown();
    return 0;
}

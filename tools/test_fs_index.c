/*
 * Task L6: Test filesystem index and asset loading.
 *
 * Tests file_id → path mapping and FS-style asset loading.
 */
#include <stdio.h>
#include <string.h>
#include "fs_index.h"

int main(void)
{
    printf("=== Task L6: Filesystem Index Test ===\n\n");
    
    /* Initialize filesystem index */
    if (!rf_fs_index_init("extracted/fs/manifest.json")) {
        fprintf(stderr, "ERROR: Failed to initialize filesystem index\n");
        return 1;
    }
    
    printf("✓ Filesystem index initialized\n");
    printf("  Total files: %u\n\n", rf_fs_index_count());
    
    /* Test file_id lookups */
    char path_buf[256];
    
    /* File ID 2: dwc/utility.bin */
    if (rf_fs_index_lookup(2, path_buf, sizeof(path_buf))) {
        printf("✓ File ID 2 → %s\n", path_buf);
    } else {
        printf("✗ File ID 2 not found\n");
    }
    
    /* File ID 3: res/00_brushing.nsbca */
    if (rf_fs_index_lookup(3, path_buf, sizeof(path_buf))) {
        printf("✓ File ID 3 → %s\n", path_buf);
    } else {
        printf("✗ File ID 3 not found\n");
    }
    
    /* File ID 100 (arbitrary) */
    if (rf_fs_index_lookup(100, path_buf, sizeof(path_buf))) {
        printf("✓ File ID 100 → %s\n", path_buf);
    } else {
        printf("✗ File ID 100 not found\n");
    }
    
    /* Test path → file_id lookup */
    uint32_t file_id = rf_fs_index_lookup_by_path("dwc/utility.bin");
    if (file_id != 0) {
        printf("✓ Path 'dwc/utility.bin' → file ID %u\n", file_id);
    } else {
        printf("✗ Path 'dwc/utility.bin' not found\n");
    }
    
    file_id = rf_fs_index_lookup_by_path("res/00_brushing.nsbca");
    if (file_id != 0) {
        printf("✓ Path 'res/00_brushing.nsbca' → file ID %u\n", file_id);
    } else {
        printf("✗ Path 'res/00_brushing.nsbca' not found\n");
    }
    
    /* Test non-existent file */
    file_id = rf_fs_index_lookup_by_path("res/nonexistent.file");
    if (file_id == 0) {
        printf("✓ Non-existent path correctly returns 0\n");
    } else {
        printf("✗ Non-existent path returned ID %u\n", file_id);
    }
    
    printf("\n=== Filesystem Index Test Complete ===\n");
    return 0;
}

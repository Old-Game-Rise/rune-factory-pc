/*
 * Filesystem index implementation — Task L6.
 *
 * Parses extracted/fs/manifest.json and builds a file_id → path index.
 */
#include "fs_index.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <cjson/cJSON.h>

#define RF_MAX_FILES 6000  /* manifest has 5227 files */

typedef struct {
    uint32_t file_id;
    char path[256];  /* e.g., "res/camp_bg03.NCGR" */
} rf_fs_entry;

static rf_fs_entry g_entries[RF_MAX_FILES];
static uint32_t g_entry_count = 0;
static bool g_initialized = false;

bool rf_fs_index_init(char const *manifest_path)
{
    if (g_initialized) {
        return true;  /* Already initialized */
    }
    
    FILE *fp = fopen(manifest_path, "rb");
    if (!fp) {
        fprintf(stderr, "fs_index: cannot open %s\n", manifest_path);
        return false;
    }
    
    /* Read entire file */
    fseek(fp, 0, SEEK_END);
    long size = ftell(fp);
    fseek(fp, 0, SEEK_SET);
    
    char *buffer = (char *)malloc(size + 1);
    if (!buffer) {
        fclose(fp);
        fprintf(stderr, "fs_index: out of memory\n");
        return false;
    }
    
    size_t bytes_read = fread(buffer, 1, size, fp);
    fclose(fp);
    
    if (bytes_read != (size_t)size) {
        free(buffer);
        fprintf(stderr, "fs_index: read error\n");
        return false;
    }
    buffer[size] = '\0';
    
    /* Parse JSON */
    cJSON *root = cJSON_Parse(buffer);
    free(buffer);
    
    if (!root) {
        fprintf(stderr, "fs_index: JSON parse error\n");
        return false;
    }
    
    cJSON *files = cJSON_GetObjectItem(root, "files");
    if (!cJSON_IsArray(files)) {
        cJSON_Delete(root);
        fprintf(stderr, "fs_index: missing 'files' array\n");
        return false;
    }
    
    int num_files = cJSON_GetArraySize(files);
    if (num_files > RF_MAX_FILES) {
        num_files = RF_MAX_FILES;
    }
    
    g_entry_count = 0;
    
    for (int i = 0; i < num_files; i++) {
        cJSON *file = cJSON_GetArrayItem(files, i);
        if (!file) continue;
        
        cJSON *file_id = cJSON_GetObjectItem(file, "file_id");
        cJSON *name = cJSON_GetObjectItem(file, "name");
        cJSON *directory = cJSON_GetObjectItem(file, "directory");
        
        if (!cJSON_IsNumber(file_id) || !cJSON_IsString(name) || !cJSON_IsString(directory)) {
            continue;
        }
        
        uint32_t id = (uint32_t)file_id->valuedouble;
        char const *fname = name->valuestring;
        char const *dir = directory->valuestring;
        
        /* Build path: "directory/name" */
        snprintf(g_entries[g_entry_count].path, 
                 sizeof(g_entries[g_entry_count].path),
                 "%s/%s", dir, fname);
        g_entries[g_entry_count].file_id = id;
        g_entry_count++;
    }
    
    cJSON_Delete(root);
    g_initialized = true;
    
    fprintf(stderr, "fs_index: loaded %u files\n", g_entry_count);
    return true;
}

bool rf_fs_index_lookup(uint32_t file_id, char *path_buf, size_t buf_size)
{
    if (!g_initialized || !path_buf || buf_size == 0) {
        return false;
    }
    
    for (uint32_t i = 0; i < g_entry_count; i++) {
        if (g_entries[i].file_id == file_id) {
            strncpy(path_buf, g_entries[i].path, buf_size - 1);
            path_buf[buf_size - 1] = '\0';
            return true;
        }
    }
    
    return false;
}

uint32_t rf_fs_index_lookup_by_path(char const *path)
{
    if (!g_initialized || !path) {
        return 0;
    }
    
    for (uint32_t i = 0; i < g_entry_count; i++) {
        if (strcmp(g_entries[i].path, path) == 0) {
            return g_entries[i].file_id;
        }
    }
    
    return 0;
}

uint32_t rf_fs_index_count(void)
{
    return g_entry_count;
}

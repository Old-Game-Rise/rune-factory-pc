/*
 * File ID to path mapping — Task L6.
 *
 * Loads extracted/fs/manifest.json and provides file_id → path lookup.
 * This mirrors the NitroSDK FS_FindFile behavior from the original game.
 */
#ifndef RF_FS_INDEX_H
#define RF_FS_INDEX_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Initialize the filesystem index from manifest.json.
 * manifest_path: path to extracted/fs/manifest.json
 * Returns true on success, false on failure. */
bool rf_fs_index_init(char const *manifest_path);

/* Look up a file by ID.
 * file_id: numeric file ID from manifest
 * path_buf: output buffer for path (e.g., "res/camp_bg03.NCGR")
 * buf_size: size of path_buf
 * Returns true if found, false otherwise. */
bool rf_fs_index_lookup(uint32_t file_id, char *path_buf, size_t buf_size);

/* Look up a file by path.
 * path: relative path (e.g., "res/camp_bg03.NCGR")
 * Returns file_id or 0 if not found. */
uint32_t rf_fs_index_lookup_by_path(char const *path);

/* Get total number of files in index. */
uint32_t rf_fs_index_count(void);

#ifdef __cplusplus
} /* extern "C" */
#endif

#endif /* RF_FS_INDEX_H */

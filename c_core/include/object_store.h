
#ifndef MINI_GIT_OBJECT_STORE_H
#define MINI_GIT_OBJECT_STORE_H

#include <stddef.h>
#include <stdint.h>

#include "sha1.h"

/*
 * Store a Git-style blob object in the object database.
 *
 * object_dir - Path to the objects directory (e.g. ".mygit/objects").
 * data       - Blob content.
 * length     - Number of bytes in the content.
 * digest     - Output SHA-1 digest of the stored object.
 *
 * Returns:
 * 0 on success, -1 on failure.
 */
int object_store_blob(
    const char *object_dir,
    const uint8_t *data,
    size_t length,
    uint8_t digest[SHA1_DIGEST_SIZE]
);

#endif

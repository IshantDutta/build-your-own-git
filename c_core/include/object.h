
#ifndef MINI_GIT_OBJECT_H
#define MINI_GIT_OBJECT_H

#include <stddef.h>
#include <stdint.h>

#include "sha1.h"

/*
 * Calculate the Git-style SHA-1 hash of a blob object.
 *
 * data   - Pointer to the blob content.
 * length - Number of bytes in the content.
 * digest - Output buffer of at least SHA1_DIGEST_SIZE bytes.
 */
void object_hash_blob(
    const uint8_t *data,
    size_t length,
    uint8_t digest[SHA1_DIGEST_SIZE]
);

#endif


#ifndef MINI_GIT_SHA1_H
#define MINI_GIT_SHA1_H

#include <stddef.h>
#include <stdint.h>

#define SHA1_DIGEST_SIZE 20

/*
 * Calculate the SHA-1 digest of input data.
 *
 * data   - Input byte sequence.
 * length - Number of input bytes.
 * digest - Output buffer of at least 20 bytes.
 */
void sha1_compute(
    const uint8_t *data,
    size_t length,
    uint8_t digest[SHA1_DIGEST_SIZE]
);

#endif


#include "sha1.h"

#include <string.h>

#define SHA1_BLOCK_SIZE 64

/* Rotate a 32-bit value to the left. */
static uint32_t rotate_left(uint32_t value, uint32_t bits)
{
    return (value << bits) | (value >> (32 - bits));
}

/* Convert four bytes into a 32-bit big-endian word. */
static uint32_t load_big_endian(const uint8_t *data)
{
    return ((uint32_t)data[0] << 24)
         | ((uint32_t)data[1] << 16)
         | ((uint32_t)data[2] << 8)
         | (uint32_t)data[3];
}

/* Process one 512-bit message block. */
static void process_block(
    uint32_t state[5],
    const uint8_t block[SHA1_BLOCK_SIZE]
)
{
    uint32_t words[80];

    for (int i = 0; i < 16; i++) {
        words[i] = load_big_endian(&block[i * 4]);
    }

    for (int i = 16; i < 80; i++) {
        words[i] = rotate_left(
            words[i - 3] ^
            words[i - 8] ^
            words[i - 14] ^
            words[i - 16],
            1
        );
    }

    uint32_t a = state[0];
    uint32_t b = state[1];
    uint32_t c = state[2];
    uint32_t d = state[3];
    uint32_t e = state[4];

    for (int i = 0; i < 80; i++) {
        uint32_t f;
        uint32_t k;

        if (i < 20) {
            f = (b & c) | ((~b) & d);
            k = 0x5A827999;
        }
        else if (i < 40) {
            f = b ^ c ^ d;
            k = 0x6ED9EBA1;
        }
        else if (i < 60) {
            f = (b & c) | (b & d) | (c & d);
            k = 0x8F1BBCDC;
        }
        else {
            f = b ^ c ^ d;
            k = 0xCA62C1D6;
        }

        uint32_t temp =
            rotate_left(a, 5) + f + e + k + words[i];

        e = d;
        d = c;
        c = rotate_left(b, 30);
        b = a;
        a = temp;
    }

    state[0] += a;
    state[1] += b;
    state[2] += c;
    state[3] += d;
    state[4] += e;
}

void sha1_compute(
    const uint8_t *data,
    size_t length,
    uint8_t digest[SHA1_DIGEST_SIZE]
)
{
    uint32_t state[5] = {
        0x67452301,
        0xEFCDAB89,
        0x98BADCFE,
        0x10325476,
        0xC3D2E1F0
    };

    size_t full_blocks = length / SHA1_BLOCK_SIZE;
    size_t remaining = length % SHA1_BLOCK_SIZE;

    /* Process complete 512-bit blocks. */
    for (size_t i = 0; i < full_blocks; i++) {
        process_block(state, &data[i * SHA1_BLOCK_SIZE]);
    }

    /* Prepare the final padded block(s). */
    uint8_t final_blocks[128] = {0};

    if (remaining > 0) {
        memcpy(final_blocks, &data[full_blocks * SHA1_BLOCK_SIZE],
               remaining);
    }

    final_blocks[remaining] = 0x80;

    size_t padded_length =
        (remaining < 56) ? 64 : 128;

    uint64_t bit_length = (uint64_t)length * 8;

    /* Append the original message length in big-endian format. */
    for (int i = 0; i < 8; i++) {
        final_blocks[padded_length - 1 - i] =
            (uint8_t)(bit_length >> (i * 8));
    }

    process_block(state, final_blocks);

    if (padded_length == 128) {
        process_block(state, final_blocks + 64);
    }

    /* Write the final digest in big-endian format. */
    for (int i = 0; i < 5; i++) {
        digest[i * 4]     = (uint8_t)(state[i] >> 24);
        digest[i * 4 + 1] = (uint8_t)(state[i] >> 16);
        digest[i * 4 + 2] = (uint8_t)(state[i] >> 8);
        digest[i * 4 + 3] = (uint8_t)state[i];
    }
}


#include "object.h"

#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/*
 * Calculate the Git-style SHA-1 hash of a blob.
 *
 * Git hashes:
 * "blob " + content length + '\0' + content
 */
void object_hash_blob(
    const uint8_t *data,
    size_t length,
    uint8_t digest[SHA1_DIGEST_SIZE]
)
{
    char header[64];
    char digits[3 * sizeof(size_t) + 1];

    size_t digit_count = 0;
    size_t value = length;

    if (digest == NULL) {
        return;
    }

    if (length > 0 && data == NULL) {
        memset(digest, 0, SHA1_DIGEST_SIZE);
        return;
    }

    /* Convert the content length into decimal digits. */
    do {
        digits[digit_count++] = (char)('0' + value % 10);
        value /= 10;
    } while (value > 0);

    /* Construct the Git blob header. */
    memcpy(header, "blob ", 5);

    for (size_t i = 0; i < digit_count; i++) {
        header[5 + i] = digits[digit_count - 1 - i];
    }

    size_t header_length = 5 + digit_count;

    /* Check for size overflow before allocating memory. */
    if (length > SIZE_MAX - header_length - 1) {
        memset(digest, 0, SHA1_DIGEST_SIZE);
        return;
    }

    size_t total_length = header_length + 1 + length;

    uint8_t *object_data = malloc(total_length);

    if (object_data == NULL) {
        memset(digest, 0, SHA1_DIGEST_SIZE);
        return;
    }

    /* Copy the Git object header. */
    memcpy(object_data, header, header_length);

    /* Add the null separator. */
    object_data[header_length] = '\0';

    /* Append the blob content. */
    if (length > 0) {
        memcpy(
            object_data + header_length + 1,
            data,
            length
        );
    }

    /* Calculate SHA-1 over the complete object. */
    sha1_compute(
        object_data,
        total_length,
        digest
    );

    free(object_data);
}

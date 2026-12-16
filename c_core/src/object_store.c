
#include "object_store.h"
#include "object.h"

#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <zlib.h>

#ifdef _WIN32
#include <direct.h>
#define MAKE_DIRECTORY(path) _mkdir(path)
#else
#include <sys/stat.h>
#define MAKE_DIRECTORY(path) mkdir(path, 0777)
#endif

#define HEX_DIGEST_SIZE (SHA1_DIGEST_SIZE * 2)

/*
 * Create a directory if it does not already exist.
 */
static int ensure_directory(const char *path)
{
    if (MAKE_DIRECTORY(path) == 0) {
        return 0;
    }

    if (errno == EEXIST) {
        return 0;
    }

    return -1;
}

/*
 * Convert a SHA-1 digest into a hexadecimal string.
 */
static void digest_to_hex(
    const uint8_t digest[SHA1_DIGEST_SIZE],
    char hex[HEX_DIGEST_SIZE + 1]
)
{
    static const char digits[] = "0123456789abcdef";

    for (size_t i = 0; i < SHA1_DIGEST_SIZE; i++) {
        hex[i * 2] = digits[digest[i] >> 4];
        hex[i * 2 + 1] = digits[digest[i] & 0x0f];
    }

    hex[HEX_DIGEST_SIZE] = '\0';
}

/*
 * Store a compressed Git-compatible blob object.
 */
int object_store_blob(
    const char *object_dir,
    const uint8_t *data,
    size_t length,
    uint8_t digest[SHA1_DIGEST_SIZE]
)
{
    if (object_dir == NULL || digest == NULL) {
        return -1;
    }

    if (length > 0 && data == NULL) {
        return -1;
    }

    /* Calculate the Git blob SHA-1 hash. */
    object_hash_blob(data, length, digest);

    /*
     * Construct the Git blob header manually.
     * Format: "blob " + decimal length + '\0'
     */
    char header[64];
    char digits[3 * sizeof(size_t) + 1];

    size_t digit_count = 0;
    size_t value = length;

    do {
        digits[digit_count++] = (char)('0' + value % 10);
        value /= 10;
    } while (value > 0);

    memcpy(header, "blob ", 5);

    for (size_t i = 0; i < digit_count; i++) {
        header[5 + i] = digits[digit_count - 1 - i];
    }

    size_t header_length = 5 + digit_count;

    /* Calculate the complete object size safely. */
    size_t total_length = header_length + 1;

    if (length > SIZE_MAX - total_length) {
        return -1;
    }

    total_length += length;

    /* Ensure the object fits in zlib's input size type. */
    if (total_length > ULONG_MAX) {
        return -1;
    }

    /* Allocate the complete uncompressed object. */
    uint8_t *object_data = malloc(total_length);

    if (object_data == NULL) {
        return -1;
    }

    memcpy(object_data, header, header_length);
    object_data[header_length] = '\0';

    if (length > 0) {
        memcpy(
            object_data + header_length + 1,
            data,
            length
        );
    }

    /* Compress the complete object using zlib. */
    uLongf compressed_length = compressBound((uLong)total_length);

    uint8_t *compressed_data = malloc((size_t)compressed_length);

    if (compressed_data == NULL) {
        free(object_data);
        return -1;
    }

    int compression_result = compress2(
        compressed_data,
        &compressed_length,
        object_data,
        (uLong)total_length,
        Z_DEFAULT_COMPRESSION
    );

    free(object_data);

    if (compression_result != Z_OK) {
        free(compressed_data);
        return -1;
    }

    /* Convert the SHA-1 digest into a hexadecimal filename. */
    char hex[HEX_DIGEST_SIZE + 1];
    digest_to_hex(digest, hex);

    /* Create the object database directory. */
    if (ensure_directory(object_dir) != 0) {
        free(compressed_data);
        return -1;
    }

    /* Create the two-character fan-out directory. */
    size_t directory_length = strlen(object_dir);

    if (directory_length > SIZE_MAX - 4) {
        free(compressed_data);
        return -1;
    }

    char *fanout_directory = malloc(directory_length + 4);

    if (fanout_directory == NULL) {
        free(compressed_data);
        return -1;
    }

    snprintf(
        fanout_directory,
        directory_length + 4,
        "%s/%c%c",
        object_dir,
        hex[0],
        hex[1]
    );

    if (ensure_directory(fanout_directory) != 0) {
        free(fanout_directory);
        free(compressed_data);
        return -1;
    }

    /* Construct the final object file path. */
    size_t path_length = strlen(fanout_directory);

    if (path_length > SIZE_MAX - 40) {
        free(fanout_directory);
        free(compressed_data);
        return -1;
    }

    char *object_path = malloc(path_length + 40);

    if (object_path == NULL) {
        free(fanout_directory);
        free(compressed_data);
        return -1;
    }

    snprintf(
        object_path,
        path_length + 40,
        "%s/%s",
        fanout_directory,
        hex + 2
    );

    free(fanout_directory);

    /* Write the compressed object to disk. */
    FILE *file = fopen(object_path, "wb");

    if (file == NULL) {
        free(object_path);
        free(compressed_data);
        return -1;
    }

    int write_success =
        fwrite(compressed_data, 1, (size_t)compressed_length, file)
        == (size_t)compressed_length;

    int close_success = fclose(file) == 0;

    free(object_path);
    free(compressed_data);

    if (!write_success || !close_success) {
        return -1;
    }

    return 0;
}

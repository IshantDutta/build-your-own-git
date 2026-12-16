
#include "object_store.h"
#include "object.h"

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <zlib.h>

#ifdef _WIN32
#include <direct.h>
#define REMOVE_DIRECTORY(path) _rmdir(path)
#else
#include <unistd.h>
#define REMOVE_DIRECTORY(path) rmdir(path)
#endif

#define TEST_OBJECT_DIR "test_object_store_db"
#define HEX_SIZE (SHA1_DIGEST_SIZE * 2)

/* Convert SHA-1 digest into hexadecimal text. */
static void digest_to_hex(
    const uint8_t digest[SHA1_DIGEST_SIZE],
    char hex[HEX_SIZE + 1]
)
{
    static const char digits[] = "0123456789abcdef";

    for (size_t i = 0; i < SHA1_DIGEST_SIZE; i++) {
        hex[i * 2] = digits[digest[i] >> 4];
        hex[i * 2 + 1] = digits[digest[i] & 0x0f];
    }

    hex[HEX_SIZE] = '\0';
}

/*
 * Store an object, read it back, decompress it,
 * and verify its complete Git object contents.
 */
static int test_store_and_verify(
    const uint8_t *data,
    size_t length,
    const char *test_name
)
{
    uint8_t digest[SHA1_DIGEST_SIZE];
    uint8_t expected_digest[SHA1_DIGEST_SIZE];

    if (object_hash_blob(data, length, expected_digest), 0) {
        /* SHA-1 calculation is performed for comparison below. */
    }

    if (object_store_blob(
            TEST_OBJECT_DIR,
            data,
            length,
            digest
        ) != 0) {
        printf("FAIL: %s - object storage failed\n", test_name);
        return 0;
    }

    if (memcmp(digest, expected_digest, SHA1_DIGEST_SIZE) != 0) {
        printf("FAIL: %s - SHA-1 mismatch\n", test_name);
        return 0;
    }

    char hex[HEX_SIZE + 1];
    digest_to_hex(digest, hex);

    char fanout[128];
    char object_path[256];

    snprintf(
        fanout,
        sizeof(fanout),
        "%s/%c%c",
        TEST_OBJECT_DIR,
        hex[0],
        hex[1]
    );

    snprintf(
        object_path,
        sizeof(object_path),
        "%s/%s",
        fanout,
        hex + 2
    );

    FILE *file = fopen(object_path, "rb");

    if (file == NULL) {
        printf("FAIL: %s - object file not found\n", test_name);
        return 0;
    }

    if (fseek(file, 0, SEEK_END) != 0) {
        fclose(file);
        return 0;
    }

    long file_size = ftell(file);

    if (file_size <= 0 || fseek(file, 0, SEEK_SET) != 0) {
        fclose(file);
        return 0;
    }

    uint8_t *compressed = malloc((size_t)file_size);

    if (compressed == NULL) {
        fclose(file);
        return 0;
    }

    size_t bytes_read = fread(compressed, 1, (size_t)file_size, file);
    fclose(file);

    if (bytes_read != (size_t)file_size) {
        free(compressed);
        return 0;
    }

    /* Construct the expected uncompressed Git object. */
    char header[64];

    int header_length = snprintf(
        header,
        sizeof(header),
        "blob %llu",
        (unsigned long long)length
    );

    if (header_length < 0 || (size_t)header_length >= sizeof(header)) {
        free(compressed);
        return 0;
    }

    size_t expected_length = (size_t)header_length + 1 + length;

    uint8_t *expected = malloc(expected_length);

    if (expected == NULL) {
        free(compressed);
        return 0;
    }

    memcpy(expected, header, (size_t)header_length);
    expected[header_length] = '\0';

    if (length > 0) {
        memcpy(expected + header_length + 1, data, length);
    }

    /* Decompress the stored object. */
    uint8_t *decompressed = malloc(expected_length);

    if (decompressed == NULL) {
        free(expected);
        free(compressed);
        return 0;
    }

    uLongf decompressed_length = (uLongf)expected_length;

    int result = uncompress(
        decompressed,
        &decompressed_length,
        compressed,
        (uLong)file_size
    );

    int success =
        result == Z_OK &&
        decompressed_length == expected_length &&
        memcmp(decompressed, expected, expected_length) == 0;

    free(decompressed);
    free(expected);
    free(compressed);

    if (!success) {
        printf("FAIL: %s - decompressed content mismatch\n", test_name);
        return 0;
    }

    printf("PASS: %s\n", test_name);
    return 1;
}

/* Remove an object file and its fan-out directory. */
static void cleanup_object(
    const uint8_t digest[SHA1_DIGEST_SIZE]
)
{
    char hex[HEX_SIZE + 1];
    char fanout[128];
    char object_path[256];

    digest_to_hex(digest, hex);

    snprintf(
        fanout,
        sizeof(fanout),
        "%s/%c%c",
        TEST_OBJECT_DIR,
        hex[0],
        hex[1]
    );

    snprintf(
        object_path,
        sizeof(object_path),
        "%s/%s",
        fanout,
        hex + 2
    );

    remove(object_path);
    REMOVE_DIRECTORY(fanout);
}

int main(void)
{
    int passed = 0;
    int total = 4;

    uint8_t empty_digest[SHA1_DIGEST_SIZE];
    uint8_t text_digest[SHA1_DIGEST_SIZE];
    uint8_t binary_digest[SHA1_DIGEST_SIZE];

    const uint8_t text[] = "Hello Mini Git";

    const uint8_t binary[] = {
        0x00, 0x01, 0x02, 0x7f,
        0x80, 0xfe, 0xff
    };

    if (test_store_and_verify(NULL, 0, "Empty blob storage")) {
        passed++;
        object_hash_blob(NULL, 0, empty_digest);
    }

    if (test_store_and_verify(
            text,
            sizeof(text) - 1,
            "Text blob storage"
        )) {
        passed++;
        object_hash_blob(text, sizeof(text) - 1, text_digest);
    }

    if (test_store_and_verify(
            binary,
            sizeof(binary),
            "Binary blob storage"
        )) {
        passed++;
        object_hash_blob(binary, sizeof(binary), binary_digest);
    }

    if (object_store_blob(
            TEST_OBJECT_DIR,
            NULL,
            10,
            binary_digest
        ) == -1 &&
        object_store_blob(
            TEST_OBJECT_DIR,
            text,
            sizeof(text) - 1,
            NULL
        ) == -1) {
        printf("PASS: Invalid input handling\n");
        passed++;
    } else {
        printf("FAIL: Invalid input handling\n");
    }

    cleanup_object(empty_digest);
    cleanup_object(text_digest);
    cleanup_object(binary_digest);

    REMOVE_DIRECTORY(TEST_OBJECT_DIR);

    printf("\n%d/%d object store tests passed.\n", passed, total);

    return passed == total ? 0 : 1;
}

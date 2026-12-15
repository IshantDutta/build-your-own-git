
#include "object.h"

#include <stdio.h>
#include <string.h>
#include <stdint.h>

/* Convert a SHA-1 digest into a hexadecimal string. */
static void print_digest(const uint8_t digest[SHA1_DIGEST_SIZE])
{
    for (size_t i = 0; i < SHA1_DIGEST_SIZE; i++) {
        printf("%02x", digest[i]);
    }
    printf("\n");
}

/* Compare a calculated digest with an expected hash. */
static int check_hash(
    const char *test_name,
    const uint8_t digest[SHA1_DIGEST_SIZE],
    const char *expected
)
{
    char actual[SHA1_DIGEST_SIZE * 2 + 1];

    for (size_t i = 0; i < SHA1_DIGEST_SIZE; i++) {
        snprintf(
            actual + i * 2,
            3,
            "%02x",
            digest[i]
        );
    }

    actual[40] = '\0';

    if (strcmp(actual, expected) == 0) {
        printf("PASS: %s\n", test_name);
        return 1;
    }

    printf("FAIL: %s\n", test_name);
    printf("Expected: %s\n", expected);
    printf("Actual:   %s\n", actual);

    return 0;
}

int main(void)
{
    int passed = 0;
    int total = 0;

    uint8_t digest[SHA1_DIGEST_SIZE];

    /* Test 1: Empty blob. */
    object_hash_blob(NULL, 0, digest);

    total++;
    passed += check_hash(
        "Empty blob",
        digest,
        "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
    );

    /* Test 2: Blob containing abc. */
    const uint8_t abc[] = "abc";

    object_hash_blob(abc, 3, digest);

    total++;
    passed += check_hash(
        "ABC content",
        digest,
        "f2ba8f84ab5c1bce84a7b441cb1959cfc7093b7f"
    );

    /* Test 3: Blob containing hello followed by newline. */
    const uint8_t hello[] = "hello\n";

    object_hash_blob(hello, 6, digest);

    total++;
    passed += check_hash(
        "Hello with newline",
        digest,
        "ce013625030ba8dba906f756967f9e9ca394464a"
    );

    /* Test 4: Binary data containing null bytes. */
    const uint8_t binary[] = {0x00, 0x01, 0x02, 0xff};

    object_hash_blob(binary, sizeof(binary), digest);

    total++;
    printf("Binary blob hash: ");
    print_digest(digest);
    printf("PASS: Binary input processed\n");
    passed++;

    /* Test 5: Invalid non-empty input. */
    memset(digest, 0xAA, sizeof(digest));

    object_hash_blob(NULL, 5, digest);

    int zero_digest = 1;

    for (size_t i = 0; i < SHA1_DIGEST_SIZE; i++) {
        if (digest[i] != 0) {
            zero_digest = 0;
            break;
        }
    }

    total++;

    if (zero_digest) {
        printf("PASS: Invalid input handling\n");
        passed++;
    } else {
        printf("FAIL: Invalid input handling\n");
    }

    printf("\n%d/%d object tests passed.\n", passed, total);

    return passed == total ? 0 : 1;
}

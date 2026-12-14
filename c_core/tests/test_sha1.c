
#include "sha1.h"

#include <stdio.h>
#include <string.h>

static int check_sha1(
    const char *test_name,
    const uint8_t *data,
    size_t length,
    const char *expected
)
{
    uint8_t digest[SHA1_DIGEST_SIZE];
    char actual[SHA1_DIGEST_SIZE * 2 + 1];

    sha1_compute(data, length, digest);

    for (int i = 0; i < SHA1_DIGEST_SIZE; i++) {
        sprintf(&actual[i * 2], "%02x", digest[i]);
    }

    actual[SHA1_DIGEST_SIZE * 2] = '\0';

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

    /* Test 1: Empty input */
    total++;
    passed += check_sha1(
        "Empty input",
        (const uint8_t *)"",
        0,
        "da39a3ee5e6b4b0d3255bfef95601890afd80709"
    );

    /* Test 2: Standard abc test */
    total++;
    passed += check_sha1(
        "abc",
        (const uint8_t *)"abc",
        3,
        "a9993e364706816aba3e25717850c26c9cd0d89d"
    );

    /* Test 3: Longer input */
    const char *long_input =
        "The quick brown fox jumps over the lazy dog";

    total++;
    passed += check_sha1(
        "Long input",
        (const uint8_t *)long_input,
        strlen(long_input),
        "2fd4e1c67a2d28fced849ee1bb76e7391b93eb12"
    );

    printf("\n%d/%d SHA-1 tests passed.\n", passed, total);

    return (passed == total) ? 0 : 1;
}

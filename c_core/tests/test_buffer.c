
#include "buffer.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static void test_buffer_initialization(void)
{
    ByteBuffer buffer;

    buffer_init(&buffer);

    assert(buffer.data == NULL);
    assert(buffer.length == 0);
    assert(buffer.capacity == 0);

    buffer_free(&buffer);

    printf("PASS: buffer initialization\n");
}

static void test_append_string(void)
{
    ByteBuffer buffer;

    buffer_init(&buffer);

    assert(buffer_append_string(&buffer, "Hello") == 0);

    assert(buffer.length == 5);
    assert(memcmp(buffer.data, "Hello", 5) == 0);

    buffer_free(&buffer);

    printf("PASS: append string\n");
}

static void test_append_binary_data(void)
{
    ByteBuffer buffer;

    const unsigned char bytes[] = {
        0x41, 0x00, 0x42, 0xFF
    };

    buffer_init(&buffer);

    assert(buffer_append(&buffer, bytes, sizeof(bytes)) == 0);

    assert(buffer.length == sizeof(bytes));
    assert(memcmp(buffer.data, bytes, sizeof(bytes)) == 0);

    buffer_free(&buffer);

    printf("PASS: append binary data\n");
}

static void test_automatic_growth(void)
{
    ByteBuffer buffer;

    char data[200];

    memset(data, 'A', sizeof(data));

    buffer_init(&buffer);

    assert(buffer_append(&buffer, data, sizeof(data)) == 0);

    assert(buffer.length == 200);
    assert(buffer.capacity >= 200);

    assert(memcmp(buffer.data, data, sizeof(data)) == 0);

    buffer_free(&buffer);

    printf("PASS: automatic buffer growth\n");
}

static void test_multiple_appends(void)
{
    ByteBuffer buffer;

    buffer_init(&buffer);

    assert(buffer_append_string(&buffer, "Mini ") == 0);
    assert(buffer_append_string(&buffer, "Git") == 0);

    assert(buffer.length == 8);
    assert(memcmp(buffer.data, "Mini Git", 8) == 0);

    buffer_free(&buffer);

    printf("PASS: multiple appends\n");
}

static void test_buffer_cleanup(void)
{
    ByteBuffer buffer;

    buffer_init(&buffer);

    assert(buffer_append_string(&buffer, "Cleanup test") == 0);

    buffer_free(&buffer);

    assert(buffer.data == NULL);
    assert(buffer.length == 0);
    assert(buffer.capacity == 0);

    printf("PASS: buffer cleanup\n");
}

int main(void)
{
    test_buffer_initialization();
    test_append_string();
    test_append_binary_data();
    test_automatic_growth();
    test_multiple_appends();
    test_buffer_cleanup();

    printf("\nAll buffer tests passed!\n");

    return 0;
}

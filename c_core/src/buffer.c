
#include "buffer.h"

#include <stdlib.h>
#include <string.h>

/*
 * Initialize the buffer.
 * No memory is allocated until data is appended.
 */
void buffer_init(ByteBuffer *buffer)
{
    if (buffer == NULL) {
        return;
    }

    buffer->data = NULL;
    buffer->length = 0;
    buffer->capacity = 0;
}

/*
 * Append bytes to the buffer.
 * The buffer grows automatically when required.
 *
 * Returns:
 * 0 on success
 * -1 on failure
 */
int buffer_append(
    ByteBuffer *buffer,
    const void *data,
    size_t length
)
{
    if (buffer == NULL) {
        return -1;
    }

    if (length == 0) {
        return 0;
    }

    if (data == NULL) {
        return -1;
    }

    /* Prevent size_t overflow. */
    if (length > SIZE_MAX - buffer->length) {
        return -1;
    }

    size_t required = buffer->length + length;

    /* Allocate memory only when necessary. */
    if (required > buffer->capacity) {
        size_t new_capacity =
            buffer->capacity == 0 ? 64 : buffer->capacity;

        while (new_capacity < required) {

            if (new_capacity > SIZE_MAX / 2) {
                new_capacity = required;
                break;
            }

            new_capacity *= 2;
        }

        uint8_t *new_data = realloc(
            buffer->data,
            new_capacity
        );

        if (new_data == NULL) {
            return -1;
        }

        buffer->data = new_data;
        buffer->capacity = new_capacity;
    }

    memcpy(
        buffer->data + buffer->length,
        data,
        length
    );

    buffer->length = required;

    return 0;
}

/*
 * Append a null-terminated string.
 * The terminating '\0' is not included.
 */
int buffer_append_string(
    ByteBuffer *buffer,
    const char *string
)
{
    if (string == NULL) {
        return -1;
    }

    return buffer_append(
        buffer,
        string,
        strlen(string)
    );
}

/*
 * Release all allocated memory.
 * Reset the structure to its initial state.
 */
void buffer_free(ByteBuffer *buffer)
{
    if (buffer == NULL) {
        return;
    }

    free(buffer->data);

    buffer->data = NULL;
    buffer->length = 0;
    buffer->capacity = 0;
}

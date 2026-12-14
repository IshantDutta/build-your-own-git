
#ifndef MINI_GIT_BUFFER_H
#define MINI_GIT_BUFFER_H

#include <stddef.h>
#include <stdint.h>

/*
 * A dynamically allocated byte buffer.
 *
 * data     - Pointer to the allocated memory.
 * length   - Number of bytes currently stored.
 * capacity - Total allocated memory.
 */
typedef struct {
    uint8_t *data;
    size_t length;
    size_t capacity;
} ByteBuffer;

/* Initialize an empty buffer. */
void buffer_init(ByteBuffer *buffer);

/* Append bytes to the buffer. Returns 0 on success. */
int buffer_append(
    ByteBuffer *buffer,
    const void *data,
    size_t length
);

/* Append a null-terminated string. */
int buffer_append_string(
    ByteBuffer *buffer,
    const char *string
);

/* Release allocated memory and reset the buffer. */
void buffer_free(ByteBuffer *buffer);

#endif

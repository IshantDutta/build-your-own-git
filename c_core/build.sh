
#!/usr/bin/env bash
set -euo pipefail

CC="${CC:-gcc}"
CFLAGS="-std=c11 -Wall -Wextra -Werror -pedantic"
INCLUDE="-I c_core/include"

echo "Building Mini Git C core..."


echo "Building Mini Git C shared library..."

$CC $CFLAGS $INCLUDE \
    -shared \
    c_core/src/buffer.c \
    c_core/src/object.c \
    c_core/src/object_store.c \
    c_core/src/sha1.c \
    -lz \
    -o c_core/mini_git_core.dll

echo "Mini Git C shared library built successfully."


$CC $CFLAGS $INCLUDE \
    c_core/tests/test_buffer.c \
    c_core/src/buffer.c \
    -o c_core/tests/test_buffer.exe

$CC $CFLAGS $INCLUDE \
    c_core/tests/test_sha1.c \
    c_core/src/sha1.c \
    -o c_core/tests/test_sha1.exe

$CC $CFLAGS $INCLUDE \
    c_core/tests/test_object.c \
    c_core/src/object.c \
    c_core/src/sha1.c \
    -o c_core/tests/test_object.exe

$CC $CFLAGS $INCLUDE \
    c_core/tests/test_object_store.c \
    c_core/src/object_store.c \
    c_core/src/object.c \
    c_core/src/sha1.c \
    -lz \
    -o c_core/tests/test_object_store.exe

echo "All C test executables built successfully."


"""
C-backed SHA-1 implementation for Mini Git.

Uses the native C library when available.
Falls back to Python hashlib if the DLL cannot be loaded.
"""

import ctypes
import hashlib
import os
from pathlib import Path


DIGEST_SIZE = 20

_DLL_DIRECTORY = None
_C_LIBRARY = None



def _load_c_library():
    """Load the Mini Git C library on Windows."""

    global _DLL_DIRECTORY

    if os.name != "nt":
        return None

    project_root = Path(__file__).resolve().parent.parent
    dll_path = project_root / "c_core" / "mini_git_core.dll"

    if not dll_path.is_file():
        return None

    try:
        # Allow developers to specify their own native runtime directory.
        runtime_dir = os.environ.get("MINI_GIT_RUNTIME_DIR")

        if runtime_dir:
            runtime_path = Path(runtime_dir).expanduser()

            if not runtime_path.is_dir():
                return None

            # Keep the directory handle alive while the DLL is in use.
            _DLL_DIRECTORY = os.add_dll_directory(str(runtime_path))

        library = ctypes.CDLL(str(dll_path))

        uint8_pointer = ctypes.POINTER(ctypes.c_uint8)

        library.sha1_compute.argtypes = [
            uint8_pointer,
            ctypes.c_size_t,
            uint8_pointer,
        ]

        library.sha1_compute.restype = None

        return library

    except (OSError, AttributeError):
        _DLL_DIRECTORY = None
        return None


_C_LIBRARY = _load_c_library()


def sha1_digest(data: bytes) -> bytes:
    """
    Calculate SHA-1 using C when available.

    Falls back to hashlib if the native library is unavailable.
    """

    if not isinstance(data, bytes):
        raise TypeError("SHA-1 input must be bytes")

    if _C_LIBRARY is None:
        return hashlib.sha1(data).digest()

    # Allocate a non-null input buffer, including for empty data.
    input_buffer = ctypes.create_string_buffer(
        data,
        len(data) + 1
    )

    output_buffer = (ctypes.c_uint8 * DIGEST_SIZE)()

    _C_LIBRARY.sha1_compute(
        ctypes.cast(
            input_buffer,
            ctypes.POINTER(ctypes.c_uint8)
        ),
        len(data),
        output_buffer
    )

    return bytes(output_buffer)


def sha1_hex(data: bytes) -> str:
    """Return the SHA-1 digest as a hexadecimal string."""

    return sha1_digest(data).hex()


def using_c_backend() -> bool:
    """Return True if the native C library loaded successfully."""

    return _C_LIBRARY is not None

import hashlib
import pytest

from mini_git import c_hash


def test_sha1_hex_matches_hashlib():
    data = b"abc"

    assert c_hash.sha1_hex(data) == hashlib.sha1(data).hexdigest()


def test_sha1_digest_matches_hashlib():
    data = b"Mini Git C backend"

    assert c_hash.sha1_digest(data) == hashlib.sha1(data).digest()


def test_sha1_empty_data():
    assert c_hash.sha1_hex(b"") == hashlib.sha1(b"").hexdigest()


def test_sha1_large_data():
    data = b"Mini Git " * 10000

    assert c_hash.sha1_hex(data) == hashlib.sha1(data).hexdigest()


def test_sha1_rejects_non_bytes():
    with pytest.raises(TypeError):
        c_hash.sha1_hex("abc")


def test_python_fallback(monkeypatch):
    monkeypatch.setattr(c_hash, "_C_LIBRARY", None)

    data = b"fallback test"

    assert c_hash.sha1_digest(data) == hashlib.sha1(data).digest()


def test_c_backend_matches_hashlib():
    if not c_hash.using_c_backend():
        pytest.skip("C backend is unavailable")

    data = b"C backend integration test"

    assert c_hash.sha1_hex(data) == hashlib.sha1(data).hexdigest()
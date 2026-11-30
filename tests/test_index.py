
import json
import pytest

from mini_git.repository import init_repository
from mini_git.index import load_index, save_index, add_file


def test_empty_index(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    assert load_index() == {}


def test_save_and_load_index(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    test_index = {
        "main.py": {
            "mode": "100644",
            "object_hash": "abc123"
        }
    }

    save_index(test_index)

    assert load_index() == test_index


def test_add_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    # Create a sample file
    file_path = tmp_path / "main.py"
    file_path.write_text("print('Hello Mini Git')")

    # Stage the file
    object_hash = add_file("main.py")

    index = load_index()

    assert "main.py" in index
    assert index["main.py"]["object_hash"] == object_hash
    assert index["main.py"]["mode"] == "100644"


def test_add_binary_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    # Create a binary file
    file_path = tmp_path / "image.bin"
    file_path.write_bytes(b"\x00\x01\x02\xFF")

    object_hash = add_file("image.bin")

    index = load_index()

    assert index["image.bin"]["object_hash"] == object_hash


def test_add_missing_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    with pytest.raises(FileNotFoundError):
        add_file("missing.py")


def test_add_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    directory = tmp_path / "src"
    directory.mkdir()

    with pytest.raises(ValueError):
        add_file("src")


def test_add_file_outside_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    outside_file = tmp_path.parent / "outside.py"
    outside_file.write_text("outside")

    with pytest.raises(ValueError):
        add_file(str(outside_file))


def test_add_mygit_internal_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    with pytest.raises(ValueError):
        add_file(".mygit/config")

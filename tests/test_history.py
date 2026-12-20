
from pathlib import Path

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit

from mini_git.history import (
    get_commit_files,
    get_commit_tree_hash,
    read_commit
)


def create_test_commit(tmp_path, monkeypatch):
    """Create a repository with root and nested files."""
    monkeypatch.chdir(tmp_path)

    init_repository()

    # Create a root-level file
    Path("hello.txt").write_bytes(b"Hello Mini Git")

    # Create a nested directory and file
    Path("docs").mkdir()
    Path("docs/notes.txt").write_bytes(b"My project notes")

    # Stage both files
    add_file("hello.txt")
    add_file("docs/notes.txt")

    # Create a commit
    commit_hash = create_commit(
        "Test commit",
        "Test User",
        "test@example.com"
    )

    return commit_hash


def test_get_commit_tree_hash(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    tree_hash = get_commit_tree_hash(commit_hash)

    assert isinstance(tree_hash, str)
    assert len(tree_hash) == 40


def test_get_commit_files_reads_root_file(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    files = get_commit_files(commit_hash)

    assert files["hello.txt"] == b"Hello Mini Git"


def test_get_commit_files_reads_nested_file(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    files = get_commit_files(commit_hash)

    assert files["docs/notes.txt"] == b"My project notes"


def test_get_commit_files_returns_all_files(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    files = get_commit_files(commit_hash)

    assert len(files) == 2
    assert "hello.txt" in files
    assert "docs/notes.txt" in files

def test_read_commit_detects_corrupted_object(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    object_path = (
        Path(".mygit")
        / "objects"
        / commit_hash[:2]
        / commit_hash[2:]
    )

    # Intentionally corrupt the commit object
    object_path.write_bytes(b"corrupted object data")

    # The corrupted object should produce a readable error
    import pytest

    with pytest.raises(
        ValueError,
        match="Corrupted commit object"
    ):
        read_commit(commit_hash)
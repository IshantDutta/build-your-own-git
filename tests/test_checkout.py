
from pathlib import Path

import pytest

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.checkout import restore_commit_files
from mini_git.checkout import check_staging_area_clean
from mini_git.checkout import check_unstaged_changes
from mini_git.checkout import check_untracked_conflicts



def create_test_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_bytes(b"Hello Mini Git")

    Path("docs").mkdir()
    Path("docs/notes.txt").write_bytes(b"My project notes")

    add_file("hello.txt")
    add_file("docs/notes.txt")

    return create_commit(
        "Test commit",
        "Test User",
        "test@example.com"
    )


def test_restore_root_file(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    destination = tmp_path / "restored"

    restore_commit_files(commit_hash, destination)

    assert (destination / "hello.txt").read_bytes() == b"Hello Mini Git"


def test_restore_nested_file(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    destination = tmp_path / "restored"

    restore_commit_files(commit_hash, destination)

    assert (
        destination / "docs" / "notes.txt"
    ).read_bytes() == b"My project notes"


def test_restore_creates_directory_structure(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    destination = tmp_path / "restored"

    restore_commit_files(commit_hash, destination)

    assert (destination / "docs").is_dir()


def test_restore_refuses_nonempty_destination(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    destination = tmp_path / "restored"
    destination.mkdir()
    (destination / "existing.txt").write_text("Do not overwrite")

    with pytest.raises(ValueError, match="must be empty"):
        restore_commit_files(commit_hash, destination)

    assert (destination / "existing.txt").read_text() == "Do not overwrite"


def test_checkout_allows_clean_staging_area(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    assert check_staging_area_clean(commit_hash) is True


def test_checkout_rejects_staged_changes(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    # Modify and stage the existing file
    Path("hello.txt").write_bytes(b"Changed content")
    add_file("hello.txt")

    with pytest.raises(ValueError, match="staged changes"):
        check_staging_area_clean(commit_hash)


def test_checkout_allows_clean_working_tree(tmp_path, monkeypatch):
    create_test_commit(tmp_path, monkeypatch)

    assert check_unstaged_changes() is True


def test_checkout_rejects_unstaged_changes(tmp_path, monkeypatch):
    create_test_commit(tmp_path, monkeypatch)

    # Modify a tracked file without staging it
    Path("hello.txt").write_bytes(b"Unstaged modification")

    with pytest.raises(ValueError, match="unstaged changes"):
        check_unstaged_changes()


def test_checkout_rejects_deleted_tracked_file(tmp_path, monkeypatch):
    create_test_commit(tmp_path, monkeypatch)

    Path("hello.txt").unlink()

    with pytest.raises(ValueError, match="tracked file is missing"):
        check_unstaged_changes()


def test_checkout_rejects_untracked_file_conflict(tmp_path, monkeypatch):
    commit_hash = create_test_commit(tmp_path, monkeypatch)

    # Create a separate target commit containing conflict.txt
    Path("conflict.txt").write_text("Target branch version")
    add_file("conflict.txt")

    from mini_git.commits import create_commit

    target_commit_hash = create_commit(
        "Add conflict file",
        "Test User",
        "test@example.com"
    )

    # Remove it from the index to simulate an untracked local file
    from mini_git.index import load_index, save_index

    index = load_index()
    del index["conflict.txt"]
    save_index(index)

    with pytest.raises(ValueError, match="untracked files"):
        check_untracked_conflicts(target_commit_hash)


from pathlib import Path

import pytest

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.checkout import restore_commit_files
from mini_git.checkout import check_staging_area_clean
from mini_git.checkout import check_unstaged_changes
from mini_git.checkout import check_untracked_conflicts
from mini_git.checkout import restore_working_directory
from mini_git.index import load_index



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

def test_restore_working_directory_updates_file(tmp_path, monkeypatch):
    initial_commit = create_test_commit(tmp_path, monkeypatch)

    # Create a second version of the file
    Path("hello.txt").write_bytes(b"Updated content")
    add_file("hello.txt")

    target_commit = create_commit(
        "Update hello.txt",
        "Test User",
        "test@example.com"
    )

    # Return the working directory to the initial commit
    restore_working_directory(initial_commit)

    # Restore the second commit
    restore_working_directory(target_commit)

    assert Path("hello.txt").read_bytes() == b"Updated content"


def test_restore_working_directory_adds_new_file(tmp_path, monkeypatch):
    initial_commit = create_test_commit(tmp_path, monkeypatch)

    Path("new.txt").write_bytes(b"New file")
    add_file("new.txt")

    target_commit = create_commit(
        "Add new file",
        "Test User",
        "test@example.com"
    )

    restore_working_directory(initial_commit)
    restore_working_directory(target_commit)

    assert Path("new.txt").read_bytes() == b"New file"


def test_restore_working_directory_updates_index(tmp_path, monkeypatch):
    initial_commit = create_test_commit(tmp_path, monkeypatch)

    Path("hello.txt").write_bytes(b"Updated content")
    add_file("hello.txt")

    target_commit = create_commit(
        "Update file",
        "Test User",
        "test@example.com"
    )

    restore_working_directory(initial_commit)
    restore_working_directory(target_commit)

    index = load_index()

    assert "hello.txt" in index
    assert index["hello.txt"]["object_hash"]

def test_restore_working_directory_deletes_removed_file(tmp_path, monkeypatch):
    initial_commit = create_test_commit(tmp_path, monkeypatch)

    # Delete a tracked file and create a new commit
    Path("hello.txt").unlink()

    from mini_git.index import load_index, save_index

    index = load_index()
    del index["hello.txt"]
    save_index(index)

    target_commit = create_commit(
        "Delete hello.txt",
        "Test User",
        "test@example.com"
    )

    restore_working_directory(initial_commit)
    restore_working_directory(target_commit)

    assert not Path("hello.txt").exists()



def test_restore_working_directory_rolls_back_on_failure(
    tmp_path, monkeypatch
):
    # Create the original commit
    initial_commit = create_test_commit(tmp_path, monkeypatch)

    # Create a second commit with changed content
    Path("hello.txt").write_bytes(b"Updated content")
    add_file("hello.txt")

    target_commit = create_commit(
        "Update hello.txt",
        "Test User",
        "test@example.com"
    )

    # Restore the original commit first
    restore_working_directory(initial_commit)

    original_index = load_index()

    # Save the original write_bytes method
    original_write_bytes = Path.write_bytes
    failure_triggered = False

    # Simulate a failure when writing the updated file
    def fail_once(path, data):
        nonlocal failure_triggered

        if (
            path == Path("hello.txt")
            and data == b"Updated content"
            and not failure_triggered
        ):
            failure_triggered = True
            raise OSError("Simulated file write failure")

        return original_write_bytes(path, data)

    monkeypatch.setattr(Path, "write_bytes", fail_once)

    # Restoration should fail, but rollback should recover the original
    with pytest.raises(OSError, match="Simulated file write failure"):
        restore_working_directory(target_commit)

    # Verify original file contents were recovered
    assert Path("hello.txt").read_bytes() == b"Hello Mini Git"

    # Verify the original index was recovered
    assert load_index() == original_index


def test_validate_path_rejects_parent_traversal():
    from mini_git.checkout import validate_working_tree_path

    with pytest.raises(ValueError, match="Invalid file path"):
        validate_working_tree_path("../outside.txt")


def test_validate_path_rejects_mygit_directory():
    from mini_git.checkout import validate_working_tree_path

    with pytest.raises(ValueError, match="Invalid file path"):
        validate_working_tree_path(".mygit/config")


def test_validate_path_rejects_backslash():
    from mini_git.checkout import validate_working_tree_path

    with pytest.raises(ValueError, match="Invalid file path"):
        validate_working_tree_path("docs\\outside.txt")


def test_validate_path_rejects_symlink_parent(tmp_path, monkeypatch):
    from mini_git.checkout import validate_working_tree_path

    monkeypatch.chdir(tmp_path)

    outside = tmp_path / "outside"
    outside.mkdir()

    link = tmp_path / "linked"

    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Symbolic links are not supported")

    with pytest.raises(ValueError, match="symbolic link"):
        validate_working_tree_path("linked/secret.txt")

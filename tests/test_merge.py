
from pathlib import Path

import pytest

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.branches import create_branch, switch_branch
from mini_git.merge import merge_file_changes
from mini_git.merge import merge_commit_snapshots
from mini_git.merge import apply_merge_result
from mini_git.objects import git_object_hash
from mini_git.merge import (
    create_conflict_content,
    write_conflict_markers
)


from mini_git.merge import (
    get_commit_parents,
    find_common_ancestor
)

from mini_git.merge import (
    classify_file_change,
    compare_commit_snapshots
)


def create_diverged_branches(tmp_path, monkeypatch):
    """Create main and feature branches with separate commits."""

    monkeypatch.chdir(tmp_path)

    init_repository()

    # Create the initial commit on main
    Path("hello.txt").write_text("Initial content")
    add_file("hello.txt")

    initial_commit = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    # Create feature branch
    create_branch("feature")

    # Make a commit on feature
    switch_branch("feature")

    Path("hello.txt").write_text("Feature content")
    add_file("hello.txt")

    feature_commit = create_commit(
        "Feature update",
        "Test User",
        "test@example.com"
    )

    # Return to main
    switch_branch("main")

    # Make a separate commit on main
    Path("main.txt").write_text("Main content")
    add_file("main.txt")

    main_commit = create_commit(
        "Main update",
        "Test User",
        "test@example.com"
    )

    return initial_commit, feature_commit, main_commit


def test_initial_commit_has_no_parents(tmp_path, monkeypatch):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    assert get_commit_parents(initial) == []


def test_commit_parent_is_detected(tmp_path, monkeypatch):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    assert get_commit_parents(feature) == [initial]
    assert get_commit_parents(main) == [initial]


def test_find_common_ancestor(tmp_path, monkeypatch):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    common_ancestor = find_common_ancestor(feature, main)

    assert common_ancestor == initial


def test_same_commit_is_its_own_common_ancestor(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    assert find_common_ancestor(initial, initial) == initial


def test_find_common_ancestor_rejects_invalid_hash():
    with pytest.raises(ValueError, match="Invalid commit hash"):
        find_common_ancestor("invalid", "also-invalid")


def test_classify_file_change():
    assert classify_file_change(None, None) == "unchanged"
    assert classify_file_change(None, b"New file") == "added"
    assert classify_file_change(b"Old file", None) == "deleted"
    assert classify_file_change(b"Old", b"New") == "modified"
    assert classify_file_change(b"Same", b"Same") == "unchanged"


def test_compare_commit_snapshots(tmp_path, monkeypatch):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    comparison = compare_commit_snapshots(
        initial,
        main,
        feature
    )

    # hello.txt was modified on feature
    assert comparison["hello.txt"]["ours_change"] == "unchanged"
    assert comparison["hello.txt"]["theirs_change"] == "modified"

    # main.txt was added on main
    assert comparison["main.txt"]["ours_change"] == "added"
    assert comparison["main.txt"]["theirs_change"] == "unchanged"


def test_compare_snapshots_detects_deleted_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("Original content")
    add_file("hello.txt")

    initial = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    create_branch("feature")

    # Delete the file on main
    Path("hello.txt").unlink()

    from mini_git.index import load_index, save_index

    index = load_index()
    del index["hello.txt"]
    save_index(index)

    main = create_commit(
        "Delete hello.txt",
        "Test User",
        "test@example.com"
    )

    comparison = compare_commit_snapshots(
        initial,
        main,
        initial
    )

    assert comparison["hello.txt"]["ours_change"] == "deleted"
    assert comparison["hello.txt"]["theirs_change"] == "unchanged"


def test_merge_file_changes():
    # Only incoming branch changed the file
    assert merge_file_changes(
        b"A", b"A", b"B"
    ) == {
        "status": "merged",
        "content": b"B"
    }

    # Only current branch changed the file
    assert merge_file_changes(
        b"A", b"B", b"A"
    ) == {
        "status": "merged",
        "content": b"B"
    }

    # Both branches made the same change
    assert merge_file_changes(
        b"A", b"B", b"B"
    ) == {
        "status": "merged",
        "content": b"B"
    }

    # Both branches changed the file differently
    assert merge_file_changes(
        b"A", b"B", b"C"
    ) == {
        "status": "conflict",
        "content": None
    }

    # Both branches deleted the file
    assert merge_file_changes(
        b"A", None, None
    ) == {
        "status": "merged",
        "content": None
    }

    # Current branch deleted, incoming branch unchanged
    assert merge_file_changes(
        b"A", None, b"A"
    ) == {
        "status": "merged",
        "content": None
    }

    # Incoming branch deleted, current branch unchanged
    assert merge_file_changes(
        b"A", b"A", None
    ) == {
        "status": "merged",
        "content": None
    }

    # One branch deleted while the other modified
    assert merge_file_changes(
        b"A", None, b"B"
    ) == {
        "status": "conflict",
        "content": None
    }


def test_merge_identical_new_files():
    result = merge_file_changes(
        None,
        b"New file",
        b"New file"
    )

    assert result == {
        "status": "merged",
        "content": b"New file"
    }


def test_merge_different_new_files():
    result = merge_file_changes(
        None,
        b"Version one",
        b"Version two"
    )

    assert result == {
        "status": "conflict",
        "content": None
    }


def test_merge_commit_snapshots_merges_independent_changes(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    result = merge_commit_snapshots(
        initial,
        main,
        feature
    )

    assert result["merged_files"]["hello.txt"] == b"Feature content"
    assert result["merged_files"]["main.txt"] == b"Main content"
    assert result["deleted_files"] == []
    assert result["conflicts"] == []


def test_merge_commit_snapshots_detects_conflicts(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    # Make a conflicting change on main
    Path("hello.txt").write_text("Main branch content")
    add_file("hello.txt")

    main = create_commit(
        "Modify hello on main",
        "Test User",
        "test@example.com"
    )

    result = merge_commit_snapshots(
        initial,
        main,
        feature
    )

    assert "hello.txt" in result["conflicts"]
    assert "main.txt" in result["merged_files"]


def test_merge_commit_snapshots_detects_deletions(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    Path("hello.txt").write_text("Original content")
    add_file("hello.txt")

    initial = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    # Delete the file on the current branch
    Path("hello.txt").unlink()

    from mini_git.index import load_index, save_index

    index = load_index()
    del index["hello.txt"]
    save_index(index)

    main = create_commit(
        "Delete hello",
        "Test User",
        "test@example.com"
    )

    result = merge_commit_snapshots(
        initial,
        main,
        initial
    )

    assert result["deleted_files"] == ["hello.txt"]
    assert result["conflicts"] == []
    assert "hello.txt" not in result["merged_files"]


def test_apply_merge_result_updates_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    Path("hello.txt").write_bytes(b"Old content")
    add_file("hello.txt")

    result = {
        "merged_files": {
            "hello.txt": b"New content"
        },
        "deleted_files": [],
        "conflicts": []
    }

    count = apply_merge_result(result)

    assert count == 1
    assert Path("hello.txt").read_bytes() == b"New content"


def test_apply_merge_result_adds_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    result = {
        "merged_files": {
            "docs/notes.txt": b"New notes"
        },
        "deleted_files": [],
        "conflicts": []
    }

    apply_merge_result(result)

    assert Path("docs/notes.txt").read_bytes() == b"New notes"


def test_apply_merge_result_deletes_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    Path("hello.txt").write_bytes(b"Old content")
    add_file("hello.txt")

    result = {
        "merged_files": {},
        "deleted_files": ["hello.txt"],
        "conflicts": []
    }

    apply_merge_result(result)

    assert not Path("hello.txt").exists()


def test_apply_merge_result_rejects_conflicts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    Path("hello.txt").write_bytes(b"Original")
    original = Path("hello.txt").read_bytes()

    result = {
        "merged_files": {},
        "deleted_files": [],
        "conflicts": ["hello.txt"]
    }

    with pytest.raises(ValueError, match="unresolved conflicts"):
        apply_merge_result(result)

    assert Path("hello.txt").read_bytes() == original


def test_apply_merge_result_updates_index(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    result = {
        "merged_files": {
            "hello.txt": b"Merged content"
        },
        "deleted_files": [],
        "conflicts": []
    }

    apply_merge_result(result)

    from mini_git.index import load_index

    index = load_index()

    expected_hash = git_object_hash(
        b"Merged content",
        "blob"
    )

    assert index["hello.txt"]["object_hash"] == expected_hash


def test_create_conflict_content():
    result = create_conflict_content(
        b"Our version",
        b"Their version"
    )

    expected = (
        b"<<<<<<< HEAD\n"
        b"Our version\n"
        b"=======\n"
        b"Their version\n"
        b">>>>>>> MERGE_HEAD\n"
    )

    assert result == expected


def test_create_conflict_content_rejects_binary():
    with pytest.raises(ValueError, match="Binary files"):
        create_conflict_content(
            b"Text content",
            b"\x00\x01\x02"
        )


def test_write_conflict_markers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    Path("hello.txt").write_bytes(b"Our version")

    comparison = {
        "hello.txt": {
            "base": b"Original",
            "ours": b"Our version",
            "theirs": b"Their version"
        }
    }

    count = write_conflict_markers(
        comparison,
        ["hello.txt"]
    )

    assert count == 1

    content = Path("hello.txt").read_bytes()

    assert b"<<<<<<< HEAD" in content
    assert b"Our version" in content
    assert b"Their version" in content
    assert b">>>>>>> MERGE_HEAD" in content


def test_write_conflict_markers_rejects_binary(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)

    Path("image.bin").write_bytes(b"\x00\x01")

    comparison = {
        "image.bin": {
            "base": b"\x00",
            "ours": b"\x00\x01",
            "theirs": b"\x00\x02"
        }
    }

    with pytest.raises(ValueError, match="Binary files"):
        write_conflict_markers(
            comparison,
            ["image.bin"]
        )

    assert Path("image.bin").read_bytes() == b"\x00\x01"

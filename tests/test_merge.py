
from pathlib import Path

import pytest

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.branches import create_branch, switch_branch
from mini_git.index import load_index, save_index
from mini_git.objects import git_object_hash
from mini_git.merge import continue_merge
from mini_git.merge import start_merge
from mini_git.merge import abort_merge
from mini_git.repository import init_repository, set_config
from mini_git.commands import execute_command


from mini_git.merge import (
    write_merge_state,
    read_merge_state,
    clear_merge_state
)

from mini_git.merge import (
    get_commit_parents,
    find_common_ancestor,
    classify_file_change,
    compare_commit_snapshots,
    merge_file_changes,
    merge_commit_snapshots,
    apply_merge_result,
    create_conflict_content,
    write_conflict_markers,
    has_conflict_markers,
    contains_conflict_markers,
    mark_conflict_resolved
)


def create_diverged_branches(tmp_path, monkeypatch):
    """Create main and feature branches with separate commits."""

    monkeypatch.chdir(tmp_path)
    init_repository()

    # Initial commit on main
    Path("hello.txt").write_text("Initial content")
    add_file("hello.txt")

    initial_commit = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    create_branch("feature")

    # Modify file on feature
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

    Path("main.txt").write_text("Main content")
    add_file("main.txt")

    main_commit = create_commit(
        "Main update",
        "Test User",
        "test@example.com"
    )

    return initial_commit, feature_commit, main_commit


# -----------------------------------------
# Common ancestor tests
# -----------------------------------------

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

    assert find_common_ancestor(feature, main) == initial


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


# -----------------------------------------
# Snapshot comparison tests
# -----------------------------------------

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

    assert comparison["hello.txt"]["ours_change"] == "unchanged"
    assert comparison["hello.txt"]["theirs_change"] == "modified"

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

    Path("hello.txt").unlink()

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


# -----------------------------------------
# Three-way file merge tests
# -----------------------------------------

def test_merge_file_changes():
    assert merge_file_changes(
        b"A", b"A", b"B"
    ) == {
        "status": "merged",
        "content": b"B"
    }

    assert merge_file_changes(
        b"A", b"B", b"A"
    ) == {
        "status": "merged",
        "content": b"B"
    }

    assert merge_file_changes(
        b"A", b"B", b"B"
    ) == {
        "status": "merged",
        "content": b"B"
    }

    assert merge_file_changes(
        b"A", b"B", b"C"
    ) == {
        "status": "conflict",
        "content": None
    }

    assert merge_file_changes(
        b"A", None, None
    ) == {
        "status": "merged",
        "content": None
    }

    assert merge_file_changes(
        b"A", None, b"A"
    ) == {
        "status": "merged",
        "content": None
    }

    assert merge_file_changes(
        b"A", b"A", None
    ) == {
        "status": "merged",
        "content": None
    }

    assert merge_file_changes(
        b"A", None, b"B"
    ) == {
        "status": "conflict",
        "content": None
    }


def test_merge_identical_new_files():
    assert merge_file_changes(
        None, b"New file", b"New file"
    ) == {
        "status": "merged",
        "content": b"New file"
    }


def test_merge_different_new_files():
    assert merge_file_changes(
        None, b"Version one", b"Version two"
    ) == {
        "status": "conflict",
        "content": None
    }


# -----------------------------------------
# Repository-wide merge analysis tests
# -----------------------------------------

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

    Path("hello.txt").unlink()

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


# -----------------------------------------
# Applying merge results tests
# -----------------------------------------

def test_apply_merge_result_updates_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    Path("hello.txt").write_bytes(b"Old content")
    add_file("hello.txt")

    result = {
        "merged_files": {"hello.txt": b"New content"},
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
        "merged_files": {"docs/notes.txt": b"New notes"},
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
        "merged_files": {"hello.txt": b"Merged content"},
        "deleted_files": [],
        "conflicts": []
    }

    apply_merge_result(result)

    index = load_index()

    expected_hash = git_object_hash(
        b"Merged content",
        "blob"
    )

    assert index["hello.txt"]["object_hash"] == expected_hash


# -----------------------------------------
# Conflict marker generation tests
# -----------------------------------------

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


# -----------------------------------------
# Conflict detection and resolution tests
# -----------------------------------------

def test_has_conflict_markers():
    content = (
        b"<<<<<<< HEAD\n"
        b"Our content\n"
        b"=======\n"
        b"Their content\n"
        b">>>>>>> MERGE_HEAD\n"
    )

    assert has_conflict_markers(content) is True


def test_has_no_conflict_markers():
    content = b"This is the resolved content.\n"

    assert has_conflict_markers(content) is False


def test_contains_conflict_markers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    Path("hello.txt").write_bytes(
        b"<<<<<<< HEAD\nOur version\n=======\n"
        b"Their version\n>>>>>>> MERGE_HEAD\n"
    )

    assert contains_conflict_markers("hello.txt") is True


def test_mark_conflict_resolved_rejects_unresolved_file(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    conflict_content = (
        b"<<<<<<< HEAD\n"
        b"Our content\n"
        b"=======\n"
        b"Their content\n"
        b">>>>>>> MERGE_HEAD\n"
    )

    Path("hello.txt").write_bytes(conflict_content)

    with pytest.raises(ValueError, match="conflict markers remain"):
        mark_conflict_resolved("hello.txt")


def test_mark_conflict_resolved_stages_file(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    resolved_content = b"This is my manually resolved version.\n"
    Path("hello.txt").write_bytes(resolved_content)

    mark_conflict_resolved("hello.txt")

    index = load_index()

    expected_hash = git_object_hash(
        resolved_content,
        "blob"
    )

    assert index["hello.txt"]["object_hash"] == expected_hash


# -----------------------------------------
# Persistent merge state tests
# -----------------------------------------

def test_write_and_read_merge_state(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    ours = "a" * 40
    theirs = "b" * 40
    base = "c" * 40

    write_merge_state(ours, theirs, base)

    state = read_merge_state()

    assert state == {
        "ours": ours,
        "theirs": theirs,
        "base": base
    }


def test_write_merge_state_rejects_existing_state(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    write_merge_state(
        "a" * 40,
        "b" * 40,
        "c" * 40
    )

    with pytest.raises(ValueError, match="already in progress"):
        write_merge_state(
            "d" * 40,
            "e" * 40,
            "f" * 40
        )


def test_write_merge_state_rejects_invalid_hash(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    with pytest.raises(ValueError, match="Invalid commit hash"):
        write_merge_state(
            "invalid",
            "b" * 40,
            "c" * 40
        )


def test_clear_merge_state(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    write_merge_state(
        "a" * 40,
        "b" * 40,
        "c" * 40
    )

    assert clear_merge_state() is True

    with pytest.raises(FileNotFoundError, match="No merge"):
        read_merge_state()


def test_clear_merge_state_when_missing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    assert clear_merge_state() is False


# -----------------------------------------
# Merge continuation tests
# -----------------------------------------

def test_continue_merge_creates_two_parent_commit(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    # Prepare the conflict-free merge result
    result = merge_commit_snapshots(
        initial,
        main,
        feature
    )

    apply_merge_result(result)

    # Save the unfinished merge state
    write_merge_state(main, feature, initial)

    # Complete the merge
    merge_commit = continue_merge(
        "Test User",
        "test@example.com"
    )

    # Verify both parents
    assert get_commit_parents(merge_commit) == [
        main,
        feature
    ]

    # Verify merge state was removed
    assert not Path(".mygit/MERGE_STATE").exists()


def test_continue_merge_rejects_missing_merge_state(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    with pytest.raises(
        FileNotFoundError,
        match="No merge is currently in progress"
    ):
        continue_merge(
            "Test User",
            "test@example.com"
        )


def test_continue_merge_rejects_unresolved_conflicts(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    # Create a conflicting change on main
    Path("hello.txt").write_text("Main conflicting content")
    add_file("hello.txt")

    main = create_commit(
        "Conflicting main change",
        "Test User",
        "test@example.com"
    )

    write_merge_state(main, feature, initial)

    # The conflicting file has not been resolved or staged
    with pytest.raises(
        ValueError,
        match="Unresolved conflict markers remain|Conflict file has"
    ):
        # Write conflict markers first
        comparison = compare_commit_snapshots(
            initial,
            main,
            feature
        )

        write_conflict_markers(
            comparison,
            ["hello.txt"]
        )

        continue_merge(
            "Test User",
            "test@example.com"
        )

    # The merge must remain unfinished
    assert Path(".mygit/MERGE_STATE").exists()


def test_continue_merge_rejects_changed_branch(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    write_merge_state(main, feature, initial)

    # Change the current branch reference
    branch_path = Path(".mygit/refs/heads/main")
    branch_path.write_text(initial + "\n")

    with pytest.raises(ValueError, match="current branch has changed"):
        continue_merge(
            "Test User",
            "test@example.com"
        )

    assert Path(".mygit/MERGE_STATE").exists()


# -----------------------------------------
# Merge initiation tests
# -----------------------------------------

def test_start_merge_applies_independent_changes(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    result = start_merge("feature")

    assert result["status"] == "merged"

    assert Path("hello.txt").read_text() == "Feature content"
    assert Path("main.txt").read_text() == "Main content"

    state = read_merge_state()

    assert state["ours"] == main
    assert state["theirs"] == feature
    assert state["base"] == initial


def test_start_merge_detects_conflicts(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    # Create a conflicting change on main
    Path("hello.txt").write_text("Main conflicting content")
    add_file("hello.txt")

    main = create_commit(
        "Conflicting main change",
        "Test User",
        "test@example.com"
    )

    result = start_merge("feature")

    assert result["status"] == "conflicts"
    assert "hello.txt" in result["conflicts"]

    content = Path("hello.txt").read_bytes()

    assert b"<<<<<<< HEAD" in content
    assert b"Main conflicting content" in content
    assert b"Feature content" in content

    state = read_merge_state()

    assert state["ours"] == main
    assert state["theirs"] == feature
    assert state["base"] == initial


# -----------------------------------------
# Merge abort tests
# -----------------------------------------

def test_abort_merge_restores_original_state(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    # Create a conflicting change on main
    Path("hello.txt").write_text("Main conflicting content")
    add_file("hello.txt")

    main = create_commit(
        "Conflicting main change",
        "Test User",
        "test@example.com"
    )

    original_index = load_index()

    # Start the merge
    result = start_merge("feature")

    assert result["status"] == "conflicts"
    assert Path(".mygit/MERGE_STATE").exists()

    # Abort the merge
    result = abort_merge()

    assert result["status"] == "aborted"

    # Original working-tree contents must be restored
    assert Path("hello.txt").read_text() == "Main conflicting content"
    assert Path("main.txt").read_text() == "Main content"

    # Original index must be restored
    assert load_index() == original_index

    # Current branch must remain at the original commit
    branch_path = Path(".mygit/refs/heads/main")
    assert branch_path.read_text().strip() == main

    # Merge state must be removed
    assert not Path(".mygit/MERGE_STATE").exists()


def test_abort_merge_restores_conflicting_added_file(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    # Create the initial commit
    Path("hello.txt").write_text("Initial content")
    add_file("hello.txt")

    initial = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    # Create feature branch and add a new file
    create_branch("feature")
    switch_branch("feature")

    Path("new.txt").write_text("Feature version")
    add_file("new.txt")

    feature = create_commit(
        "Add feature file",
        "Test User",
        "test@example.com"
    )

    # Return to main and add a different version
    switch_branch("main")

    Path("new.txt").write_text("Main version")
    add_file("new.txt")

    main = create_commit(
        "Add main file",
        "Test User",
        "test@example.com"
    )

    # Start a merge that conflicts on new.txt
    result = start_merge("feature")

    assert result["status"] == "conflicts"
    assert Path("new.txt").exists()

    # Abort must remove the file because it did not exist
    # in the original main commit.
    abort_merge()

    assert Path("new.txt").exists()
    assert Path("new.txt").read_text() == "Main version"
    assert Path("hello.txt").read_text() == "Initial content"
    assert not Path(".mygit/MERGE_STATE").exists()

    branch_path = Path(".mygit/refs/heads/main")
    assert branch_path.read_text().strip() == main


def test_abort_merge_rejects_missing_merge_state(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    with pytest.raises(
        FileNotFoundError,
        match="No merge is currently in progress"
    ):
        abort_merge()


def test_abort_merge_rejects_changed_branch(
    tmp_path, monkeypatch
):
    initial, feature, main = create_diverged_branches(
        tmp_path, monkeypatch
    )

    write_merge_state(main, feature, initial)

    # Change the branch reference unexpectedly
    branch_path = Path(".mygit/refs/heads/main")
    branch_path.write_text(initial + "\n")

    with pytest.raises(
        ValueError,
        match="current branch has changed"
    ):
        abort_merge()

    # Merge state must remain available
    assert Path(".mygit/MERGE_STATE").exists()


def test_start_merge_performs_fast_forward(tmp_path, monkeypatch):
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

    # Create feature from the initial commit
    create_branch("feature")
    switch_branch("feature")

    # Add a new file and commit it on feature
    Path("feature.txt").write_text("Feature content")
    add_file("feature.txt")

    feature_commit = create_commit(
        "Add feature file",
        "Test User",
        "test@example.com"
    )

    # Return to main, which is now behind feature
    switch_branch("main")

    # Perform fast-forward merge
    result = start_merge("feature")

    assert result["status"] == "fast-forward"

    # Verify main now points to the feature commit
    main_ref = Path(".mygit/refs/heads/main")
    assert main_ref.read_text().strip() == feature_commit

    # Verify working-tree restoration
    assert Path("hello.txt").read_text() == "Initial content"
    assert Path("feature.txt").read_text() == "Feature content"

    # Verify the index contains the new file
    index = load_index()
    expected_hash = git_object_hash(b"Feature content", "blob")
    assert index["feature.txt"]["object_hash"] == expected_hash

    # Fast-forward should not create an unfinished merge
    assert not Path(".mygit/MERGE_STATE").exists()

    # The original commit remains the parent of the feature commit
    assert get_commit_parents(feature_commit) == [initial_commit]


def test_find_common_ancestor_rejects_unrelated_histories(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    # Create the first independent root commit on main
    Path("main.txt").write_text("Main history")
    add_file("main.txt")

    main_commit = create_commit(
        "Main root commit",
        "Test User",
        "test@example.com"
    )
    # Remove the committed file before creating the independent history.
    # This prevents it from appearing as an untracked checkout conflict.
    Path("main.txt").unlink()

    # Point HEAD to a new branch with no existing reference.
    # This makes the next commit an independent root commit.
    Path(".mygit/HEAD").write_text(
        "ref: refs/heads/orphan\n",
        encoding="utf-8"
    )

    # Start with an empty staging index
    save_index({})

    Path("orphan.txt").write_text("Independent history")
    add_file("orphan.txt")

    orphan_commit = create_commit(
        "Orphan root commit",
        "Test User",
        "test@example.com"
    )

    # Confirm both commits have no parents
    assert get_commit_parents(main_commit) == []
    assert get_commit_parents(orphan_commit) == []

    # No common ancestor should exist
    with pytest.raises(ValueError, match="No common ancestor found"):
        find_common_ancestor(main_commit, orphan_commit)


def test_start_merge_rejects_unrelated_histories_without_changes(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    init_repository()

    # Create the first independent history on main
    Path("main.txt").write_text("Main history")
    add_file("main.txt")

    main_commit = create_commit(
        "Main root commit",
        "Test User",
        "test@example.com"
    )

    # Remove the committed file before creating the independent history.
    # This avoids an untracked-file checkout conflict when returning to main.
    Path("main.txt").unlink()

    # Create a second independent root commit on orphan
    Path(".mygit/HEAD").write_text(
        "ref: refs/heads/orphan\n",
        encoding="utf-8"
    )
    save_index({})

    Path("orphan.txt").write_text("Independent history")
    add_file("orphan.txt")

    orphan_commit = create_commit(
        "Orphan root commit",
        "Test User",
        "test@example.com"
    )

    # Confirm both histories have independent root commits
    assert get_commit_parents(main_commit) == []
    assert get_commit_parents(orphan_commit) == []

    # Return to main before attempting the merge
    switch_branch("main")

    main_ref = Path(".mygit/refs/heads/main")
    orphan_ref = Path(".mygit/refs/heads/orphan")

    original_main_ref = main_ref.read_text(encoding="ascii").strip()
    original_orphan_ref = orphan_ref.read_text(encoding="ascii").strip()
    original_index = load_index()

    # Attempting to merge unrelated histories must fail safely
    with pytest.raises(ValueError, match="No common ancestor found"):
        start_merge("orphan")

    # Neither branch reference may change
    assert main_ref.read_text(encoding="ascii").strip() == original_main_ref
    assert orphan_ref.read_text(encoding="ascii").strip() == original_orphan_ref

    # The working directory and staging index must remain unchanged
    assert Path("main.txt").read_text() == "Main history"
    assert not Path("orphan.txt").exists()
    assert load_index() == original_index

    # No unfinished merge state may be created
    assert not Path(".mygit/MERGE_STATE").exists()

    assert original_main_ref == main_commit
    assert original_orphan_ref == orphan_commit


def test_cli_automatically_completes_conflict_free_merge(
    tmp_path, monkeypatch, capsys
):
    """The CLI should automatically create a merge commit when no conflicts exist."""

    initial_commit, feature_commit, main_commit = create_diverged_branches(
        tmp_path, monkeypatch
    )

    # Configure author identity for the automatic merge commit.
    set_config("user.name", "Test User")
    set_config("user.email", "test@example.com")

    # Start the merge through the CLI.
    execute_command("merge", ["feature"])

    output = capsys.readouterr().out

    # The CLI should report successful completion.
    assert "Merge changes applied successfully." in output
    assert "Merge completed successfully." in output
    assert "Merge commit:" in output

    # The merge state should be cleared.
    assert not Path(".mygit/MERGE_STATE").exists()

    # Both branches' changes should be present.
    assert Path("hello.txt").read_text() == "Feature content"
    assert Path("main.txt").read_text() == "Main content"

    # A genuine two-parent merge commit should exist.
    merge_commit = Path(".mygit/refs/heads/main").read_text(
        encoding="ascii"
    ).strip()

    assert merge_commit not in (initial_commit, feature_commit, main_commit)
    assert get_commit_parents(merge_commit) == [
        main_commit,
        feature_commit
    ]

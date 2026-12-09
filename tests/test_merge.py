
from pathlib import Path

import pytest

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.branches import create_branch, switch_branch

from mini_git.merge import (
    get_commit_parents,
    find_common_ancestor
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

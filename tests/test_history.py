
from pathlib import Path

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.history import get_commit_history


# Test 1: Verify commit history order
def test_commit_history_order(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    # Create first commit
    Path("hello.txt").write_text("Version 1")
    add_file("hello.txt")

    first_commit = create_commit(
        "First commit",
        "Test User",
        "test@example.com"
    )

    # Create second commit
    Path("hello.txt").write_text("Version 2")
    add_file("hello.txt")

    second_commit = create_commit(
        "Second commit",
        "Test User",
        "test@example.com"
    )

    # Create third commit
    Path("hello.txt").write_text("Version 3")
    add_file("hello.txt")

    third_commit = create_commit(
        "Third commit",
        "Test User",
        "test@example.com"
    )

    # Retrieve history
    history = get_commit_history()

    # Latest commit should appear first
    assert history[0]["hash"] == third_commit
    assert history[1]["hash"] == second_commit
    assert history[2]["hash"] == first_commit

    # Check the total number of commits
    assert len(history) == 3


# Test 2: Verify parent relationships
def test_commit_history_parents(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("First version")
    add_file("hello.txt")

    first_commit = create_commit(
        "First commit",
        "Test User",
        "test@example.com"
    )

    Path("hello.txt").write_text("Second version")
    add_file("hello.txt")

    second_commit = create_commit(
        "Second commit",
        "Test User",
        "test@example.com"
    )

    history = get_commit_history()

    assert history[0]["parent"] == first_commit
    assert history[1]["parent"] is None


# Test 3: Verify empty repository history
def test_empty_commit_history(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    history = get_commit_history()

    assert history == []

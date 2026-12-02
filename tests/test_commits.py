
from pathlib import Path

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit


def test_create_initial_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    # Initialize a new repository
    init_repository()

    # Create and stage a file
    Path("hello.txt").write_text("Hello, Git!")
    add_file("hello.txt")

    # Create the first commit
    commit_hash = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    # Check that a valid commit hash was returned
    assert len(commit_hash) == 40

    # Check that main points to this commit
    branch_file = Path(".mygit/refs/heads/main")
    assert branch_file.read_text().strip() == commit_hash


def test_create_second_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    # Initialize a new repository
    init_repository()

    # Create and stage the first version
    Path("hello.txt").write_text("First version")
    add_file("hello.txt")

    # Create the first commit
    first_commit = create_commit(
        "First commit",
        "Test User",
        "test@example.com"
    )

    # Modify and stage the file
    Path("hello.txt").write_text("Second version")
    add_file("hello.txt")

    # Create the second commit
    second_commit = create_commit(
        "Second commit",
        "Test User",
        "test@example.com"
    )

    # Both commits should have different hashes
    assert first_commit != second_commit

    # Main should point to the second commit
    branch_file = Path(".mygit/refs/heads/main")
    assert branch_file.read_text().strip() == second_commit

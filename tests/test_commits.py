
import zlib
import pytest
from pathlib import Path

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit


# Helper function to read a stored commit object
def read_commit_object(commit_hash):
    object_path = (
        Path(".mygit/objects")
        / commit_hash[:2]
        / commit_hash[2:]
    )

    compressed_data = object_path.read_bytes()
    raw_data = zlib.decompress(compressed_data)

    header, content = raw_data.split(b"\0", 1)

    return content.decode("utf-8")


# Test 1: Create the first commit
def test_create_initial_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("Hello, Git!")
    add_file("hello.txt")

    commit_hash = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    assert len(commit_hash) == 40

    branch_file = Path(".mygit/refs/heads/main")
    assert branch_file.read_text().strip() == commit_hash


# Test 2: Create a second commit
def test_create_second_commit(tmp_path, monkeypatch):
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

    assert first_commit != second_commit

    branch_file = Path(".mygit/refs/heads/main")
    assert branch_file.read_text().strip() == second_commit


# Test 3: Check the parent of the second commit
def test_second_commit_has_correct_parent(tmp_path, monkeypatch):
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

    commit_content = read_commit_object(second_commit)

    assert f"parent {first_commit}" in commit_content


# Test 4: Verify commit metadata and tree object
def test_commit_metadata_and_tree(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("Hello, Git!")
    add_file("hello.txt")

    commit_hash = create_commit(
        "Testing commit metadata",
        "Test User",
        "test@example.com"
    )

    commit_content = read_commit_object(commit_hash)

    assert "Testing commit metadata" in commit_content

    assert "author Test User <test@example.com>" in commit_content
    assert "committer Test User <test@example.com>" in commit_content

    tree_hash = commit_content.splitlines()[0].split(" ")[1]

    tree_path = (
        Path(".mygit/objects")
        / tree_hash[:2]
        / tree_hash[2:]
    )

    assert tree_path.exists()

    tree_data = zlib.decompress(tree_path.read_bytes())
    header, content = tree_data.split(b"\0", 1)

    assert header.startswith(b"tree ")


# Test 5: Merge commit has two parents
def test_merge_commit_has_two_parents(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("Initial content")
    add_file("hello.txt")

    first_commit = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    Path("hello.txt").write_text("Feature content")
    add_file("hello.txt")

    second_commit = create_commit(
        "Feature commit",
        "Test User",
        "test@example.com"
    )

    merge_commit = create_commit(
        "Merge feature",
        "Test User",
        "test@example.com",
        second_parent=first_commit
    )

    content = read_commit_object(merge_commit)

    parents = [
        line[7:]
        for line in content.splitlines()
        if line.startswith("parent ")
    ]

    assert parents == [second_commit, first_commit]


# Test 6: Reject an invalid second parent
def test_merge_commit_rejects_invalid_second_parent(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("Initial content")
    add_file("hello.txt")

    create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    with pytest.raises(ValueError, match="Invalid second parent"):
        create_commit(
            "Invalid merge",
            "Test User",
            "test@example.com",
            second_parent="invalid"
        )


# Test 7: Reject identical merge parents
def test_merge_commit_rejects_same_parents(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)

    init_repository()

    Path("hello.txt").write_text("Initial content")
    add_file("hello.txt")

    first_commit = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    with pytest.raises(ValueError, match="must be different"):
        create_commit(
            "Invalid merge",
            "Test User",
            "test@example.com",
            second_parent=first_commit
        )

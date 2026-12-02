
import zlib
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

    # Check that a valid SHA-1 hash was returned
    assert len(commit_hash) == 40

    # Check that main points to this commit
    branch_file = Path(".mygit/refs/heads/main")
    assert branch_file.read_text().strip() == commit_hash


# Test 2: Create a second commit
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

    # Check that both commits have different hashes
    assert first_commit != second_commit

    # Check that main points to the second commit
    branch_file = Path(".mygit/refs/heads/main")
    assert branch_file.read_text().strip() == second_commit


# Test 3: Check the parent of the second commit
def test_second_commit_has_correct_parent(tmp_path, monkeypatch):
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

    # Read the actual second commit object
    commit_content = read_commit_object(second_commit)

    # Check that the parent is the first commit
    assert f"parent {first_commit}" in commit_content


# Test 4: Verify commit metadata and tree object
def test_commit_metadata_and_tree(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    # Initialize repository
    init_repository()

    # Create and stage a file
    Path("hello.txt").write_text("Hello, Git!")
    add_file("hello.txt")

    # Create commit
    commit_hash = create_commit(
        "Testing commit metadata",
        "Test User",
        "test@example.com"
    )

    # Read the commit object
    commit_content = read_commit_object(commit_hash)

    # Verify commit message
    assert "Testing commit metadata" in commit_content

    # Verify author and committer
    assert "author Test User <test@example.com>" in commit_content
    assert "committer Test User <test@example.com>" in commit_content

    # Extract tree hash from the first line
    tree_hash = commit_content.splitlines()[0].split(" ")[1]

    # Locate the stored tree object
    tree_path = (
        Path(".mygit/objects")
        / tree_hash[:2]
        / tree_hash[2:]
    )

    # Verify that the tree object exists
    assert tree_path.exists()

    # Verify that it is a valid compressed object
    tree_data = zlib.decompress(tree_path.read_bytes())
    header, content = tree_data.split(b"\0", 1)

    assert header.startswith(b"tree ")
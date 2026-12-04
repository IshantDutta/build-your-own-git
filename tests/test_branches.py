
import pytest

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.branches import create_branch, list_branches


def setup_repository(tmp_path, monkeypatch):
    """Create a temporary repository with one initial commit."""
    monkeypatch.chdir(tmp_path)

    init_repository()

    # Create a file to commit
    test_file = tmp_path / "hello.txt"
    test_file.write_text("Hello Mini Git!")

    # Stage and commit the file
    add_file("hello.txt")
    commit_hash = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    return commit_hash


def test_create_branch_points_to_current_commit(tmp_path, monkeypatch):
    commit_hash = setup_repository(tmp_path, monkeypatch)

    create_branch("feature")

    branch_file = tmp_path / ".mygit" / "refs" / "heads" / "feature"

    assert branch_file.exists()
    assert branch_file.read_text().strip() == commit_hash


def test_list_branches_marks_current(tmp_path, monkeypatch):
    setup_repository(tmp_path, monkeypatch)

    create_branch("feature")

    branches = list_branches()

    assert branches == ["  feature", "* main"]


def test_duplicate_branch_rejected(tmp_path, monkeypatch):
    setup_repository(tmp_path, monkeypatch)

    create_branch("feature")

    with pytest.raises(ValueError, match="Branch already exists"):
        create_branch("feature")


def test_branch_requires_initial_commit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_repository()

    with pytest.raises(ValueError, match="before the first commit"):
        create_branch("feature")


def test_invalid_branch_name_rejected(tmp_path, monkeypatch):
    setup_repository(tmp_path, monkeypatch)

    with pytest.raises(ValueError, match="Invalid branch name"):
        create_branch("../bad")

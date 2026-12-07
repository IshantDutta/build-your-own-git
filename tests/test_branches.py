
from pathlib import Path

from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.branches import (
    create_branch,
    switch_branch,
    get_current_branch
)


def create_two_branch_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    # Initialize repository
    init_repository()

    # Create the first version on main
    Path("hello.txt").write_text("Main branch content")
    add_file("hello.txt")

    main_commit = create_commit(
        "Initial commit",
        "Test User",
        "test@example.com"
    )

    # Create feature branch
    create_branch("feature")

    # Switch to feature
    switch_branch("feature")

    # Make a different version on feature
    Path("hello.txt").write_text("Feature branch content")
    add_file("hello.txt")

    feature_commit = create_commit(
        "Update feature file",
        "Test User",
        "test@example.com"
    )

    return main_commit, feature_commit


def test_switch_branch_restores_target_files(tmp_path, monkeypatch):
    main_commit, feature_commit = create_two_branch_repository(
        tmp_path, monkeypatch
    )

    # Switch back to main
    switch_branch("main")

    assert Path("hello.txt").read_text() == "Main branch content"
    assert get_current_branch() == "main"


def test_switch_branch_updates_head(tmp_path, monkeypatch):
    create_two_branch_repository(tmp_path, monkeypatch)

    switch_branch("main")

    head_content = Path(".mygit/HEAD").read_text().strip()

    assert head_content == "ref: refs/heads/main"


def test_switch_branch_restores_feature_files(tmp_path, monkeypatch):
    create_two_branch_repository(tmp_path, monkeypatch)

    # Switch to main and then back to feature
    switch_branch("main")
    switch_branch("feature")

    assert Path("hello.txt").read_text() == "Feature branch content"
    assert get_current_branch() == "feature"

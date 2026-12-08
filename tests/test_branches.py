import pytest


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



def test_switch_branch_rejects_staged_changes(tmp_path, monkeypatch):
    create_two_branch_repository(tmp_path, monkeypatch)

    Path("hello.txt").write_text("Staged modification")
    add_file("hello.txt")

    with pytest.raises(ValueError, match="staged changes"):
        switch_branch("main")

    assert get_current_branch() == "feature"


def test_switch_branch_rejects_unstaged_changes(tmp_path, monkeypatch):
    create_two_branch_repository(tmp_path, monkeypatch)

    Path("hello.txt").write_text("Unstaged modification")

    with pytest.raises(ValueError, match="unstaged changes"):
        switch_branch("main")

    assert get_current_branch() == "feature"


def test_switch_branch_rejects_untracked_file_conflict(tmp_path, monkeypatch):
    create_two_branch_repository(tmp_path, monkeypatch)

    # Add a file to main that does not exist on feature
    switch_branch("main")

    Path("main_only.txt").write_text("Main branch file")
    add_file("main_only.txt")

    create_commit(
        "Add main-only file",
        "Test User",
        "test@example.com"
    )

    # Return to feature
    switch_branch("feature")

    # Create an untracked file with the same name
    Path("main_only.txt").write_text("My untracked file")

    with pytest.raises(ValueError, match="untracked files"):
        switch_branch("main")

    assert get_current_branch() == "feature"
    assert Path("main_only.txt").read_text() == "My untracked file"


def test_failed_branch_switch_does_not_update_head(
    tmp_path, monkeypatch
):
    create_two_branch_repository(tmp_path, monkeypatch)

    original_write_bytes = Path.write_bytes
    failure_triggered = False

    def fail_once(path, data):
        nonlocal failure_triggered

        if (
            path == Path("hello.txt")
            and data == b"Main branch content"
            and not failure_triggered
        ):
            failure_triggered = True
            raise OSError("Simulated restoration failure")

        return original_write_bytes(path, data)

    monkeypatch.setattr(Path, "write_bytes", fail_once)

    with pytest.raises(OSError, match="Simulated restoration failure"):
        switch_branch("main")

    assert get_current_branch() == "feature"
    assert Path("hello.txt").read_text() == "Feature branch content"


def test_head_update_failure_rolls_back_branch_switch(
    tmp_path, monkeypatch
):
    create_two_branch_repository(tmp_path, monkeypatch)

    original_replace = Path.replace

    def fail_head_replace(path, target):
        if path.name == "HEAD.tmp" and Path(target).name == "HEAD":
            raise OSError("Simulated HEAD update failure")

        return original_replace(path, target)

    monkeypatch.setattr(Path, "replace", fail_head_replace)

    with pytest.raises(OSError, match="Simulated HEAD update failure"):
        switch_branch("main")

    # HEAD must still point to feature
    assert get_current_branch() == "feature"

    # Original working-directory content must be restored
    assert Path("hello.txt").read_text() == "Feature branch content"


def test_branch_switch_reports_rollback_failure(
    tmp_path, monkeypatch
):
    create_two_branch_repository(tmp_path, monkeypatch)

    original_write_bytes = Path.write_bytes

    def fail_target_and_rollback(path, data):
        if path == Path("hello.txt"):
            if data == b"Main branch content":
                # Simulate a partially completed target write
                original_write_bytes(path, b"PARTIAL")
                raise OSError("Simulated target write failure")

            if data == b"Feature branch content":
                raise OSError("Simulated rollback write failure")

        return original_write_bytes(path, data)

    monkeypatch.setattr(
        Path,
        "write_bytes",
        fail_target_and_rollback
    )

    with pytest.raises(
        RuntimeError,
        match="rollback was incomplete"
    ):
        switch_branch("main")

    # HEAD must remain on the original branch
    assert get_current_branch() == "feature"

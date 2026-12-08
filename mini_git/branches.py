
from pathlib import Path
import re

from mini_git.checkout import (
    check_staging_area_clean,
    check_unstaged_changes,
    check_untracked_conflicts,
    restore_working_directory
)


REPO_DIR = Path(".mygit")
BRANCHES_DIR = REPO_DIR / "refs" / "heads"


def get_current_branch():
    """
    Find the currently active branch using HEAD.
    """

    head_path = REPO_DIR / "HEAD"

    if not head_path.exists():
        raise FileNotFoundError("Not a Mini Git repository")

    head_content = head_path.read_text(
        encoding="utf-8"
    ).strip()

    if not head_content.startswith("ref: refs/heads/"):
        raise ValueError("Detached HEAD is not supported yet")

    return head_content[len("ref: refs/heads/"):]


def list_branches():
    """
    Return all available branches.
    """

    if not BRANCHES_DIR.is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    current_branch = get_current_branch()

    branches = []

    for branch_path in sorted(BRANCHES_DIR.iterdir()):

        if branch_path.is_file():
            branch_name = branch_path.name

            if branch_name == current_branch:
                branches.append("* " + branch_name)
            else:
                branches.append("  " + branch_name)

    return branches


def create_branch(branch_name):
    """
    Create a new branch pointing to the current commit.
    """

    if not REPO_DIR.is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Validate branch name
    if (
        not isinstance(branch_name, str)
        or not branch_name
        or branch_name in (".", "..")
        or branch_name.startswith("-")
        or branch_name.endswith(".")
        or branch_name.endswith(".lock")
        or ".." in branch_name
        or not re.fullmatch(r"[A-Za-z0-9._-]+", branch_name)
    ):
        raise ValueError("Invalid branch name")

    # Find the current branch reference
    current_branch = get_current_branch()

    current_reference = BRANCHES_DIR / current_branch

    if not current_reference.is_file():
        raise ValueError("Cannot create a branch before the first commit")

    # Read the current commit hash
    current_hash = current_reference.read_text(
        encoding="ascii"
    ).strip()

    if (
        len(current_hash) != 40
        or not all(c in "0123456789abcdef" for c in current_hash)
    ):
        raise ValueError("Invalid current commit hash")

    # Check whether the branch already exists
    new_branch_path = BRANCHES_DIR / branch_name

    if new_branch_path.exists():
        raise ValueError("Branch already exists")

    # Create the branch reference
    new_branch_path.write_text(
        current_hash + "\n",
        encoding="ascii"
    )

    print(f"Created branch: {branch_name}")

    return current_hash



def switch_branch(branch_name):
    """
    Safely switch branches.

    Restore the target commit first, then update HEAD atomically.
    If updating HEAD fails, restore the previous working directory.
    """

    if not REPO_DIR.is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Validate branch name
    if (
        not isinstance(branch_name, str)
        or not re.fullmatch(r"[A-Za-z0-9._-]+", branch_name)
    ):
        raise ValueError("Invalid branch name")

    # Check whether the target branch exists
    branch_path = BRANCHES_DIR / branch_name

    if not branch_path.is_file():
        raise ValueError(f"Branch '{branch_name}' does not exist")

    current_branch = get_current_branch()

    if branch_name == current_branch:
        print(f"Already on branch '{branch_name}'")
        return

    # Read current and target commit hashes
    current_reference = BRANCHES_DIR / current_branch

    if not current_reference.is_file():
        raise ValueError("Current branch has no commits")

    current_commit = current_reference.read_text(
        encoding="ascii"
    ).strip()

    target_commit = branch_path.read_text(
        encoding="ascii"
    ).strip()

    # Validate commit hashes
    for commit_hash in (current_commit, target_commit):
        if (
            len(commit_hash) != 40
            or not all(c in "0123456789abcdef" for c in commit_hash)
        ):
            raise ValueError("Invalid branch commit hash")

    # Perform safety checks
    check_staging_area_clean(current_commit)
    check_unstaged_changes()
    check_untracked_conflicts(target_commit)

    head_path = REPO_DIR / "HEAD"
    temporary_head = REPO_DIR / "HEAD.tmp"

    old_head_content = head_path.read_text(
        encoding="utf-8"
    )

    # Restore target branch files first
    restore_working_directory(target_commit)

    try:
        # Write the new HEAD to a temporary file
        temporary_head.write_text(
            f"ref: refs/heads/{branch_name}\n",
            encoding="utf-8"
        )

        # Replace HEAD atomically
        temporary_head.replace(head_path)

    except Exception:
        # Attempt to restore the previous working directory and index
        try:
            restore_working_directory(current_commit)

            # Restore the original HEAD content
            head_path.write_text(
                old_head_content,
                encoding="utf-8"
            )

        except Exception as rollback_error:
            raise RuntimeError(
                "Branch switching failed and rollback was incomplete"
            ) from rollback_error

        raise

    finally:
        # Remove temporary HEAD file if it still exists
        if temporary_head.exists():
            temporary_head.unlink()

    print(f"Switched to branch '{branch_name}'")

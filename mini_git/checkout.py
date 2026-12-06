
from pathlib import Path, PurePosixPath

from mini_git.history import get_commit_files
from mini_git.commits import build_tree_from_index
from mini_git.history import get_commit_tree_hash
from mini_git.index import load_index
from mini_git.objects import git_object_hash


def restore_commit_files(commit_hash, destination):
    """
    Restore all files from a commit into an empty destination directory.

    The destination must be empty to prevent accidental overwrites.
    """

    destination = Path(destination)

    # Create the destination if it does not exist
    destination.mkdir(parents=True, exist_ok=True)

    # Refuse to overwrite existing files
    if any(destination.iterdir()):
        raise ValueError(
            "Destination directory must be empty"
        )

    # Retrieve all committed files
    files = get_commit_files(commit_hash)

    # Restore each file
    for file_path, content in files.items():

        # Interpret the stored path as a POSIX path
        relative_path = PurePosixPath(file_path)

        # Prevent unsafe paths
        if (
            relative_path.is_absolute()
            or not relative_path.parts
            or any(
                part in ("", ".", "..") or "\\" in part
                for part in relative_path.parts
            )
        ):
            raise ValueError("Invalid file path in commit")

        # Build the destination path
        output_path = destination.joinpath(*relative_path.parts)

        # Create parent directories
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Write the original file contents
        output_path.write_bytes(content)

    return len(files)


def check_staging_area_clean(current_commit_hash):
    """
    Check whether the staging area matches the current commit.
    """

    current_tree_hash = get_commit_tree_hash(current_commit_hash)

    staged_index = load_index()

    staged_tree_hash = build_tree_from_index(staged_index)

    if staged_tree_hash != current_tree_hash:
        raise ValueError(
            "Cannot checkout: you have staged changes. "
            "Commit your changes before switching branches."
        )

    return True


def check_unstaged_changes():
    """
    Check whether tracked files have been modified or deleted
    since they were last staged.
    """

    index = load_index()

    for file_path, details in index.items():

        path = Path(file_path)

        # Check whether a tracked file was deleted
        if not path.is_file():
            raise ValueError(
                f"Cannot checkout: tracked file is missing: {file_path}"
            )

        # Read the current file contents
        current_content = path.read_bytes()

        # Calculate its Git blob hash
        current_hash = git_object_hash(current_content, "blob")

        # Compare with the staged version
        if current_hash != details["object_hash"]:
            raise ValueError(
                f"Cannot checkout: unstaged changes in {file_path}"
            )

    return True


def check_untracked_conflicts(target_commit_hash):
    """
    Detect untracked files that would be overwritten
    by the target commit.
    """

    target_files = get_commit_files(target_commit_hash)

    index = load_index()
    tracked_files = set(index.keys())

    conflicts = []

    for file_path in target_files:
        target_path = Path(file_path)

        # Check whether the target file already exists locally
        if (
            (target_path.exists() or target_path.is_symlink())
            and file_path not in tracked_files
        ):
            conflicts.append(file_path)
            continue

        # Check whether an untracked file blocks a target directory
        parent = target_path.parent

        while parent != Path("."):
            parent_name = parent.as_posix()

            if (
                (parent.exists() or parent.is_symlink())
                and not parent.is_dir()
                and parent_name not in tracked_files
            ):
                conflicts.append(parent_name)
                break

            parent = parent.parent

    if conflicts:
        raise ValueError(
            "Cannot checkout: untracked files would be overwritten: "
            + ", ".join(sorted(set(conflicts)))
        )

    return True

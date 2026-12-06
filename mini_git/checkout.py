
from pathlib import Path, PurePosixPath

from mini_git.history import get_commit_files
from mini_git.commits import build_tree_from_index
from mini_git.history import get_commit_tree_hash
from mini_git.index import load_index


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

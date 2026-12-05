
from pathlib import Path, PurePosixPath

from mini_git.history import get_commit_files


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

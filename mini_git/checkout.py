
from pathlib import Path, PurePosixPath

from mini_git.history import get_commit_files
from mini_git.commits import build_tree_from_index
from mini_git.history import get_commit_tree_hash
from mini_git.index import load_index, save_index
from mini_git.objects import git_object_hash


def validate_working_tree_path(file_path):
    """
    Validate a repository-relative file path.

    Reject unsafe paths, .mygit access, symbolic links,
    and paths blocked by non-directory components.
    """

    if not isinstance(file_path, str) or not file_path:
        raise ValueError("Invalid file path")

    relative_path = PurePosixPath(file_path)

    if (
        relative_path.is_absolute()
        or not relative_path.parts
        or "\\" in file_path
        or ":" in file_path
        or "//" in file_path
        or file_path.startswith("/")
        or file_path.endswith("/")
        or any(
            part in ("", ".", "..")
            for part in relative_path.parts
        )
        or relative_path.parts[0].casefold() == ".mygit"
    ):
        raise ValueError("Invalid file path")

    current_path = Path(".")

    for index, part in enumerate(relative_path.parts):
        current_path = current_path / part

        if current_path.is_symlink():
            raise ValueError(
                f"Cannot access symbolic link: {current_path}"
            )

        if index < len(relative_path.parts) - 1:
            if current_path.exists() and not current_path.is_dir():
                raise ValueError(
                    f"Path component is not a directory: {current_path}"
                )

    return Path(*relative_path.parts)


def restore_commit_files(commit_hash, destination):
    """
    Restore all files from a commit into an empty destination.
    """

    destination = Path(destination)

    destination.mkdir(parents=True, exist_ok=True)

    if any(destination.iterdir()):
        raise ValueError("Destination directory must be empty")

    files = get_commit_files(commit_hash)

    for file_path, content in files.items():

        relative_path = PurePosixPath(file_path)

        if (
            relative_path.is_absolute()
            or not relative_path.parts
            or "\\" in file_path
            or any(
                part in ("", ".", "..")
                for part in relative_path.parts
            )
        ):
            raise ValueError("Invalid file path in commit")

        output_path = destination.joinpath(*relative_path.parts)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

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

        path = validate_working_tree_path(file_path)

        if not path.is_file():
            raise ValueError(
                f"Cannot checkout: tracked file is missing: {file_path}"
            )

        current_content = path.read_bytes()

        current_hash = git_object_hash(current_content, "blob")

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

        target_path = validate_working_tree_path(file_path)

        if (
            (target_path.exists() or target_path.is_symlink())
            and file_path not in tracked_files
        ):
            conflicts.append(file_path)
            continue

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


def restore_working_directory(target_commit_hash):
    """
    Restore files from a commit into the current working directory.

    If restoration fails, attempt to restore the original files
    and staging index.
    """

    target_files = get_commit_files(target_commit_hash)

    current_index = load_index()

    current_files = set(current_index.keys())
    target_paths = set(target_files.keys())

    affected_files = current_files | target_paths

    # Validate every target and current index path first
    for file_path in target_paths:
        validate_working_tree_path(file_path)

    for file_path in current_files:
        validate_working_tree_path(file_path)

    # Save the original contents of affected files
    original_files = {}

    for file_path in affected_files:

        path = validate_working_tree_path(file_path)

        if path.exists():
            if not path.is_file():
                raise ValueError(
                    f"Cannot restore over a directory: {file_path}"
                )

            original_files[file_path] = path.read_bytes()

        else:
            original_files[file_path] = None

    try:
        # Remove tracked files absent from the target commit
        for file_path in current_files - target_paths:

            path = validate_working_tree_path(file_path)

            if path.is_file():
                path.unlink()

        # Restore files from the target commit
        new_index = {}

        for file_path, content in target_files.items():

            path = validate_working_tree_path(file_path)

            path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            path.write_bytes(content)

            object_hash = git_object_hash(content, "blob")

            new_index[file_path] = {
                "mode": "100644",
                "object_hash": object_hash
            }

        # Save the updated staging index
        save_index(new_index)

    except Exception:
        # Attempt to restore original working-directory contents
        try:
            for file_path, original_content in original_files.items():

                path = validate_working_tree_path(file_path)

                if path.exists():
                    if path.is_file():
                        path.unlink()
                    else:
                        raise ValueError(
                            f"Cannot roll back directory: {file_path}"
                        )

                if original_content is not None:
                    path.parent.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    path.write_bytes(original_content)

            # Restore the original staging index
            save_index(current_index)

        except Exception as rollback_error:
            raise RuntimeError(
                "Restoration failed and rollback was incomplete"
            ) from rollback_error

        raise

    return len(target_files)

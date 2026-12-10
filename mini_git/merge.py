from mini_git.history import get_commit_files
from collections import deque
from pathlib import Path, PurePosixPath

from mini_git.index import load_index, save_index
from mini_git.objects import git_object_hash

from mini_git.history import read_commit


def validate_commit_hash(commit_hash):
    """Check that a commit hash is a valid SHA-1 hash."""

    if (
        not isinstance(commit_hash, str)
        or len(commit_hash) != 40
        or any(
            character not in "0123456789abcdef"
            for character in commit_hash
        )
    ):
        raise ValueError("Invalid commit hash")


def get_commit_parents(commit_hash):
    """
    Return all parent hashes belonging to a commit.

    Normal commits have one parent.
    Initial commits have no parents.
    Merge commits can have two parents.
    """

    validate_commit_hash(commit_hash)

    commit_content = read_commit(commit_hash)

    if "\n\n" not in commit_content:
        raise ValueError("Invalid commit format")

    metadata, message = commit_content.split("\n\n", 1)

    parents = []

    for line in metadata.splitlines():

        if line.startswith("parent "):
            parent_hash = line[7:].strip()

            validate_commit_hash(parent_hash)

            parents.append(parent_hash)

    return parents


def get_ancestor_distances(commit_hash):
    """
    Find every ancestor of a commit and its distance.

    The starting commit has distance 0.
    Its parents have distance 1.
    Their parents have distance 2, and so on.
    """

    validate_commit_hash(commit_hash)

    distances = {}
    queue = deque([(commit_hash, 0)])

    while queue:

        current_hash, distance = queue.popleft()

        if current_hash in distances:
            continue

        distances[current_hash] = distance

        parents = get_commit_parents(current_hash)

        for parent_hash in parents:
            if parent_hash not in distances:
                queue.append((parent_hash, distance + 1))

    return distances


def find_common_ancestor(commit_a, commit_b):
    """
    Find the nearest common ancestor of two commits.

    The closest shared ancestor is selected using the
    smallest combined distance from both commits.
    """

    validate_commit_hash(commit_a)
    validate_commit_hash(commit_b)

    # Find ancestors of both commits
    ancestors_a = get_ancestor_distances(commit_a)
    ancestors_b = get_ancestor_distances(commit_b)

    # Find hashes shared by both histories
    common_ancestors = (
        set(ancestors_a.keys())
        & set(ancestors_b.keys())
    )

    if not common_ancestors:
        raise ValueError("No common ancestor found")

    # Select the closest shared ancestor
    best_ancestor = min(
        common_ancestors,
        key=lambda commit_hash: (
            ancestors_a[commit_hash] + ancestors_b[commit_hash],
            max(
                ancestors_a[commit_hash],
                ancestors_b[commit_hash]
            )
        )
    )

    return best_ancestor


def classify_file_change(base_content, branch_content):
    """
    Identify how a file changed between the base and a branch.
    """

    if base_content is None and branch_content is None:
        return "unchanged"

    if base_content is None:
        return "added"

    if branch_content is None:
        return "deleted"

    if base_content != branch_content:
        return "modified"

    return "unchanged"


def compare_commit_snapshots(base_commit, ours_commit, theirs_commit):
    """
    Compare three commit snapshots.

    base_commit: Common ancestor
    ours_commit: Current branch
    theirs_commit: Branch being merged

    Returns a dictionary containing each file and its changes.
    """

    # Retrieve files from all three commits
    base_files = get_commit_files(base_commit)
    ours_files = get_commit_files(ours_commit)
    theirs_files = get_commit_files(theirs_commit)

    # Collect every file path appearing in any snapshot
    all_paths = (
        set(base_files.keys())
        | set(ours_files.keys())
        | set(theirs_files.keys())
    )

    comparison = {}

    for file_path in sorted(all_paths):

        # Get file contents from each snapshot
        base_content = base_files.get(file_path)
        ours_content = ours_files.get(file_path)
        theirs_content = theirs_files.get(file_path)

        # Classify changes independently
        ours_change = classify_file_change(
            base_content,
            ours_content
        )

        theirs_change = classify_file_change(
            base_content,
            theirs_content
        )

        comparison[file_path] = {
            "base": base_content,
            "ours": ours_content,
            "theirs": theirs_content,
            "ours_change": ours_change,
            "theirs_change": theirs_change
        }

    return comparison


def merge_file_changes(base_content, ours_content, theirs_content):
    """
    Decide how to merge one file using three-way comparison.

    Returns:
        {
            "status": "merged" or "conflict",
            "content": merged bytes or None
        }

    None represents a deleted file.
    """

    # Both branches made the same change
    if ours_content == theirs_content:
        return {
            "status": "merged",
            "content": ours_content
        }

    # Only the incoming branch changed the file
    if ours_content == base_content:
        return {
            "status": "merged",
            "content": theirs_content
        }

    # Only the current branch changed the file
    if theirs_content == base_content:
        return {
            "status": "merged",
            "content": ours_content
        }

    # Both branches changed the file differently
    return {
        "status": "conflict",
        "content": None
    }


def merge_commit_snapshots(base_commit, ours_commit, theirs_commit):
    """
    Analyse all files in three commit snapshots.

    Returns:
        merged_files: Files that can be merged automatically.
        deleted_files: Files that should be deleted.
        conflicts: Files requiring manual resolution.
    """

    comparison = compare_commit_snapshots(
        base_commit,
        ours_commit,
        theirs_commit
    )

    merged_files = {}
    deleted_files = []
    conflicts = []

    for file_path, changes in comparison.items():

        result = merge_file_changes(
            changes["base"],
            changes["ours"],
            changes["theirs"]
        )

        if result["status"] == "conflict":
            conflicts.append(file_path)

        elif result["content"] is None:
            deleted_files.append(file_path)

        else:
            merged_files[file_path] = result["content"]

    return {
        "merged_files": merged_files,
        "deleted_files": sorted(deleted_files),
        "conflicts": sorted(conflicts)
    }


def apply_merge_result(merge_result):
    """
    Apply a conflict-free merge result to the working directory.

    Updates tracked files, removes deleted files,
    and rebuilds the staging index.

    If an operation fails, attempts to restore the
    original working directory and index.
    """

    merged_files = merge_result["merged_files"]
    deleted_files = merge_result["deleted_files"]
    conflicts = merge_result["conflicts"]

    # Never apply a merge that contains conflicts
    if conflicts:
        raise ValueError(
            "Cannot apply merge: unresolved conflicts: "
            + ", ".join(conflicts)
        )

    if not isinstance(merged_files, dict):
        raise ValueError("Invalid merged files")

    if not isinstance(deleted_files, list):
        raise ValueError("Invalid deleted files")

    # Read the current staging index
    current_index = load_index()
    current_files = set(current_index.keys())

    target_files = set(merged_files.keys())
    deleted_paths = set(deleted_files)

    # A path cannot be both merged and deleted
    if target_files & deleted_paths:
        raise ValueError(
            "Invalid merge result: a file cannot be "
            "both merged and deleted"
        )

    affected_files = (
        current_files | target_files | deleted_paths
    )

    # Validate all paths before modifying anything
    for file_path in affected_files:

        if not isinstance(file_path, str):
            raise ValueError("Invalid file path in merge result")

        relative_path = PurePosixPath(file_path)

        if (
            relative_path.is_absolute()
            or not relative_path.parts
            or any(
                part in ("", ".", "..") or "\\" in part
                for part in relative_path.parts
            )
            or relative_path.parts[0].casefold() == ".mygit"
        ):
            raise ValueError("Invalid file path in merge result")

    # Check for file/directory path collisions
    all_paths = target_files | deleted_paths

    for file_path in all_paths:
        path = PurePosixPath(file_path)

        for parent in path.parents:
            if parent.as_posix() in all_paths:
                raise ValueError(
                    "Invalid merge result: file/directory path conflict"
                )

    # Save original file contents for rollback
    original_files = {}

    for file_path in affected_files:

        path = Path(file_path)

        # Reject symbolic links
        if path.is_symlink():
            raise ValueError(
                f"Cannot apply merge through symbolic link: {file_path}"
            )

        # Check parent directories for symbolic links
        parent = path.parent

        while parent != Path("."):
            if parent.is_symlink():
                raise ValueError(
                    f"Cannot apply merge through symbolic link: {parent}"
                )
            parent = parent.parent

        if path.exists():

            if not path.is_file():
                raise ValueError(
                    f"Cannot apply merge over a directory: {file_path}"
                )

            original_files[file_path] = path.read_bytes()

        else:
            original_files[file_path] = None

    try:
        # Remove files deleted by the merge
        for file_path in deleted_paths:

            path = Path(file_path)

            if path.is_file():
                path.unlink()

        # Write successfully merged files
        new_index = {}

        for file_path, content in merged_files.items():

            if not isinstance(content, bytes):
                raise ValueError(
                    f"Invalid file content: {file_path}"
                )

            path = Path(file_path)

            path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            path.write_bytes(content)

            object_hash = git_object_hash(
                content,
                "blob"
            )

            new_index[file_path] = {
                "mode": "100644",
                "object_hash": object_hash
            }

        # Update the staging index
        save_index(new_index)

    except Exception as original_error:

        try:
            # Restore original files
            for file_path, content in original_files.items():

                path = Path(file_path)

                if path.exists() or path.is_symlink():

                    if path.is_file() or path.is_symlink():
                        path.unlink()

                if content is not None:
                    path.parent.mkdir(
                        parents=True,
                        exist_ok=True
                    )
                    path.write_bytes(content)

            # Restore the original index
            save_index(current_index)

        except Exception as rollback_error:
            raise RuntimeError(
                "Merge application failed and rollback was incomplete"
            ) from rollback_error

        raise original_error

    return len(merged_files)


def create_conflict_content(
    ours_content,
    theirs_content,
    ours_label="HEAD",
    theirs_label="MERGE_HEAD"
):
    """
    Create standard conflict markers for a text file.

    Binary files and invalid UTF-8 content are rejected.
    """

    if (
        not isinstance(ours_label, str)
        or not isinstance(theirs_label, str)
        or any(
            character in ours_label + theirs_label
            for character in "\r\n"
        )
    ):
        raise ValueError("Invalid conflict labels")

    if ours_content is None:
        ours_text = ""
    else:
        if not isinstance(ours_content, bytes):
            raise ValueError("Invalid current file content")

        if b"\0" in ours_content:
            raise ValueError("Binary files cannot use conflict markers")

        try:
            ours_text = ours_content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("File is not valid UTF-8 text")

    if theirs_content is None:
        theirs_text = ""
    else:
        if not isinstance(theirs_content, bytes):
            raise ValueError("Invalid incoming file content")

        if b"\0" in theirs_content:
            raise ValueError("Binary files cannot use conflict markers")

        try:
            theirs_text = theirs_content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("File is not valid UTF-8 text")

    # Build the conflict-marked text
    result = f"<<<<<<< {ours_label}\n"

    result += ours_text

    if ours_text and not ours_text.endswith("\n"):
        result += "\n"

    result += "=======\n"

    result += theirs_text

    if theirs_text and not theirs_text.endswith("\n"):
        result += "\n"

    result += f">>>>>>> {theirs_label}\n"

    return result.encode("utf-8")


def write_conflict_markers(
    comparison,
    conflicts,
    ours_label="HEAD",
    theirs_label="MERGE_HEAD"
):
    """
    Write conflict markers into all conflicting files.

    The staging index is deliberately left unchanged.
    If writing fails, original file contents are restored.
    """

    if not isinstance(comparison, dict):
        raise ValueError("Invalid comparison data")

    if not isinstance(conflicts, list):
        raise ValueError("Invalid conflict list")

    conflict_files = {}

    # Validate and prepare every conflict before writing
    for file_path in conflicts:

        if file_path not in comparison:
            raise ValueError(
                f"Missing comparison data for: {file_path}"
            )

        relative_path = PurePosixPath(file_path)

        if (
            relative_path.is_absolute()
            or not relative_path.parts
            or any(
                part in ("", ".", "..") or "\\" in part
                for part in relative_path.parts
            )
            or relative_path.parts[0].casefold() == ".mygit"
        ):
            raise ValueError("Invalid conflict file path")

        changes = comparison[file_path]

        if not isinstance(changes, dict):
            raise ValueError("Invalid conflict comparison")

        marker_content = create_conflict_content(
            changes["ours"],
            changes["theirs"],
            ours_label,
            theirs_label
        )

        conflict_files[file_path] = marker_content

    # Save original contents for rollback
    original_files = {}

    for file_path in conflict_files:

        path = Path(file_path)

        if path.is_symlink():
            raise ValueError(
                f"Cannot write through symbolic link: {file_path}"
            )

        parent = path.parent

        while parent != Path("."):
            if parent.is_symlink():
                raise ValueError(
                    f"Cannot write through symbolic link: {parent}"
                )
            parent = parent.parent

        if path.exists():

            if not path.is_file():
                raise ValueError(
                    f"Conflict path is not a file: {file_path}"
                )

            original_files[file_path] = path.read_bytes()

        else:
            original_files[file_path] = None

    try:
        # Write all conflict files
        for file_path, content in conflict_files.items():

            path = Path(file_path)

            path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            path.write_bytes(content)

    except Exception as original_error:

        try:
            # Restore original files
            for file_path, content in original_files.items():

                path = Path(file_path)

                if path.exists():
                    if path.is_file():
                        path.unlink()

                if content is not None:
                    path.parent.mkdir(
                        parents=True,
                        exist_ok=True
                    )
                    path.write_bytes(content)

        except Exception as rollback_error:
            raise RuntimeError(
                "Conflict writing failed and rollback was incomplete"
            ) from rollback_error

        raise original_error

    return len(conflict_files)

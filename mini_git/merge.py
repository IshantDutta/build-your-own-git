import json
import re


from collections import deque
from pathlib import Path, PurePosixPath

from mini_git.history import get_commit_files, read_commit
from mini_git.index import load_index, save_index, add_file
from mini_git.objects import git_object_hash
from mini_git.commits import create_commit


def validate_commit_hash(commit_hash):
    """Check that a commit hash is a valid SHA-1 hash."""

    if (
        not isinstance(commit_hash, str)
        or len(commit_hash) != 40
        or any(c not in "0123456789abcdef" for c in commit_hash)
    ):
        raise ValueError("Invalid commit hash")


def get_commit_parents(commit_hash):
    """Return all parent hashes belonging to a commit."""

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
    """Find every ancestor of a commit and its distance."""

    validate_commit_hash(commit_hash)

    distances = {}
    queue = deque([(commit_hash, 0)])

    while queue:
        current_hash, distance = queue.popleft()

        if current_hash in distances:
            continue

        distances[current_hash] = distance

        for parent_hash in get_commit_parents(current_hash):
            if parent_hash not in distances:
                queue.append((parent_hash, distance + 1))

    return distances


def find_common_ancestor(commit_a, commit_b):
    """Find the nearest common ancestor of two commits."""

    validate_commit_hash(commit_a)
    validate_commit_hash(commit_b)

    ancestors_a = get_ancestor_distances(commit_a)
    ancestors_b = get_ancestor_distances(commit_b)

    common_ancestors = (
        set(ancestors_a.keys()) & set(ancestors_b.keys())
    )

    if not common_ancestors:
        raise ValueError("No common ancestor found")

    return min(
        common_ancestors,
        key=lambda commit_hash: (
            ancestors_a[commit_hash] + ancestors_b[commit_hash],
            max(
                ancestors_a[commit_hash],
                ancestors_b[commit_hash]
            )
        )
    )


def classify_file_change(base_content, branch_content):
    """Identify how a file changed between the base and a branch."""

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
    """Compare the three snapshots used in a three-way merge."""

    base_files = get_commit_files(base_commit)
    ours_files = get_commit_files(ours_commit)
    theirs_files = get_commit_files(theirs_commit)

    all_paths = (
        set(base_files.keys())
        | set(ours_files.keys())
        | set(theirs_files.keys())
    )

    comparison = {}

    for file_path in sorted(all_paths):
        base_content = base_files.get(file_path)
        ours_content = ours_files.get(file_path)
        theirs_content = theirs_files.get(file_path)

        comparison[file_path] = {
            "base": base_content,
            "ours": ours_content,
            "theirs": theirs_content,
            "ours_change": classify_file_change(
                base_content, ours_content
            ),
            "theirs_change": classify_file_change(
                base_content, theirs_content
            )
        }

    return comparison


def merge_file_changes(base_content, ours_content, theirs_content):
    """Decide how to merge one file using three-way comparison."""

    if ours_content == theirs_content:
        return {
            "status": "merged",
            "content": ours_content
        }

    if ours_content == base_content:
        return {
            "status": "merged",
            "content": theirs_content
        }

    if theirs_content == base_content:
        return {
            "status": "merged",
            "content": ours_content
        }

    return {
        "status": "conflict",
        "content": None
    }


def merge_commit_snapshots(base_commit, ours_commit, theirs_commit):
    """Analyse all files in three commit snapshots."""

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

    Attempts to restore original files and the index
    if applying the merge fails.
    """

    merged_files = merge_result["merged_files"]
    deleted_files = merge_result["deleted_files"]
    conflicts = merge_result["conflicts"]

    if conflicts:
        raise ValueError(
            "Cannot apply merge: unresolved conflicts: "
            + ", ".join(conflicts)
        )

    if not isinstance(merged_files, dict):
        raise ValueError("Invalid merged files")

    if not isinstance(deleted_files, list):
        raise ValueError("Invalid deleted files")

    current_index = load_index()
    current_files = set(current_index.keys())

    target_files = set(merged_files.keys())
    deleted_paths = set(deleted_files)

    if target_files & deleted_paths:
        raise ValueError(
            "Invalid merge result: a file cannot be "
            "both merged and deleted"
        )

    affected_files = current_files | target_files | deleted_paths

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

    # Check file/directory path collisions
    all_paths = target_files | deleted_paths

    for file_path in all_paths:
        path = PurePosixPath(file_path)

        for parent in path.parents:
            if parent.as_posix() in all_paths:
                raise ValueError(
                    "Invalid merge result: file/directory path conflict"
                )

    # Save original contents for rollback
    original_files = {}

    for file_path in affected_files:
        path = Path(file_path)

        if path.is_symlink():
            raise ValueError(
                f"Cannot apply merge through symbolic link: {file_path}"
            )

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
        # Remove deleted files
        for file_path in deleted_paths:
            path = Path(file_path)

            if path.is_file():
                path.unlink()

        # Write merged files and rebuild the index
        new_index = {}

        for file_path, content in merged_files.items():
            if not isinstance(content, bytes):
                raise ValueError(
                    f"Invalid file content: {file_path}"
                )

            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

            object_hash = git_object_hash(content, "blob")

            new_index[file_path] = {
                "mode": "100644",
                "object_hash": object_hash
            }

        save_index(new_index)

    except Exception:
        try:
            for file_path, content in original_files.items():
                path = Path(file_path)

                if path.exists() or path.is_symlink():
                    if path.is_file() or path.is_symlink():
                        path.unlink()

                if content is not None:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(content)

            save_index(current_index)

        except Exception as rollback_error:
            raise RuntimeError(
                "Merge application failed and rollback was incomplete"
            ) from rollback_error

        raise

    return len(merged_files)


def create_conflict_content(
    ours_content,
    theirs_content,
    ours_label="HEAD",
    theirs_label="MERGE_HEAD"
):
    """Create standard conflict markers for a text file."""

    if (
        not isinstance(ours_label, str)
        or not isinstance(theirs_label, str)
        or any(c in ours_label + theirs_label for c in "\r\n")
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

    The staging index is left unchanged.
    Original contents are restored if writing fails.
    """

    if not isinstance(comparison, dict):
        raise ValueError("Invalid comparison data")

    if not isinstance(conflicts, list):
        raise ValueError("Invalid conflict list")

    conflict_files = {}

    # Validate and prepare all conflict contents first
    for file_path in conflicts:
        if not isinstance(file_path, str) or file_path not in comparison:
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

        conflict_files[file_path] = create_conflict_content(
            changes["ours"],
            changes["theirs"],
            ours_label,
            theirs_label
        )

    # Save original contents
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
        for file_path, content in conflict_files.items():
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

    except Exception:
        try:
            for file_path, content in original_files.items():
                path = Path(file_path)

                if path.exists() or path.is_symlink():
                    if path.is_file() or path.is_symlink():
                        path.unlink()

                if content is not None:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(content)

        except Exception as rollback_error:
            raise RuntimeError(
                "Conflict writing failed and rollback was incomplete"
            ) from rollback_error

        raise

    return len(conflict_files)


def has_conflict_markers(content):
    """Check whether file contents contain Git conflict markers."""

    if not isinstance(content, bytes):
        raise ValueError("File content must be bytes")

    for line in content.splitlines():
        if (
            line.startswith(b"<<<<<<< ")
            or line == b"======="
            or line.startswith(b">>>>>>> ")
        ):
            return True

    return False


def contains_conflict_markers(file_path):
    """Check whether a file still contains conflict markers."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Conflict file not found: {file_path}"
        )

    if path.is_symlink():
        raise ValueError("Cannot inspect a symbolic link")

    return has_conflict_markers(path.read_bytes())


def mark_conflict_resolved(file_path):
    """
    Mark a manually resolved conflict as resolved.

    Stage the file only when no conflict markers remain.
    """

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Conflict file not found: {file_path}"
        )

    if path.is_symlink():
        raise ValueError("Cannot resolve a symbolic link")

    parent = path.parent

    while parent != Path("."):
        if parent.is_symlink():
            raise ValueError("Cannot resolve through a symbolic link")
        parent = parent.parent

    content = path.read_bytes()

    if has_conflict_markers(content):
        raise ValueError(
            f"Cannot resolve {file_path}: conflict markers remain"
        )

    return add_file(file_path)


# -----------------------------------------
# Persistent merge state
# -----------------------------------------

MERGE_STATE_PATH = Path(".mygit") / "MERGE_STATE"


def write_merge_state(ours_commit, theirs_commit, base_commit):
    """
    Save information about an unfinished merge.

    This allows Mini Git to remember the merge
    even after the program exits.
    """

    if not Path(".mygit").is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    for commit_hash in (ours_commit, theirs_commit, base_commit):
        validate_commit_hash(commit_hash)

    if ours_commit == theirs_commit:
        raise ValueError("Cannot merge a commit with itself")

    if MERGE_STATE_PATH.exists():
        raise ValueError("A merge is already in progress")

    state = {
        "ours": ours_commit,
        "theirs": theirs_commit,
        "base": base_commit
    }

    temporary_path = MERGE_STATE_PATH.with_suffix(".tmp")

    try:
        temporary_path.write_text(
            json.dumps(state, indent=4),
            encoding="utf-8"
        )

        temporary_path.replace(MERGE_STATE_PATH)

    finally:
        if temporary_path.exists():
            temporary_path.unlink()

    return state


def read_merge_state():
    """Read and validate the saved merge state."""

    if not Path(".mygit").is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    if not MERGE_STATE_PATH.is_file():
        raise FileNotFoundError("No merge is currently in progress")

    try:
        state = json.loads(
            MERGE_STATE_PATH.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Invalid merge state file")

    if not isinstance(state, dict):
        raise ValueError("Invalid merge state file")

    if set(state.keys()) != {"ours", "theirs", "base"}:
        raise ValueError("Invalid merge state fields")

    for commit_hash in state.values():
        validate_commit_hash(commit_hash)

    if state["ours"] == state["theirs"]:
        raise ValueError("Invalid merge state: identical commits")

    return state


def clear_merge_state():
    """Remove the saved merge state after a merge finishes."""

    if not Path(".mygit").is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    if not MERGE_STATE_PATH.exists():
        return False

    MERGE_STATE_PATH.unlink()

    return True


def continue_merge(author_name, author_email, message="Merge commit"):
    """
    Complete an unfinished merge by creating a two-parent commit.

    The resolved files must already be staged.
    """

    if not Path(".mygit").is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Read the saved merge information
    state = read_merge_state()

    ours_commit = state["ours"]
    theirs_commit = state["theirs"]
    base_commit = state["base"]

    # Verify that HEAD still points to the original branch commit
    head_path = Path(".mygit/HEAD")

    head_content = head_path.read_text(
        encoding="utf-8"
    ).strip()

    if not head_content.startswith("ref: "):
        raise ValueError("Detached HEAD is not supported")

    branch_reference = head_content[5:]
    branch_path = Path(".mygit") / branch_reference

    if (
        Path(branch_reference).is_absolute()
        or ".." in Path(branch_reference).parts
    ):
        raise ValueError("Invalid branch reference")

    if not branch_path.is_file():
        raise ValueError("Current branch reference is missing")

    current_commit = branch_path.read_text(
        encoding="ascii"
    ).strip()

    if current_commit != ours_commit:
        raise ValueError(
            "Cannot continue merge: current branch has changed"
        )

    # Recalculate which files originally had conflicts
    comparison = compare_commit_snapshots(
        base_commit,
        ours_commit,
        theirs_commit
    )

    conflicts = [
        file_path
        for file_path, changes in comparison.items()
        if merge_file_changes(
            changes["base"],
            changes["ours"],
            changes["theirs"]
        )["status"] == "conflict"
    ]

    # Load the staging index
    index = load_index()

    # Every conflicting file must be resolved and staged
    for file_path in conflicts:

        path = Path(file_path)

        if path.is_symlink() or not path.is_file():
            raise ValueError(
                f"Conflict file is missing or invalid: {file_path}"
            )

        content = path.read_bytes()

        if has_conflict_markers(content):
            raise ValueError(
                f"Unresolved conflict markers remain: {file_path}"
            )

        if file_path not in index:
            raise ValueError(
                f"Conflict file has not been staged: {file_path}"
            )

        expected_hash = git_object_hash(content, "blob")

        if index[file_path]["object_hash"] != expected_hash:
            raise ValueError(
                f"Conflict file has unstaged changes: {file_path}"
            )

    # Ensure all indexed files match their working-tree contents
    for file_path, details in index.items():

        path = Path(file_path)

        if path.is_symlink() or not path.is_file():
            raise ValueError(
                f"Staged file is missing or invalid: {file_path}"
            )

        current_hash = git_object_hash(
            path.read_bytes(),
            "blob"
        )

        if current_hash != details["object_hash"]:
            raise ValueError(
                f"Unstaged changes detected in {file_path}"
            )

    # Create the merge commit with two parents
    commit_hash = create_commit(
        message,
        author_name,
        author_email,
        second_parent=theirs_commit
    )

    # Clear merge state only after successful commit creation
    clear_merge_state()

    return commit_hash


def abort_merge():
    """
    Cancel an unfinished merge and restore the original checkout.

    The current branch must still point to the commit
    that was checked out when the merge started.
    """

    if not Path(".mygit").is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Read the saved merge information
    state = read_merge_state()
    ours_commit = state["ours"]
    theirs_commit = state["theirs"]
    base_commit = state["base"]

    # Verify that HEAD still points to the original branch
    head_path = Path(".mygit/HEAD")

    head_content = head_path.read_text(
        encoding="utf-8"
    ).strip()

    if not head_content.startswith("ref: "):
        raise ValueError("Detached HEAD is not supported")

    branch_reference = head_content[5:]
    branch_path = Path(".mygit") / branch_reference

    if (
        Path(branch_reference).is_absolute()
        or ".." in Path(branch_reference).parts
    ):
        raise ValueError("Invalid branch reference")

    if not branch_path.is_file():
        raise ValueError("Current branch reference is missing")

    current_commit = branch_path.read_text(
        encoding="ascii"
    ).strip()

    if current_commit != ours_commit:
        raise ValueError(
            "Cannot abort merge: current branch has changed"
        )

    # Get the original committed files
    original_files = get_commit_files(ours_commit)

    # Find files that were in conflict
    comparison = compare_commit_snapshots(
        base_commit,
        ours_commit,
        theirs_commit
    )

    conflicts = [
        file_path
        for file_path, changes in comparison.items()
        if merge_file_changes(
            changes["base"],
            changes["ours"],
            changes["theirs"]
        )["status"] == "conflict"
    ]

    # Restore the original working directory and staging index
    from mini_git.checkout import restore_working_directory

    restore_working_directory(ours_commit)

    # Remove conflict-created files that did not exist originally.
    # These files may not have been present in the staging index.
    for file_path in conflicts:

        if file_path in original_files:
            continue

        path = Path(file_path)

        if path.is_symlink():
            raise ValueError(
                f"Cannot remove conflict file through symbolic link: "
                f"{file_path}"
            )

        parent = path.parent

        while parent != Path("."):
            if parent.is_symlink():
                raise ValueError(
                    f"Cannot remove conflict file through symbolic link: "
                    f"{parent}"
                )
            parent = parent.parent

        if path.exists():
            if not path.is_file():
                raise ValueError(
                    f"Cannot remove conflict path: {file_path}"
                )

            path.unlink()

    # Remove merge state only after restoration succeeds
    clear_merge_state()

    return {
        "status": "aborted",
        "message": "Merge aborted successfully."
    }



def start_merge(branch_name):
    """
    Start merging another branch into the current branch.

    Automatically applies changes that can be merged.
    Writes conflict markers for conflicting files.
    Saves merge information for later continuation.
    """

    
    from mini_git.checkout import (
        check_staging_area_clean,
        check_unstaged_changes,
        check_untracked_conflicts,
        restore_working_directory
    )

    if not Path(".mygit").is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Validate the supplied branch name
    if (
        not isinstance(branch_name, str)
        or not re.fullmatch(r"[A-Za-z0-9._-]+", branch_name)
    ):
        raise ValueError("Invalid branch name")

    # Do not allow another merge to start while one is unfinished
    if MERGE_STATE_PATH.exists():
        raise ValueError("A merge is already in progress")

    # Read the current branch from HEAD
    head_path = Path(".mygit/HEAD")

    head_content = head_path.read_text(
        encoding="utf-8"
    ).strip()

    if not head_content.startswith("ref: refs/heads/"):
        raise ValueError("Detached HEAD is not supported")

    current_branch = head_content[len("ref: refs/heads/"):]

    if (
        not current_branch
        or not re.fullmatch(r"[A-Za-z0-9._-]+", current_branch)
    ):
        raise ValueError("Invalid current branch reference")

    # Do not merge the current branch into itself
    if branch_name == current_branch:
        raise ValueError("Cannot merge a branch into itself")

    # Read both branch references
    ours_path = Path(".mygit/refs/heads") / current_branch
    theirs_path = Path(".mygit/refs/heads") / branch_name

    if not ours_path.is_file():
        raise ValueError("Current branch has no commits")

    if not theirs_path.is_file():
        raise ValueError(f"Branch '{branch_name}' does not exist")

    ours_commit = ours_path.read_text(
        encoding="ascii"
    ).strip()

    theirs_commit = theirs_path.read_text(
        encoding="ascii"
    ).strip()

    validate_commit_hash(ours_commit)
    validate_commit_hash(theirs_commit)

    if ours_commit == theirs_commit:
        return {
            "status": "up-to-date",
            "message": "Both branches point to the same commit."
        }

    # Check that the working directory is safe to modify
    check_staging_area_clean(ours_commit)
    check_unstaged_changes()
    check_untracked_conflicts(theirs_commit)

    # Find the common ancestor
    base_commit = find_common_ancestor(
        ours_commit,
        theirs_commit
    )

    # Check whether the target branch is already merged
    if base_commit == theirs_commit:
        return {
            "status": "up-to-date",
            "message": "Already up to date."
        }

    # Fast-forward: the current branch is directly behind the target.
    # Restore the target snapshot, then move only the current branch ref.
    if base_commit == ours_commit:
        temporary_reference = ours_path.with_name(
            ours_path.name + ".tmp"
        )

        if temporary_reference.exists():
            raise ValueError(
                "Cannot fast-forward: temporary branch reference already exists"
            )

        # Restore the target files and index before moving the branch pointer.
        restore_working_directory(theirs_commit)

        try:
            temporary_reference.write_text(
                theirs_commit + "\n",
                encoding="ascii"
            )
            temporary_reference.replace(ours_path)

        except Exception:
            # Restore the original checkout if the reference update fails.
            try:
                restore_working_directory(ours_commit)

                if temporary_reference.exists():
                    temporary_reference.unlink()

            except Exception as rollback_error:
                raise RuntimeError(
                    "Fast-forward failed and rollback was incomplete"
                ) from rollback_error

            raise

        finally:
            if temporary_reference.exists():
                temporary_reference.unlink()

        return {
            "status": "fast-forward",
            "message": "Fast-forward merge completed successfully.",
            "conflicts": []
        }

    # Compare all three commit snapshots
    comparison = compare_commit_snapshots(
        base_commit,
        ours_commit,
        theirs_commit
    )

    # Calculate the merge result
    result = merge_commit_snapshots(
        base_commit,
        ours_commit,
        theirs_commit
    )

    # Save merge information before modifying files
    write_merge_state(
        ours_commit,
        theirs_commit,
        base_commit
    )

    try:
        # Apply changes that do not have conflicts
        apply_merge_result({
            "merged_files": result["merged_files"],
            "deleted_files": result["deleted_files"],
            "conflicts": []
        })

        # Write conflict markers where required
        if result["conflicts"]:
            write_conflict_markers(
                comparison,
                result["conflicts"]
            )

    except Exception:
        # Keep merge state if setup partially succeeded.
        # This allows recovery instead of losing merge information.
        raise

    if result["conflicts"]:
        return {
            "status": "conflicts",
            "message": "Merge started with conflicts.",
            "conflicts": result["conflicts"]
        }

    return {
        "status": "merged",
        "message": "Merge changes applied successfully.",
        "conflicts": []
    }
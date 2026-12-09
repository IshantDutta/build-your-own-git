from mini_git.history import get_commit_files
from collections import deque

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

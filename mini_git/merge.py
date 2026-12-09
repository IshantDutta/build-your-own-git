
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

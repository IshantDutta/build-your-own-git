
import zlib
from pathlib import Path


REPO_DIR = Path(".mygit")


def read_commit(commit_hash):
    """
    Read and decompress a commit object using its SHA-1 hash.
    """

    object_path = (
        REPO_DIR / "objects" / commit_hash[:2] / commit_hash[2:]
    )

    if not object_path.exists():
        raise FileNotFoundError(
            f"Commit object not found: {commit_hash}"
        )

    # Decompress the stored object
    compressed_data = object_path.read_bytes()
    raw_data = zlib.decompress(compressed_data)

    # Separate object header and commit content
    header, content = raw_data.split(b"\0", 1)

    if not header.startswith(b"commit "):
        raise ValueError("Object is not a commit")

    return content.decode("utf-8")


def get_commit_history():
    """
    Read commit history by following parent references.
    """

    if not REPO_DIR.is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Read the current branch from HEAD
    head_path = REPO_DIR / "HEAD"
    head_content = head_path.read_text(
        encoding="utf-8"
    ).strip()

    if not head_content.startswith("ref: "):
        raise ValueError("Detached HEAD is not supported yet")

    branch_reference = head_content[5:]
    branch_path = REPO_DIR / branch_reference

    if not branch_path.exists():
        return []

    current_hash = branch_path.read_text(
        encoding="ascii"
    ).strip()

    history = []
    visited = set()

    # Follow the parent chain
    while current_hash:

        if current_hash in visited:
            raise ValueError("Commit history contains a cycle")

        visited.add(current_hash)

        commit_content = read_commit(current_hash)

        # Separate metadata from commit message
        metadata, message = commit_content.split("\n\n", 1)

        commit_data = {
            "hash": current_hash,
            "message": message.strip(),
            "parent": None,
            "author": None
        }

        # Extract commit metadata
        for line in metadata.splitlines():

            if line.startswith("parent "):
                commit_data["parent"] = line[7:]

            elif line.startswith("author "):
                commit_data["author"] = line[7:]

        history.append(commit_data)

        # Move to the parent commit
        current_hash = commit_data["parent"]

    return history


def show_log():
    """
    Display the commit history.
    """

    history = get_commit_history()

    if not history:
        print("No commits yet.")
        return

    for commit in history:

        print("----------------------------------------")
        print(f"commit {commit['hash']}")
        print(f"Author: {commit['author']}")
        print()
        print(f"    {commit['message']}")
        print()



def get_commit_tree_hash(commit_hash):
    """
    Extract the root tree hash from a commit object.
    """

    commit_content = read_commit(commit_hash)

    for line in commit_content.splitlines():
        if line.startswith("tree "):
            tree_hash = line[5:].strip()

            if (
                len(tree_hash) != 40
                or any(c not in "0123456789abcdef" for c in tree_hash)
            ):
                raise ValueError("Invalid tree hash in commit")

            return tree_hash

    raise ValueError("Commit does not contain a tree reference")

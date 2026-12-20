
import zlib
from pathlib import Path

from mini_git.objects import read_tree, deserialize_tree, read_blob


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

    try:
        raw_data = zlib.decompress(compressed_data)
    except zlib.error as error:
        raise ValueError(
            f"Corrupted commit object: {commit_hash}"
        ) from error

    # Separate object header and commit content
    try:
        header, content = raw_data.split(b"\0", 1)
    except ValueError as error:
        raise ValueError(
            f"Invalid commit object format: {commit_hash}"
        ) from error

    if not header.startswith(b"commit "):
        raise ValueError("Object is not a commit")

    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            f"Invalid commit object content: {commit_hash}"
        ) from error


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
        try:
            metadata, message = commit_content.split("\n\n", 1)
        except ValueError as error:
            raise ValueError(
                f"Invalid commit metadata: {current_hash}"
            ) from error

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


def get_commit_files(commit_hash):
    """
    Read all files stored in a commit.

    Returns a dictionary containing:
    relative file path: file content in bytes
    """

    root_tree_hash = get_commit_tree_hash(commit_hash)

    files = {}

    def read_directory(tree_hash, current_path=""):
        # Read and deserialize the current tree
        tree_data = read_tree(tree_hash)
        entries = deserialize_tree(tree_data)

        for entry in entries:
            # Construct the relative file path
            if current_path:
                file_path = current_path + "/" + entry.name
            else:
                file_path = entry.name

            if entry.mode == "40000":
                # Recursively read nested directories
                read_directory(entry.object_hash, file_path)

            elif entry.mode in ("100644", "100755"):
                # Retrieve the original file content
                files[file_path] = read_blob(entry.object_hash)

            elif entry.mode == "120000":
                # Symbolic links are not restored yet
                raise NotImplementedError(
                    "Symbolic link checkout is not supported yet"
                )

            else:
                raise ValueError("Unsupported tree entry mode")

    read_directory(root_tree_hash)

    return files

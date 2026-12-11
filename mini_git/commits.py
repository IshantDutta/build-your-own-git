
import hashlib
import zlib
from pathlib import Path
from datetime import datetime

from mini_git.index import load_index
from mini_git.objects import TreeEntry, store_tree


# Location of our Mini Git repository
REPO_DIR = Path(".mygit")


def build_tree_from_index(index):
    """
    Build a tree object using only staged files.

    This creates nested trees for directories.
    """

    root = {}

    # Organize staged files into a directory structure
    for file_path, details in index.items():

        parts = file_path.split("/")

        if (
            not file_path
            or file_path.startswith("/")
            or "\\" in file_path
            or any(part in ("", ".", "..") for part in parts)
        ):
            raise ValueError("Invalid staged file path")

        current = root

        for part in parts[:-1]:
            if part not in current:
                current[part] = {}

            if not isinstance(current[part], dict):
                raise ValueError("File and directory path conflict")

            current = current[part]

        filename = parts[-1]

        if filename in current:
            raise ValueError("Duplicate staged file path")

        current[filename] = (
            details["mode"],
            details["object_hash"]
        )

    # Recursively create tree objects
    def create_tree(directory):

        entries = []

        for name, value in directory.items():

            if isinstance(value, dict):

                # Create a nested directory tree
                object_hash = create_tree(value)

                entry = TreeEntry(
                    mode="40000",
                    name=name,
                    object_hash=object_hash
                )

            else:

                mode, object_hash = value

                entry = TreeEntry(
                    mode=mode,
                    name=name,
                    object_hash=object_hash
                )

            entries.append(entry)

        return store_tree(entries)

    return create_tree(root)


def store_commit_object(content):
    """
    Store a compressed Git-compatible commit object.
    """

    # Create Git commit header
    header = f"commit {len(content)}\0".encode("ascii")

    # Combine header and content
    full_object = header + content

    # Calculate SHA-1
    commit_hash = hashlib.sha1(full_object).hexdigest()

    # Compress the object
    compressed_object = zlib.compress(full_object)

    # Determine object storage location
    object_directory = (
        REPO_DIR / "objects" / commit_hash[:2]
    )

    object_path = object_directory / commit_hash[2:]

    # Create directory
    object_directory.mkdir(parents=True, exist_ok=True)

    # Store object if it doesn't already exist
    if not object_path.exists():
        object_path.write_bytes(compressed_object)

    return commit_hash


def create_commit(
    message,
    author_name,
    author_email,
    second_parent=None
):
    """
    Create a commit from the current staging area.

    Steps:
    1. Read staged files.
    2. Build a tree.
    3. Create a commit object.
    4. Store the commit.
    5. Update the current branch.

    An optional second_parent allows creation of merge commits.
    """

    # Check repository
    if not REPO_DIR.is_dir():
        raise FileNotFoundError("Not a Mini Git repository")

    # Validate commit message
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Commit message cannot be empty")

    # Validate author information
    if (
        not isinstance(author_name, str)
        or not author_name.strip()
        or not isinstance(author_email, str)
        or not author_email.strip()
        or any(c in author_name + author_email for c in "\r\n")
    ):
        raise ValueError("Invalid author information")

    # Read HEAD
    head_path = REPO_DIR / "HEAD"
    head_content = head_path.read_text(encoding="utf-8").strip()

    # Get current branch reference
    if not head_content.startswith("ref: "):
        raise ValueError("Detached HEAD is not supported yet")

    branch_reference = head_content[5:]

    reference_path = REPO_DIR / branch_reference

    if (
        Path(branch_reference).is_absolute()
        or ".." in Path(branch_reference).parts
    ):
        raise ValueError("Invalid branch reference")

    # Read parent commit if one exists
    parent_hash = None

    if reference_path.exists():
        parent_hash = reference_path.read_text(
            encoding="ascii"
        ).strip()

        if parent_hash and (
            len(parent_hash) != 40
            or any(c not in "0123456789abcdef" for c in parent_hash)
        ):
            raise ValueError("Invalid parent commit hash")

        if not parent_hash:
            parent_hash = None

    # Validate optional second parent
    if second_parent is not None:

        if (
            not isinstance(second_parent, str)
            or len(second_parent) != 40
            or any(
                c not in "0123456789abcdef"
                for c in second_parent
            )
        ):
            raise ValueError("Invalid second parent commit hash")

        if not parent_hash:
            raise ValueError(
                "A merge commit must have a first parent"
            )

        if second_parent == parent_hash:
            raise ValueError(
                "Merge commit parents must be different"
            )

    # Step 1: Read staging area
    index = load_index()

    # Step 2: Build tree from staged files
    tree_hash = build_tree_from_index(index)

    # Generate timestamp
    now = datetime.now().astimezone()

    timestamp = int(now.timestamp())
    timezone = now.strftime("%z") or "+0000"

    # Format author and committer
    author = (
        f"{author_name} <{author_email}> "
        f"{timestamp} {timezone}"
    )

    # Step 3: Construct commit content
    commit_content = f"tree {tree_hash}\n"

    # Add first parent
    if parent_hash:
        commit_content += f"parent {parent_hash}\n"

    # Add second parent for merge commits
    if second_parent is not None:
        commit_content += f"parent {second_parent}\n"

    commit_content += f"author {author}\n"
    commit_content += f"committer {author}\n"
    commit_content += "\n"
    commit_content += message.rstrip("\n") + "\n"

    # Convert to bytes
    commit_bytes = commit_content.encode("utf-8")

    # Step 4: Store commit object
    commit_hash = store_commit_object(commit_bytes)

    # Step 5: Update current branch reference
    reference_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    reference_path.write_text(
        commit_hash + "\n",
        encoding="ascii"
    )

    print(f"Tree: {tree_hash}")
    print(f"Commit created: {commit_hash}")

    return commit_hash


import hashlib
import os
import zlib

from pathlib import Path
from dataclasses import dataclass

def sha1_hash(data: bytes) -> str:
    """
    Generate a SHA-1 hash for the given data.

    Args:
        data: Content in bytes.

    Returns:
        A 40-character hexadecimal SHA-1 hash.
    """

    # Ensure that the input is in bytes
    if not isinstance(data, bytes):
        raise TypeError("SHA-1 input must be bytes")

    # Generate the SHA-1 hash
    hash_object = hashlib.sha1(data)

    # Convert the digest into hexadecimal representation
    return hash_object.hexdigest()


def git_object_hash(data: bytes, object_type: str = "blob") -> str:
    """
    Generate a Git-compatible SHA-1 object hash.

    Args:
        data: Object content in bytes.
        object_type: Type of Git object.

    Returns:
        A 40-character hexadecimal SHA-1 hash.
    """

    # Validate the content
    if not isinstance(data, bytes):
        raise TypeError("Object content must be bytes")

    # Validate the object type
    valid_types = ("blob", "tree", "commit", "tag")

    if object_type not in valid_types:
        raise ValueError("Invalid Git object type")

    # Calculate the content size in bytes
    content_size = len(data)

    # Construct the Git object header
    header = f"{object_type} {content_size}".encode("ascii")

    # Combine header, null byte and actual content
    full_object = header + b"\0" + data

    # Generate SHA-1 hash of the complete object
    return sha1_hash(full_object)


def store_blob(data: bytes) -> str:
    """
    Store a blob object inside .mygit/objects.

    Returns:
        The SHA-1 object ID.
    """

    if not isinstance(data, bytes):
        raise TypeError("Blob content must be bytes")

    # Generate the Git-compatible object hash
    object_hash = git_object_hash(data, "blob")

    # Construct the Git object representation
    header = f"blob {len(data)}".encode("ascii")
    full_object = header + b"\0" + data

    # Compress the complete object
    compressed_object = zlib.compress(full_object)

    # Split the hash into directory and filename
    directory_name = object_hash[:2]
    file_name = object_hash[2:]

    # Construct the object directory path
    object_directory = os.path.join(
        ".mygit", "objects", directory_name
    )

    # Create the directory if it doesn't exist
    os.makedirs(object_directory, exist_ok=True)

    # Construct the final object path
    object_path = os.path.join(
        object_directory, file_name
    )

    # Avoid rewriting an existing object
    if not os.path.exists(object_path):
        with open(object_path, "wb") as object_file:
            object_file.write(compressed_object)

    print(f"Blob stored: {object_hash}")

    return object_hash


def read_blob(object_hash: str) -> bytes:
    """
    Retrieve and decompress a stored blob.

    Returns:
        Original blob content in bytes.
    """

    # Validate the object hash
    if (
        not isinstance(object_hash, str)
        or len(object_hash) != 40
        or any(c not in "0123456789abcdef" for c in object_hash)
    ):
        raise ValueError("Invalid object hash")

    # Reconstruct the object path
    directory_name = object_hash[:2]
    file_name = object_hash[2:]

    object_path = os.path.join(
        ".mygit", "objects", directory_name, file_name
    )

    # Check whether the object exists
    if not os.path.isfile(object_path):
        raise FileNotFoundError("Blob object not found")

    # Read compressed data
    with open(object_path, "rb") as object_file:
        compressed_data = object_file.read()

    # Decompress the object
    full_object = zlib.decompress(compressed_data)

    # Separate header and content
    header, content = full_object.split(b"\0", 1)

    # Extract object type and size
    object_type, object_size = header.split(b" ", 1)

    # Verify object type
    if object_type != b"blob":
        raise ValueError("Object is not a blob")

    # Verify content size
    if len(content) != int(object_size):
        raise ValueError("Blob size mismatch")

    # Verify object integrity
    if git_object_hash(content, "blob") != object_hash:
        raise ValueError("Blob hash verification failed")

    return content


def store_file(file_path: str) -> str:
    """
    Read a file and store its contents as a Git blob.

    Args:
        file_path: Path to the file.

    Returns:
        SHA-1 object ID.
    """

    # Open the file in binary read mode
    with open(file_path, "rb") as file:
        data = file.read()

    # Store the file contents as a blob
    object_hash = store_blob(data)

    return object_hash


@dataclass
class TreeEntry:
    """
    Represents one entry inside a Git tree object.
    """

    mode: str
    name: str
    object_hash: str

    def __post_init__(self):
        """
        Validate the tree entry after initialization.
        """

        # Supported Git entry modes
        valid_modes = (
            "100644",  # Normal file
            "100755",  # Executable file
            "40000",   # Directory
            "120000",  # Symbolic link
        )

        # Validate the mode
        if self.mode not in valid_modes:
            raise ValueError("Invalid tree entry mode")

        # Validate the filename
        if (
            not isinstance(self.name, str)
            or not self.name
            or self.name in (".", "..")
            or "/" in self.name
            or "\0" in self.name
        ):
            raise ValueError("Invalid tree entry name")

        # Validate the object hash
        if (
            not isinstance(self.object_hash, str)
            or len(self.object_hash) != 40
            or any(c not in "0123456789abcdef"
                   for c in self.object_hash)
        ):
            raise ValueError("Invalid object hash")


def serialize_tree(entries: list[TreeEntry]) -> bytes:
    """
    Convert a list of TreeEntry objects into Git-compatible
    binary tree data.
    """

    if not isinstance(entries, (list, tuple)):
        raise TypeError("Entries must be a list or tuple")

    # Validate every entry
    for entry in entries:
        if not isinstance(entry, TreeEntry):
            raise TypeError("All entries must be TreeEntry objects")

    # Git sorts entries by their names.
    # Directories are treated as if their names end with '/'.
    sorted_entries = sorted(
        entries,
        key=lambda entry: (
            entry.name.encode("utf-8")
            + (b"/" if entry.mode == "40000" else b"")
        )
    )

    serialized_data = b""

    for entry in sorted_entries:

        # Convert mode and filename into bytes
        mode = entry.mode.encode("ascii")
        name = entry.name.encode("utf-8")

        # Convert 40-character hexadecimal hash into 20 bytes
        object_hash = bytes.fromhex(entry.object_hash)

        # Construct the complete tree entry
        serialized_entry = (
            mode
            + b" "
            + name
            + b"\0"
            + object_hash
        )

        # Append the entry to the complete tree data
        serialized_data += serialized_entry

    return serialized_data



def store_tree(entries: list[TreeEntry]) -> str:
    """
    Serialize, hash, compress and store a Git tree object.

    Returns the SHA-1 object hash.
    """

    # Step 1: Serialize tree entries
    tree_data = serialize_tree(entries)

    # Step 2: Construct Git object header
    header = f"tree {len(tree_data)}\0".encode("ascii")

    # Step 3: Combine header and tree data
    full_object = header + tree_data

    # Step 4: Calculate SHA-1
    object_hash = hashlib.sha1(full_object).hexdigest()

    # Step 5: Compress the complete object
    compressed_object = zlib.compress(full_object)

    # Step 6: Determine object storage location
    object_directory = (
        Path.cwd()
        / ".mygit"
        / "objects"
        / object_hash[:2]
    )

    object_path = object_directory / object_hash[2:]

    # Step 7: Create directory if necessary
    object_directory.mkdir(parents=True, exist_ok=True)

    # Step 8: Store object only if it doesn't already exist
    if not object_path.exists():
        object_path.write_bytes(compressed_object)

    return object_hash


def read_tree(object_hash: str) -> bytes:
    """
    Retrieve and verify a stored Git tree object.

    Returns the original serialized tree data.
    """

    # Validate object hash
    if (
        not isinstance(object_hash, str)
        or len(object_hash) != 40
        or any(c not in "0123456789abcdef" for c in object_hash)
    ):
        raise ValueError("Invalid object hash")

    # Locate object
    object_path = (
        Path.cwd()
        / ".mygit"
        / "objects"
        / object_hash[:2]
        / object_hash[2:]
    )

    # Read compressed object
    compressed_object = object_path.read_bytes()

    # Decompress object
    full_object = zlib.decompress(compressed_object)

    # Verify SHA-1 integrity
    calculated_hash = hashlib.sha1(full_object).hexdigest()

    if calculated_hash != object_hash:
        raise ValueError("Object hash verification failed")

    # Separate header and content
    header, tree_data = full_object.split(b"\0", 1)

    # Verify object type
    if not header.startswith(b"tree "):
        raise ValueError("Object is not a tree")

    # Verify declared content size
    declared_size = int(header[5:])

    if declared_size != len(tree_data):
        raise ValueError("Tree object size mismatch")

    return tree_data


def deserialize_tree(data: bytes) -> list[TreeEntry]:
    """
    Convert binary Git tree data back into TreeEntry objects.
    """

    if not isinstance(data, bytes):
        raise TypeError("Tree data must be bytes")

    entries = []
    position = 0

    while position < len(data):

        # Find the space separating mode and filename
        space_index = data.find(b" ", position)

        if space_index == -1:
            raise ValueError("Invalid tree entry: missing space")

        # Find the null byte separating filename and hash
        null_index = data.find(b"\0", space_index + 1)

        if null_index == -1:
            raise ValueError("Invalid tree entry: missing null byte")

        # Extract mode and filename
        mode_bytes = data[position:space_index]
        name_bytes = data[space_index + 1:null_index]

        # The hash starts immediately after the null byte
        hash_start = null_index + 1
        hash_end = hash_start + 20

        # Check whether the complete hash exists
        if hash_end > len(data):
            raise ValueError("Invalid tree entry: incomplete hash")

        hash_bytes = data[hash_start:hash_end]

        try:
            mode = mode_bytes.decode("ascii")
            name = name_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("Invalid tree entry encoding")

        # Convert binary hash into hexadecimal string
        object_hash = hash_bytes.hex()

        # Reconstruct the TreeEntry object
        entry = TreeEntry(
            mode=mode,
            name=name,
            object_hash=object_hash
        )

        entries.append(entry)

        # Move to the beginning of the next entry
        position = hash_end

    return entries



def build_tree_from_directory(directory: str | Path) -> str:
    """
    Recursively build a Git tree from a directory.

    Files are stored as blobs.
    Subdirectories are stored as nested trees.

    Returns:
        The SHA-1 hash of the root tree.
    """

    # Convert the directory into a Path object
    directory = Path(directory)

    # Check whether the directory exists
    if not directory.exists():
        raise FileNotFoundError("Directory does not exist")

    if not directory.is_dir():
        raise NotADirectoryError("Path is not a directory")

    # Store all entries belonging to this directory
    entries = []

    # Visit every item inside the directory
    for item in directory.iterdir():

        # Never include the repository's own object database
        if item.name == ".mygit" and directory.resolve() == Path.cwd().resolve():
            continue

        # Handle symbolic links before checking directories
        if item.is_symlink():

            # Store the link target as blob content
            link_target = os.fsencode(os.readlink(item))
            object_hash = store_blob(link_target)

            entry = TreeEntry(
                mode="120000",
                name=item.name,
                object_hash=object_hash
            )

        # Handle subdirectories recursively
        elif item.is_dir():

            # Build the nested tree
            object_hash = build_tree_from_directory(item)

            entry = TreeEntry(
                mode="40000",
                name=item.name,
                object_hash=object_hash
            )

        # Handle regular files
        elif item.is_file():

            # Store the file as a blob
            object_hash = store_file(str(item))

            entry = TreeEntry(
                mode="100644",
                name=item.name,
                object_hash=object_hash
            )

        else:
            # Ignore unsupported filesystem entries
            continue

        # Add the entry to the current directory tree
        entries.append(entry)

    # Serialize, hash, compress and store the tree
    tree_hash = store_tree(entries)

    return tree_hash

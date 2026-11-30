import os
import pytest
import zlib

from mini_git.objects import sha1_hash
from mini_git.objects import git_object_hash
from mini_git.objects import store_blob, read_blob
from mini_git.objects import store_file
from mini_git.objects import TreeEntry
from mini_git.objects import deserialize_tree

from mini_git.objects import (
    build_tree_from_directory,
    read_tree,
    deserialize_tree,
    read_blob
)



def test_sha1_known_value():

    result = sha1_hash(b"abc")

    assert result == "a9993e364706816aba3e25717850c26c9cd0d89d"


def test_sha1_empty_content():

    result = sha1_hash(b"")

    assert result == "da39a3ee5e6b4b0d3255bfef95601890afd80709"


def test_identical_content_same_hash():

    file_a = b"Hello World"
    file_b = b"Hello World"

    assert sha1_hash(file_a) == sha1_hash(file_b)


def test_different_content_different_hash():

    file_a = b"Hello World"
    file_b = b"Hello Git"

    assert sha1_hash(file_a) != sha1_hash(file_b)


def test_binary_content():

    binary_data = bytes([0, 1, 2, 3, 255])

    result = sha1_hash(binary_data)

    assert len(result) == 40


def test_invalid_input():

    with pytest.raises(TypeError):
        sha1_hash("Hello")




def test_empty_blob_hash():

    result = git_object_hash(b"")

    # Known Git SHA-1 hash of an empty blob
    assert result == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def test_git_object_hash_format():

    result = git_object_hash(b"Hello")

    assert len(result) == 40


def test_git_hash_differs_from_raw_hash():

    data = b"Hello"

    raw_hash = sha1_hash(data)
    object_hash = git_object_hash(data)

    assert raw_hash != object_hash


def test_different_object_types_produce_different_hashes():

    data = b"Hello"

    blob_hash = git_object_hash(data, "blob")
    tree_hash = git_object_hash(data, "tree")

    assert blob_hash != tree_hash


def test_invalid_object_type():

    with pytest.raises(ValueError):
        git_object_hash(b"Hello", "invalid")


def test_git_object_rejects_string():

    with pytest.raises(TypeError):
        git_object_hash("Hello")




def test_store_and_read_blob(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    data = b"Hello World"

    object_hash = store_blob(data)

    retrieved_data = read_blob(object_hash)

    assert retrieved_data == data


def test_store_empty_blob(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    object_hash = store_blob(b"")

    assert read_blob(object_hash) == b""


def test_store_binary_blob(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    data = bytes([0, 1, 2, 3, 255])

    object_hash = store_blob(data)

    assert read_blob(object_hash) == data


def test_identical_blobs_share_object(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    data = b"Hello World"

    hash_a = store_blob(data)
    hash_b = store_blob(data)

    assert hash_a == hash_b

    object_path = os.path.join(
        ".mygit", "objects", hash_a[:2], hash_a[2:]
    )

    assert os.path.isfile(object_path)


def test_missing_blob(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    with pytest.raises(FileNotFoundError):
        read_blob("a" * 40)




def test_store_text_file(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    file_path = tmp_path / "hello.txt"
    file_path.write_bytes(b"Hello World")

    object_hash = store_file(str(file_path))

    assert read_blob(object_hash) == b"Hello World"


def test_store_binary_file(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    os.makedirs(".mygit/objects")

    binary_data = bytes([0, 1, 2, 3, 255])

    file_path = tmp_path / "image.bin"
    file_path.write_bytes(binary_data)

    object_hash = store_file(str(file_path))

    assert read_blob(object_hash) == binary_data


def test_store_missing_file():

    with pytest.raises(FileNotFoundError):
        store_file("nonexistent_file.txt")



def test_create_valid_tree_entry():

    entry = TreeEntry(
        mode="100644",
        name="main.py",
        object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    assert entry.mode == "100644"
    assert entry.name == "main.py"
    assert entry.object_hash == "86bbd86772f7c496c400c5bef7009f057f17f235"


def test_create_directory_tree_entry():

    entry = TreeEntry(
        mode="40000",
        name="src",
        object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    assert entry.mode == "40000"
    assert entry.name == "src"


def test_invalid_tree_entry_mode():

    with pytest.raises(ValueError):
        TreeEntry(
            mode="999999",
            name="main.py",
            object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
        )


def test_invalid_tree_entry_name():

    with pytest.raises(ValueError):
        TreeEntry(
            mode="100644",
            name="",
            object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
        )


def test_invalid_tree_entry_hash():

    with pytest.raises(ValueError):
        TreeEntry(
            mode="100644",
            name="main.py",
            object_hash="invalid_hash"
        )


def test_tree_entry_rejects_directory_path():

    with pytest.raises(ValueError):
        TreeEntry(
            mode="100644",
            name="src/main.py",
            object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
        )



from mini_git.objects import serialize_tree


def test_serialize_empty_tree():

    result = serialize_tree([])

    assert result == b""


def test_serialize_single_tree_entry():

    entry = TreeEntry(
        mode="100644",
        name="main.py",
        object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    result = serialize_tree([entry])

    expected = (
        b"100644 main.py\0"
        + bytes.fromhex(
            "86bbd86772f7c496c400c5bef7009f057f17f235"
        )
    )

    assert result == expected


def test_serialized_hash_is_20_bytes():

    entry = TreeEntry(
        mode="100644",
        name="main.py",
        object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    result = serialize_tree([entry])

    # Metadata is 15 bytes
    assert len(result[15:]) == 20


def test_serialize_multiple_entries():

    entry1 = TreeEntry(
        "100644",
        "main.py",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    entry2 = TreeEntry(
        "100644",
        "README.md",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    result = serialize_tree([entry1, entry2])

    assert result.startswith(b"100644 README.md\0")
    assert b"100644 main.py\0" in result


def test_tree_entries_are_sorted():

    entry1 = TreeEntry(
        "100644",
        "zebra.txt",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    entry2 = TreeEntry(
        "100644",
        "apple.txt",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    result = serialize_tree([entry1, entry2])

    assert result.startswith(b"100644 apple.txt\0")



def test_tree_directory_sorting():

    directory = TreeEntry(
        "40000",
        "src",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    file_entry = TreeEntry(
        "100644",
        "src.txt",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    result = serialize_tree([file_entry, directory])

    # Git treats directory names as if they end with '/'
    # '.' (46) comes before '/' (47)
    assert result.startswith(b"100644 src.txt\0")



from mini_git.objects import store_tree, read_tree


def test_store_and_read_tree(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    from mini_git.repository import init_repository

    init_repository()

    entry = TreeEntry(
        "100644",
        "main.py",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    tree_hash = store_tree([entry])

    retrieved = read_tree(tree_hash)

    assert retrieved == serialize_tree([entry])


def test_store_empty_tree(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    from mini_git.repository import init_repository

    init_repository()

    tree_hash = store_tree([])

    assert read_tree(tree_hash) == b""


def test_tree_object_is_compressed(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    from mini_git.repository import init_repository

    init_repository()

    tree_hash = store_tree([])

    object_path = (
        tmp_path
        / ".mygit"
        / "objects"
        / tree_hash[:2]
        / tree_hash[2:]
    )

    stored_data = object_path.read_bytes()

    assert zlib.decompress(stored_data).startswith(b"tree 0\0")


def test_identical_trees_share_object(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    from mini_git.repository import init_repository

    init_repository()

    entry = TreeEntry(
        "100644",
        "main.py",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    hash1 = store_tree([entry])
    hash2 = store_tree([entry])

    assert hash1 == hash2


def test_invalid_tree_hash():

    with pytest.raises(ValueError):
        read_tree("invalid_hash")



def test_deserialize_empty_tree():

    result = deserialize_tree(b"")

    assert result == []


def test_deserialize_single_tree_entry():

    original = TreeEntry(
        "100644",
        "main.py",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    serialized = serialize_tree([original])

    result = deserialize_tree(serialized)

    assert len(result) == 1
    assert result[0].mode == "100644"
    assert result[0].name == "main.py"
    assert result[0].object_hash == original.object_hash


def test_deserialize_multiple_entries():

    entry1 = TreeEntry(
        "100644",
        "main.py",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    entry2 = TreeEntry(
        "100644",
        "README.md",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    serialized = serialize_tree([entry1, entry2])

    result = deserialize_tree(serialized)

    assert len(result) == 2
    assert result[0].name == "README.md"
    assert result[1].name == "main.py"


def test_deserialize_directory_entry():

    directory = TreeEntry(
        "40000",
        "src",
        "86bbd86772f7c496c400c5bef7009f057f17f235"
    )

    serialized = serialize_tree([directory])

    result = deserialize_tree(serialized)

    assert result[0].mode == "40000"
    assert result[0].name == "src"


def test_deserialize_missing_space():

    with pytest.raises(ValueError):
        deserialize_tree(b"100644main.py\0")


def test_deserialize_missing_null_byte():

    with pytest.raises(ValueError):
        deserialize_tree(b"100644 main.py")


def test_deserialize_incomplete_hash():

    with pytest.raises(ValueError):
        deserialize_tree(b"100644 main.py\0abc")



def prepare_repository(tmp_path, monkeypatch):
    """Create an isolated Mini Git repository for testing."""

    monkeypatch.chdir(tmp_path)

    objects_dir = tmp_path / ".mygit" / "objects"
    objects_dir.mkdir(parents=True)


def test_build_nested_directory(tmp_path, monkeypatch):

    prepare_repository(tmp_path, monkeypatch)

    # Create a sample project
    (tmp_path / "main.py").write_text("print('Hello')")

    src = tmp_path / "src"
    src.mkdir()

    (src / "calculator.py").write_text("def add(a, b): return a + b")

    # Build the root tree
    root_hash = build_tree_from_directory(tmp_path)

    root_entries = deserialize_tree(read_tree(root_hash))

    # Find the src directory entry
    src_entry = next(
        entry for entry in root_entries
        if entry.name == "src"
    )

    assert src_entry.mode == "40000"

    # Read the nested tree
    src_entries = deserialize_tree(
        read_tree(src_entry.object_hash)
    )

    assert len(src_entries) == 1
    assert src_entries[0].name == "calculator.py"

    # Verify the file blob
    content = read_blob(src_entries[0].object_hash)

    assert content == b"def add(a, b): return a + b"


def test_mygit_directory_is_excluded(tmp_path, monkeypatch):

    prepare_repository(tmp_path, monkeypatch)

    (tmp_path / "main.py").write_text("Hello")

    root_hash = build_tree_from_directory(tmp_path)

    entries = deserialize_tree(read_tree(root_hash))

    names = [entry.name for entry in entries]

    assert "main.py" in names
    assert ".mygit" not in names


def test_empty_nested_directory(tmp_path, monkeypatch):

    prepare_repository(tmp_path, monkeypatch)

    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    root_hash = build_tree_from_directory(tmp_path)

    entries = deserialize_tree(read_tree(root_hash))

    empty_entry = next(
        entry for entry in entries
        if entry.name == "empty"
    )

    assert empty_entry.mode == "40000"

    nested_entries = deserialize_tree(
        read_tree(empty_entry.object_hash)
    )

    assert nested_entries == []

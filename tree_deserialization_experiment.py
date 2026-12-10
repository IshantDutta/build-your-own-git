
from mini_git.objects import (
    TreeEntry,
    store_tree,
    read_tree,
    deserialize_tree
)

# Create two entries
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

# Store the tree
tree_hash = store_tree([entry1, entry2])

print("Stored Tree Hash:", tree_hash)

# Retrieve binary tree data
tree_data = read_tree(tree_hash)

# Deserialize binary data
entries = deserialize_tree(tree_data)

print("\nReconstructed Tree Entries:")

for entry in entries:
    print("------------------------")
    print("Mode:", entry.mode)
    print("Filename:", entry.name)
    print("Object Hash:", entry.object_hash)

# Verify reconstruction
print("\nVerification:", len(entries) == 2)

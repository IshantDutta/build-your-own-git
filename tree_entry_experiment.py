
from mini_git.objects import TreeEntry


entry = TreeEntry(
    mode="100644",
    name="main.py",
    object_hash="86bbd86772f7c496c400c5bef7009f057f17f235"
)

print("Tree Entry Details")
print("------------------")

print("Mode:", entry.mode)
print("Filename:", entry.name)
print("Object Hash:", entry.object_hash)

print("\nEntry created successfully!")

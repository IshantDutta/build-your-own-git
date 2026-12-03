
from mini_git.objects import sha1_hash, git_object_hash

data = b"Hello"

print("Original content:", data)

print("\nRaw SHA-1:")
print(sha1_hash(data))

print("\nGit blob SHA-1:")
print(git_object_hash(data))

print("\nGit tree SHA-1:")
print(git_object_hash(data, "tree"))

print("\nEmpty blob SHA-1:")
print(git_object_hash(b""))

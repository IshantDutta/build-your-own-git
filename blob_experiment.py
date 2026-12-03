
from mini_git.objects import store_blob, read_blob


# Content we want to store
data = b"Hello World"

# Store the content
object_hash = store_blob(data)

print("\nObject ID:", object_hash)

# Retrieve the content
retrieved = read_blob(object_hash)

print("Retrieved content:", retrieved)

# Verify the content
print("Content matches:", retrieved == data)

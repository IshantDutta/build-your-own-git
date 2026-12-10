
from mini_git.objects import store_file, read_blob

# Store the actual file
object_hash = store_file("hello.txt")

print("Object ID:", object_hash)

# Retrieve the stored content
content = read_blob(object_hash)

print("Retrieved content:", content.decode("utf-8"))

# Verify
print("Verification:", content.decode("utf-8") ==
      "Hello from my own Git implementation!")

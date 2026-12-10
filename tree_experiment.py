
# Our example blob hash
object_hash = "86bbd86772f7c496c400c5bef7009f057f17f235"

# Convert hexadecimal hash into 20-byte binary data
binary_hash = bytes.fromhex(object_hash)

# Create the tree entry metadata
mode = b"100644"
filename = b"main.py"

# Serialize the tree entry
entry = mode + b" " + filename + b"\0" + binary_hash

print("Original hash length:", len(object_hash))
print("Binary hash length:", len(binary_hash))

print("Tree entry length:", len(entry))
print("Serialized entry:", entry)

# Verify the structure
assert len(binary_hash) == 20
assert entry.startswith(b"100644 main.py\0")

print("\nTree entry serialization successful!")

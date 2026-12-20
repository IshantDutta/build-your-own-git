# Mini Git - System Architecture

## 1. Overview

Mini Git is a miniature version-control system inspired by Git.

The project is primarily implemented in Python, with a C core providing selected low-level operations.

Its architecture is divided into several modules responsible for repository management, object storage, staging, commits, history, branches, checkout and merging.

The main entry point is `main.py`, which passes CLI commands to the command dispatcher in `mini_git/commands.py`.

## 2. High-Level Architecture

```text
                 User
                  |
                  v
               main.py
                  |
                  v
          commands.py
                  |
        +---------+----------+
        |         |          |
        v         v          v
    Repository  Index     Commit/History
        |         |          |
        +---------+----------+
                  |
                  v
             Object Store
                  |
             +----+----+
             |         |
             v         v
          Python      C Core
          hashlib    SHA-1
             |         |
             +----+----+
                  |
                  v
              .mygit/
                  |
        +---------+----------+
        |         |          |
      Objects   References   HEAD
```

The diagram represents the main logical components. The C backend is optional and is used for selected hashing operations.

## 3. Repository Layer

**File:** `mini_git/repository.py`

The repository layer initializes and manages the internal Mini Git repository.

Running:

```bash
python main.py init
```

creates the `.mygit` directory.

Its internal structure includes:

```text
.mygit/
├── objects/
├── refs/
│   └── heads/
├── HEAD
├── config
└── index
```

Responsibilities:

- Initialize repository directories.
- Create the initial branch reference.
- Maintain the HEAD reference.
- Store and retrieve user configuration.
- Provide repository-related validation.

HEAD normally contains a symbolic reference to the active branch, such as:

```text
ref: refs/heads/main
```

## 4. Object Storage

**File:** `mini_git/objects.py`

Mini Git uses content-addressed storage.

Objects are identified by SHA-1 hashes calculated from their Git-style object representation.

The general object format is:

```text
<object-type> <content-size>\0<content>
```

The complete object is hashed and compressed using zlib before being stored.

Object files are organized by the first two characters of their hash:

```text
.mygit/objects/
└── ab/
    └── cdef...
```

### Blob objects

Blobs store file contents.

The object's hash depends on its type, content size and contents.

### Tree objects

Trees represent directory snapshots.

Each tree entry contains information such as:

- File or directory mode.
- Entry name.
- Referenced object hash.

Nested directories are represented by nested tree objects.

### Object validation

Blob and tree readers validate the stored object type, declared size and content hash when reading objects. Commit reading checks compression and commit-object structure and reports malformed data as a readable error.

## 5. Staging and Index

**File:** `mini_git/index.py`

The index represents the staging area.

When a user runs:

```bash
python main.py add example.txt
```

Mini Git reads the file, creates or stores its blob object and records the staged information in the index.

The index stores information including:

- Repository-relative file path.
- File mode.
- Blob object hash.

The index is persisted inside `.mygit/index` using JSON.

The staging layer also validates file paths to prevent unsafe access to repository internals and paths outside the repository.

## 6. Commit System

**File:** `mini_git/commits.py`

A commit records a snapshot of the staged project state.

The commit process is:

1. Read the staging index.
2. Build a tree from staged files.
3. Create the commit metadata.
4. Include the parent commit reference when applicable.
5. Store the commit object.
6. Update the active branch reference.

A commit contains:

- Root tree hash.
- Parent commit hash or hashes.
- Author information.
- Commit timestamp.
- Commit message.

Merge commits can contain two parent references.

## 7. Commit History

**File:** `mini_git/history.py`

The history module reads commit objects and follows their parent references.

The `log` command displays:

- Commit hash.
- Author.
- Commit message.

**History traversal:** The current `log` implementation follows the first-parent chain. It presents a linear history view and does not render the full commit graph or traverse commits reachable only through a merge commit's second parent.

The history module also provides functionality to retrieve a commit's root tree and reconstruct the file snapshot represented by that commit.

## 8. Branch Management

**File:** `mini_git/branches.py`

Branches are represented by files under:

```text
.mygit/refs/heads/
```

Each branch reference stores the hash of its latest commit.

The branch module supports:

- Listing branches.
- Creating branches.
- Identifying the current branch.
- Switching branches.

HEAD identifies the currently active branch.

## 9. Checkout and Working Directory Restoration

**File:** `mini_git/checkout.py`

Checkout restores the working directory to match a selected commit.

Before changing branches, Mini Git performs safety checks for:

- Staged changes.
- Unstaged modifications.
- Untracked files that could be overwritten.

The restoration process reconstructs the committed snapshot and updates the index.

Branch switching updates HEAD after restoring the target snapshot.

The implementation also includes rollback handling for failures during branch switching.

**Current limitation:** Symbolic-link entries can be represented in tree objects, but symbolic-link checkout/restoration is not supported.

## 10. Merge System

**File:** `mini_git/merge.py`

Mini Git supports fast-forward and three-way merging.

### Fast-forward merge

When the current branch is directly behind the target branch, Mini Git restores the target snapshot and advances the current branch reference.

No new merge commit is necessary.

### Three-way merge

When both branches have independent changes, Mini Git:

1. Finds their common ancestor.
2. Reads the three relevant commit snapshots.
3. Compares changes made on both branches.
4. Combines changes that can be merged automatically.
5. Identifies conflicting files.

Conflict-free three-way merges are completed automatically by the CLI by creating a merge commit.

### Conflict resolution

When conflicts occur, Mini Git writes conflict markers into affected files.

The user manually resolves these files and stages the resolved versions.

### Persistent merge state

An unfinished merge is recorded in:

```text
.mygit/MERGE_STATE
```

This stores the original branch commit, target commit and common ancestor.

### Completing a merge

```bash
python main.py add resolved-file.txt
python main.py merge --continue
```

The continuation process verifies that conflicting files have been resolved and staged before creating a two-parent merge commit.

### Aborting a merge

```bash
python main.py merge --abort
```

The abort operation restores the original committed snapshot and clears the merge state after successful restoration.

## 11. C Core

**Directory:** `c_core/`

The C core implements selected low-level operations using C11.

Its components include:

- Buffer management.
- SHA-1 hashing.
- Git-style object hashing.
- Compressed blob storage.

The native library is built as:

```text
c_core/mini_git_core.dll
```

The C build uses GCC and zlib.

Build and run the C tests using:

```bash
bash c_core/build.sh
bash c_core/test.sh
```

The C test suite covers the buffer, SHA-1, object and object-storage components.

## 12. Python-C Integration

**File:** `mini_git/c_hash.py`

Python communicates with the native C library through `ctypes`.

The hashing layer attempts to load the native library and configure its function signatures.

On Windows, the optional environment variable:

```text
MINI_GIT_RUNTIME_DIR
```

can specify the directory containing the native runtime dependencies.

If the C library cannot be loaded, the implementation falls back to Python's built-in `hashlib`.

This allows the Python implementation to remain usable even when the native backend is unavailable.

## 13. Testing Architecture

**Directory:** `tests/`

Python tests use pytest to validate repository operations, object storage, commits, branches, checkout and merging.

**Directory:** `c_core/tests/`

The C tests validate individual native components.

The project therefore has two complementary test layers:

- Python integration and functionality tests.
- C component-level tests.

## 14. Design Principles

The project explores several fundamental version-control concepts:

- Content-addressed storage.
- Immutable object representation.
- Snapshot-based commits.
- Parent-linked commit history.
- Branch references and HEAD.
- Staging indexes.
- Three-way merging.
- Conflict detection and resolution.
- Python-C interoperability.

## 15. Scope and Current Limitations

Mini Git deliberately implements a focused subset of version-control functionality. The following behaviour is not currently implemented:

- A `status` command for summarising working-tree and staging changes.
- Full commit-graph traversal and graph-style history display. The `log` command follows first parents only.
- Detached HEAD operation.
- Symbolic-link checkout/restoration.
- Remote repository operations such as `fetch`, `pull` and `push`.

These limitations are intentional boundaries of this educational implementation, not claims of compatibility with the full Git command set.

Mini Git is intended to demonstrate version-control concepts. It is not a complete replacement for Git or a production-ready version-control system.

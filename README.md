# Build Your Own Git

A miniature, Git-inspired version-control system built in Python, with a C core for selected low-level operations.

The goal of this project is to understand how Git works internally by implementing its fundamental concepts: content-addressed object storage, staging, snapshots, commits, branches, checkout, and merging.

> **Status:** Core implementation and automated testing completed. This is an educational project, not a replacement for Git.

## Features

- **Repository initialization:** Creates a `.mygit` directory with object storage, references, `HEAD`, and configuration.
- **Configuration:** Stores and retrieves user identity for commit metadata.
- **Blob objects:** Stores file contents using Git-style object headers, SHA-1 identifiers, and zlib compression.
- **Tree objects:** Serializes directory structures and builds snapshots from staged files.
- **Staging:** Tracks file changes through an index.
- **Commits and history:** Creates commits, links parent commits, updates branch references, and displays a first-parent history.
- **Branches:** Supports branch creation, listing, and switching.
- **Checkout:** Restores tracked files from repository snapshots, with safety checks for uncommitted changes.
- **Merge:** Supports fast-forward and three-way merges, conflict detection, conflict resolution, merge continuation, and merge abortion.
- **C core:** Implements buffer management, SHA-1 hashing, Git-style object hashing, and compressed blob storage.
- **Python-C integration:** Uses the C SHA-1 backend when available and falls back to Python's `hashlib` implementation when it is unavailable.

## Technology Stack

- Python
- C (C11)
- SHA-1
- zlib
- `ctypes` for Python-C integration
- `pytest` for automated testing
- GCC / MSYS2 UCRT64 for the Windows C build environment

## Project Structure

```text
build-your-own-git/
├── c_core/
│   ├── include/
│   ├── src/
│   ├── tests/
│   ├── build.sh
│   └── test.sh
├── mini_git/
│   ├── repository.py
│   ├── commands.py
│   ├── objects.py
│   ├── c_hash.py
│   ├── index.py
│   ├── commits.py
│   ├── history.py
│   ├── branches.py
│   ├── checkout.py
│   └── merge.py
├── tests/
├── docs/
├── main.py
├── README.md
└── requirements.txt
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/IshantDutta/build-your-own-git.git
cd build-your-own-git
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Initialize a repository

```bash
python main.py init
```

### 5. Configure your identity

```bash
python main.py config user.name "Your Name"
python main.py config user.email "you@example.com"
```

### 6. Stage and commit files

```bash
python main.py add path/to/file.txt
python main.py commit -m "Initial commit"
```

### 7. Explore history and branches

```bash
python main.py log
python main.py branch
python main.py branch feature/example
python main.py checkout feature/example
```

Run Mini Git commands from the working directory you want the `.mygit` repository to manage.

## Optional: Build the C Backend (Windows)

The Python implementation works without the C backend using Python's built-in `hashlib` implementation.

To build the native C backend:

1. Install [MSYS2](https://www.msys2.org/) and the UCRT64 GCC toolchain.
2. Open the MSYS2 UCRT64 terminal.
3. Install GCC and zlib if they are not already installed:

```bash
pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-zlib
```

4. Navigate to the cloned project and build the C library:

```bash
bash c_core/build.sh
```

5. Run the C test suite:

```bash
bash c_core/test.sh
```

6. In Windows PowerShell, configure the MSYS2 runtime directory:

```powershell
$env:MINI_GIT_RUNTIME_DIR = "C:\msys64\ucrt64\bin"
```

7. Verify that the C backend loaded:

```powershell
python -c "from mini_git.c_hash import using_c_backend; print('C backend active:', using_c_backend())"
```

If the backend is unavailable, Mini Git automatically falls back to Python's `hashlib` implementation.

The environment variable applies to the current PowerShell session.

## Merge Workflow

Mini Git supports both fast-forward and three-way merging.

To merge another branch:

```bash
python main.py merge feature/example
```

When conflicts occur, Mini Git reports the affected files. Resolve them manually, stage the resolved files, and continue the merge:

```bash
python main.py add path/to/resolved-file.txt
python main.py merge --continue
```

To cancel an in-progress merge and restore the previous state:

```bash
python main.py merge --abort
```

Conflict-free three-way merges are completed automatically.

## Running Tests

### Python tests

Run the complete Python test suite:

```powershell
python -m pytest -q .\tests
```

### C tests

Build and run the C test suite using the MSYS2 UCRT64 terminal:

```bash
bash c_core/build.sh
bash c_core/test.sh
```

The C build requires GCC and zlib.

The Python implementation can operate independently of the native C library through its `hashlib` fallback.

## Scope and Limitations

Mini Git deliberately implements a focused subset of version-control functionality. It is an educational project rather than a drop-in replacement for Git.

Current limitations include:

- There is no `status` command.
- The `log` command follows the first-parent chain. It does not display a complete commit graph or list commits reachable only through a merge commit's second parent.
- Detached HEAD operation is not supported.
- Symbolic links can be represented in tree objects, but checkout/restoration of symbolic links is not supported.
- Mini Git does not implement remote repository operations such as `fetch`, `pull`, or `push`.

Use regular Git to manage and share the source code for this project; Mini Git manages its own local repository data in `.mygit`.

## Concepts Explored

- Content-addressed storage
- SHA-1 hashing
- Git object format
- Blob, tree, and commit objects
- zlib compression
- Staging indexes
- Snapshot creation and restoration
- Commit history and parent references
- Branch management
- Fast-forward and three-way merging
- Merge conflict detection and resolution
- Python-C interoperability
- Low-level memory and buffer management in C

## Author

**Ishant Chandra Dutta**

- GitHub: [@IshantDutta](https://github.com/IshantDutta)
- GitHub Profile: https://github.com/IshantDutta
- Project Repository: [Build Your Own Git](https://github.com/IshantDutta/build-your-own-git)

---

This project was created for learning and experimentation. It is not intended to replace Git or serve as a production version-control system.

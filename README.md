# Build Your Own Git

A small, educational Git-inspired version-control system written in Python. The project explores how Git stores content, builds snapshots, records commits, and manages branch references.

> **Status:** Actively developed. Some areas, including the C core and merge workflow integration, are still works in progress.

## What is implemented

- **Repository initialization:** Creates a `.mygit` directory with object storage, branch references, `HEAD`, and repository configuration.
- **Configuration:** Stores and reads user name and email for commit metadata.
- **Staging:** Adds individual files to a JSON-based index and stores their content as blob objects.
- **Git-style object storage:** Builds SHA-1 object IDs, writes compressed objects, and validates object hashes and sizes when reading.
- **Trees and snapshots:** Serializes and deserializes tree entries and builds directory trees from staged content.
- **Commits and history:** Creates commit objects, links parent commits, updates the current branch reference, and reads commit history.
- **Branches and checkout:** Includes branch listing/creation, branch switching, and checkout-related functionality.
- **Merge analysis:** Contains helper functions for finding common ancestors, comparing snapshots, and identifying file-level conflicts. The merge workflow is not yet exposed as a complete CLI command.

## Project structure

```text
build-your-own-git/
├── main.py
├── mini_git/
│   ├── repository.py
│   ├── commands.py
│   ├── objects.py
│   ├── index.py
│   ├── commits.py
│   ├── history.py
│   ├── branches.py
│   ├── checkout.py
│   └── merge.py
├── tests/
├── docs/
└── c_core/
```

## Run locally

Use Python 3.10 or later.

1. Clone the repository:

```bash
git clone https://github.com/IshantDutta/build-your-own-git.git
cd build-your-own-git
```

2. Initialize a Mini Git repository in the project directory you want to version:

```bash
python main.py init
```

3. Configure commit identity:

```bash
python main.py config user.name "Your Name"
python main.py config user.email "you@example.com"
```

4. Stage a file and create a commit:

```bash
python main.py add path/to/file.txt
python main.py commit -m "Add first file"
```

5. Inspect history and branches:

```bash
python main.py log
python main.py branch
python main.py branch feature/example
python main.py checkout feature/example
```

Run commands from the working directory that you want the `.mygit` repository to manage. The current `add` command stages individual files; directory staging is not yet supported.

## Tests

The `tests/` directory contains tests for object handling, repositories, staging index, commits, history, branches, checkout, and merge-related helpers.

Run the test suite with:

```bash
python -m pytest
```

## Concepts explored

- SHA-1 content addressing
- Git object headers and compressed object storage
- Blob, tree, and commit objects
- Staging indexes and snapshots
- Parent-linked commit history
- Branch references and checkout
- Common-ancestor search and three-way file comparison

## Author

**Ishant Chandra Dutta**

- GitHub: [@IshantDutta](https://github.com/IshantDutta)
- Profile: [GitHub profile](https://github.com/IshantDutta/IshantDutta)

---

This project is for learning and experimentation. It is not intended to replace Git or be used as a production version-control system.

# Build Your Own Git
## Project Development, Debugging and Technical Report

**Project:** Build Your Own Git  
**Repository:** https://github.com/IshantDutta/build-your-own-git  
**Primary languages:** Python and C  
**Environment:** Windows, Visual Studio Code, PowerShell, MSYS2 UCRT64  
**Testing framework:** pytest  
**Development period covered:** November–December 2026

---

# 1. Project Overview

Build Your Own Git is an educational implementation of a miniature version-control system inspired by Git.

The main objective was to understand how Git works internally by implementing its fundamental mechanisms rather than simply using existing Git commands.

The project was developed primarily in Python, with selected low-level operations implemented in C. The two languages were integrated using Python's `ctypes` library.

The implementation explores several fundamental concepts:

- Content-addressed object storage.
- SHA-1 hashing.
- Blob, tree and commit objects.
- Zlib compression.
- File staging and index management.
- Commit creation and history.
- Branch management and checkout.
- Fast-forward and three-way merging.
- Merge conflict detection and resolution.
- Python and C interoperability.
- Automated testing and error handling.

The project was developed incrementally, with individual features implemented, tested, debugged and refined.

# 2. Project Objectives

The primary objectives were:

1. Understand the internal architecture of Git.
2. Implement a Git-inspired repository structure.
3. Understand how Git stores file contents and identifies objects.
4. Implement commits and snapshots.
5. Understand how branches and references operate.
6. Implement safe branch switching and file restoration.
7. Understand commit ancestry and common ancestor detection.
8. Implement fast-forward and three-way merging.
9. Handle merge conflicts and interrupted merge operations.
10. Integrate a native C backend with Python.
11. Develop automated tests for core functionality.
12. Document technical decisions, limitations and debugging experiences.

# 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main application and CLI implementation |
| C (C11) | Selected low-level operations |
| SHA-1 | Content-addressed object identification |
| zlib | Object compression |
| ctypes | Python–C integration |
| pytest | Python automated testing |
| GCC | Compiling the native C components |
| MSYS2 UCRT64 | Windows C development environment |
| Git and GitHub | Source control and project hosting |

# 4. System Architecture and Implementation

## 4.1 Repository Initialization

The project implements its own repository structure, inspired by Git's internal layout.

The repository maintains object storage, references, a HEAD pointer, configuration and staging information.

The initialization mechanism creates the necessary internal directories and files.

## 4.2 Object Storage

The object model is based on Git-inspired object types:

- Blob objects store file contents.
- Tree objects represent directory structures and reference other objects.
- Commit objects represent repository snapshots and their associated metadata.

Objects are identified using SHA-1 hashes.

The implementation also uses zlib compression to reduce object storage requirements.

## 4.3 Staging and Index

The staging system maintains information about files selected for the next commit.

It allows the project to prepare a snapshot before creating a commit.

## 4.4 Commit System

The commit implementation records snapshots using tree references and commit metadata.

The project also implements commit history and parent relationships.

## 4.5 Branch Management and Checkout

Branches are maintained using references to commits.

Checkout functionality switches between branches and restores the corresponding working-directory contents.

Safety checks were added to protect existing user changes during branch switching.

## 4.6 Merge Implementation

The merge system supports:

- Fast-forward merging.
- Commit ancestry traversal.
- Common ancestor identification.
- Three-way file comparison.
- Conflict detection.
- Conflict resolution.
- Merge continuation.
- Merge abortion.

Conflict-free merges can automatically produce a merge commit with two parents.

## 4.7 C Backend Integration

Selected low-level operations were implemented in C.

The Python application communicates with the native implementation using `ctypes`.

The project also includes a Python fallback when the native C backend is unavailable.

This allows the main application to remain usable without requiring the native backend to be available in every environment.

# 5. Development Timeline

The following timeline reconstructs the development milestones from the available discussions and repository commit history.

## Phase 1 — Initial Design and Python Foundation

**November 2026**

The initial work focused on understanding Git's internal structure and defining the project architecture.

Key activities:

- Planned the repository's internal directory structure.
- Established the Python module architecture.
- Planned repository initialization.
- Designed the object-storage mechanism.
- Planned staging, commits, branches and checkout.
- Established an incremental testing strategy.

The initial implementation was designed to use Python before introducing the C backend.

## Phase 2 — Checkout and Repository Safety

**5–8 December 2026**

The focus shifted towards implementing safe checkout and working-directory restoration.

Key activities:

- Implemented recursive commit file retrieval.
- Added working-directory restoration.
- Implemented staging-area safety checks.
- Added detection of modified and deleted tracked files.
- Added detection of untracked-file and parent-path conflicts.
- Implemented rollback when branch switching failed.
- Added tests for failure and recovery scenarios.

This phase was important because branch switching must not silently overwrite user data.

## Phase 3 — Merge Algorithms

**8–9 December 2026**

The project moved towards implementing Git-inspired merge functionality.

Key activities:

- Implemented commit ancestry traversal.
- Developed common ancestor detection.
- Added commit snapshot comparison.
- Implemented three-way merge decisions.
- Added automated tests for merge behaviour.

This introduced one of the more complex parts of the project: understanding how two branches can be combined while preserving changes from both.

## Phase 4 — SHA-1 and Object Storage

**14–16 December 2026**

The focus shifted towards object hashing and storage.

Key activities:

- Implemented SHA-1 hashing.
- Added SHA-1 tests.
- Implemented Git blob object hashing.
- Added the object-hashing interface.
- Implemented compressed blob object storage.
- Added object-storage tests.
- Began developing the native C implementation.

## Phase 5 — C Backend Integration

**17–18 December 2026**

The project expanded beyond its original Python-only implementation.

Key activities:

- Implemented shared SHA-1 hashing for commit objects.
- Integrated the C backend for Git object hashing.
- Added a Python interface to the C SHA-1 backend.
- Added C SHA-1 integration tests.
- Implemented C blob object hashing.
- Added compressed C object storage.
- Created the C core build script.
- Made the C runtime directory configurable.
- Added automated C test execution.
- Improved CLI help and unknown-command handling.
- Removed a duplicated merge command handler.

## Phase 6 — Final Refinement and Validation

**19–20 December 2026**

The final development phase focused on correctness, testing and documentation.

Key activities:

- Improved README documentation.
- Completed architecture and setup documentation.
- Improved merge behaviour.
- Fixed corrupted commit-object handling.
- Stopped tracking the Mini Git runtime repository.
- Clarified project scope and limitations.
- Documented history traversal and implementation limitations.
- Validated fresh-clone CLI workflows.

# 6. Errors, Bugs and Debugging Work

This section documents the main technical problems recorded during development.

## 6.1 Pytest Import File Mismatch

**Category:** Test environment and test discovery  
**Status:** Resolved

### Problem

The project contained multiple test directories, including:

- `tests/`
- `personal_git_cli_test/tests/`

Running pytest from the project root caused it to discover test files with overlapping module names.

This resulted in an import mismatch error.

The issue was related to test collection rather than necessarily indicating a defect in the implementation itself.

### Root cause

Pytest was collecting test modules from multiple locations that contained files with conflicting import identities.

### Solution

The test execution command was narrowed to the intended test directory:

```powershell
python -m pytest -q .\tests
```

This avoided the conflicting collection of the second test directory.

### Verification

The recorded testing history subsequently showed successful test runs, including a 142-passed, 1-skipped run during development.

The later release-validation runs also completed successfully.

### Learning

Test discovery and test execution scope are important parts of maintaining a reliable Python project.

A test collection problem should be distinguished from an actual application-code failure.

---

## 6.2 Branch Switching and Working-Directory Restoration

**Category:** Checkout implementation and data safety  
**Status:** Resolved and tested

### Problem

Switching branches requires more than updating the HEAD reference.

The working directory must also be updated to match the selected commit.

This introduces several risks:

- Existing modified files may be overwritten.
- Deleted tracked files may not be handled correctly.
- Untracked files may conflict with files being restored.
- Parent-directory paths may conflict with files in the target snapshot.
- A failed branch switch may leave the repository in an inconsistent state.

### Root cause

Checkout operations involve multiple filesystem and repository-state changes. Updating one part successfully does not guarantee that the entire operation has completed safely.

### Solution

The implementation was progressively improved with:

1. Staging-area cleanliness checks.
2. Detection of modified tracked files.
3. Detection of deleted tracked files.
4. Detection of untracked-file conflicts.
5. Parent-path conflict detection.
6. Working-directory restoration.
7. Index rebuilding.
8. Rollback when the HEAD update failed.

Tests were added to verify the safety checks and restoration behaviour.

### Verification

The recorded development history includes tests for:

- Working-directory restoration.
- Safe checkout.
- Untracked-file conflicts.
- Incomplete branch-switch rollback.
- Failure and recovery behaviour.

### Learning

Filesystem operations should be treated carefully when implementing version-control functionality.

A failed checkout should not leave the repository partially updated.

---

## 6.3 Commit Ancestry and Common Ancestor Detection

**Category:** Merge algorithm  
**Status:** Implemented and tested

### Problem

A three-way merge requires identifying the common ancestor of two branches.

Comparing only the latest snapshots is insufficient because changes need to be evaluated relative to their shared history.

### Root cause

Branches can evolve independently after diverging from a common commit.

A merge therefore needs to understand the commit graph and identify the appropriate base snapshot.

### Solution

The project implemented:

- Commit ancestry traversal.
- Common ancestor detection.
- Commit snapshot comparison.
- Three-way file merge decisions.

Automated tests were added for ancestry and common ancestor behaviour.

### Verification

The development history records automated tests for the ancestry and common ancestor implementation, followed by tests for three-way merge decisions.

### Learning

Understanding commit history is essential for implementing meaningful merge behaviour.

---

## 6.4 Three-Way Merge Behaviour

**Category:** Merge implementation  
**Status:** Resolved and tested

### Problem

The initial merge implementation needed to handle different types of branch relationships.

These include:

- Fast-forward merges.
- Diverged branches with independent changes.
- Changes that conflict.
- Cases where no manual conflict resolution is required.

A merge should not unnecessarily require manual intervention when the two branches can be combined safely.

### Root cause

Merge behaviour depends on the relationship between the two branch histories and the changes made relative to their common ancestor.

### Solution

The merge implementation was improved to support:

- Fast-forward detection.
- Common ancestor-based snapshot comparison.
- Three-way file merge decisions.
- Automatic completion of conflict-free merges.
- Two-parent merge commits.

### Verification

The final validation history confirms that:

- Conflict-free three-way merging worked.
- Fast-forward merging worked.
- The generated merge commit contained two parent records.
- The up-to-date fast-forward scenario passed.

### Learning

Merge algorithms must account for both commit ancestry and file-level changes.

A merge commit is not simply a commit containing the latest files; its parent relationships are also important.

---

## 6.5 Merge Conflict Handling

**Category:** Merge state management  
**Status:** Resolved and tested

### Problem

When two branches modify the same content incompatibly, the merge cannot safely complete automatically.

The implementation needed to preserve the conflict state and allow the user to resolve it.

It also needed to support cancelling an incomplete merge.

### Root cause

A merge operation may involve intermediate repository states that cannot be treated as ordinary completed commits.

The system needs to distinguish an active merge from a completed merge.

### Solution

The project implemented:

- Conflict detection.
- Conflict resolution.
- Merge state tracking.
- `merge --continue`.
- `merge --abort`.

The merge state was maintained so the application could identify an incomplete merge.

### Verification

The final CLI validation confirmed that:

- Conflicts could be detected.
- The conflict-resolution workflow worked.
- `merge --continue` completed the merge.
- `merge --abort` restored the original file contents.
- The merge-state file was cleared after abortion.

### Learning

Long-running repository operations need explicit state management and reliable recovery mechanisms.

---

## 6.6 Python and C Backend Integration

**Category:** Language interoperability  
**Status:** Implemented and tested

### Problem

The project originally used Python for its core functionality.

Introducing a C backend required the Python application to communicate with compiled native code.

This introduced additional build, loading and interoperability considerations.

### Root cause

Python and C use different execution environments and interfaces.

The application needed a reliable mechanism to call native functions without making the entire project dependent on the native backend.

### Solution

The project introduced:

- A C core.
- A shared-library build process.
- Python bindings through `ctypes`.
- A shared SHA-1 hashing interface.
- C object-hashing functionality.
- Compressed object-storage functionality.
- Configurable C runtime-directory handling.
- A Python fallback.

### Verification

The recorded tests included:

- C SHA-1 tests.
- Python–C integration tests.
- C blob-object tests.
- Compressed object-storage tests.
- Automated C test execution.

The final release-validation history recorded all 18 C tests passing.

### Learning

Native integration requires careful interface design, build configuration and testing.

Providing a fallback also makes the application more portable and easier to execute in environments where the native backend is unavailable.

---

## 6.7 Corrupted Commit Object Handling

**Category:** Error handling and data validation  
**Status:** Resolved

### Problem

The project needed to handle corrupted commit objects safely.

Invalid or damaged object data should not be treated as a valid commit.

### Root cause

Object storage can contain data that does not meet the expected commit-object structure.

The application needs to validate data before relying on it.

### Solution

A dedicated fix was implemented to handle corrupted commit objects safely.

### Verification

The fix is recorded in the repository history as:

`fix: handle corrupted commit objects safely`

### Learning

A version-control system should validate stored data and fail safely when repository objects are invalid.

---

## 6.8 Runtime Repository Accidentally Tracked

**Category:** Repository hygiene  
**Status:** Resolved

### Problem

The Mini Git runtime repository was being tracked by the project's own Git repository.

This could introduce generated repository data into the source-code repository.

### Root cause

The runtime repository and the development repository serve different purposes.

The runtime data should be generated during execution rather than included as normal source files.

### Solution

The runtime repository was removed from tracking.

The fix was recorded as:

`fix: stop tracking Mini Git runtime repository`

### Verification

The repository history records the cleanup.

### Learning

Generated files and runtime data should be separated from source code.

This is particularly important when developing a version-control system that itself creates repository metadata.

---

## 6.9 CLI Command Handling

**Category:** Command-line interface  
**Status:** Resolved

### Problem

The command-line interface required clearer usage information and better handling of unknown commands.

There was also duplicated merge command handling.

### Solution

The project introduced:

- CLI help and usage documentation.
- Improved reporting of unknown CLI commands.
- Removal of the duplicated merge command handler.

### Verification

The repository history records the corresponding commits:

- `feat: add CLI help and usage documentation`
- `fixed report unknown CLI commands`
- `remove duplicated merge command handler`

### Learning

A command-line application needs predictable command handling and understandable error messages, not just correct internal functionality.

---

## 6.10 Native Build Artifacts and Runtime Configuration

**Category:** Build configuration  
**Status:** Resolved

### Problem

Compiled C artifacts and runtime files should not be treated as ordinary source files.

The project also needed a configurable location for the C runtime directory.

### Solution

The development work included:

- A C core build script.
- Configurable C runtime-directory handling.
- Ignoring compiled C build artifacts.
- Automated C test execution.

### Verification

The repository history records these changes as separate development commits.

### Learning

Build outputs should be reproducible and separated from source code.

A configurable runtime path also makes the project easier to run across different environments.

---

# 7. Testing and Validation

Testing was an important part of the project, particularly as the implementation became more complex.

The development process included unit tests, integration tests and command-line workflow validation.

## 7.1 Python Test Suite

The recorded release-validation results include:

| Configuration | Result |
|---|---:|
| Python fallback | 150 passed, 2 skipped |
| C-enabled Python suite | 151 passed, 1 skipped |

The skips were associated with environment-dependent functionality:

- Native C backend unavailable in the fallback configuration.
- Windows symbolic-link test limitations.

## 7.2 C Test Suite

The recorded final C test result was:

**18 tests passed.**

## 7.3 CLI Workflow Testing

The following workflows were validated in a fresh clone:

| Workflow | Recorded result |
|---|---|
| Repository initialization | Passed |
| Commit and history workflows | Passed |
| Branch operations | Passed |
| Fast-forward merge | Passed |
| Conflict-free three-way merge | Passed |
| Merge conflict workflow | Passed |
| Merge continuation | Passed |
| Merge abortion | Passed |
| Merge-state cleanup after abortion | Passed |

The fresh-clone testing was especially useful because it checked whether the project could be executed outside the original development environment.

## 7.4 Testing Philosophy

The project followed an incremental testing approach.

Features were implemented and tested individually before being integrated into larger workflows.

This helped identify issues in:

- Object creation.
- File restoration.
- Branch switching.
- Commit ancestry.
- Merge behaviour.
- Native C integration.

The testing process also highlighted the importance of separating environment-related failures from actual implementation defects.

# 8. Architecture and Engineering Decisions

Several decisions shaped the implementation.

### Python as the primary language

Python was used for the main application because it allowed rapid implementation and easier testing of repository operations.

### C for selected low-level operations

C was introduced to explore lower-level implementation and native integration.

### SHA-1 object identification

SHA-1 was used to implement Git-inspired content-addressed object identification.

This is an educational implementation choice, not a recommendation for new security-sensitive cryptographic systems.

### Zlib compression

Zlib was used to compress stored objects.

### ctypes integration

The project used `ctypes` to connect Python with native C functionality.

### Python fallback

A fallback implementation was retained so the core application could still operate when the native backend was unavailable.

### Automated testing

The project used pytest and a separate C test suite to validate implementation behaviour.

# 9. Current Scope and Known Limitations

The project is an educational miniature version-control system, not a complete replacement for Git.

The documented limitations include:

- No `status` command.
- Commit history traversal follows first parents rather than providing complete commit-graph traversal.
- Detached HEAD is not implemented.
- Symbolic-link checkout and restoration are unsupported.
- Remote repository operations such as `fetch`, `pull` and `push` are not implemented.

These limitations are documented to make the project's scope clear.

# 10. Key Technical Learnings

Building this project provided practical experience with several systems-programming concepts.

## 10.1 Content-addressed storage

I learned how object identifiers can be generated from content and used to organise stored data.

## 10.2 Internal representation of commits

I gained a better understanding of how commits reference tree objects and how snapshots can be represented without simply copying an entire project every time.

## 10.3 Branches and references

Implementing branches and checkout provided practical experience with references, commit pointers and working-directory state.

## 10.4 Merge algorithms

Implementing three-way merging helped me understand common ancestors, divergent histories, conflict detection and merge commits.

## 10.5 Error handling and recovery

Checkout rollback and merge abortion highlighted the importance of preserving repository consistency when operations fail.

## 10.6 Python and C interoperability

Integrating a C backend helped me understand native compilation, shared libraries, function interfaces and `ctypes`.

## 10.7 Test-driven debugging

Writing tests for individual features helped identify edge cases and validate fixes instead of relying solely on manual execution.

## 10.8 Software documentation

The project demonstrated the importance of documenting architecture, setup instructions, implementation limitations and development decisions.

# 11. Development Approach and Consistency

The project was developed incrementally rather than as one large implementation.

The GitHub commit history records individual development steps, including:

- Feature implementation.
- Test creation.
- Bug fixes.
- Refactoring.
- Native integration.
- Documentation improvements.

The repository history returned at least 100 recent commits in the available GitHub search results. This is a lower bound, not a verified lifetime commit count.

The development record shows that implementation and testing were closely connected. New functionality was accompanied by tests, and later commits addressed edge cases and improvements discovered during validation.

The project therefore represents more than a final codebase: its commit history provides a record of the engineering process.

# 12. Conclusion

Build Your Own Git started as an attempt to understand how Git works internally.

Over the course of development, it grew into a miniature version-control system with object storage, commits, branches, checkout, merging, conflict handling and a native C backend.

The most valuable part of the process was not simply implementing the commands. It was understanding the underlying mechanisms and dealing with the problems that appeared along the way.

Working on checkout safety, merge algorithms, repository state management, native integration and automated testing provided practical experience with concepts that are fundamental to systems programming.

The project reinforced an important lesson:

**Understanding a system becomes much easier when you attempt to build its underlying mechanisms yourself.**

---

# Appendix A — Important Development Milestones

The following repository commit messages provide examples of the development work:

| Development milestone | Commit message |
|---|---|
| SHA-1 implementation | `implemented Sha1 hashing` |
| Blob object hashing | `implemented Git blob object hashing` |
| Compressed object storage | `implemented compressed blob object storage` |
| C backend integration | `integrated C backend for Git object hashing` |
| Python–C interface | `added Python interface for C SHA-1 backend` |
| C test runner | `test: add automated C test runner` |
| Three-way merge | `added automated test for three way merging` |
| Checkout rollback | `fix: roll back branch switch if HEAD update fails` |
| Merge improvement | `fix: automatically complete conflict-free merges` |
| Corrupted commit handling | `fix: handle corrupted commit objects safely` |
| Runtime repository cleanup | `fix: stop tracking Mini Git runtime repository` |
| Documentation | `complete architecture and setup documentation` |

# Appendix B — Validation Summary

The latest recorded validation results available during preparation of this report:

- Python fallback suite: 150 passed, 2 skipped.
- C-enabled Python suite: 151 passed, 1 skipped.
- C test suite: 18 passed.
- Fresh-clone CLI workflows: validated.
- Conflict-free three-way merge: validated.
- Merge conflict resolution and continuation: validated.
- Merge abortion and state cleanup: validated.
- Fast-forward merge: validated.

**Report note:** This document is based on the available development conversations and repository history. It should be treated as a reconstructed development record rather than a complete machine-generated log of every terminal command or error encountered during the project.


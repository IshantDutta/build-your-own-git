
import json
from pathlib import Path

from mini_git.objects import store_blob


# Location of our Mini Git repository
REPO_DIR = Path(".mygit")
INDEX_FILE = REPO_DIR / "index"


def load_index():
    """
    Load the staging area from the index file.

    If the index does not exist yet,
    return an empty dictionary.
    """

    if not INDEX_FILE.exists():
        return {}

    with INDEX_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_index(index):
    """
    Save the staging area to the index file.
    """

    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)

    with INDEX_FILE.open("w", encoding="utf-8") as file:
        json.dump(index, file, indent=4)


def add_file(file_path):
    """
    Add a file to the Mini Git staging area.
    """

    # Check whether a Mini Git repository exists
    if not REPO_DIR.is_dir():
        raise FileNotFoundError(
            "Not a Mini Git repository."
        )

    # Convert the supplied path into a Path object
    path = Path(file_path).resolve()

    # Get the current project directory
    project_root = Path.cwd().resolve()

    # Ensure the file belongs to the project
    try:
        relative_path = path.relative_to(project_root)
    except ValueError:
        raise ValueError(
            "Cannot stage files outside the repository."
        )

    # Prevent staging Mini Git's internal files
    if relative_path.parts[0].casefold() == ".mygit":
        raise ValueError(
            "Cannot stage Mini Git internal files."
        )

    # Check whether the file exists
    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    # Directories are not supported by this command yet
    if not path.is_file():
        raise ValueError(
            "Only files can be staged."
        )

    # Read the file in binary mode
    content = path.read_bytes()

    # Store the content as a Git blob
    object_hash = store_blob(content)

    # Load the existing staging area
    index = load_index()

    # Create or update the file's index entry
    index[relative_path.as_posix()] = {
        "mode": "100644",
        "object_hash": object_hash
    }

    # Save the updated index
    save_index(index)

    print(f"Staged: {relative_path.as_posix()}")

    return object_hash

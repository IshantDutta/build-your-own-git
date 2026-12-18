import sys

from mini_git.commands import execute_command


HELP_TEXT = """
Build Your Own Git - Mini Git CLI

Usage:
    python main.py <command> [arguments]

Commands:

    init
        Initialize a Mini Git repository.

    config user.name "Your Name"
    config user.email "you@example.com"
        Configure commit identity.

    config --list
        Display saved configuration.

    config --get <key>
        Display a configuration value.

    add <filename> [filename ...]
        Stage one or more files.

    commit -m "message"
        Create a commit.

    log
        Display commit history.

    branch
        List branches.

    branch <branch-name>
        Create a branch.

    checkout <branch-name>
        Switch branches.

    merge <branch-name>
        Merge another branch.

    merge --continue
        Complete a merge after resolving conflicts.

    merge --abort
        Abort an unfinished merge.

Options:
    -h, --help
        Display this help message.
"""


def main():

    if len(sys.argv) < 2:
        print(HELP_TEXT)
        return

    command = sys.argv[1]

    if command in ("--help", "-h", "help"):
        print(HELP_TEXT)
        return

    arguments = sys.argv[2:]

    execute_command(command, arguments)


if __name__ == "__main__":
    main()
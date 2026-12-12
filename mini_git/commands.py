
from mini_git.repository import (
    init_repository,
    set_config,
    get_config
)

from mini_git.index import add_file
from mini_git.commits import create_commit
from mini_git.history import show_log
from mini_git.branches import (
    list_branches,
    create_branch,
    switch_branch
)

from mini_git.merge import (
    start_merge,
    continue_merge
)


def execute_command(command, arguments=None):

    if arguments is None:
        arguments = []

    # Initialize repository
    if command == "init":
        init_repository()

    # Stage files
    elif command == "add":

        if not arguments:
            print("Error: Please specify a file to stage.")
            return

        for filename in arguments:
            try:
                add_file(filename)
            except (ValueError, FileNotFoundError) as error:
                print(f"Error: {error}")
                return

    # Configure user details
    elif command == "config":

        if arguments == ["--list"]:

            name = get_config("user.name")
            email = get_config("user.email")

            print(f"user.name={name}")
            print(f"user.email={email}")

        elif len(arguments) == 2 and arguments[0] == "--get":

            value = get_config(arguments[1])

            if value is None:
                print(f"Configuration not found: {arguments[1]}")
            else:
                print(value)

        elif len(arguments) == 2:

            try:
                set_config(arguments[0], arguments[1])
                print(f"Updated {arguments[0]}")

            except (ValueError, FileNotFoundError) as error:
                print(f"Error: {error}")

        else:
            print("Usage:")
            print('python main.py config user.name "Your Name"')
            print('python main.py config user.email "you@example.com"')
            print("python main.py config --list")

    # Create a commit
    elif command == "commit":

        message = None
        author_name = None
        author_email = None

        i = 0

        while i < len(arguments):

            if arguments[i] in ("-m", "--message"):

                if i + 1 >= len(arguments):
                    print("Error: Please provide a commit message.")
                    return

                message = arguments[i + 1]
                i += 2

            elif arguments[i] == "--author":

                if i + 1 >= len(arguments):
                    print("Error: Please provide an author name.")
                    return

                author_name = arguments[i + 1]
                i += 2

            elif arguments[i] == "--email":

                if i + 1 >= len(arguments):
                    print("Error: Please provide an author email.")
                    return

                author_email = arguments[i + 1]
                i += 2

            else:
                print(f"Error: Unknown commit argument: {arguments[i]}")
                return

        if not message:
            print("Error: Commit message is required. Use -m.")
            return

        # Use saved configuration if explicit values were not supplied
        author_name = author_name or get_config("user.name")
        author_email = author_email or get_config("user.email")

        if not author_name or not author_email:
            print("Error: Configure your name and email first.")
            print('Use: python main.py config user.name "Your Name"')
            print('Use: python main.py config user.email "you@example.com"')
            return

        try:
            create_commit(message, author_name, author_email)

        except (ValueError, FileNotFoundError) as error:
            print(f"Error: {error}")

    # Display commit history
    elif command == "log":

        try:
            show_log()

        except (ValueError, FileNotFoundError) as error:
            print(f"Error: {error}")

    # Manage branches
    elif command == "branch":

        try:
            if len(arguments) == 0:

                branches = list_branches()

                if not branches:
                    print("No branches found.")
                else:
                    for branch in branches:
                        print(branch)

            elif len(arguments) == 1:

                create_branch(arguments[0])

            else:
                print("Usage:")
                print("python main.py branch")
                print("python main.py branch <branch-name>")

        except (ValueError, FileNotFoundError) as error:
            print(f"Error: {error}")

    # Switch branches
    elif command == "checkout":

        try:
            if len(arguments) != 1:
                print("Usage: python main.py checkout <branch-name>")
            else:
                switch_branch(arguments[0])

        except (ValueError, FileNotFoundError) as error:
            print(f"Error: {error}")

    # Merge branches
    elif command == "merge":

        if not arguments:
            print("Usage:")
            print("python main.py merge <branch-name>")
            print("python main.py merge <branch-name> -m <message>")
            print("python main.py merge --continue [-m <message>]")
            return

        message = "Merge commit"

        # Parse merge arguments
        if arguments[0] == "--continue":
            merge_mode = "continue"
            i = 1

        else:
            merge_mode = "start"
            branch_name = arguments[0]
            i = 1

        while i < len(arguments):

            if arguments[i] in ("-m", "--message"):

                if i + 1 >= len(arguments):
                    print("Error: Please provide a merge commit message.")
                    return

                message = arguments[i + 1]
                i += 2

            else:
                print(f"Error: Unknown merge argument: {arguments[i]}")
                return

        # Read saved author information
        author_name = get_config("user.name")
        author_email = get_config("user.email")

        if not author_name or not author_email:
            print("Error: Configure your name and email first.")
            print('Use: python main.py config user.name "Your Name"')
            print('Use: python main.py config user.email "you@example.com"')
            return

        try:

            # Continue an unfinished merge
            if merge_mode == "continue":

                commit_hash = continue_merge(
                    author_name,
                    author_email,
                    message
                )

                print("Merge completed successfully.")
                print(f"Merge commit: {commit_hash}")

            # Start merging another branch
            else:

                result = start_merge(branch_name)

                status = result["status"]

                if status == "up-to-date":

                    print(result["message"])

                elif status == "fast-forward":

                    print(result["message"])

                elif status == "merged":

                    # No conflicts: finish the merge commit automatically
                    commit_hash = continue_merge(
                        author_name,
                        author_email,
                        message
                    )

                    print("Merge completed successfully.")
                    print(f"Merge commit: {commit_hash}")

                elif status == "conflicts":

                    print("Merge started, but conflicts were found.")

                    for filename in result["conflicts"]:
                        print(f"Conflict: {filename}")

                    print("\nResolve the conflicts manually.")
                    print("Then stage the resolved files using:")
                    print("python main.py add <filename>")

                    print("\nFinally, complete the merge using:")
                    print("python main.py merge --continue")

                else:
                    print(f"Unknown merge status: {status}")

        except (ValueError, FileNotFoundError, RuntimeError) as error:
            print(f"Error: {error}")

    else:
        print(f"Unknown command: {command}")

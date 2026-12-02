
from mini_git.repository import init_repository
from mini_git.index import add_file
from mini_git.commits import create_commit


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
            add_file(filename)

    # Create a commit
    elif command == "commit":

        message = None
        author_name = None
        author_email = None

        # Read command-line arguments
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

        # Check required arguments
        if not message:
            print("Error: Commit message is required. Use -m.")
            return

        if not author_name or not author_email:
            print("Error: Author name and email are required.")
            print(
                'Usage: python main.py commit -m "message" '
                '--author "Your Name" --email "you@example.com"'
            )
            return

        # Create the commit
        try:
            create_commit(message, author_name, author_email)

        except (ValueError, FileNotFoundError) as error:
            print(f"Error: {error}")

    else:
        print(f"Unknown command: {command}")

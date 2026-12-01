from mini_git.repository import init_repository
from mini_git.index import add_file


def execute_command(command, arguments=None):

    if arguments is None:
        arguments = []

    if command == "init":
        init_repository()

    elif command == "add":

        if not arguments:
            print("Error: Please specify a file to stage.")
            return

        for filename in arguments:

            add_file(filename)

    else:
        print(f"Unknown command: {command}")


import sys

from mini_git.commands import execute_command


def main():

    if len(sys.argv) < 2:
        print("Usage: python main.py <command> [arguments]")
        return

    command = sys.argv[1]

    arguments = sys.argv[2:]

    execute_command(command, arguments)


if __name__ == "__main__":
    main()

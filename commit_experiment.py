from mini_git.commits import create_commit

commit_hash = create_commit(
    message="My first Mini Git commit",
    author_name="Mini Git Developer",
    author_email="developer@example.com"
)

print("\nCommit Hash:", commit_hash)
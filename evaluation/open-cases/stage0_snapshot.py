"""Fetch the pinned advisory-database commit (shallow) into a directory and verify the commit.
usage: python3 stage0_snapshot.py DIR [COMMIT]   (default commit is the one in PLAN.md section 3)"""
import subprocess
import sys

PIN = "df91aad44a430352511d51e3ffd36889f47f3d86"


def main(d, commit=PIN):
    run = lambda *a: subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "init", "-q", d], check=True)
    run("remote", "add", "origin", "https://github.com/github/advisory-database.git")
    run("fetch", "-q", "--depth", "1", "origin", commit)
    run("checkout", "-q", "FETCH_HEAD")
    head = run("rev-parse", "HEAD")
    assert head == commit, (head, commit)
    print("snapshot at", head)


if __name__ == "__main__":
    main(*sys.argv[1:3])

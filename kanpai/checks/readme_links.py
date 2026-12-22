"""Check inline Markdown links against the Git index, including sparse checkouts."""

from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from functools import lru_cache
import os
import posixpath
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


@lru_cache(None)
def targets(revision):
    files = git("ls-tree", "-rz", "--name-only", revision) if revision else git("ls-files", "-z")
    paths = set(files.rstrip("\0").split("\0"))
    return paths | {str(d) for p in paths for d in PurePosixPath(p).parents}


def check():
    current = targets("")
    names = {
        "README.md", "VERSIONS.md", "guide.md", "BUILD.md", "SOURCES.md",
        "POSING.md", "STAGE.md", "NOTICES.md",
    }
    readmes = sorted(f for f in current if PurePosixPath(f).name in names)
    errors, links = [], 0
    for f in readmes:
        in_code = False
        for n, line in enumerate(git("show", ":" + f).splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_code = not in_code
            if in_code:
                continue
            for url in re.findall(r"\]\(([^ )]+)\)", line):
                parsed = urlsplit(url)
                path = unquote(parsed.path)
                commit = ""
                if parsed.netloc:
                    match = re.fullmatch(
                        r"/clarencechien/omnipoc/(?:tree|blob)/([0-9a-f]{40})/(.+)", path
                    )
                    if parsed.netloc != "github.com" or not match:
                        continue
                    commit, path = match.groups()
                elif path:
                    path = posixpath.join(posixpath.dirname(f), path)
                else:
                    continue
                links += 1
                if posixpath.normpath(path) not in targets(commit):
                    errors.append(f"{f}:{n}  {url}")
    print(f"Checked {links} repository links in {len(readmes)} documents")
    if errors:
        print(*errors, sep="\n", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    root = git("rev-parse", "--show-toplevel").strip()
    os.chdir(root)
    sys.exit(check())

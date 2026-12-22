"""Verify a pinned subset of four upstreams. Fetch only with explicit --fetch."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

LOCK = Path(__file__).with_name("upstream.json")


def verify(folder, fetch=False, *, only=None):
    repos = {}
    entries = json.loads(LOCK.read_bytes())
    names = {row["repository"].split("/")[1] for row in entries}
    selected = names if only is None else set(only)
    if not selected or not selected <= names:
        raise ValueError("Choose a project from " + ", ".join(sorted(names)))
    for item in entries:
        name = item["repository"]
        short = name.split("/")[1]
        if short not in selected:
            continue
        root = folder.resolve() / short
        repos[short] = root
        for rel, fingerprint in item["files"].items():
            path = root / rel
            if not path.resolve().is_relative_to(root):
                raise ValueError(f"Path outside work tree: {rel}")
            if not path.is_file() and fetch:
                url = f'https://raw.githubusercontent.com/{name}/{item["commit"]}/{rel}'
                with urlopen(url, timeout=60) as response:
                    data = response.read(10_000_000)
                if sha256(data).hexdigest() != fingerprint:
                    raise ValueError(f"Unexpected upstream content: {name}/{rel}")
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as out:
                    out.write(data)
            if not path.is_file() or sha256(path.read_bytes()).hexdigest() != fingerprint:
                raise ValueError(f"Missing or changed upstream file: {name}/{rel}")
    return repos


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--only", nargs="+", help="Use a subset, e.g. --only handcraft")
    args = parser.parse_args()
    for name in verify(args.directory, args.fetch, only=args.only):
        print("Verified", name)

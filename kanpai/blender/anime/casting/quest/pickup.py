"""Compare a replacement segment in context, then adopt it with its original archived."""

from pathlib import Path
import argparse
import json
import os
import shutil
import tempfile

from continuity import inspect
from edit import conform
from score import LENGTH
from spool import accepted, digest


def pair(path):
    return path, path.with_suffix(".json")


def stage(work, root, take, shot, chosen):
    merged = root / "parts"
    merged.mkdir()
    for src in sorted((work / "parts").glob(shot + "-*.mp4")):
        for part in pair(take / "parts" / src.name if src.name in chosen else src):
            (merged / part.name).symlink_to(part)
    if len(accepted(root, shot, True)) != LENGTH[shot]:
        raise ValueError("Incomplete preview")


def preserve(src, dest):
    shutil.copyfile(src, dest)
    if digest(src) != digest(dest):
        raise OSError("Failed copy of " + src.name)


def promote(work, take, shot, chosen):
    # Assemble both sets before touching an accepted batch. Keep an independent
    # copy of the originals, including the per-frame provenance, after adoption.
    backup = take / "previous" / shot
    backup.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=work / "parts") as temp:
        pending = Path(temp)
        targets = []
        for filename in chosen:
            for old in pair(work / "parts" / filename):
                preserve(old, backup / old.name)
                preserve(take / "parts" / old.name, pending / old.name)
                targets.append(old)
        try:
            for old in targets:
                os.replace(pending / old.name, old)
            if len(accepted(work, shot, True)) != LENGTH[shot]:
                raise ValueError("Missing frame")
        except BaseException:
            for old in targets:
                preserve(backup / old.name, pending / old.name)
                os.replace(pending / old.name, old)
            raise


def run(work, shot, name, preview, apply):
    if not name.replace("-", "").isalnum():
        raise ValueError("Invalid retake name")
    work = work.resolve()
    take = work / "retakes" / name
    if take.resolve() != take:
        raise ValueError("Invalid path")
    if len(accepted(work, shot, True)) != LENGTH[shot]:
        raise ValueError("Incomplete original")
    if not accepted(take, shot, True):
        raise ValueError("No replacement frames")
    chosen = [p.name for p in sorted((take / "parts").glob(shot + "-*.mp4"))]
    if not chosen or any(not (work / "parts" / n).is_file() for n in chosen):
        raise ValueError("Use the original batch boundaries")
    sources = sorted((work / "parts").glob(shot + "-*.mp4"))
    expected = [
        (p.name, digest(take / "parts" / p.name if p.name in chosen else p)) for p in sources
    ]
    if apply:
        meta = json.loads(preview.with_suffix(".json").read_bytes())
        if (
            meta["shots"] != [shot]
            or digest(preview) != meta["sha256"]
            or [(i["source"], i["sha256"]) for i in meta["sources"]] != expected
        ):
            raise ValueError("The reviewed preview does not match the proposed cut")
        promote(work, take, shot, chosen)
        print("Adopted", name, chosen)
    else:
        if preview.suffix != ".mp4" or preview.exists() or preview.with_suffix(".json").exists():
            raise ValueError("Choose a new MP4 destination")
        with tempfile.TemporaryDirectory(dir=work / "retakes") as tmp:
            stage(work, Path(tmp), take, shot, chosen)
            conform(Path(tmp), preview.resolve(), [shot])
        print(inspect(preview)["shots"][shot])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("work", type=Path)
    a.add_argument("shot", choices=LENGTH)
    a.add_argument("name")
    a.add_argument("preview", type=Path)
    a.add_argument("--apply", action="store_true")
    options = a.parse_args()
    run(options.work, options.shot, options.name, options.preview, options.apply)

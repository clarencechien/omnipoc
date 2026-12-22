"""Assemble an independent, music-synced two-shot audition at the timing of 03."""

from pathlib import Path
import argparse
import json
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from spool import digest, encode_png, install, chunks
from score import LENGTH
from edit import conform
from continuity import inspect

CUT = 49


def cut(takes, dest, *, reference=False):
    if dest.suffix != ".mp4" or dest.exists() or dest.with_suffix(".json").exists():
        raise ValueError("Choose a new MP4 name")
    n = LENGTH["03"]
    with tempfile.TemporaryDirectory(dir=takes) as temp:
        base = Path(temp)
        frames = base / "frames" / "03"
        frames.mkdir(parents=True)
        (base / "parts").mkdir()
        samples = None
        elapsed = 0.0
        peak = 0.0
        pairs = 0
        variants = {}
        for j in range(1, n + 1):
            actor = "Bob" if j < CUT else "Pony"
            src = (takes / actor / f"{j:04d}.png").resolve()
            meta = src.with_suffix(".json")
            row = json.loads(meta.read_bytes())
            contacts = row["hair"][actor]
            samples = samples or row["spp"]
            if (
                row["base"] != reference
                or row.get("only") is not None
                or row["variant"] != variants.setdefault(actor, row["variant"])
                or row["actor"] != actor
                or samples < 10
                or row["spp"] != samples
                or row["draft"]
                or row["index"] != j
                or contacts["frame"] != j
                or contacts["over_50um"]
                or digest(src) != row["sha256"]
            ):
                raise ValueError(f"Review {actor} {j}")
            peak = max(peak, contacts["peak_after_um"])
            pairs += contacts["audit_pairs"]
            elapsed += row["seconds"]
            for path in (src, meta):
                (frames / path.name).symlink_to(path)
        for lo, hi in chunks("03"):
            out = base / "batch.mp4"
            data = encode_png(base, "03", lo, hi, samples, "cpu", out)
            install(base, out, data, "03", lo, hi, samples, "cpu")
        temp_movie = base / "test.mp4"
        meta = conform(base, temp_movie, ["03"])
        scan = inspect(temp_movie)
        events = scan["shots"]["03"]["events"]
        if any(event[1] == "hold" for event in events):
            raise ValueError("Review repeated frames")
        info = dict(
            **meta,
            samples=samples,
            variants=variants,
            reference=reference,
            local_frame_seconds=round(elapsed, 3),
            first_pony_frame=CUT,
            hair_pairs=pairs,
            peak_after_um=peak,
            events=events,
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(temp_movie.read_bytes())
        if digest(dest) != meta["sha256"]:
            raise IOError("Export checksum differs")
        dest.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("takes", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--reference", action="store_true", help="Require the matching --base takes")
    opt = p.parse_args()
    cut(opt.takes.resolve(), opt.dest.resolve(), reference=opt.reference)

"""Check five moving glasses and six pairs of arms and sleeves on the chorus timeline."""

import argparse
import json
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from inspect_toast import inspect
from rehearse import cast
from score import LENGTH


def run(work, dest, shots):
    report = {}
    for shot in shots:
        info = inspect(work, shot, 1, True, performances=cast(work, shot))
        report[shot] = info
        # 29 grouped meshes. Omit same-actor combinations except for
        # sleeve versus mug, which can collide during wrist rotation.
        if (
            info["participants"] != 5
            or info["frames"] != LENGTH[shot]
            or info["checks"] != 360 * LENGTH[shot]
        ):
            raise ValueError(("Incomplete chorus", shot))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for shot, info in report.items():
        if info["intersections"]:
            raise ValueError(("Review chorus", shot, info["intersections"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("shots", nargs="*", metavar="SHOT")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not set(args.shots) <= {"21", "28a"}:
        p.error("Choose 21, 28a or both")
    run(args.work, args.out, args.shots or ["28a", "21"])

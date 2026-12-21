"""Estimate the cost in wall seconds of rendering this specific shot on a local CPU.

This reads five timed Cycles exposures. It cannot start a cloud job.
"""

from pathlib import Path
import argparse
import json
import math
import statistics

FRAMES = (1, 2, 36, 52, 79)


def compare(rows, reference):
    ready = [row for row in rows if row.get("ready")]
    entries = [row for row in rows if "frame" in row]
    times = reference["seconds"]
    if len(ready) != 1 or ready[0]["samples"] != reference["adaptive_max_spp"]:
        raise ValueError("Use the same sample limit as the reference")
    if [r["frame"] for r in entries] != list(FRAMES):
        raise ValueError(f"Run these frames in order: {FRAMES}")
    if any("device" in r for r in rows) or any(r["pairs"] <= 0 for r in entries):
        raise ValueError("Expected a CPU pass with live hair contacts")
    cpu = [r["seconds"] for r in entries]
    gpu = [times["sample_frames"][str(f)] for f in FRAMES]
    setup = ready[0]["elapsed"]
    if not all(math.isfinite(t) and t > 0 for t in [*cpu, *gpu, setup, times["blender"]]):
        raise ValueError("Invalid timing")
    # Count the first frame exactly once, then weight the two camera setups
    # by their actual durations in this edit. Do not extrapolate network time.
    warm_wide = statistics.mean(cpu[1:3])
    close = statistics.mean(cpu[3:])
    estimate = setup + cpu[0] + 39 * warm_wide + 85 * close
    return dict(
        frames=FRAMES,
        local_seconds=cpu,
        reference_seconds=gpu,
        local_setup_seconds=setup,
        local_wide_mean_excluding_first=round(warm_wide, 3),
        local_close_mean=round(close, 3),
        sampled_warm_ratio=round(sum(cpu[1:]) / sum(gpu[1:]), 3),
        local_estimated_seconds=round(estimate, 2),
        reference_measured_seconds=times["blender"],
        estimated_render_ratio=round(estimate / times["blender"], 3),
    )


def main():
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from deliver import probe

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Five JPEGs and the CPU pass log named log")
    parser.add_argument("--reference", type=Path, default=Path(__file__).with_name("five.json"))
    args = parser.parse_args()
    doc = json.loads(args.reference.read_bytes())
    log = (args.directory / "log").read_text(errors="replace")
    rows = [json.loads(line[6:]) for line in log.splitlines() if line.startswith("STUDY ")]
    result = compare(rows, doc["production"])
    for n in FRAMES:
        video = probe(args.directory / f"{n:03d}.jpg")[0]
        if [video["width"], video["height"]] != doc["movie"]["resolution"]:
            raise ValueError(f"Resolution mismatch on {n}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

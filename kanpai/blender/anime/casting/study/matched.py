"""Compare one CPU exposure per setup against the delivered GPU sections.

Local, no Modal SDK required. Run after a shot has been received.
Measure full-resolution rendering and compare spatial averages to reduce
sensitivity to sample noise, different OIDN builds and H.264 quantization.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import numpy as np

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from deliver import digest, take_inputs, render_sources, sections, FF
from timeline import CUTS, DURATIONS


def groups(shot, refs):
    """Weight only the angles and exposures actually delivered by a GPU."""
    cuts = CUTS[shot]
    result = []
    for lo, hi in zip(cuts, cuts[1:] + [DURATIONS[shot] + 1]):
        edits = [j for j in range(lo, hi) if j in refs]
        if edits:
            result.append((edits[len(edits) // 2], len(edits)))
    assert result and sum(n for _, n in result) == len(refs)
    return result


def reference(work, shot):
    data = {}
    source, inputs = render_sources(), take_inputs(work, shot)
    for span in sections(shot):
        path = work / "parts" / f"{shot}-{span[0]:03}-{span[-1]:03}.mp4"
        info = json.loads(path.with_suffix(".json").read_bytes())
        c = info["config"]
        assert c["source"] == source and c["inputs"] == inputs
        assert digest(path) == info["sha256"] and (c["first"], c["last"]) == (span[0], span[-1])
        assert c["shot"] == shot and not c["preview"] and len(info["frames"]) == len(span)
        if "backend" not in info:
            continue
        for j, record in zip(span, info["frames"]):
            assert record["frame"]["edit"] == j
            data[j] = path, j - span.start, record, c, info["setup"]
    if not data:
        raise ValueError("No GPU sections in this shot")
    return data


def read(path, index=0):
    raw = subprocess.check_output(
        FF
        + [
            "-xerror",
            "-threads",
            "1",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-frames:v",
            "1",
            "-vf",
            f"select=eq(n\\,{index}),scale=160:90:flags=area,format=rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(raw, np.uint8).reshape(90, 160, 3).astype("f")


def compare(work, shot, refs, folder, wall):
    rows = [json.loads(line) for line in (folder / "run-000.jsonl").read_text().splitlines()]
    assert len(rows) == len(groups(shot, refs))
    samples = []
    for (j, length), row in zip(groups(shot, refs), rows):
        movie, offset, stored, config, summary = refs[j]
        local = row["row"]
        gpu = stored["frame"]
        for key in ("shot", "edit", "frame", "w", "h", "spp", "shutter"):
            assert local[key] == gpu[key], (key, local, gpu)
        assert set(row["hair"]) == set(stored["hair"]) == set(summary)
        for name, h in row["hair"].items():
            remote = stored["hair"][name]
            assert h["frame"] == remote["frame"] and min(h["audit_pairs"], remote["audit_pairs"]) > 0
            for key in ("frames", "locks", "guides", "strands", "points", "iterations"):
                assert rows[0]["setup"][name][key] == summary[name][key]
        png = folder / f"{shot}-{j:03}.png"
        assert png.stat().st_size == local["bytes"]
        a, b = read(png), read(movie, offset)
        diff = np.abs(a - b)
        samples.append(
            dict(
                edit=j,
                angle_frames=length,
                cpu_s=local["elapsed"],
                gpu_s=gpu["elapsed"],
                speedup=round(local["elapsed"] / gpu["elapsed"], 2),
                rgb_mae=round(float(diff.mean()), 3),
                rgb_p95=round(float(np.percentile(diff, 95)), 3),
                mean_rgb_shift=np.round((a - b).mean(axis=(0, 1)).astype(float), 3).tolist(),
            )
        )
        print("MATCHED", samples[-1], flush=True)
    weight = sum(r["angle_frames"] for r in samples)
    cpu = sum(r["angle_frames"] * r["cpu_s"] for r in samples)
    gpu = sum(r["angle_frames"] * r["gpu_s"] for r in samples)
    t0 = wall - sum(r["cpu_s"] for r in samples)
    return dict(
        shot=shot,
        width=config["width"],
        spp=config["spp"],
        shutter=config["shutter"],
        samples=samples,
        comparison="mean absolute RGB difference on area-averaged 160x90, 8-bit range. Local PNG vs delivered H.264",
        cpu_elapsed_s=round(wall, 2),
        local_startup_and_exit_s=round(t0, 2),
        cpu_weighted_frame_s=round(cpu / weight, 3),
        gpu_weighted_frame_s=round(gpu / weight, 3),
        frame_speedup_weighted=round(cpu / gpu, 2),
        projected_cpu_exposures_s=round(cpu, 1),
        projected_cpu_total_s=round(cpu + t0 * len({r[0] for r in refs.values()}), 1),
        measured_gpu_exposures_s=round(sum(r[2]["frame"]["elapsed"] for r in refs.values()), 1),
        renderer_sha256=config["source"],
        inputs=config["inputs"],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("shot", choices=["30b", "19"])
    p.add_argument("output", type=Path)
    p.add_argument("--blender", default=os.getenv("BLENDER", "blender"))
    p.add_argument("--threads", type=int, default=4)
    args = p.parse_args()
    work = args.work.resolve()
    if args.output.exists():
        raise FileExistsError(args.output)
    refs = reference(work, args.shot)
    config = next(iter(refs.values()))[3]
    with (
        tempfile.TemporaryDirectory(prefix="cpu-check-", dir=work) as temp,
        tempfile.TemporaryDirectory() as frames,
    ):
        job = Path(temp)
        folder = Path(frames)
        (job / "motion").symlink_to(work / "motion", target_is_directory=True)
        cmd = [
            args.blender,
            "-b",
            "--factory-startup",
            "-t",
            str(args.threads),
            "--python-exit-code",
            "1",
            "-P",
            str(D / "sequence.py"),
            "--",
            str(job),
            args.shot,
            str(folder),
            "--frames",
            *[str(j) for j, _ in groups(args.shot, refs)],
            "--width",
            str(config["width"]),
            "--spp",
            str(config["spp"]),
            "--shutter",
            str(config["shutter"]),
            "--ceiling",
            "13.6",
            "--ledger",
            str(folder / "run-000.jsonl"),
        ]
        start = time.monotonic()
        subprocess.run(cmd, check=True)
        result = compare(work, args.shot, refs, folder, time.monotonic() - start)
        assert result["renderer_sha256"] == render_sources()
        assert result["inputs"] == take_inputs(work, args.shot)
    with args.output.open("x") as f:
        print(json.dumps(result, indent=2), file=f)
    print(result["shot"], "weighted speedup", result["frame_speedup_weighted"], flush=True)


if __name__ == "__main__":
    main()

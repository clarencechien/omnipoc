"""An offline viewer of the actual input and both passes of the GEM-X test."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from rgb_check import observe
from clap_score import observe_clap
from rgb_motion import GEM, REV, FILES, read_frames

CAMERAS = (
    ("clap", "clap-source", "rgb-clap", 40, "拍手近景", "第 27 鏡", 121),
    ("follow", "old", "rgb", 116, "河岸跟拍", "第 23 鏡", 1),
    ("fixed", "fixed", "rgb-fixed", 50, "河岸定機", "第 23 鏡", 1),
)


def pictures(source, view, n):
    frames = read_frames(source, n, view == "fixed", view == "clap")
    digest = hashlib.sha256(frames).hexdigest()
    # Only the viewer crops the cake shot. The models see the original RGB.
    with tempfile.TemporaryDirectory() as tmp:
        filters = ["-vf", "crop=640:720:320:0"] if view == "clap" else []
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-threads",
                "1",
                "-filter_threads",
                "1",
                "-framerate",
                "25",
                "-i",
                str(source / "%04d.png"),
                "-frames:v",
                str(n),
                *filters,
                "-c:v",
                "libwebp",
                "-quality",
                "78",
                "-compression_level",
                "3",
                "-threads",
                "1",
                str(Path(tmp) / "%04d.webp"),
            ],
            check=True,
        )
        seq = [
            base64.b64encode((Path(tmp) / f"{i:04d}.webp").read_bytes()).decode("ascii")
            for i in range(1, n + 1)
        ]
    return digest, seq


def pack(view, title, shot, first, report, arrays, seq):
    if "xyz_estimated" not in arrays:
        raise ValueError("Run the complete motion predictor first")
    actual = arrays["xyz_truth"] * 1000.0
    predicted = arrays["xyz_estimated"] * 1000.0
    if view == "clap":
        actual = actual - actual[:, :2].mean(axis=1, keepdims=True)
        predicted = predicted - predicted[:, :2].mean(axis=1, keepdims=True)
    u0 = arrays["xy_truth"].copy()
    u1 = arrays["xy_detected"][..., :2].copy()
    if view == "clap":
        u0[..., 0] -= 320
        u1[..., 0] -= 320
    e2 = np.linalg.norm(u0 - u1, axis=2)
    e3 = np.linalg.norm(actual - predicted, axis=2)
    key = "shoulder_centered_error_mm" if view == "clap" else "root_relative_error_mm"
    for err, name in [(e2, "error_px"), (e3, key)]:
        if abs(float(err.mean()) - report[name]["all"]["mean"]) > 0.0051:
            raise ValueError("Viewer and report disagree")

    def arr(a):
        return np.asarray(a, dtype=float).round(2).tolist()

    packet = dict(
        view=view,
        title=title,
        shot=shot,
        first=first,
        pictures=seq,
        actual=arr(actual),
        predicted=arr(predicted),
        original=arr(u0),
        detected=arr(u1),
        e2=arr(e2),
        e3=arr(e3),
    )
    if "tip_truth" in arrays:
        tips = arrays["tip_truth"] - [320.0, 0.0]
        fingers = arrays["tip_detected"][..., :2] - [320.0, 0.0]
        diff = np.linalg.norm(tips - fingers, axis=-1)
        if abs(float(diff.mean()) - report["fingertips_2d"]["all"]["mean_px"]) > 0.0051:
            raise ValueError("Finger endpoints disagree")
        packet.update(tips=arr(tips), observedTips=arr(fingers), tipErrors=arr(diff))
    if "foot_cues" in report:
        packet["feet"] = report["foot_cues"]
    return packet


def write(data, dest):
    page = Path(__file__).with_name("rgb_review.template").read_text()
    content = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    dest.write_text(page.replace("__DATA__", content), encoding="utf-8")


def audit(folder, report):
    """Verify the three stages describe this exact take before publishing."""
    meta = {}
    previous = None
    for stage in ("keypoints", "pose", "motion"):
        row = json.loads((folder / f"{stage}.json").read_text())
        if (
            row["stage"],
            row["rgb_sha256"],
            row["frames"],
            row["code"],
            row["weights"],
            row["fps"],
        ) != (stage, report["source_rgb_sha256"], report["samples_30hz"], GEM, REV, 30):
            raise ValueError(f"Stale condition in {folder.name}, {stage}")
        camera = row["crop"], row["intrinsics"]
        if previous is not None and camera != previous:
            raise ValueError(f"Camera mismatch in {folder.name}")
        previous = camera
        if stage == "keypoints":
            meta["hand_set_boxes"] = row["crop"]
            meta["lower_leg_swap_frames_25hz"] = row.get("lower_leg_swap_frames_25hz", [])
        if meta["lower_leg_swap_frames_25hz"] and stage != "motion":
            continue
        meta[stage] = {k: row[k] for k in ("device", "torch", "batch", "seconds", "fields")}
    return {"conditions": meta, **report}


def assemble(work, dest, clap_only=False):
    data = []
    scores = {}
    for view, src, folder, n, title, shot, first in CAMERAS:
        if clap_only and view != "clap":
            continue
        if view == "clap":
            report, arrays = observe_clap(work, work / folder)
        else:
            report, arrays = observe(work, work / folder, view == "fixed")
        digest, seq = pictures(work / src, view, n)
        if digest != report["source_rgb_sha256"] or report["frames"] != n:
            raise ValueError("Wrong source take")
        data.append(pack(view, title, shot, first, report, arrays, seq))
        scores[view] = audit(work / folder, report)
        if view in ("clap", "fixed"):
            if view == "clap":
                paired, revised = observe_clap(work, work / folder, ik=True)
                corrected_title = "拍手＋IK"
                scores["clap_ik"] = paired
            else:
                paired, revised = observe(work, work / "rgb-fixed-paired", True)
                corrected_title = "定機校正"
                scores["fixed_paired"] = audit(work / "rgb-fixed-paired", paired)
            if digest != paired["source_rgb_sha256"] or paired["frames"] != n:
                raise ValueError("Paired camera must use the same pixels")
            data.append(pack(view, corrected_title, shot, first, paired, revised, []))
            data[-1]["paired"] = True
            data[-1]["reuse"] = len(data) - 2
        print(view, report["frames"], flush=True)
    write(data, dest)
    manifest = dict(
        code=GEM,
        weights=REV,
        checkpoints={f: sha for f, _, sha in FILES.values()},
        original_fps=25,
        model_fps=30,
        distinct_images=sum(len(row["pictures"]) for row in data),
        notes=[
            "Known lens and rotation. No pose or depth input.",
            "Clap IK reuses the original detections, pose and motion. It was developed on this shot.",
            "The two views of the walk share animation frames 1 through 50.",
            "Fixed paired reuses the image features and exchanges selected 2D side labels.",
            "Stage times are wall seconds on shared CPUs, with concurrent rendering.",
        ][: 2 if clap_only else None],
        takes=scores,
    )
    dest.with_suffix(".json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("work", type=Path)
    a.add_argument("dest", type=Path)
    a.add_argument("--clap-only", action="store_true")
    args = a.parse_args()
    assemble(args.work, args.dest, args.clap_only)

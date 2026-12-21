"""Check the downloaded study and produce a public report without Modal identifiers."""

import argparse
from pathlib import Path
import math
import hashlib
import json
import statistics
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from deliver import digest, probe, inspect
from verify import frame_hashes
from study.pace import FRAMES


def ledger(rows, silent):
    def only(key):
        (item,) = [row for row in rows if key in row]
        return item

    if not rows[-1].get("stopped") or only("delivered")["delivered"] != digest(silent):
        raise ValueError("Incomplete return or different negative")
    entries = [r for r in rows if "frame" in r]
    if [r["frame"] for r in entries] != list(range(1, 126)):
        raise ValueError("Incorrect exposure sequence")
    if any(
        r["pairs"] <= 0
        or r["seconds"] <= 0
        or not math.isfinite(r["seconds"])
        or not 0 <= r["residual"] <= r["pairs"]
        for r in entries
    ):
        raise ValueError("Missing strand or timing data")
    setup = only("ready")
    gpu = only("device")
    end = only("job_s")
    if end["sha256"] != digest(silent) or silent.stat().st_size != end["size"]:
        raise ValueError("Downloaded size or digest differs")
    arms = {
        r["actor"] + r["side"]: {k: r[k] for k in ["elbow_deg", "wrist_deg", "slip_mm"]}
        for r in rows
        if "elbow_deg" in r
    }
    if set(arms) != {"Bob.L", "Bob.R", "Pony.L", "Pony.R"}:
        raise ValueError("Missing armature")
    hair = {}
    for r in rows:
        if r.get("setup", "").startswith("GUIDES "):
            _, tag, _, data = r["setup"].split(" ", 3)
            data = json.loads(data)
            hair[tag.split("-")[-1]] = {
                k: data[k] for k in ("locks", "strands", "points", "rest_after")
            }
    if set(hair) != {"Bob", "Pony"}:
        raise ValueError("Missing hair setup")
    wall = rows[-1]["wall_s"]
    if not (0 < setup["elapsed"] < end["render_s"] <= end["job_s"] <= wall):
        raise ValueError("Check the Blender and transfer intervals")
    public = dict(
        device=gpu["device"],
        backend=gpu["backend"],
        blender=gpu["version"],
        adaptive_max_spp=setup["samples"],
        input_bundle_sha256=only("payload")["payload"],
        seconds=dict(
            setup=setup["elapsed"],
            first=entries[0]["seconds"],
            wide_excluding_first=round(statistics.mean(r["seconds"] for r in entries[1:40]), 3),
            close=round(statistics.mean(r["seconds"] for r in entries[40:]), 3),
            blender=end["render_s"],
            through_encode=end["job_s"],
            total_wall=wall,
            sample_frames={str(f): entries[f - 1]["seconds"] for f in FRAMES},
        ),
        joints=arms,
        hair=hair,
        strand_pairs=sum(r["pairs"] for r in entries),
        residual_over_1um=sum(r["residual"] for r in entries),
    )

    if any("gpu_observations" in row for row in rows):
        record = only("gpu_observations")
        keys = ("gpu_observations", "active_observations", "peak_load", "peak_used_mib")
        public["load_2s"] = {k: record[k] for k in keys}
    return public


def audit_surfaces(path):
    report = json.loads(path.read_bytes())
    if report["between_arm_x_min_mm"] <= 0 or set(report["actors"]) != {"Bob", "Pony"}:
        raise ValueError("Incomplete actor clearance test")
    for who, data in report["actors"].items():
        checks = data["checks"]
        if data["frames"] != 125 or any(n != 125 for n in checks.values()) or data["intersections"]:
            raise ValueError("Incomplete report or arm intersection for " + who)
        for side in (".L", ".R"):
            for key in (
                "self",
                "Smocked cuff" + side,
                "Cuff return" + side,
                "Trousers" if who == "Pony" else "Eight gore skirt",
                "Cardigan" if who == "Pony" else "Gathered blouse",
                ("Bunched sleeve" if who == "Pony" else "Lantern") + side,
            ):
                if "Arm" + side + " / " + key not in checks:
                    raise ValueError("Missing surface " + key)
        if len(checks) < 23 or "Arm.L / Arm.R" not in checks:
            raise ValueError("Incomplete set of comparisons")
    return report


def check_movie(movie, silent=None):
    v = inspect(movie, 125, 1280)
    streams = probe(movie)
    if len(streams) != 2 or v["color_space"] != "bt709" or v["pix_fmt"] != "yuv420p":
        raise ValueError("Unexpected track or video format")
    a = streams[1]
    if a["codec_name"] != "aac" or a["sample_rate"] != "48000" or a["channels"] != 2:
        raise ValueError("Unexpected audio format")
    pts = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "frame=pts_time,key_frame",
            "-of",
            "json",
            str(movie),
        ]
    )
    data = json.loads(pts)["frames"]
    np.testing.assert_allclose(
        [float(r["pts_time"]) for r in data], np.arange(125) / 25.0, rtol=0, atol=0.000001
    )
    if data[0]["key_frame"] != 1 or data[40]["key_frame"] != 1:
        raise ValueError("Missing keyframe at camera change")
    hashes = frame_hashes(movie)
    if len(set(hashes)) != 125 or (silent is not None and hashes != frame_hashes(silent)):
        raise ValueError("Duplicate, missing or altered picture")

    def raw(options):
        return subprocess.check_output(
            ["ffmpeg", "-nostdin", "-xerror", "-v", "error", "-threads", "2", "-i", str(movie)]
            + options
            + ["-"]
        )

    samples = np.frombuffer(raw(["-map", "0:a:0", "-vn", "-f", "f32le"]), "<f4").reshape(-1, 2)[:240000]
    power = np.sqrt((samples**2).mean(axis=0))
    if samples.shape != (240000, 2) or not np.isfinite(samples).all() or np.min(power) < 0.001:
        raise ValueError("Truncated or silent soundtrack")
    rgb = raw(
        [
            "-map",
            "0:v:0",
            "-an",
            "-filter_threads",
            "2",
            "-vf",
            "scale=320:180,format=gray",
            "-f",
            "rawvideo",
        ]
    )
    gray = np.frombuffer(rgb, "u1").reshape(125, 180, 320).astype("f")
    changes = np.abs(np.diff(gray, axis=0)).mean(axis=(1, 2))
    if np.argmax(changes) != 39 or gray.std(axis=(1, 2)).min() < 7 or changes.min() == 0:
        raise ValueError("Check shot change or frozen picture")
    return dict(
        file_sha256=digest(movie),
        bytes=movie.stat().st_size,
        frames=len(hashes),
        seconds=float(v["duration"]),
        fps=25,
        resolution=[1280, 720],
        starts=[1, 41],
        audio_rms_dbfs=[round(float(20 * np.log10(r)), 3) for r in power],
        ordered_frame_digest=hashlib.sha256(b"".join(bytes.fromhex(h) for h in hashes)).hexdigest(),
        biggest_change_outside_cut=round(float(np.delete(changes, 39).max()), 3),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--negative", type=Path, help="Silent MP4 with its .jsonl log alongside it")
    p.add_argument("--save", type=Path, help="Write an unused JSON path")
    p.add_argument("--surfaces", type=Path, help="Full Blender inspect_five.py report")
    p.add_argument("--against", type=Path, help="Check a release against its published JSON")
    args = p.parse_args()
    record = dict(movie=check_movie(args.movie, args.negative))
    if args.negative:
        log = args.negative.with_suffix(".jsonl").read_text().splitlines()
        record["production"] = ledger([json.loads(line) for line in log], args.negative)
    if args.surfaces:
        record["surfaces"] = audit_surfaces(args.surfaces)
    if args.against:
        published = json.loads(args.against.read_bytes())
        for name in ("file_sha256", "ordered_frame_digest", "frames", "starts"):
            if record["movie"][name] != published["movie"][name]:
                raise ValueError(f"Release mismatch for {name}")
    text = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    print(text)
    if args.save:
        with args.save.open("x", encoding="utf-8") as dest:
            dest.write(text)


if __name__ == "__main__":
    main()

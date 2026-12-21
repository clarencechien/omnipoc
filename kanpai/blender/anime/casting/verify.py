"""Aggregate the independent playback, fitting, collision and encoded movie checks."""

import argparse, hashlib, json, statistics, subprocess
from pathlib import Path
from collections import Counter, defaultdict
from timeline import CUTS, DURATIONS, FPS, TOTAL
from deliver import digest, inspect, sound, render_sources, take_inputs

HERE = Path(__file__).resolve().parent
ACTORS = dict(zip(DURATIONS, [6, 5, 6, 1]))


def check_glasses(shot_actor, metrics):
    report = metrics["glasses"]
    actor = shot_actor.split("-")[-1]
    expected = []
    if actor in ("Lead", "Senior"):
        rim = "Wire rim" if actor == "Senior" else "Acetate rim"
        expected = sorted(["Bridge", "Lens", "Lens.001", rim, rim + ".001"])
    assert report["parts"] == expected, (shot_actor, report["parts"])
    assert report["samples"] == metrics["frames"] * len(expected), shot_actor
    assert not report["intersections"], (shot_actor, report["intersections"][:3])


def check_eyelids(shot_actor, metrics):
    lids = metrics["eyelids"]
    assert lids["samples"] == 2 * metrics["frames"], shot_actor
    assert not lids["intersections"], (shot_actor, lids["intersections"][:3])
    assert 0 <= lids["shut"] <= metrics["closed_samples"] <= lids["samples"], shot_actor
    assert 0 <= lids["shut_pair_max_mm"] < 0.001, shot_actor
    assert lids["catchlight_samples"] == 2 * lids["samples"], shot_actor
    assert not lids["catchlight_hits"], (shot_actor, lids["catchlight_hits"][:3])


def check_temples(table):
    """All 13 free curls, excluding their roots, at every exposure."""
    from study.duet import N

    counts = dict(study=N, **{name: DURATIONS[name] for name in ("11", "19", "28d")})
    assert set(table) == set(counts)
    locks = {"Tendril left": 5, "Tendril near": 3, "Tendril cheek": 5}
    objects = {"skin": 1, "Pinna": 2, "Tragus": 2, "Lobe": 2, "Gold ear stud": 2, "Petal": 10}
    for shot, n in counts.items():
        entry = table[shot]
        assert entry["frames"] == n and entry["locks"] == locks, shot
        assert Counter(i.split(".")[0] for i in entry["objects"]) == objects, shot
        assert len(set(entry["objects"])) == sum(objects.values()), shot
        assert entry["pairs"] == n * len(locks) * sum(objects.values()), shot
        assert not entry["intersections"], (shot, entry["intersections"][:3])


def read(path):
    return json.loads(path.read_text())


def compact_surface(path, frames):
    data = read(path)
    r = data["result"]
    assert r["samples"] == 2 * frames and r["outer"]["frames"] == frames, path
    assert r["matrix"] < 0.00006
    bad = {}
    tests = Counter()
    gaps = {}
    for key in (".L", ".R"):
        table = data["frames"][key]
        assert [t["frame"] for t in table] == list(range(1, frames + 1)), path
        assert "self" in r[key]
        for name, (low, high, count) in sorted(r[key].items()):
            if count:
                bad[key + " " + name] = count
            n = sum(1 for entry in table if name in entry)
            tests[name] += n
            if name.endswith("_mm"):
                gaps[key + " " + name] = low
    tests["between_hands"] += frames
    if r["between_hands"]:
        bad["between_hands"] = r["between_hands"]
    if "trousers" in r:
        if max(r["trousers"]):
            bad["coat_and_trousers"] = r["trousers"]
        tests["coat_and_trousers"] += frames * len(r["trousers"])
    outer = r["outer"]["stats"]
    assert len(outer) > 0
    for pair, (peak, j, n) in sorted(outer.items()):
        if peak:
            bad[pair] = [peak, j, n]
        tests["outer"] += frames
    return dict(
        frames=frames,
        arms=r["samples"],
        evaluations=dict(tests),
        minimum_mm=gaps,
        pose_error=round(r["matrix"], 9),
        issues=bad,
    )


def surfaces(work, joints, cloth):
    summary = {}
    for label, directory in [("source", "cuffs"), ("edit", "editor")]:
        rows = {}
        counter = Counter()
        low = {}
        for name in sorted(joints):
            expected = cloth[name]["frames"] if label == "source" else DURATIONS[name.split("-")[0]]
            r = compact_surface(work / directory / (name + ".json"), expected)
            rows[name] = r
            counter.update(r["evaluations"])
            for metric, x in r["minimum_mm"].items():
                key = metric.split()[1]
                low[key] = min(x, low.get(key, 1.0e6))
        summary[label] = dict(
            arms=counter["self"],
            evaluations=counter,
            minimum_mm=low,
            max_pose_error=max(r["pose_error"] for r in rows.values()),
            issues={k: r["issues"] for k, r in rows.items() if r["issues"]},
        )
    return summary


def cast(work):
    joints = read(work / "motion" / "joints.json")
    assert dict(Counter(k.split("-")[0] for k in joints)) == ACTORS
    skeleton = read(work / "skeleton.json")
    assert set(skeleton) == set(joints)
    for actor, rig in skeleton.items():
        shot = actor.split("-")[0]
        assert rig["edits"] == DURATIONS[shot] and rig["joints"] == 50 * DURATIONS[shot], actor
        assert rig["max_joint_error_mm"] < 0.01 and rig["max_length_error_mm"] < 0.01, actor
        assert all(p["max_drift_mm"] < 1.0 for p in rig["feet"].values()), actor
        assert max(joints[actor]["foot" + side + "_error_mm"] for side in (".L", ".R")) < 0.01, actor
        # Flag rapid rotations and extreme flexions for this particular cast.
        # The limits are regression guards, not clinical ranges of motion.
        assert rig["neck_rotation_deg"] < 50 and rig["fastest"]["degrees"] < 23, actor
        angles = rig["angles_deg"]
        assert angles["wrist"][1] < 50 and angles["elbow"][1] < 130, actor
        assert angles["finger"][1] < 100 and angles["arm_elevation"][1] < 125, actor
        if shot in ("11", "19") and not actor.endswith("-Host"):
            assert 48 < angles["knee"][0] <= angles["knee"][1] < 120, actor
    seats = read(work / "seating.json")
    assert set(seats) == {"11", "19"}
    for shot, item in seats.items():
        assert item["parts"]["step"] and item["parts"]["seats"] and item["bvh"] > 0
        assert not item["intersections"], shot
        assert len(item["sole_mm"]) == 5 and max(map(abs, item["sole_mm"].values())) < 0.2, shot
    temples = read(work / "temples.json")
    check_temples(temples)
    acting = read(work / "expressions.json")
    camera = read(work / "camera.json")
    assert set(camera) == set(DURATIONS)
    for s, row in camera.items():
        assert row["samples"] == DURATIONS[s] * 3 and row["angles"] == CUTS[s]
        assert row["shutter_deg"] == 320.0
        assert row["max_position_axis_mm"] <= 0.2 and row["max_focus_mm"] <= 0.2
    assert set(acting) == set(joints)
    assert sum(len(r["bilabials"]) for k, r in acting.items() if k.endswith("-Lead")) == 15
    assert sum(len(r["bilabials"]) for r in acting.values()) == 46
    for shot_actor, metrics in acting.items():
        assert metrics["frames"] == DURATIONS[shot_actor.split("-")[0]]
        assert metrics["max_input_error"] < 1.0e-5, shot_actor
        assert metrics["signed_lip_min_mm"] > 0.0, shot_actor
        assert metrics["max_jaw_step"] <= 0.38601, shot_actor
        assert metrics["shortest_reopening"] is None or metrics["shortest_reopening"] >= 8, shot_actor
        for stop in metrics["bilabials"]:
            assert 1 <= stop["edit"] <= metrics["frames"], shot_actor
            assert 0 <= stop["jaw"] < 0.00001 and 0.0 < stop["gap_mm"] < 0.17, shot_actor
        assert metrics["signed_lid_min_mm"] >= -0.1, shot_actor
        assert metrics["closed_gap_max_mm"] <= 0.1, shot_actor
        assert metrics["open_samples"] and metrics["pupil_margin_min_mm"] > 0.0, shot_actor
        assert not metrics["pupil_outside"], shot_actor
        check_glasses(shot_actor, metrics)
        check_eyelids(shot_actor, metrics)
    books = read(HERE / "data" / "patterns.json")
    cloth = {k: read(work / "cloth" / (k + ".json")) for k in joints}
    assert all(
        r["layers"] == 2 and r["max_seam_mm"] < 0.01 and r["layer_mm"][0] > 0 for r in cloth.values()
    )
    assert all(r["max_bone_error_mm"] < 0.00001 for r in joints.values())
    fitting = read(HERE / "lineup" / "measurements.json")
    assert len(fitting) == 6
    poses = defaultdict(list)
    for v in fitting.values():
        for angle in ("front", "side", "back"):
            poses[angle].append(v[angle]["silhouette"])
    findings = surfaces(work, joints, cloth)
    keyboard = read(work / "keyclearance.json")
    assert len(keyboard) == 8 and all(
        v["ticks"] > 1000 and 0.0 < v["max_depth_mm"] <= 2.0 and v["clearance_mm"] > 0
        for v in keyboard.values()
    )
    toast = {key: read(work / f"mugs-{key}.json") for key in ["11", "28d"]}
    assert all(v["sleeves"] and v["frames"] == DURATIONS[key] for key, v in toast.items())
    return dict(
        performances=joints,
        skeleton=skeleton,
        seating=seats,
        facial_controls=acting,
        side_curls=temples,
        camera=camera,
        cloth=cloth,
        scarf=read(work / "muffler.json"),
        pieces=len(books),
        area_m2=round(sum(v["area_m2"] for v in books.values()), 6),
        min_layer_mm=min(r["layer_mm"][0] for r in cloth.values()),
        mean_silhouette_iou={a: round(statistics.mean(v), 4) for a, v in poses.items()},
        surfaces=findings,
        toast=toast,
        keyboard=keyboard,
    )


def ledger(parts, cast_data, work):
    inputs = {s: take_inputs(work, s) for s in DURATIONS}
    film = defaultdict(list)
    guides = {}
    samples = defaultdict(list)
    source = render_sources()
    widths = set()
    configs = {}
    sections = []
    for file in sorted(parts.glob("*.json")):
        info = read(file)
        if "config" not in info:
            continue
        config = info["config"]
        s = config["shot"]
        assert not config["preview"] and s in DURATIONS, file
        assert source == config["source"] and inputs[s] == config["inputs"], file
        assert config["last"] - config["first"] + 1 == len(info["frames"]), file
        widths.add(config["width"])
        settings = {k: config[k] for k in ("spp", "shutter", "crf", "bitrate")}
        assert configs.setdefault(s, settings) == settings, file
        sections.append(dict(name=file.stem, sha256=info["sha256"], elapsed_s=info["elapsed"]))
        assert info["sha256"] == digest(file.with_suffix(".mp4")), file
        actors = {name.split("-")[1] for name in cast_data["performances"] if name.startswith(s + "-")}
        assert actors == set(info["setup"]), file
        for name, setup in info["setup"].items():
            tag = s + "-" + name
            if tag in guides:
                assert setup == guides[tag]
            guides[tag] = setup
        for j, row in enumerate(info["frames"], config["first"]):
            frame = row["frame"]
            assert actors == set(row["hair"]) and frame["shot"] == s and frame["edit"] == j, file
            assert j == len(film[s]) + 1, file
            assert frame["spp"] == config["spp"] and frame["shutter"] == config["shutter"], file
            assert frame["w"] == config["width"] and frame["h"] == config["width"] * 9 // 16, file
            film[s].append(frame)
            for name, r in row["hair"].items():
                tag = s + "-" + name
                tick = 1.0 + (j - 1) * guides[tag]["frames"] / DURATIONS[s]
                assert abs(r["frame"] - tick) < 1.0e-5 and abs(frame["frame"] - tick) < 1.0e-5
                assert r["audit_pairs"] > 0
                samples[tag].append(r)
    assert dict((s, len(v)) for s, v in film.items()) == DURATIONS
    assert len(widths) == 1
    timing = {}
    for shot, records in film.items():
        elapsed = [r["elapsed"] for r in records]
        timing[shot] = dict(
            frames=len(records),
            angles=CUTS[shot],
            **configs[shot],
            median_s=round(statistics.median(elapsed), 2),
            total_s=round(sum(elapsed), 1),
        )
    hairs = {}
    for tag, rows in samples.items():
        assert len(rows) == DURATIONS[tag.split("-")[0]]
        hairs[tag] = dict(
            setup=guides[tag],
            samples=len(rows),
            before=sum(v["before"] for v in rows),
            audit_pairs=sum(v["audit_pairs"] for v in rows),
            after_1um=sum(v["after"] for v in rows),
            max_residual_um=max(v["peak_after_um"] for v in rows),
            after_50um=sum(v["over_50um"] for v in rows),
            affected_edits=[i for i, r in enumerate(rows, 1) if r["after"]],
        )
    return dict(
        timing=timing,
        hair=hairs,
        renderer_sha256=source,
        inputs_sha256=inputs,
        source_width=widths.pop(),
        sections=sections,
        strand_frames=sum(r["setup"]["strands"] * r["samples"] for r in hairs.values()),
        checked_pairs=sum(r["audit_pairs"] for r in hairs.values()),
        after_1um=sum(r["after_1um"] for r in hairs.values()),
        max_residual_um=max(r["max_residual_um"] for r in hairs.values()),
    )


def frame_hashes(path):
    """SHA-256 per decoded YUV frame, independent of MP4 packet headers."""
    result = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-fps_mode",
            "passthrough",
            "-f",
            "framehash",
            "-hash",
            "sha256",
            "-",
        ],
        text=True,
    )
    return [line.rsplit(",", 1)[-1].strip() for line in result.splitlines() if line and line[0] != "#"]


def check_order(file, parts):
    actual = frame_hashes(file)
    expected = [h for p in parts for h in frame_hashes(p)]
    assert len(expected) == len(actual) == TOTAL, (len(expected), len(actual))
    for i, (a, b) in enumerate(zip(actual, expected), 1):
        assert len(a) == 64 and a == b, (i, a, b)
    return hashlib.sha256(bytes.fromhex("".join(actual))).hexdigest()


def continuity(z):
    """Mark each angle's largest changes for review, excluding genuine hard cuts.

    Luma and adjacent-frame differences use 8-bit grayscale at 192 x 108.
    A large value can be a fast gesture or a camera move. It is a cue to
    inspect that edit, not a decision about the quality of the movement.
    """
    import numpy as np

    report = {}
    base = 0
    for shot, length in DURATIONS.items():
        starts = CUTS[shot]
        for angle, (i, j) in enumerate(zip(starts, [*starts[1:], length + 1]), 1):
            images = z[base + i - 1 : base + j - 1]
            change = np.abs(np.diff(images, axis=0)).mean(axis=(1, 2))
            luma = images.mean(axis=(1, 2))
            steps = np.abs(np.diff(luma))
            assert len(images) == j - i and change.size > 0
            report[f"{shot}.{angle}"] = dict(
                frames=[base + i, base + j - 1],
                luma_range=[round(float(v), 3) for v in (luma.min(), luma.max())],
                median_change=round(float(np.median(change)), 3),
                max_change=round(float(change.max()), 3),
                max_change_frame=base + i + 1 + int(change.argmax()),
                max_luma_step=round(float(steps.max()), 3),
                max_luma_step_frame=base + i + 1 + int(steps.argmax()),
            )
        base += length
    assert base == len(z)
    return report


def movie(file):
    import numpy as np

    streams = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(file)])
    )["streams"]
    w = streams[0]["width"]
    v = inspect(file, TOTAL, w, True)
    assert w >= 1280 and v["height"] >= 720 and v["color_space"] == "bt709"
    pts = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_frames",
                "-show_entries",
                "frame=pts_time,key_frame",
                "-of",
                "json",
                str(file),
            ]
        )
    )["frames"]
    assert len(pts) == TOTAL
    keys = [i for i, f in enumerate(pts) if f["key_frame"]]
    assert max(abs(float(f["pts_time"]) - i / FPS) for i, f in enumerate(pts)) < 1.0e-6
    head = 0
    for name, duration in DURATIONS.items():
        assert all(head + j - 1 in keys for j in CUTS[name])
        head += duration
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(file),
            "-map",
            "0:v:0",
            "-vf",
            "scale=192:108,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    z = np.frombuffer(raw, "u1").reshape(-1, 108, 192).astype("f")
    assert len(z) == TOTAL and np.isfinite(z).all()
    sd = z.std(axis=(1, 2))
    change = np.mean(np.abs(np.diff(z, axis=0)), axis=(1, 2))
    assert sd.min() > 7 and change.min() > 0.0
    return dict(
        filename=file.name,
        video_sha256=digest(file),
        audio=sound(file),
        dimensions=[w, v["height"]],
        fps=FPS,
        decoded=len(z),
        seconds=TOTAL / FPS,
        min_stddev=round(float(sd.min()), 3),
        min_frame_difference=round(float(change.min()), 3),
        forced_cut_keys=sum(map(len, CUTS.values())),
        continuity=continuity(z),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--parts", type=Path)
    p.add_argument("--movie", type=Path)
    args = p.parse_args()
    d = cast(args.work)
    print(json.dumps(d["surfaces"], indent=1))
    if args.movie:
        parts = args.parts or args.work / "parts"
        d.update(ledger(parts, d, args.work))
        d["movie"] = movie(args.movie)
        d["movie"]["ordered_frame_digest"] = check_order(
            args.movie, [parts / (r["name"] + ".mp4") for r in d["sections"]]
        )
        assert d["movie"]["dimensions"][0] == d["source_width"]
        print(d["movie"], d["checked_pairs"], d["after_1um"], d["max_residual_um"])
    args.dest.write_text(json.dumps(d, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    if any(r["issues"] for r in d["surfaces"].values()) or any(
        r["intersections"] for r in d["toast"].values()
    ):
        raise SystemExit("Review the identified pairs.")


if __name__ == "__main__":
    main()

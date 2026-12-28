"""30a. Photograph all five verified layers in the original alley, CPU only."""

import argparse
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stride_stage import K, M, Q, PNG, BOUNDS, LENGTH, fingerprint, read, sha, sources
from motion_guide import CAST
from apply_take import treatment, source_digest
import stride_dress

SHOT = "30a"
COUNT = LENGTH[SHOT]
PLAYERS = CAST[SHOT]
SIGNATURE = "5b6fbdb4e582d17b9feb09a78f1d70898bd8a5b8b26e89559d890548d9ec4213"


# Farewell dresses Lead in the next shot's winter wardrobe. The pose,
# camera and 72-frame exposure still belong to shot 30a for everyone.
COSTUMES = {n: "30b" if n == "Lead" else SHOT for n in PLAYERS}


def read_costumes(work, players):
    if (
        {n: a.shot for n, a in players.items()} != COSTUMES
        or any(a.who != n or a.take.shot != SHOT for n, a in players.items())
    ):
        raise ValueError("Wrong departing cast, performance or winter wardrobe")
    cloth = {}
    for n, a in players.items():
        c = read(work / "cloth" / f"{a.shot}-{n}.json")
        if c["frames"] != COUNT or c["layers"] != 2 or not 0 <= c["max_seam_mm"] <= 0.01:
            raise ValueError(f"Missing cloth for {n}")
        cloth[n] = c
    return cloth


def receipts_in(work):
    group = read(work / "stride-group.json")
    shoes = read(work / "check-30a.json")
    scarf = read(work / "scarf.json")
    exposure = read(work / "exposure-30a.json")
    pair = read(work / "shoes.json")
    if (
        pair["poses"] != {n: group["actors"][n]["pose"] for n in ("Pony", "Lead")}
        or pair["frames"] != COUNT
        or pair["checks"] != 86400
        or pair["intersecting_frames"]
        or pair["hits"]
    ):
        raise ValueError("Review the adjacent shoes")
    arms = {n: read(work / "swing" / f"30a-{n}.json") for n in PLAYERS}
    if (
        fingerprint({k: r["pose"] for k, r in group["actors"].items()}) != SIGNATURE
        or scarf["frames"] != COUNT
        or scarf["pairs"] != 8352
        or scarf["intersections"]
    ):
        raise ValueError("Different walk or failed scarf check")
    for who in PLAYERS:
        t = group["actors"][who]
        s = shoes[who]
        a = arms[who]
        e = exposure["actors"][who]
        if (
            t["archive_sha256"] != sha(work / "bakes" / f"30a-{who}.npz")
            or s["frames"] != COUNT
            or s["minimum_clearance_mm"] < 0
            or s["frames_with_both_shoes_above_3mm"]
            or s["peak_planted_motion_mm"] > 0.01
            or a["frames"] != COUNT
            or a["take"] != t["pose"]
            or not a["checks"]
            or a["hits"]
            or e["pose"] != t["pose"]
            or e["samples"] != 3 * COUNT
            or e["flight_samples"]
            or e["penetration_samples"]
        ):
            raise ValueError(f"Review contact checks for {who}")
    if any(p["unseparated"] for p in exposure["projected_sole_and_heel_separation"].values()):
        raise ValueError("Review projected footprints")
    return dict(
        group=group,
        shoes=shoes,
        arms=arms,
        scarf=scarf,
        exposure=exposure,
        shoe_meshes=pair,
        wardrobe=stride_dress.verified(work),
    )


def camera(u):
    eye = np.array([-2.082, -2.858, 1.232]) * (1 - u) + np.array([-2.16, -1.604, 1.061]) * u
    goal = np.array([1.012, 0.087, 0.96]) * (1 - u) + np.array([-0.462, 2.579, 0.914]) * u
    return eye, goal, 29.61 - 0.473 * u, 6.041, goal + [0.0, 0.0, 0.386]


def prepare(stage, angle):
    """Key the doors, flurries and lamps for the same exposure as the five walkers."""
    import shutter
    from alley import Alley
    from stage import ease
    from performer import keys
    from location import point_camera

    animated = [(ob, "location") for ob in stage.s.objects if ob.name.startswith("Snow | drift")]
    for ob, _, _ in stage.lamps:
        animated.extend(((ob, "rotation_euler"), (ob, "delta_location")))
    animated.extend((ob, "rotation_euler") for ob, _ in stage.noren)
    animated.extend((ob, "delta_location") for ob, _ in stage.sliders)
    tracks = {channel: [] for channel in animated}
    if not any(path == "location" for ob, path in tracks):
        raise ValueError("Missing snow motion")
    for i in range(1, COUNT + 1):
        u = (i - 1) / (COUNT - 1)
        Alley.goto(stage, i, u)
        for ob, sign in stage.sliders:
            ob.delta_location.y = -0.782 * sign * (1 - ease(u, 0.13, 0.642))
        for (ob, path), values in tracks.items():
            values.append(tuple(getattr(ob, path)))
    for (ob, path), values in tracks.items():
        keys(ob, path, values, "Street")

    def expose(scene, cam, actors, tick, sample):
        u = np.clip((tick - 1) / (COUNT - 1), 0.0, 1.0)
        point_camera(cam, *camera(u))
        cam.data.clip_start = 0.735

    view = SimpleNamespace(
        s=stage.s, cam=stage.cam, F=COUNT, actors=stage.players.actors, expose=expose
    )
    with patch.dict(shutter.CUTS, {stage.s.name: [1]}):
        shutter.configure(view, angle)
    return len(tracks)


def pose(stage, i):
    import bpy

    stage.players.pose(i)
    bpy.context.view_layer.update()
    cam = stage.cam
    eye, goal, lens, stop, _ = camera((i - 1) / (COUNT - 1))
    if (
        np.linalg.norm(eye - np.array(cam.location)) > 1.0e-5
        or abs(cam.data.lens - lens) > 1.0e-4
        or abs(cam.data.dof.aperture_fstop - stop) > 1.0e-4
        or abs(cam.data.clip_start - 0.735) > 1e-5
    ):
        raise ValueError(f"Camera mismatch at frame {i}")
    return stage.players.contacts


def scripts():
    more = [
        M / "stride_group.py",
        M / "stride_dress.py",
        M / "stride_neighbors.py",
        M / "stride_cuff.py",
        M / "stride_cuff_check.py",
        K / "trousers.py",
        K / "needle.py",
        M / "walk-contacts.json",
        M / "motion_layers.py",
        M / "stride_clearance.py",
        M / "stride_shoes.py",
        M / "stride_departure.py",
        Q / "alley.py",
        Q / "doorway.py",
        K / "horizon.py",
        K / "winter.py",
        K / "lasts.py",
    ]
    return {**sources(), **{str(p.relative_to(K)): sha(p) for p in more}}


def validate(img, row, i, stamp):
    with img.open("rb") as f:
        if f.read(len(PNG)) != PNG:
            raise ValueError(f"Wrong resolution: {img}")
    if (
        row["frame"] != i
        or row["master"] != BOUNDS[SHOT][0] + i
        or row["settings_sha256"] != stamp
        or row["bytes"] != img.stat().st_size
        or sha(img) != row["sha256"]
        or set(row["hair"]) != set(PLAYERS)
    ):
        raise ValueError(f"Missing actors or stale image: {img}")
    for n, h in row["hair"].items():
        if (
            h["frame"] != i
            or h["audit_pairs"] <= 0
            or any(h[k] for k in ("after", "peak_after_um", "over_50um", "over_100um"))
        ):
            raise ValueError(f"Unresolved hair for {n} on {i}")
    return row


def receipts(folder):
    p = read(folder / "production.json")
    spec = p["settings"]
    if (
        spec["sources"] != scripts()
        or p["costumes"] != COSTUMES
        or set(p["cloth"]) != set(PLAYERS)
        or spec["device"] != "CPU"
        or spec["engine"] != "CYCLES"
        or spec["shot"] != SHOT
        or spec["frames"] != COUNT
        or spec["fps"] != 25
        or spec["samples"] < 20
        or spec["shutter"] != 126
        or spec["checks"] != fingerprint(p["checks"])
    ):
        raise ValueError("Changed photography")
    stamp = fingerprint(spec)
    data = [
        validate(folder / f"{i:04}.png", read(folder / f"{i:04}.json"), i, stamp)
        for i in range(1, COUNT + 1)
    ]
    if len({r["sha256"] for r in data}) != COUNT:
        raise ValueError("Repeated exposure")
    return p, data


def render(work, folder, samples, frames):
    import bpy
    from shoot import make
    from studio import shoot

    checks = receipts_in(work)
    indices = frames or range(1, COUNT + 1)
    if not all(1 <= i <= COUNT for i in indices) or samples < 20:
        raise ValueError("Invalid frames or samples")
    folder.mkdir(parents=True, exist_ok=True)
    spec = dict(
        shot=SHOT,
        width=1280,
        height=720,
        frames=COUNT,
        fps=25,
        engine="CYCLES",
        device="CPU",
        samples=samples,
        passes=9,
        shutter=126,
        blender=bpy.app.version_string,
        checks=fingerprint(checks),
        sources=scripts(),
        textiles={p.name: sha(p) for p in sorted((work / "textiles").glob("*.jpg"))},
    )
    manifest = folder / "production.json"
    if manifest.exists() and read(manifest)["settings"] != spec:
        raise ValueError("Different departure in this folder")
    stamp = fingerprint(spec)
    todo = []
    for i in dict.fromkeys(indices):
        img = folder / f"{i:04}.png"
        meta = img.with_suffix(".json")
        if img.exists() or meta.exists():
            if not meta.exists():
                interrupted = img.with_suffix(".part.json")
                validate(img, read(interrupted), i, stamp)
                interrupted.replace(meta)
            validate(img, read(meta), i, stamp)
        else:
            todo.append(i)
    if not todo:
        print("VERIFIED", len(indices), flush=True)
        return
    treatment(work)
    stride_dress.install(checks["wardrobe"]["actors"])
    stage = make(SHOT, work)
    try:
        poses = {who: source_digest(a.take) for who, a in stage.players.actors.items()}
        if fingerprint(poses) != SIGNATURE:
            raise ValueError("Photographed poses changed")
        s = stage.s
        s.cycles.device = "CPU"
        s.cycles.samples = samples
        s.cycles.use_animated_seed = False
        s.render.image_settings.compression = 50
        count = prepare(stage, spec["shutter"])
        cloth = read_costumes(work, stage.players.actors)
        info = dict(
            settings=spec,
            checks=checks,
            cloth=cloth,
            costumes=COSTUMES,
            scarf=read(work / "muffler.json"),
            animated_street_channels=count,
        )
        if manifest.exists():
            if read(manifest) != info:
                raise ValueError("Costume changed on restart")
        else:
            manifest.write_text(json.dumps(info, indent=2) + "\n")
        print("READY", SHOT, len(todo), samples, stamp, flush=True)
        for i in todo:
            start = time.monotonic()
            hair = pose(stage, i)
            img = folder / f"{i:04}.png"
            tmp = img.with_suffix(".part.png")
            shoot(s, tmp, 1280, 720, denoise=True)
            row = dict(
                frame=i,
                master=BOUNDS[SHOT][0] + i,
                settings_sha256=stamp,
                seconds=round(time.monotonic() - start, 3),
                hair=hair,
                bytes=tmp.stat().st_size,
                sha256=sha(tmp),
            )
            validate(tmp, row, i, stamp)
            pending = img.with_suffix(".part.json")
            pending.write_text(json.dumps(row) + "\n")
            tmp.replace(img)
            pending.replace(img.with_suffix(".json"))
            print("KFRAME", json.dumps(row), flush=True)
    finally:
        stage.close()
    print("DONE", SHOT, len(todo), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--frames", type=int, nargs="+")
    render(**vars(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])))

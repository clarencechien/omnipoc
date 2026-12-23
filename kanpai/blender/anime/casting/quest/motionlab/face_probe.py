"""Read GLR-Small on the two welcome takes and held-out birthday camera.

Keep the rig labels out of image inference. A separate Blender command records
the actual target curves, including the layer driven by the Japanese lyrics.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from face_signal import CHECKS, KEYS, THRESHOLD, digest, fit, head_map, ratios, read_controls, score

LAB = HERE.parent / "lab"
SOURCES = {"original": (1, 102), "welcome": (1, 102), "lead": (109, 217)}
SUBJECTS = {"Bob": ("welcome", 1, 48), "Pony": ("welcome", 49, 102), "Lead": ("lead", 109, 217)}
# The boxes are hand-placed from the pictures. Only the face region is
# annotated. The two welcome takes use identical boxes and the same clock.
CAMERAS = (
    [(1, 778, 346, 368), (15, 810, 339, 368), (36, 862, 321, 368), (48, 900, 330, 368)],
    [(49, 396, 317, 368), (102, 396, 317, 368)],
    [
        (109, 591, 269, 330),
        (127, 642, 257, 338),
        (144, 660, 252, 352),
        (163, 690, 283, 366),
        (180, 708, 313, 382),
        (194, 684, 286, 382),
        (207, 631, 242, 390),
        (217, 607, 247, 388),
    ],
)
TESTS = {
    "main": (0, 1),
    "left": (-0.04, 1),
    "right": (0.04, 1),
    "tighter": (0, 0.92),
    "wider": (0, 1.08),
}


def box(frame, case="main"):
    for camera in CAMERAS:
        f, *values = np.asarray(camera).T
        if f[0] <= frame <= f[-1]:
            cx, cy, side = [round(np.interp(frame, f, v)) for v in values]
            offset, scale = TESTS[case]
            size = round(side * scale)
            x, y = cx + round(side * offset) - size // 2, cy - size // 2
            if min(x, y) < 0 or x + size > 1280 or y + size > 720:
                raise ValueError("Face outside the frame")
            return x, y, size
    raise ValueError(frame)


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def record(work):
    from motion_guide import Q

    sys.path.append(str(Q.parent.parent))
    import applause
    from celebrate import birthday
    from vowels import perform

    applause.install()
    t = birthday(work, "27")
    if np.any(t.vocal):
        perform(t, t.vocal)
    first, last = SOURCES["lead"]
    controls = {k: t.controls[k][first - 1 : last].round(6).tolist() for k in KEYS}
    dump(work / "glr" / "acting.json", dict(first=first, last=last, values=controls))


def frames(work, source):
    from PIL import Image

    first, last = SOURCES[source]
    if source == "lead":
        for i in range(first, last + 1):
            png = work / "frames" / "27" / f"{i:04d}.png"
            row = json.loads(png.with_suffix(".json").read_text())
            if (row["shot"], row["index"], row["draft"], row["sha256"]) != (
                "27",
                i,
                False,
                digest(png),
            ):
                raise ValueError(f"Unverified {png}")
            with Image.open(png) as image:
                if image.size != (1280, 720):
                    raise ValueError("Expected a native 720p plate")
                yield i, image.convert("RGB")
        return
    movie = LAB / (source + ".mp4")
    meta = json.loads(movie.with_suffix(".json").read_text())
    if digest(movie) != meta["sha256"] or meta["first_pony_frame"] != 49:
        raise ValueError("Expected the matching 03 take. Check Git LFS.")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-i",
        str(movie),
        "-filter_threads",
        "1",
        "-map",
        "0:v:0",
        "-an",
        "-pix_fmt",
        "rgb24",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(first, last + 1):
            yield i, Image.frombytes("RGB", (1280, 720), proc.stdout.read(1280 * 720 * 3))
        if proc.stdout.read(1) != b"" or proc.wait():
            raise ValueError("Unexpected source picture count")


def face(image, region):
    from PIL import Image

    x, y, size = region
    return image.crop((x, y, x + size, y + size)).resize((448, 448), Image.Resampling.BILINEAR)


def predict(work, source, cases, runner, weights):
    """No fitting labels, projection matrices or actor meshes are used here."""
    tracks = {k: [] for k in cases}
    hasher = hashlib.sha256()
    for i, image in frames(work, source):
        hasher.update(image.tobytes())
        for case, points in tracks.items():
            region = box(i, case)
            pixels = np.asarray(face(image, region))[None]
            raw = runner(image=pixels)["landmarks_pixel"]
            if raw.shape != (1, 729, 2) or not np.isfinite(raw).all():
                raise ValueError("Unexpected GLR output")
            xy = (raw[0] + 0.5) * region[-1] / 448 - 0.5 + list(region[:2])
            points.append(weights @ xy)
    print(source, len(points), len(cases), hasher.hexdigest()[:12], flush=True)
    return {k: np.asarray(x) for k, x in tracks.items()}, hasher.hexdigest()


def references(root):
    result = {}
    truth = json.loads((LAB / "motion.json").read_text())["actors"]
    truth["Lead"] = json.loads((root / "acting.json").read_text())

    def controls(block, key, count):
        values = np.column_stack([block[key][k] for k in KEYS])
        if values.shape != (count, 2) or not np.all((values >= 0) & (values <= 1)):
            raise ValueError("Wrong reference curves")
        return values

    baseline = []
    for name, (_, first, last) in SUBJECTS.items():
        d = truth[name]
        if (d["first"], d["last"]) != (first, last):
            raise ValueError("Reference frame numbering changed")
        n = last - first + 1
        if name != "Lead":
            baseline.append(controls(d, "base", n))
        result[name] = controls(d, "values" if name == "Lead" else "takes", n)
    return np.vstack(baseline), result


def evaluate(root, tracks, neutral):
    baseline, targets = references(root)
    cal = fit(ratios(tracks["original"]["main"]), baseline)
    records = {}
    plot = {}
    for case in tracks["welcome"]:
        trial = {}
        for name, (source, first, last) in SUBJECTS.items():
            i = first - SOURCES[source][0]
            xy = tracks[source][case][i : i + last - first + 1]
            spans = ratios(xy)
            raw, ctrl = read_controls(spans, cal, neutral)
            trial[name] = score(first, targets[name], raw, ctrl, spans)
            if case == "main":
                plot[name + "_points"] = xy
                plot[name + "_ref"] = targets[name]
                plot[name + "_read"] = ctrl
                plot[name + "_raw"] = raw
        records[case] = trial
    np.savez(root / "measurements.npz", **plot)
    export_curves(root / "face-series.csv", plot)
    return cal, records


def export_curves(path, data):
    """Provide the public, per-frame basis of the score without model weights."""
    with path.open("w", newline="", encoding="utf-8") as file:
        rows = csv.writer(file, lineterminator="\n")
        rows.writerow(
            [
                "shot",
                "actor",
                "frame",
                "eyelid_ratio",
                "lip_ratio",
                "blink_authored",
                "blink_neutral",
                "blink_calibrated",
                "jaw_authored",
                "jaw_calibrated",
            ]
        )
        for name, (source, first, last) in SUBJECTS.items():
            spans = ratios(data[name + "_points"])
            lid = spans[:, :2].mean(1)
            ref = data[name + "_ref"]
            raw = data[name + "_raw"]
            out = data[name + "_read"]
            for k, frame in enumerate(range(first, last + 1)):
                values = (lid[k], spans[k, 2], ref[k, 0], raw[k], out[k, 0], ref[k, 1], out[k, 1])
                rows.writerow(
                    ["27" if source == "lead" else "03", name, frame, *(f"{v:.9f}" for v in values)]
                )


def measure(work, stress):
    from ai_edge_litert.interpreter import Interpreter
    from importlib.metadata import version

    root = work / "glr"
    for name, stamp in CHECKS.items():
        path = (root if name.endswith(".txt") else root / "model") / name
        if digest(path) != stamp:
            raise ValueError(f"Wrong model resource {name}")
    meta = json.loads((root / "model" / "metadata.json").read_text())
    info = meta["signatures"][0]["tasks"][0]["landmarks"]
    indices = np.asarray(info["landmark_indices"])
    weights, test = head_map(root, indices)
    model = Interpreter(model_path=str(root / "model" / "model.tflite"), num_threads=1)
    runner = model.get_signature_runner("serving_default")
    sources = {}
    tracks = {}
    for name in SOURCES:
        cases = list(TESTS) if stress and name != "original" else ["main"]
        tracks[name], sources[name] = predict(work, name, cases, runner, weights)
    calibration, results = evaluate(root, tracks, test["neutral_eye_ratio"])
    data = dict(
        source_rgb_sha256=sources,
        model_sha256=CHECKS,
        runtime={k: version(k) for k in ("ai-edge-litert", "numpy", "scipy", "Pillow")},
        input="hand-framed 448px RGB; single-frame GLR Small v4.0; no identity fitting",
        mapping_check=test,
        threshold=THRESHOLD,
        calibration_source="original 03, 102 frames, Bob and Pony pooled",
        calibration=calibration,
        controller_labels="blink and jaw; not physical eyelid or lip distances",
        camera_keys=CAMERAS,
        crop_dx_scale={k: TESTS[k] for k in results},
        results=results,
        measurements_sha256=digest(root / "measurements.npz"),
    )
    dump(root / "face-check.json", data)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("step", choices=("record", "measure"))
    p.add_argument("--stress", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    (a.work / "glr").mkdir(parents=True, exist_ok=True)
    if a.step == "record":
        record(a.work)
    else:
        measure(a.work, a.stress)

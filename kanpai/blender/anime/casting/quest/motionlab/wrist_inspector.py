"""A self-contained inspector for the six matched wrist and arm performances.

All displayed angles come from the unrounded three-dimensional joint
positions. Reuse the casting inspector's joint ordering and mm units.
"""

import argparse
from pathlib import Path
import json
import sys

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
from izakaya_lens import ALL, CUTS
from izakaya_motion import take, wrist_angles
from toast_acting import ACCENT, acting
from toast_view import pack, NAMES


def axes(t):
    (tag,) = t.props
    series = pack(t)
    axis = wrist_angles(t, tag)[0]
    if not np.all(np.isfinite(axis)) or axis.max() >= 30:
        raise ValueError("Unexpected angle range")
    series["m"] = np.column_stack((np.array(series["m"])[:, :2], np.round(axis, 3))).tolist()
    series["peak"] = int(axis.argmax()) + 1
    return series


def preview(file):
    """WebP comparison only. Video and proof sheets use the original PNGs."""
    from PIL import Image
    import base64
    import io

    buf = io.BytesIO()
    with Image.open(file) as image:
        if image.size != (1280, 720):
            raise ValueError(f"Invalid render dimensions {file}")
        frame = image.convert("RGB").resize((832, 468), Image.Resampling.LANCZOS)
        frame.save(buf, format="WEBP", quality=86, method=4)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def photos(work, actors, stage, hands, older, top, *, moving_before=False):
    from cut_motion import digest
    from izakaya_edit import receipts
    from toast_replay import OFFSETS, matched, receipt

    records = receipts(stage)
    source = records[0]["settings"]
    result = dict(
        start=OFFSETS.start,
        series=moving_before,
        stage=[preview(stage / f"{r['frame']:04}.png") for r in records],
        players={},
    )
    seen = set()
    for name, actor in actors.items():
        if source["motion"][name] != digest(work / "motion" / f"28d-{name}.npz"):
            raise ValueError(f"Changed performance {name}")
        k = actor["accent"]

        def check(folder, f, before=False, camera="side"):
            png, row = receipt(folder, name, f, before=before)
            matched(row["settings"], source, name, before=before, camera=camera)
            if not before and row["hairs"] != records[f - 1]["hairs"][name]:
                raise ValueError(f"Different simulation at the two angles {png}")
            angle = actor["takes"][0 if before else 1]["m"][f - 1][2]
            if abs(angle - row["deviation"]) > 0.0007 or row["sha256"] in seen:
                raise ValueError(f"Unmatched or repeated photo {png}")
            seen.add(row["sha256"])
            return preview(png)

        result["players"][name] = dict(
            old=(
                [check(older, k + i, before=True) for i in OFFSETS]
                if moving_before
                else check(older, k, before=True)
            ),
            top=check(top, k, camera="overhead"),
            side=[check(hands, k + i) for i in OFFSETS],
        )
    return result


def attach(html, images):
    if not images:
        return html
    view = (M / "wrist_photos.template").read_text(encoding="utf-8")
    view = view.replace(
        "__MOVIE_FRAMES__", json.dumps(images, allow_nan=False, separators=(",", ":"))
    )
    return html.replace("</html>", view + "\n</html>")


def export(work, dest, camera_dirs=None, *, moving_before=False):
    if moving_before and not camera_dirs:
        raise ValueError("A moving comparison needs all four camera folders")
    actors = {}
    for n in ALL:
        t = take(work, n)
        old = acting(work, n)
        cuts = [(lo, hi) for _, lo, hi, cast in CUTS if n in cast]
        actors[n] = dict(
            name=NAMES[n],
            side=1 if ".L" in t.props else -1,
            accent=ACCENT[n],
            cuts=cuts,
            takes=[axes(old), axes(t)],
        )
    html = Path(__file__).with_suffix(".template").read_text()
    data = json.dumps(actors, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    images = (
        photos(work, actors, *camera_dirs, moving_before=moving_before) if camera_dirs else None
    )
    dest.write_text(attach(html.replace("__POSE_DATA__", data), images), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument(
        "--photos",
        nargs=4,
        type=Path,
        metavar=("STAGE", "HANDS", "OLDER", "TOP"),
        help="Embed matched picture sequences for offline scrubbing. Requires Pillow with WebP.",
    )
    p.add_argument(
        "--moving-before",
        action="store_true",
        help="Require 45 original-rig frames per actor in OLDER for side-by-side playback.",
    )
    a = p.parse_args()
    export(a.work, a.dest, a.photos, moving_before=a.moving_before)

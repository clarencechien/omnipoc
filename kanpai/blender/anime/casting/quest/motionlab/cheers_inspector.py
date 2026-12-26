"""Bundle the retaken hand meshes and time-locked film previews for offline use."""

import argparse
import base64
import json
import subprocess
from pathlib import Path
import zipfile
from unittest.mock import patch

import grip_audit
import grip_inspector
from grip_study import capture
from cheers_audit import last, response, take
from cheers_angles import paired, OFFSET
from cheers_edit import PREFIX, camera_check, receipt, receipts
from cheers_portrait import frames, ACCENT
from cheers_pressure import pair
from cut_motion import digest, note

M = Path(__file__).resolve().parent
PRIOR = M / "kanpai-grip-review.zip"
PRIOR_SHA = "3c98f3755401409e32768572bfeb07c1ee2078b32ecbf57683f33fb3fd7c347d"
FILE = "kanpai-cheers.html"


MACRO = M / "cheers_macro.template"


def expansion(viewer):
    # Keep the earlier offline viewers reproducible with their original template.
    style, section = MACRO.read_text().split("</style>")
    content, js = section.split("<script>")
    for tag, block in (
        ("</head>", style + "</style>"),
        ("<footer>", content),
        ("</body>", "<script>" + js),
    ):
        if viewer.count(tag) != 1:
            raise ValueError(("Missing template slot", tag))
        viewer = viewer.replace(tag, block + "\n" + tag, 1)
    return viewer


def plate(file):
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-i",
            str(file),
            "-filter_threads",
            "1",
            "-frames:v",
            "1",
            "-c:v",
            "libwebp",
            "-quality",
            "94",
            "-threads",
            "1",
            "-f",
            "webp",
            "pipe:1",
        ]
    )
    if data[8:12] != b"WEBP":
        raise ValueError(("Could not encode hand study", file))
    return base64.b64encode(data).decode("ascii")


def model(work, cache, meshes, stage=None, portraits=None, reverse=None, macro=None):
    if reverse and not portraits:
        raise ValueError("Reverse inserts need portrait footage")
    # Reuse the checked mesh/preview format, retaining the same index on
    # every tick. Older photography is comparable only on the group camera.
    if (portraits or macro) and not stage:
        raise ValueError("Need the group receipts for the portrait cameras")
    with patch.multiple(grip_audit, take=take, previous=last):
        data = grip_inspector.data(work, cache, meshes, stage)
    data["portraits"] = bool(portraits)
    data["reverse"] = bool(reverse)
    previous = None
    if stage:
        if digest(PRIOR) != PRIOR_SHA:
            raise ValueError("Fetch the previous grip review through Git LFS")
        previous = capture(PRIOR)
        production = receipts(stage)
        if len(previous["stage"]) != 146 or previous["cuts"] != json.loads(
            json.dumps(data["cuts"])
        ):
            raise ValueError("Different ensemble clock or cut list")
        data["earlier"] = dict(stage=previous["stage"], sha256=PRIOR_SHA)
    seen = set()
    for name, actor in data["cast"].items():
        if "layers" not in actor["meta"]:
            raise ValueError(("Missing deformation stages", name))
        _, per_frame = response(take(work, name), last(work, name))
        actor["flexion_deg"] = per_frame["flexion_deg"]
        if previous and actor["previous"] != previous["cast"][name]["current"]:
            raise ValueError(("Previous joint trace differs", name))
        if macro:
            files, record = pair(macro, production, {name: {**actor, **per_frame}}, name)
            for image in record["poses"]:
                if image["exposure"] in seen:
                    raise ValueError(("Duplicate exposure", name))
                seen.add(image["exposure"])
            actor["macro"] = {**record, "images": [plate(f) for f in files]}
        if not portraits:
            continue
        pics = []
        for tick in frames(name):
            file, row = receipt(portraits, name, tick)
            group = production[tick - 1]
            if group["frame"] != tick or row["hairs"] != group["hairs"][name]:
                raise ValueError((name, tick, "Different clock or hair pose"))
            camera_check(row["settings"], group["settings"], name)
            if (
                row["sha256"] in seen
                or abs(row["deviation"] - actor["current"][tick - 1][0]) > 0.0007
            ):
                raise ValueError((name, tick, "Duplicate or inconsistent portrait"))
            seen.add(row["sha256"])
            pics.append(grip_inspector.preview(file))
        actor.update(side_first=frames(name).start, photos=pics)
        if reverse:
            tick = ACCENT[name] + OFFSET
            _, opposite, record = paired(portraits, reverse, name, production[tick - 1])
            if record["reverse"] in seen:
                raise ValueError(("Duplicate reverse view", name))
            seen.add(record["reverse"])
            actor.update(top=grip_inspector.preview(opposite), reverse_frame=tick)
    return data


def export(work, cache, meshes, output, stage=None, portraits=None, reverse=None, macro=None):
    body = model(work, cache, meshes, stage, portraits, reverse, macro)
    layout = M / "grip_inspector.template"
    raster = M / "grip_raster.cjs"
    viewer = layout.read_text()
    if macro:
        viewer = expansion(viewer)
    if viewer.count("%CAPTURE%") != 1 or viewer.count("%RASTER%") != 1:
        raise ValueError("Missing template slot")
    bundle = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    html = viewer.replace("%RASTER%", raster.read_text()).replace("%CAPTURE%", bundle)
    output.mkdir(parents=True, exist_ok=True)
    path = output / (PREFIX + "review.zip")
    part = path.with_suffix(".part")
    with zipfile.ZipFile(part, "w") as z:
        info = zipfile.ZipInfo(FILE, date_time=(2026, 1, 1, 0, 0, 0))
        z.writestr(info, html.encode(), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(part) as z:
        if z.namelist() != [FILE] or z.read(FILE).decode() != html:
            raise ValueError("Viewer verification failed")
    part.replace(path)
    note(
        path,
        fps=body["fps"],
        frames=body["frames"],
        actors={k: v["meta"] for k, v in body["cast"].items()},
        stage_frames=len(body["stage"]),
        portrait_frames=sum(len(v.get("photos", [])) for v in body["cast"].values()),
        earlier_sha256=PRIOR_SHA if body["earlier"] else None,
        renderer_sha256=digest(raster),
        layout_sha256=digest(layout),
        reverse_frames=sum("top" in v for v in body["cast"].values()),
        macro_frames=sum(2 for v in body["cast"].values() if "macro" in v),
        macro_sha256=digest(MACRO) if macro else None,
        filename=FILE,
    )
    print(path, path.stat().st_size, digest(path))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "cache", "meshes", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--stage", type=Path)
    p.add_argument("--portraits", type=Path)
    p.add_argument("--reverse", type=Path)
    p.add_argument("--macro", type=Path)
    o = p.parse_args()
    export(o.work, o.cache, o.meshes, o.out, o.stage, o.portraits, o.reverse, o.macro)

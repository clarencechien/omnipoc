"""Package the film's actual skin animation as a standalone offline review.

Only add photographs from the verified stage and side productions. Hand-only
inspection works right after the bakes, without either set of beauty frames.
"""

import argparse
import base64
import json
from pathlib import Path
import sys
import zipfile
import zlib

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from grip_audit import sha, tracks
from toast_view import NAMES
from toast_replay import ORDER, OFFSETS, matched, receipt
from toast_acting import ACCENT
from izakaya_edit import receipts
from izakaya_lens import CUTS
from wrist_inspector import preview

# Only this version is aligned with the "previous" skeleton traces. Its
# older animation is intentionally left out.
PREVIOUS_REVIEW = "994f77c897314a122f9b6bea3ce7a1dcb2532fc3591a35dc51e679f45473a520"


def compare_source(path, sides, top=None):
    if sha(path) != PREVIOUS_REVIEW:
        raise ValueError("Expected the original 28d review, fetched with Git LFS")
    with zipfile.ZipFile(path) as package:
        html = package.read("kanpai-izakaya-both.html")
    buf = html.split(b"const source=", 1)[1].split(b";", 1)[0]
    original = json.loads(buf)
    if (
        original["start"] != OFFSETS.start
        or len(original["stage"]) != 146
        or set(original["players"]) != set(ORDER)
        or any(len(person["side"]) != len(OFFSETS) for person in original["players"].values())
    ):
        raise ValueError("Previous review has a different camera sequence")
    result = dict(stage=original["stage"], sha256=PREVIOUS_REVIEW)
    if sides:
        result["side"] = {name: original["players"][name]["side"] for name in ORDER}
    if top:
        result["top"] = {key: original["players"][key]["top"] for key in ORDER}
    return result


def data(work, cache, meshes, stage=None, sides=None, previous=None, top=None, sheet=None):
    if top and not sides or sheet and not top:
        raise ValueError("The overhead sheet requires both camera exposures")
    pairs = {}
    cast = {}
    frames = receipts(stage) if stage else None
    seen = set()
    for name in ORDER:
        info, stream = tracks(work, cache, name)
        meta = json.loads((meshes / (name + ".json")).read_text())
        if "layers" in meta:
            reference = meta["layers"]
            if (
                reference["components"] != 7
                or reference["peak_error_mm"] > 0.00434
                or reference["max_recomposition_error_mm"] > 0.001
                or reference["max_skin_trace_error_mm"] > 0.0002
                or min(reference["peak_layer_mm"]) <= 0
            ):
                raise ValueError((name, "diagnostic mesh differs from the film"))
        source = meshes / (name + ".bin")
        buf = source.read_bytes()
        if (
            meta["name"] != name
            or meta["frames"] != 146
            or meta["side"] != stream["side"]
            or sha(source) != meta["sha256"]
            or len(zlib.decompress(buf)) != meta["bytes"]
            or meta["peak_error_mm"] > 0.00434
            or info["signature"] != meta["signature"]
            or info["sha256"] != meta["pads_sha256"]
        ):
            raise ValueError((name, "different skin or motion cache"))
        stream.update(meta=meta, title=NAMES[name], payload=base64.b64encode(buf).decode("ascii"))
        if frames:
            spec = frames[0]["settings"]
            if spec["pads"][name] != info["sha256"] or spec["motion"][name] != sha(
                work / "motion" / ("28d-" + name + ".npz")
            ):
                raise ValueError((name, "different film take"))
        if sides:
            if not frames:
                raise ValueError("The side camera requires the ensemble receipts")

            def checked(folder, frame, camera):
                file, row = receipt(folder, name, frame)
                matched(row["settings"], spec, name, camera=camera)
                if row["hairs"] != frames[frame - 1]["hairs"][name]:
                    raise ValueError((name, frame, "different simulation"))
                if (
                    row["sha256"] in seen
                    or abs(row["deviation"] - stream["current"][frame - 1][0]) > 0.0007
                ):
                    raise ValueError((name, frame, "duplicate or mismatched photograph"))
                seen.add(row["sha256"])
                if frame == ACCENT[name]:
                    pairs.setdefault(name, []).append((file, row))
                return preview(file)

            images = [checked(sides, ACCENT[name] + k, "side") for k in OFFSETS]
            if top:
                stream["top"] = checked(top, ACCENT[name], "overhead")
            stream.update(side_first=ACCENT[name] + OFFSETS.start, photos=images)
        cast[name] = stream
    if len({"layers" in entry["meta"] for entry in cast.values()}) != 1:
        raise ValueError("Mixed single and multi-stage captures")
    if sheet:
        from toast_proof import compose

        sheet.parent.mkdir(exist_ok=True, parents=True)
        compose(pairs, sheet, overhead=True)
    pictures = [preview(stage / f"{i:04}.png") for i in range(1, 147)] if frames else []
    if previous and not stage:
        raise ValueError("Comparison requires the current 28d stage")
    return dict(
        cast=cast,
        stage=pictures,
        frames=146,
        fps=25,
        cuts=CUTS,
        earlier=compare_source(previous, sides, top) if previous else None,
    )


def build(
    work,
    cache,
    meshes,
    output,
    stage=None,
    sides=None,
    previous=None,
    top=None,
    sheet=None,
    report=None,
):
    model = data(work, cache, meshes, stage, sides, previous, top, sheet)
    template = Path(__file__).with_suffix(".template").read_text()
    raster = Path(__file__).with_name("grip_raster.cjs").read_text()
    if template.count("%CAPTURE%") != 1 or template.count("%RASTER%") != 1:
        raise ValueError("Viewer template needs one capture and one mesh renderer")
    template = template.replace("%RASTER%", raster)
    text = template.replace(
        "%CAPTURE%",
        json.dumps(model, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
            "<", "\\u003c"
        ),
    )
    target = output.resolve()
    target.parent.mkdir(exist_ok=True, parents=True)
    if output.suffix == ".zip":
        info = zipfile.ZipInfo("kanpai-grip.html", date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        with zipfile.ZipFile(target, "w") as package:
            package.writestr(info, text.encode("utf-8"))
        with zipfile.ZipFile(target) as package:
            if package.testzip() or package.read(info.filename).decode("utf-8") != text:
                raise ValueError("Damaged archive")
    elif output.suffix == ".html":
        target.write_text(text)
    else:
        raise ValueError("Expected .html or .zip")
    digest = sha(target)
    if report is not None:
        summary = dict(
            sha256=digest,
            bytes=target.stat().st_size,
            renderer_sha256=sha(M / "grip_raster.cjs"),
            fps=model["fps"],
            frames=model["frames"],
            side_frames=sum(len(a.get("photos", [])) for a in model["cast"].values()),
            overhead_stills=sum("top" in a for a in model["cast"].values()),
            earlier_sha256=model["earlier"]["sha256"] if previous else None,
            sheet_sha256=sha(sheet) if sheet else None,
            actors={name: a["meta"] for name, a in model["cast"].items()},
        )
        report.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(target, target.stat().st_size, digest)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("work", "cache", "meshes", "output"):
        p.add_argument(key, type=Path)
    p.add_argument("--stage", type=Path)
    p.add_argument("--hands", type=Path)
    p.add_argument(
        "--previous",
        type=Path,
        help="Optional kanpai-izakaya-review.zip for locked before/after photos",
    )
    p.add_argument("--top", type=Path, help="Optional overhead stills at each lift accent")
    p.add_argument("--sheet", type=Path, help="Write a contact sheet from both cameras")
    p.add_argument(
        "--report", type=Path, help="Write a compact manifest of the packed skin and source hashes"
    )
    args = p.parse_args()
    build(
        args.work,
        args.cache,
        args.meshes,
        args.output,
        args.stage,
        args.hands,
        args.previous,
        args.top,
        args.sheet,
        args.report,
    )

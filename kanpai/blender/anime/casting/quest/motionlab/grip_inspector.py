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
from wrist_inspector import preview


def data(work, cache, meshes, stage=None, sides=None):
    cast = {}
    frames = receipts(stage) if stage else None
    for name in ORDER:
        info, stream = tracks(work, cache, name)
        meta = json.loads((meshes / (name + ".json")).read_text())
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
            if spec["pads"][name] != info["sha256"]:
                raise ValueError((name, "different film take"))
        if sides:
            if not frames:
                raise ValueError("The side camera requires the ensemble receipts")
            images = []
            for offset in OFFSETS:
                frame = ACCENT[name] + offset
                file, row = receipt(sides, name, frame)
                matched(row["settings"], spec, name)
                if row["hairs"] != frames[frame - 1]["hairs"][name]:
                    raise ValueError((name, frame, "different simulation"))
                images.append(preview(file))
            stream.update(side_first=ACCENT[name] + OFFSETS.start, photos=images)
        cast[name] = stream
    pictures = [preview(stage / f"{i:04}.png") for i in range(1, 147)] if frames else []
    return dict(cast=cast, stage=pictures, frames=146, fps=25)


def build(work, cache, meshes, output, stage=None, sides=None):
    model = data(work, cache, meshes, stage, sides)
    template = Path(__file__).with_suffix(".template").read_text()
    if template.count("%CAPTURE%") != 1:
        raise ValueError("Viewer template needs one capture")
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
    print(target, target.stat().st_size, sha(target))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("work", "cache", "meshes", "output"):
        p.add_argument(key, type=Path)
    p.add_argument("--stage", type=Path)
    p.add_argument("--hands", type=Path)
    args = p.parse_args()
    build(args.work, args.cache, args.meshes, args.output, args.stage, args.hands)

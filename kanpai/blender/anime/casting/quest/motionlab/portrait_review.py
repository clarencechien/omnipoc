"""Bundle an offline, frame-addressable review of the six designs and performances."""

import argparse
import base64
import json
from pathlib import Path
from PIL import Image
from reaction_cut import CUTS, FPS, digest

HERE = Path(__file__).resolve().parent
CASTING = HERE.parents[1]
# Name, cast sheet position, crop centre in the native 1280-wide movie,
# source frame for cast, then soft smile, open mouth and laugh if available.
MARKS = {
    "Bob": ("短髮", 3, 806, 28, 25, 31, 38),
    "Pony": ("馬尾", 4, 390, 56, 49, 56, 63),
    "Junior": ("後輩", 1, 729, 35),
    "Senior": ("前輩", 2, 551, 36),
    "Host": ("店長", 5, 661, 40),
    "Lead": ("主角", 0, 645, 29),
}


def bundle(folder, dest, *, likeness=False):
    prefix = "kanpai-likeness-" if likeness else "kanpai-xr-"
    movie = folder / (prefix + "closeups.mp4")
    receipt = json.loads(movie.with_suffix(".json").read_bytes())
    if digest(movie) != receipt["sha256"] or receipt["fps"] != FPS:
        raise ValueError("Review requires the checked close-up film")
    files = {
        "cast": folder / (prefix + "cast.jpg"),
        "oldCast": HERE / "kanpai-xr-cast.jpg" if likeness else CASTING / "cast.jpg",
        "faces": folder / (prefix + "expressions.jpg"),
        "oldFaces": HERE / "kanpai-xr-expressions.jpg" if likeness else CASTING / "expression.jpg",
        "film": movie,
    }
    if likeness:
        files["turns"] = folder / "kanpai-likeness-turns.jpg"
    if dest.suffix != ".html" or dest.exists():
        raise ValueError("Choose a new HTML path")
    actors = []
    start = 0
    for actor, (lo, hi) in CUTS.items():
        name, index, center, *poses = MARKS[actor]
        cut = receipt["cuts"][actor]
        if (cut["source"], cut["first"], cut["last"]) != ([lo, hi], start + 1, start + hi - lo + 1):
            raise ValueError("Unexpected shot order")
        if not all(lo <= frame <= hi for frame in poses):
            raise ValueError("Wrong source frame")
        actors.append(
            dict(name=name, index=index, center=center, poses=poses, start=start, lo=lo, hi=hi)
        )
        start = cut["last"]
    page = (HERE / "portrait_review.html.in").read_text()
    if likeness:
        page = page.replace("六人表情試映", "六人修形試映").replace("六人試映", "六人修形試映")
        page = page.replace("<!-- TURN_SHEET -->", '<img id="turns" src="turns" alt="">')
        page = page.replace("影片保留", "兩位女生可用「五角度對照」比較前後版的固定微笑。影片保留")
    page = page.replace('"ACTORS"', json.dumps(actors, ensure_ascii=False))
    for name, p in files.items():
        if p.suffix == ".jpg":
            with Image.open(p) as im:
                expected = (2400, 3233) if "cast" in name.lower() else (2413, 3217)
                if name == "turns":
                    expected = (2672, 2258)
                if im.size != expected:
                    raise ValueError("Unexpected sheet size")
        media = "video/mp4" if name == "film" else "image/jpeg"
        data = base64.b64encode(p.read_bytes()).decode("ascii")
        tag = f'src="{name}"'
        if page.count(tag) != 1:
            raise ValueError(tag)
        page = page.replace(tag, f'src="data:{media};base64,{data}"')
    dest.write_text(page)
    print(dest, dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--likeness", action="store_true", help="Show the new sculpt and use XR as the baseline"
    )
    args = p.parse_args()
    bundle(args.folder, args.out, likeness=args.likeness)

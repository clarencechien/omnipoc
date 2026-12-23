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


def bundle(folder, dest, *, likeness=False, refined=False):
    if likeness and refined:
        raise ValueError("Choose one generation")
    label = "refined" if refined else "likeness" if likeness else "xr"
    prior = "likeness" if refined else "xr"
    prefix = f"kanpai-{label}-"
    previous = f"kanpai-{prior}-"
    angles = likeness or refined
    movie = folder / (prefix + "closeups.mp4")
    receipt = json.loads(movie.with_suffix(".json").read_bytes())
    if digest(movie) != receipt["sha256"] or receipt["fps"] != FPS:
        raise ValueError("Review requires the checked close-up film")
    files = {
        "cast": folder / (prefix + "cast.jpg"),
        "oldCast": HERE / (previous + "cast.jpg") if angles else CASTING / "cast.jpg",
        "faces": folder / (prefix + "expressions.jpg"),
        "oldFaces": HERE / (previous + "expressions.jpg") if angles else CASTING / "expression.jpg",
        "film": movie,
    }
    if angles:
        files["turns"] = folder / (prefix + "turns.jpg")
    if refined:
        earlier = HERE / (previous + "closeups.mp4")
        prev = json.loads(earlier.with_suffix(".json").read_bytes())
        if (
            prev["fps"] != FPS
            or digest(earlier) != prev["sha256"]
            or prev["sound"] != receipt["sound"]
        ):
            raise ValueError("Missing or unmatched previous close-ups")
        files["priorFilm"] = earlier
    if dest.suffix != ".html" or dest.exists():
        raise ValueError("Choose a new HTML path")
    actors = []
    start = 0
    for actor, (lo, hi) in CUTS.items():
        name, index, center, *poses = MARKS[actor]
        cut = receipt["cuts"][actor]
        if (cut["source"], cut["first"], cut["last"]) != ([lo, hi], start + 1, start + hi - lo + 1):
            raise ValueError("Unexpected shot order")
        if refined and any(
            prev["cuts"][actor][key] != cut[key] for key in ("first", "last", "source")
        ):
            raise ValueError("Motion comparison requires frame-matched cuts")
        if not all(lo <= frame <= hi for frame in poses):
            raise ValueError("Wrong source frame")
        actors.append(
            dict(name=name, index=index, center=center, poses=poses, start=start, lo=lo, hi=hi)
        )
        start = cut["last"]
    page = (HERE / "portrait_review.html.in").read_text()
    if angles:
        page = page.replace("六人表情試映", "六人修形試映").replace("六人試映", "六人修形試映")
        page = page.replace("<!-- TURN_SHEET -->", '<img id="turns" src="turns" alt="">')
        page = page.replace("影片保留", "兩位女生可用「五角度對照」比較前後版的固定微笑。影片保留")
    if refined:
        page = page.replace(
            "<!-- PRIOR_FILM -->",
            '<video id="previousClip" muted playsinline preload="auto" src="priorFilm" hidden></video>',
        )
        page = page.replace(
            "<!-- SWITCH_FILM -->",
            '<button id="switchFilm" aria-pressed="false">看前版動態</button>',
        )
        page = page.replace(
            "選角色或表情", "「看前版動態」會停在同一格切換居酒屋影片。選角色或表情"
        )
        page = page.replace("六人修形試映", "六人近景對照")
    page = page.replace('"ACTORS"', json.dumps(actors, ensure_ascii=False))
    for name, p in files.items():
        if p.suffix == ".jpg":
            with Image.open(p) as im:
                expected = (2400, 3233) if "cast" in name.lower() else (2413, 3217)
                if name == "turns":
                    expected = (2672, 2258)
                if im.size != expected:
                    raise ValueError("Unexpected sheet size")
        media = "video/mp4" if p.suffix == ".mp4" else "image/jpeg"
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
    group = p.add_mutually_exclusive_group()
    group.add_argument(
        "--refined",
        action="store_true",
        help="Review the side grooms and compare both performances",
    )
    group.add_argument(
        "--likeness", action="store_true", help="Show the new sculpt and use XR as the baseline"
    )
    args = p.parse_args()
    bundle(args.folder, args.out, likeness=args.likeness, refined=args.refined)

"""Build the offline two-actor lesson from checked-in stills and renders."""

from pathlib import Path
import argparse
from base64 import b64encode
import json
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from isolate import LAB, LOOKS, PEAKS, PAD, TOP, WIDTH, HEIGHT, DX, DY, measure
from cut import CUT
from curves import read, timing
from recut import locked_chapter
from edit import check_picture, sound
from spool import digest
from score import FPS, LENGTH

EXTRAS = ("hands.html", "NOTICES.md", "upstream.json")
CHAPTER = "in-context.mp4"


def data_url(path, content_type):
    return f"data:{content_type};base64," + b64encode(path.read_bytes()).decode("ascii")


def compare_sources():
    inputs = []
    for i, stem in enumerate(("original", "welcome", "side-by-side")):
        meta = read(stem + ".json")
        path = LAB / (stem + ".mp4")
        n = LENGTH["03"]
        if meta["sha256"] != digest(path) or meta["frames"] != n:
            raise ValueError(f"Missing or changed movie: {path.name}")
        check_picture(path, n)
        if meta["first_pony_frame"] != CUT or (i < 2 and meta["reference"] != (i == 0)):
            raise ValueError("Unexpected A/B order")
        if sound(path) != meta["soundtrack"]:
            raise ValueError(f"Incorrect audio: {path.name}")
        inputs.append(meta)
    before, after, both = inputs
    if (both["left"], both["right"]) != (before["sha256"], after["sha256"]):
        raise ValueError("Comparison assembled from different inputs")
    if len({v["soundtrack"] for v in inputs}) != 1:
        raise ValueError("Mixed soundtracks")
    if before["samples"] != after["samples"] or both["fps"] != FPS:
        raise ValueError("Different sample or frame rates")
    chapter = locked_chapter(
        LAB / CHAPTER, read("../kanpai-quest-3d.json")["sha256"], after["sha256"], both["soundtrack"]
    )
    if chapter["alternate"] != read("alternate.json")["sha256"]:
        raise ValueError("Unexpected feature edit")
    return path


def lesson(movie):
    panel = LAB / "isolation.png"
    measurements = measure(panel, list(PEAKS))
    if measurements != read("isolation.json"):
        raise ValueError("Changed isolation sheet")
    controls = read("controls.json")
    clips = []
    for col, (who, (tick, name)) in enumerate(PEAKS.items()):
        record = controls[who]
        if tick != record["peak"] or record["frames"] != LENGTH["03"]:
            raise ValueError(who)
        cases = {}
        for index, mode in enumerate(LOOKS):
            cases[mode] = dict(
                y=TOP + index * DY,
                peak=record["variants"][mode]["at_peak"],
                delta=measurements["actors"][who]["regions"][mode]["mean_absolute_rgb"],
            )
        clips.append(
            dict(
                id=who, name=name, tick=tick, x=PAD + col * (DX * 2 + 26),
                base=record["variants"]["base"]["at_peak"], cases=cases,
            )
        )
    data = dict(
        fps=FPS, frames=LENGTH["03"], width=WIDTH, height=HEIGHT, stride=DX, clips=clips,
        sheet=data_url(panel, "image/png"), fit=data_url(LAB / "fit.jpg", "image/jpeg"),
        video=data_url(movie, "video/mp4"), motion=timing(controls),
    )
    template = (LAB / "lesson.template").read_text(encoding="utf-8")
    if template.count("@@LESSON@@") != 1:
        raise ValueError("Template has no data slot")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("@@LESSON@@", payload).encode("utf-8")


def package(target):
    if target.suffix != ".zip" or target.exists():
        raise ValueError("Choose a new ZIP file")
    files = {"index.html": lesson(compare_sources())}
    files.update({name: (LAB / name).read_bytes() for name in EXTRAS})
    files[CHAPTER] = (LAB / CHAPTER).read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        local = Path(tmp) / "lesson.zip"
        with ZipFile(local, "x") as z:
            for name, body in files.items():
                member = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                member.external_attr = 0o100644 << 16
                z.writestr(member, body, compress_type=ZIP_DEFLATED, compresslevel=6)
        with ZipFile(local) as z:
            if {k: z.read(k) for k in z.namelist()} != files:
                raise IOError("Incomplete ZIP")
        local.replace(target)
    print(target.name, target.stat().st_size, digest(target))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    package(parser.parse_args().target)

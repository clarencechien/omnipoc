"""CPU retake, stand-alone comparisons and a synchronous six-camera recut.

Use the user-provided song preserved by the previous verified cut. Never
concatenate the six overlapping inspection windows into a story timeline.
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from cheers_portrait import INSERTS, LENGTH, ORDER, frames
from cut_motion import (
    digest,
    FPS,
    frame_hashes,
    inspect,
    lyrics_for_edit,
    note,
    run,
    sound,
    subtitle_rows,
)
from burn_lyrics import WORDS, require_fonts, typeset
from grip_edit import ensemble, half_speed
from izakaya_edit import COUNT, START, END, check_text, encode, receipts as group_receipts, conform
from cheers_fibre import validate_projection
from toast_acting import ACCENT
from toast_replay import matched, receipt

BASE = M / "kanpai-grip-mv.mp4"
MASTER = M / "kanpai-grip-mv-hq.mp4"
PREFIX = "kanpai-cheers-"


def receipts(folder):
    rows = group_receipts(folder)
    for row in rows:
        for hair in row["hairs"].values():
            if "refinement" in hair:
                validate_projection(hair["refinement"])
    return rows


def main_take(folder, out, base=BASE, hq=MASTER):
    receipts(folder)
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        ensemble(folder, work, base, hq)
        for p in sorted(work.glob("kanpai-grip-*")):
            p.replace(out / (PREFIX + p.name.removeprefix("kanpai-grip-")))


def link(src, dest):
    try:
        os.link(src, dest)
    except OSError:
        shutil.copyfile(src, dest)


def camera_check(spec, main, name, camera="portrait"):
    if camera not in ("portrait", "reverse", "macro"):
        raise ValueError(("Unknown portrait camera", camera))
    scripts = dict(main["scripts"])
    scripts["cheers_portrait.py"] = digest(M / "cheers_portrait.py")
    if camera == "macro":
        scripts["cheers_macro.py"] = digest(M / "cheers_macro.py")
    matched(spec, {**main, "scripts": scripts}, name, camera=camera)
    for source in scripts:
        if source.startswith("cheers_") and digest(M / source) != scripts[source]:
            raise ValueError(("Stale camera source", name, source))


def solo_sequence(folder, stage, work):
    seen = set()
    firsts = []
    samples = set()
    actors = {}
    for name in ORDER:
        rows = []
        firsts.append(1 + len(seen))
        for frame in frames(name):
            src, r = receipt(folder, name, frame)
            main = stage[frame - 1]
            if not rows:
                camera_check(r["settings"], main["settings"], name)
                samples.add(r["settings"]["samples"])
            if r["hairs"] != main["hairs"][name] or main["frame"] != frame:
                raise ValueError(("Hair pose changed", name, frame))
            if rows and r["settings"] != rows[0]["settings"]:
                raise ValueError(("Mixed renders", src))
            if r["sha256"] in seen:
                raise ValueError("Duplicate portrait " + str(src))
            marks = np.asarray(
                [r["projection"][k] for k in ("wrist", "eye", "mouth", "handle", "top", "base")]
            )
            if not np.isfinite(marks).all() or np.min(marks) <= 0 or np.max(marks) >= 1:
                raise ValueError(("Clipped principal mark", src, marks))
            seen.add(r["sha256"])
            link(src, work / f"{len(seen):04}.png")
            rows.append(r)
        window = frames(name)
        actors[name] = dict(
            source_first=window[0],
            source_last=window[-1],
            cut_first=firsts[-1],
            cut_last=len(seen),
            accent=ACCENT[name],
            peak_angle_deg=max(r["deviation"] for r in rows),
            hashes=[r["sha256"] for r in rows],
            stage=[stage[r["frame"] - 1]["sha256"] for r in rows],
            seconds=round(sum(r["seconds"] for r in rows), 2),
            peak_hair_um=max(r["hairs"]["peak_after_um"] for r in rows),
            refinements=sum("refinement" in r["hairs"] for r in rows),
            peak_gib=max(r["ram_gib"] for r in rows),
            camera_start=rows[0]["view"],
            camera_end=rows[-1]["view"],
        )
    if len(samples) != 1 or len(seen) != LENGTH * len(ORDER):
        raise ValueError("Incomplete camera sequence")
    return actors, firsts, samples.pop()


def portraits(folder, main, out, base=BASE):
    """Six inspection windows with a continuous excerpt of the supplied song."""
    stage = receipts(main)
    dest = out / (PREFIX + "portraits.mp4")
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        actors, firsts, samples = solo_sequence(folder, stage, work)
        count = LENGTH * len(ORDER)
        picture = encode(work, work, False, count=count, firsts=firsts)
        audio = (
            f"atrim=start={(END-count)/FPS:.4f}:end={END/FPS:.4f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.025,afade=t=out:st={count/FPS-.16:.4f}:d=0.160"
        )
        clip = work / "inspection.mp4"
        run(
            [
                "-i",
                str(picture),
                "-i",
                str(base),
                "-map",
                "0:v",
                "-map",
                "1:a:0",
                "-af",
                audio,
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "224k",
                "-map_chapters",
                "-1",
                "-map_metadata",
                "-1",
                "-video_track_timescale",
                "12800",
                "-movflags",
                "+faststart",
                str(clip),
            ]
        )
        inspect(clip, 1280, 720, count)
        if frame_hashes(clip) != frame_hashes(picture):
            raise ValueError("Portrait edit differs from source frames")
        clip.replace(dest)
        note(
            dest,
            shot="28d",
            device="CPU",
            renderer="CYCLES",
            samples=samples,
            shutter=stage[0]["settings"]["shutter"],
            dimensions=[1280, 720],
            frames=count,
            fps=FPS,
            sequence=actors,
            numbering="Inclusive video frames, starting at 1.",
            music="Inspection windows overlap in time. The joined review uses a continuous excerpt of the supplied song.",
            music_range=[END - count, END],
            soundtrack=sound(dest),
            camera_sha256=digest(M / "cheers_portrait.py"),
        )
    half_speed(dest, out / (PREFIX + "portraits-half.mp4"), count=count)


def choices():
    timeline = {i: None for i in range(1, COUNT + 1)}
    if set(ORDER) != {n for n, _, _ in INSERTS} or len(INSERTS) != len(ORDER):
        raise ValueError("Missing or repeated actor")
    for name, start, end in INSERTS:
        if start > end or start not in frames(name) or end not in frames(name):
            raise ValueError(("Unphotographed action", name))
        for f in range(start, end + 1):
            if timeline[f] is not None:
                raise ValueError("Overlapping cut")
            timeline[f] = name
    return timeline


def synced(folder, main, out):
    """Return to the exact song tick of the ensemble after every close-up."""
    stage = receipts(main)
    reviewed = out / (PREFIX + "portraits.mp4")
    summary = json.loads(reviewed.with_suffix(".json").read_bytes())
    source = out / (PREFIX + "720p.mp4")
    old = json.loads(source.with_suffix(".json").read_bytes())
    if digest(reviewed) != summary["sha256"] or digest(source) != old["sha256"]:
        raise ValueError("Review or soundtrack changed")
    timeline = choices()
    dest = out / (PREFIX + "closecut.mp4")
    with TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        firsts = []
        for i, name in timeline.items():
            if i == 1 or timeline[i - 1] != name:
                firsts.append(i)
            if name:
                src, r = receipt(folder, name, i)
                actor = summary["sequence"][name]
                k = i - actor["source_first"]
                if actor["stage"][k] != stage[i - 1]["sha256"] or r["sha256"] != actor["hashes"][k]:
                    raise ValueError(("Source tick differs", name, i))
            else:
                src = main / f"{i:04}.png"
            link(src, work / f"{i:04}.png")
        picture = encode(work, work, False, firsts=firsts)
        lyrics = lyrics_for_edit(["28d"], subtitle_rows(WORDS))
        require_fonts(lyrics)
        ass, windows = typeset(lyrics)
        if windows != [(0, 145)]:
            raise ValueError(("Unexpected subtitle range", windows))
        (work / "lyrics.ass").write_text(ass, encoding="utf-8")
        captioned = encode(work, work, True, firsts=firsts)
        checks = check_text(picture, captioned, work, windows)
        insert = out / (PREFIX + "closecut-lyrics.mp4")
        outputs = [
            (picture, dest, {"lyrics": False}),
            (
                captioned,
                insert,
                {"lyrics": ["ja", "zh-Hant"], "windows": windows, "pixel_checks": checks},
            ),
        ]
        for video, path, details in outputs:
            mux_closeup(video, path, details, source, work, old, summary)


def mux_closeup(picture, dest, metadata, source, work, old, summary):
    clip = work / dest.name
    run(
        [
            "-i",
            str(picture),
            "-i",
            str(source),
            "-map",
            "0:v",
            "-map",
            "1:a:0",
            "-c",
            "copy",
            "-map_chapters",
            "-1",
            "-map_metadata",
            "-1",
            "-video_track_timescale",
            "12800",
            "-movflags",
            "+faststart",
            str(clip),
        ]
    )
    inspect(clip, 1280, 720, COUNT)
    if sound(clip) != sound(source) or frame_hashes(clip) != frame_hashes(picture):
        raise ValueError("Close-cut picture or music changed")
    clip.replace(dest)
    note(
        dest,
        frames=COUNT,
        fps=FPS,
        dimensions=[1280, 720],
        inserts=INSERTS,
        shot="28d",
        numbering="Inclusive video frames, starting at 1. All other frames use the ensemble.",
        source=old["sha256"],
        portraits=summary["sha256"],
        soundtrack=sound(dest),
        source_frames=[START, END],
        **metadata,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--portraits", type=Path)
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--hq", type=Path, default=MASTER)
    parser.add_argument("--small-only", action="store_true")
    parser.add_argument(
        "--closecut-movie",
        action="store_true",
        help="Also deliver the 36-shot movie with the six portrait inserts",
    )
    opt = parser.parse_args()
    if opt.closecut_movie and not opt.portraits:
        parser.error("--closecut-movie needs --portraits")
    stage, out = opt.stage.resolve(), opt.out.resolve()
    if opt.portraits:
        folder = opt.portraits.resolve()
        portraits(folder, stage, out, opt.base.resolve())
        synced(folder, stage, out)
        if opt.closecut_movie:
            conform(
                opt.base.resolve(),
                out / (PREFIX + "closecut-lyrics.mp4"),
                out / (PREFIX + "mv-closecut.mp4"),
            )
    else:
        main_take(stage, out, opt.base.resolve(), None if opt.small_only else opt.hq.resolve())

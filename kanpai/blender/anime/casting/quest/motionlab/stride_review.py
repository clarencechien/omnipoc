"""Show the two walks at one third speed with a synchronized second angle.

Upper panels come from the actual old and new bilingual masters. The lower
panels are new, orthographic Cycles passes of the matching armatures. No
interpolated poses and no audio in this comparison.
"""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from cut_motion import BOUNDS, COLOUR, HERE, copy_range, digest, frame_hashes, inspect, note, run
from burn_lyrics import HEADER, ass_time, require_fonts
from stride_edit import BASE, verify_master
from stride_take import LANDINGS, RELEASE
from stride_stage import POSE, read
from stride_departure import COUNT, SIGNATURE, fingerprint

RIVER = 64
REPEAT = 3
TOTAL = (RIVER + COUNT) * REPEAT
INK, WHITE, SILVER = "15282c", "fffdf5", "c2d6d4"
BLUE, ORANGE, MINT, CORAL = "60cbdc", "ffae73", "78e1bb", "ff9784"


def contacts():
    before, after = [read(HERE / f"stride-shoes-{name}.json") for name in ("before", "after")]
    if (
        before["frames"] != COUNT
        or after["frames"] != COUNT
        or before["checks"] != after["checks"]
        or after["intersecting_frames"]
        or before["intersecting_frames"] != [r["frame"] for r in before["hits"]]
    ):
        raise ValueError("Check the two shoe reports")
    return before, after


def validate_angles(side, overhead):
    left, right = contacts()
    rows = []
    for video, shot, length in ((side, "23", RIVER), (overhead, "30a", COUNT)):
        info = read(video.with_suffix(".json"))
        inspect(video, 1280, 360, length, audio=False)
        if (
            info["shot"] != shot
            or info["frames"] != length
            or info["fps"] != 25
            or info["camera"] != "orthographic"
            or info["renderer"] != "CYCLES"
            or info["device"] != "CPU"
            or info["sha256"] != digest(video)
            or info["samples"] < 8
            or info["dimensions"] != [1280, 360]
            or len(set(frame_hashes(video))) != length
        ):
            raise ValueError(f"Review second camera in {video}")
        rows.append(info)
    a, b = rows
    if a.get("ankle_fit") != digest(HERE / "stride_cuff.py"):
        raise ValueError("Review the side angle against the re-fitted cuff")
    for name, pose, expected in (("before", RELEASE, []), ("after", POSE, LANDINGS)):
        lane = a["pose"][name]
        heights = lane["gap_mm"]
        shared = [i + 1 for i, h in enumerate(heights) if max(h) < 3]
        if (
            lane["pose"] != pose
            or shared != lane["double"]
            or shared != expected
            or len(heights) != RIVER
            or min(map(min, heights)) < 0
            or max(map(min, heights)) >= 3
            or lane["cloth"]["layers"] != 2
        ):
            raise ValueError(f"Wrong support or camera in {name}")
    if b["pose"] != {"before": left["poses"], "after": right["poses"]}:
        raise ValueError("Incorrect pair in overhead view")
    return a, b


def captions(angle):
    """Label actual sole distances. A gap under 3 mm is a geometric support marker."""
    before, after = contacts()
    lines = [HEADER]
    glyphs = set()

    def label(start, end, x, y, text, size=28, colour=WHITE, anchor=4):
        rgb = colour[4:] + colour[2:4] + colour[:2]
        tags = rf"{{\an{anchor}\pos({x},{y})\fs{size}\bord0\shad0\1c&H{rgb}&}}"
        glyphs.update(text)
        lines.append(f"Dialogue: 0,{ass_time(start*4)},{ass_time(end*4)},TC,,0,0,0,,{tags}{text}\n")

    n = RIVER + COUNT
    label(0, n, 26, 382, "原版", 31, WHITE)
    label(0, n, 666, 382, "新版", 31, MINT)
    for offset in (0, 640):
        label(0, RIVER, offset + 116, 382, "23   河堤提包", 27, SILVER)
        label(RIVER, n, offset + 116, 382, "30a   雪夜離店", 27, SILVER)
        label(0, n, offset + 392, 382, "1/3 速", 24, SILVER)
        label(RIVER, n, offset + 24, 702, "馬尾女生", 25, ORANGE)
        label(RIVER, n, offset + 146, 702, "男主角", 25, BLUE)
        label(RIVER, n, offset + 255, 702, "俯視", 24, SILVER)
    for j in range(n):
        river = j < RIVER
        f = j + 1 if river else j + 1 - RIVER
        for name, offset, report in (("before", 0, before), ("after", 640, after)):
            label(
                j,
                j + 1,
                offset + 615,
                382,
                f"{f:02} / {RIVER if river else COUNT:02} 格",
                25,
                WHITE,
                6,
            )
            if river:
                l, r = angle["pose"][name]["gap_mm"][j]
                both = max(l, r) < 3
                state = "雙腳著地" if both else "左腳著地" if l < 3 else "右腳著地"
                label(j, j + 1, offset + 24, 702, state, 25, MINT if both else WHITE)
                label(j, j + 1, offset + 177, 702, "鞋底距地", 23, SILVER)
                label(j, j + 1, offset + 316, 702, f"左 {l:.1f}", 24, WHITE)
                label(j, j + 1, offset + 469, 702, f"右 {r:.1f} mm", 24, WHITE)
            else:
                collision = f in report["intersecting_frames"]
                label(
                    j,
                    j + 1,
                    offset + 613,
                    702,
                    "鞋子相交" if collision else "鞋子分開",
                    25,
                    CORAL if collision else MINT,
                    6,
                )
    require_fonts([("", "", "".join(sorted(glyphs)))])
    return "".join(lines)


def layout():
    paths = []
    for part, length in enumerate((RIVER, COUNT)):
        for col in range(2):
            paths.append(
                f"[{3*part+col}:v]trim=end_frame={length},setpts=PTS-STARTPTS,"
                f"scale=640:360:flags=lanczos,setsar=1[p{part}{col}]"
            )
        paths.extend(
            [
                f"[p{part}0][p{part}1]hstack=inputs=2:shortest=1[main{part}]",
                f"[{3*part+2}:v]trim=end_frame={length},setpts=PTS-STARTPTS,setsar=1[qa{part}]",
                f"[main{part}][qa{part}]vstack=inputs=2:shortest=1[s{part}]",
            ]
        )
    paths.append(
        "[s0][s1]concat=n=2:v=1:a=0,settb=1/25,setpts=N,"
        f"drawbox=x=0:y=360:w=iw:h=44:color=0x{INK}:t=fill,"
        f"drawbox=x=0:y=684:w=iw:h=36:color=0x{INK}:t=fill,"
        f"drawbox=x=638:y=0:w=4:h=ih:color=0x{INK}:t=fill,"
        "drawbox=x=18:y=372:w=3:h=20:color=0xffffff:t=fill,"
        f"drawbox=x=658:y=372:w=3:h=20:color=0x{MINT}:t=fill,"
        "ass=marks.ass,"
        f"setpts=N*{REPEAT},fps=fps=25:round=up,tpad=stop_mode=clone:stop={REPEAT},"
        f"trim=end_frame={TOTAL},setpts=N/(25*TB),format=yuv420p[result]"
    )
    return ";".join(paths)


def inspect_review(result):
    """A movie may list 408 packets while MP4 discards its padded last frame."""
    inspect(result, 1280, 720, TOTAL, audio=False)
    report = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=time_base,duration_ts:frame=pts",
                "-of",
                "json",
                str(result),
            ]
        )
    )
    (stream,) = report["streams"]
    # The review track uses 12,800 ticks per second, 512 ticks per picture.
    if (
        stream["time_base"] != "1/12800"
        or stream["duration_ts"] != 512 * TOTAL
        or [frame["pts"] for frame in report["frames"]] != list(range(0, 512 * TOTAL, 512))
    ):
        raise ValueError("Missing, mistimed or discarded frame in the slow comparison")


def encode(wd, inputs, result, labels):
    (wd / "marks.ass").write_text(labels, encoding="utf-8")
    sources = []
    for src in inputs:
        sources += ["-threads", "1", "-i", str(src.resolve())]
    run(
        sources
        + [
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            layout(),
            "-map",
            "[result]",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-an",
            # Give the final cloned frame a full duration when writing the MP4 edit list.
            "-r:v",
            "25",
            "-fps_mode",
            "cfr",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "13",
            "-preset",
            "medium",
            *COLOUR,
            "-movflags",
            "+faststart",
            "-video_track_timescale",
            "12800",
            str(result.resolve()),
        ],
        cwd=wd,
    )
    inspect_review(result)


def review(out, side, overhead, base=BASE):
    out = out.resolve()
    master = out / "kanpai-stride-mv.mp4"
    old = verify_master(base)
    meta = read(master.with_suffix(".json"))
    if (
        meta["sha256"] != digest(master)
        or meta["soundtrack"] != old["soundtrack"]
        or set(meta["replaced"]) != {"23", "30a"}
    ):
        raise ValueError("Supply the conformed master")
    fit = read(out / "stride-23.json")["production"]["sock_fit"]
    if fit["test"]["algorithm"] != digest(HERE / "stride_cuff.py"):
        raise ValueError("Different sock fit in shot 23")
    group = read(out / "stride-30a.json")["production"]["checks"]["group"]["actors"]
    if fingerprint({n: d["pose"] for n, d in group.items()}) != SIGNATURE:
        raise ValueError("Unknown cast")
    angles = validate_angles(side, overhead)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        wd = Path(tmp)
        inputs = []
        for shot, camera in (("23", side), ("30a", overhead)):
            start, end = BOUNDS[shot]
            for label, film in (("before", base), ("after", master)):
                segment = wd / f"{shot}-{label}.mp4"
                copy_range(film, start, end - start, segment)
                inspect(segment, 1280, 720, end - start, audio=False)
                inputs.append(segment)
            inputs.append(camera)
        target = wd / "kanpai-stride-compare.mp4"
        encode(wd, inputs, target, captions(angles[0]))
        note(
            target,
            dimensions=[1280, 720],
            fps=25,
            frames=TOTAL,
            audio=False,
            hold=REPEAT,
            source_frames={"23": RIVER, "30a": COUNT},
            before=old["sha256"],
            after=meta["sha256"],
            support_threshold_mm=3,
            shoe_contact_frames_before=contacts()[0]["intersecting_frames"],
            angles=angles,
        )
        for item in (target.with_suffix(".json"), target):
            item.replace(out / item.name)
    print("COMPARE", TOTAL, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("out", "side", "overhead"):
        p.add_argument(name, type=Path)
    review(**vars(p.parse_args()))

"""Cut 28d into the bilingual performance master without recompressing its other shots.

No frame interpolation. Both the 5.84 second review and the film are 25 fps.
The film takes its entire AAC stream and the original 36 chapters from base.
"""

import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from cut_motion import (
    BOUNDS,
    COLOUR,
    FPS,
    HERE,
    TOTAL,
    chapter_list,
    check_picture,
    copy_range,
    digest,
    excerpt,
    frame_hashes,
    inspect,
    lyrics_for_edit,
    note,
    run,
    sound,
    subtitle_rows,
    video_check,
)
from burn_lyrics import WORDS, check_lines, read_samples, require_fonts, samples, typeset
from edit import probe
from izakaya_lens import ALL, CUTS, mark
from izakaya_refine import verify as verify_hair

START, END = BOUNDS["28d"]
COUNT = END - START
BASE = HERE / "kanpai-performance-mv.mp4"
STILL_HEADER = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000500000002d0")


def receipts(folder):
    """Fail closed on missing, stale, wrong-size, duplicated or mixed renders."""
    spec = json.loads((folder / "production.json").read_bytes())["settings"]
    for field, actual in dict(
        shot="28d", fps=25, device="CPU", engine="CYCLES", width=1280, height=720
    ).items():
        if spec[field] != actual:
            raise ValueError((field, spec[field]))
    if set(spec["motion"]) != set(ALL) or spec["passes"] < 1 or spec["samples"] < 1:
        raise ValueError("Missing actors or solver settings")
    frames = []
    used = set()
    for i in range(1, COUNT + 1):
        img = folder / f"{i:04}.png"
        record = json.loads(img.with_suffix(".json").read_bytes())
        with img.open("rb") as stream:
            if stream.read(len(STILL_HEADER)) != STILL_HEADER:
                raise ValueError(f"Not a native 1280 x 720 PNG: {img}")
        if record["settings"] != spec or record["view"] != mark(i)[0] or record["frame"] != i:
            raise ValueError(f"Mixed production or wrong camera: {img}")
        if digest(img) != record["sha256"] or record["sha256"] in used:
            raise ValueError(f"Changed or duplicate image: {img}")
        used.add(record["sha256"])
        hair = record["hairs"]
        if set(hair) != set(ALL) or any(
            x["frame"] != i or not x["audit_pairs"] for x in hair.values()
        ):
            raise ValueError(f"Missing fibre report: {img}")
        for record_hair in hair.values():
            verify_hair(record_hair, spec["passes"])
        frames.append(record)
    return frames


def encode(folder, work, lyrics, *, count=COUNT, firsts=None):
    output = work / ("title.mp4" if lyrics else "picture.mp4")
    vf = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1"
    if lyrics:
        vf += ",ass=lyrics.ass"
    if firsts is None:
        firsts = [i for _, i, _, _ in CUTS]
    cuts = ",".join(f"{(i-1)/FPS:.4f}" for i in firsts)
    run(
        [
            "-framerate",
            str(FPS),
            "-start_number",
            "1",
            "-i",
            str(folder / "%04d.png"),
            "-frames:v",
            str(count),
            "-an",
            "-filter_threads",
            "1",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "14",
            "-threads",
            "3",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "48",
            "-force_key_frames",
            cuts,
            "-profile:v",
            "high",
            "-level:v",
            "3.1",
            "-maxrate",
            "11500k",
            "-bufsize",
            "9000k",
            *COLOUR,
            "-video_track_timescale",
            "12800",
            "-movflags",
            "+faststart",
            str(output),
        ],
        cwd=work,
    )
    report = video_check(output, count)
    if min(report["mean_changes"]) <= 0.0 or len(set(frame_hashes(output))) != count:
        raise ValueError("A decoded frame was repeated")
    return output


def check_text(clean, title, work, windows, *, count=COUNT, clear_left=60):
    # Compare all decoded lyric bands with libass output. Verify the
    # Japanese and Traditional Chinese separately, including the pause.
    frames = list(range(count))
    original = read_samples(clean, frames, work, True)
    burned = read_samples(title, frames, work, False)
    indices, _ = samples(windows, length=count)
    checks = check_lines(original[indices], burned[indices], windows, length=count)
    mask = np.zeros(count, bool)
    for lo, hi in windows:
        mask[lo:hi] = True
    peak = [0.0, 0.0]
    for show, pair, screen in zip(mask, original, burned, strict=True):
        base, goal = np.split(pair.astype(np.int16), 2, axis=1)
        if not show:
            if not np.array_equal(goal, base) or np.mean(np.abs(screen - base)) > 10:
                raise ValueError("The lyric survived beyond its cue")
            continue
        for j, region in enumerate((slice(0, 61), slice(61, None))):
            contrast = np.abs(goal[region] - base[region])
            painted = contrast >= 55
            if painted[:, :clear_left].any() or painted[:, -60:].any():
                raise ValueError("Lyric violates picture safe area")
            if painted.sum() < 350:
                raise ValueError("Insufficient caption coverage")
            delta = np.abs(screen[region] - goal[region])
            peak[j] = max(peak[j], float(delta[painted].mean() / contrast[painted].mean()))
    if max(peak) > 0.25:
        raise ValueError("Insufficient lyric contrast")
    checks.update(
        all_frames=count,
        captioned_frames=int(mask.sum()),
        max_error_by_line=np.round(peak, 5).tolist(),
    )
    return checks


def conform(base, insert, dest):
    conform_shots(base, {"28d": insert}, dest)


def conform_shots(base, inserts, dest):
    """Only replace complete chapters. Check every decoded frame, including all joins."""
    if not inserts:
        raise ValueError("No chapters supplied")
    ordered = sorted(inserts, key=lambda k: BOUNDS[k][0])
    meta = json.loads(base.with_suffix(".json").read_bytes())
    if (
        digest(base) != meta["sha256"]
        or meta["mode"] != "burned-in"
        or meta["languages"] != ["ja", "zh-Hant"]
    ):
        raise ValueError("Expected a checked JP + TC performance movie")
    keys = check_picture(base, TOTAL)
    chapters = chapter_list(base)
    if len(chapters) != 36:
        raise ValueError("Missing chapters")
    if sound(base) != meta["soundtrack"] or digest(WORDS) != meta["lyrics_sha256"]:
        raise ValueError("Different song or lyrics")
    expected = frame_hashes(base)
    cursor = 0
    pieces = []
    for shot in ordered:
        start, end = BOUNDS[shot]
        if (
            start < cursor
            or not {start, end} <= set(keys)
            or not any(
                k.startswith(shot + " ") and (lo, hi) == (start, end) for k, lo, hi in chapters
            )
        ):
            raise ValueError(f"{shot} must coincide with a chapter and two seek points")
        edited = frame_hashes(inserts[shot])
        if len(edited) != end - start:
            raise ValueError(f"Invalid replacement duration for {shot}")
        if start > cursor:
            pieces.append((base, cursor, start - cursor))
        pieces.append((inserts[shot], 0, end - start))
        expected[start:end] = edited
        cursor = end
    if cursor < TOTAL:
        pieces.append((base, cursor, TOTAL - cursor))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as raw:
        temp = Path(raw)
        files = []
        for i, (source, offset, frames) in enumerate(pieces):
            path = temp / f"piece-{i}.mp4"
            copy_range(source, offset, frames, path)
            files.append(f"file {path.name}\nduration {frames/FPS:.4f}\n")
        (temp / "cut.txt").write_text("".join(files))
        target = temp / "result.mp4"
        run(
            [
                "-f",
                "concat",
                "-i",
                "cut.txt",
                "-i",
                str(base),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-map_metadata",
                "1",
                "-map_chapters",
                "1",
                "-c",
                "copy",
                "-video_track_timescale",
                "12800",
                "-movflags",
                "+faststart",
                str(target),
            ],
            cwd=temp,
        )
        seek = check_picture(target, TOTAL)
        if chapter_list(target) != chapters or not all(i in seek for _, i, _ in chapters):
            raise ValueError("Changed chapters or seek points")
        if sound(target) != meta["soundtrack"] or any(
            s["codec_type"] == "subtitle" for s in probe(target)
        ):
            raise ValueError("Changed audio or added a duplicate subtitle stream")
        if expected != frame_hashes(target):
            raise ValueError("Decoded frame mismatch in the film")
        target.replace(dest)
    note(
        dest,
        **{
            k: meta[k]
            for k in (
                "frames",
                "fps",
                "chapters",
                "cues",
                "mode",
                "languages",
                "lyric_frames",
                "lyrics_sha256",
                "subtitle_streams",
                "soundtrack",
            )
        },
        source_sha256=meta["sha256"],
        **(
            {"insert_sha256": digest(inserts[ordered[0]])}
            if len(ordered) == 1
            else {"inserts_sha256": {k: digest(inserts[k]) for k in ordered}}
        ),
        replaced={k: list(BOUNDS[k]) for k in ordered},
        unmodified_frames=TOTAL - sum(BOUNDS[k][1] - BOUNDS[k][0] for k in ordered),
        checks=["all decoded frames", "chapter titles and timing", "AAC stream"],
    )


def edit(folder, out, base):
    report = receipts(folder)
    opt = report[0]["settings"]
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as raw:
        wd = Path(raw)
        lyrics = lyrics_for_edit(["28d"], subtitle_rows(WORDS))
        require_fonts(lyrics)
        ass, windows = typeset(lyrics)
        if windows != [(0, 145)]:
            raise ValueError("Unexpected 28d lyric range")
        (wd / "lyrics.ass").write_text(ass, encoding="utf-8")
        picture = encode(folder, wd, False)
        captioned = encode(folder, wd, True)
        checks = check_text(picture, captioned, wd, windows)
        clean = wd / "kanpai-izakaya-720p.mp4"
        title = wd / "kanpai-izakaya-lyrics.mp4"
        excerpt(base, {"28d": picture}, clean)
        # Reuse the very same AAC packets for the two standalone cuts.
        run(
            [
                "-i",
                str(captioned),
                "-i",
                str(clean),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c",
                "copy",
                "-map_chapters",
                "-1",
                "-video_track_timescale",
                "12800",
                "-movflags",
                "+faststart",
                str(title),
            ]
        )
        inspect(title, 1280, 720, COUNT)
        if sound(title) != sound(clean) or frame_hashes(title) != frame_hashes(captioned):
            raise ValueError("Review audio or picture mismatch")
        info = dict(
            shot="28d",
            frames=COUNT,
            source_frames=[START, END],
            fps=FPS,
            dimensions=[1280, 720],
            renderer=opt["engine"],
            device=opt["device"],
            samples=opt["samples"],
            shutter=opt["shutter"],
            audio="excerpt, 25 ms fade in and 160 ms fade out",
            soundtrack=sound(title),
        )
        note(clean, **info, lyrics=False)
        note(title, **info, lyrics=["ja", "zh-Hant"], windows=windows, pixel_checks=checks)
        film = wd / "kanpai-izakaya-mv.mp4"
        conform(base, title, film)
        for result in (clean, title, film):
            for file in (result, result.with_suffix(".json")):
                file.replace(out / file.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "input", type=Path, help="render folder or a checked, captioned clip with --splice"
    )
    p.add_argument("output", type=Path, help="folder or output MP4 with --splice")
    p.add_argument("--base", type=Path, default=BASE)
    p.add_argument(
        "--splice", action="store_true", help="Cut the finished clip into another checked master"
    )
    args = p.parse_args()
    src, dst, base = (x.resolve() for x in (args.input, args.output, args.base))
    if args.splice:
        if src in (base, dst) or dst == base or dst.suffix != ".mp4":
            p.error("Specify three distinct video files")
        proof = json.loads(src.with_suffix(".json").read_bytes())
        if digest(src) != proof["sha256"] or proof.get("lyrics") != ["ja", "zh-Hant"]:
            p.error("Expected a checked captioned take")
        conform(base, src, dst)
    else:
        edit(src, dst, base)

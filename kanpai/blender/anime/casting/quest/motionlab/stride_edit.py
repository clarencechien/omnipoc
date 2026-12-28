"""Conform shots 23 and 30a onto the full bilingual cut which already contains 28d."""

import argparse
import hashlib
import json
from pathlib import Path
import statistics
import tempfile

from cut_motion import (
    BOUNDS,
    FPS,
    HERE,
    TOTAL,
    digest,
    excerpt,
    frame_hashes,
    inspect,
    lyrics_for_edit,
    note,
    run,
    sound,
    subtitle_rows,
)
from burn_lyrics import WORDS, require_fonts, typeset
from izakaya_edit import check_text, conform_shots, encode
from stride_stage import COUNT, fingerprint, read, receipts
import stride_departure

BASE = HERE / "kanpai-cheers-mv-exchange.mp4"
MASTER_SHA = "a7597f2e4a59fac7535a6cf131f87b31e937a74d26e5c223e3a2fee1bf7771c2"
START, END = BOUNDS["23"]
CENTER = 944
WINDOWS = [(5, 54), (60, 105)]


def captions():
    lyrics = lyrics_for_edit(["23"], subtitle_rows(WORDS))
    ass, windows = typeset(lyrics)
    if windows != WINDOWS or ass.count(r"\pos(640,") != 4:
        raise ValueError("Check both shot 23 lyric pairs and the gap between them")
    return ass.replace(r"\pos(640,", rf"\pos({CENTER},"), lyrics


def verify_master(base):
    meta = read(base.with_suffix(".json"))
    if (
        meta["sha256"] != MASTER_SHA
        or digest(base) != MASTER_SHA
        or meta["replaced"].get("28d") != list(BOUNDS["28d"])
        or meta["frames"] != TOTAL
        or meta["cues"] != 57
    ):
        raise ValueError("Use the checked 28d exchange edition as the master")
    return meta


def summary(production, rows):
    hairs = (
        [r["hair"] for r in rows]
        if production["settings"]["shot"] == "23"
        else [contact for row in rows for contact in row["hair"].values()]
    )
    times = [r["seconds"] for r in rows]
    return dict(
        production=production,
        settings_sha256=fingerprint(production["settings"]),
        hair=dict(
            actor_frames=len(hairs),
            audit_pairs=sum(x["audit_pairs"] for x in hairs),
            after=sum(x["after"] for x in hairs),
            peak_after_um=max(x["peak_after_um"] for x in hairs),
        ),
        timing=dict(
            total_frame_seconds=round(sum(times), 3),
            median_frame_seconds=round(statistics.median(times), 3),
        ),
        native_frames=[dict(frame=r["frame"], sha256=r["sha256"]) for r in rows],
    )


def river(folder, out, exposure, base=BASE):
    folder, out, base = (p.resolve() for p in (folder, out, base))
    meta = verify_master(base)
    if "sock_fit" in read(folder / "production.json"):
        from stride_fit import receipts as fitted_receipts

        production, rows = fitted_receipts(folder)
    else:
        production, rows = receipts(folder)
    spec = production["settings"]
    sample = read(exposure)
    sh = sample["actors"]["Lead"]
    if (
        sample["shot"] != "23"
        or sample["shutter_deg"] != spec["shutter"]
        or sh["pose"] != production["checks"]["motion"]["pose"]
        or sh["penetration_samples"]
        or sh["flight_samples"]
        or sh["samples"] != 3 * COUNT
        or sample["projected_sole_and_heel_separation"]["same_actor"]["unseparated"]
    ):
        raise ValueError("Shutter validation is missing or inconsistent")
    ass, lyrics = captions()
    require_fonts(lyrics)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as raw:
        wd = Path(raw)
        (wd / "lyrics.ass").write_text(ass, encoding="utf-8")
        picture = encode(folder, wd, False, count=COUNT, firsts=[1])
        captioned = encode(folder, wd, True, count=COUNT, firsts=[1])
        pixels = check_text(picture, captioned, wd, WINDOWS, count=COUNT, clear_left=675)
        clean = wd / "kanpai-stride-river.mp4"
        title = wd / "kanpai-stride-river-lyrics.mp4"
        excerpt(base, {"23": picture}, clean)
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
            raise ValueError("Review sound or image mismatch")
        info = dict(
            shot="23",
            frames=COUNT,
            source_frames=[START, END],
            fps=FPS,
            dimensions=[1280, 720],
            renderer=spec["engine"],
            device=spec["device"],
            samples=spec["samples"],
            shutter=spec["shutter"],
            audio="excerpt, 25 ms fade in and 160 ms fade out",
            soundtrack=sound(title),
            source_sha256=meta["sha256"],
            settings_sha256=fingerprint(spec),
        )
        note(clean, **info, lyrics=False)
        note(
            title,
            **info,
            lyrics=["ja", "zh-Hant"],
            windows=WINDOWS,
            pixel_checks=pixels,
            lyric_x=CENTER,
            ass_sha256=hashlib.sha256(ass.encode()).hexdigest(),
        )
        print("REVIEW", COUNT, pixels, flush=True)
        report = summary(production, rows)
        report["exposure"] = sample
        if "sock_fit" in production:
            first = production["sock_fit"]["visibility"]["first_reused"]
            report["retake"] = dict(refilmed=first - 1, retained=COUNT + 1 - first)
        report["edit"] = dict(
            source=meta["sha256"], insert_sha256=digest(title), windows=WINDOWS, pixel_checks=pixels
        )
        deliver(out, wd / "stride-23.json", report, clean, title)


def deliver(out, proof, report, *clips):
    proof.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for item in clips:
        for path in (item, item.with_suffix(".json")):
            path.replace(out / path.name)
    proof.replace(out / proof.name)


def departure(folder, out, base=BASE):
    folder, out, base = (p.resolve() for p in (folder, out, base))
    meta = verify_master(base)
    production, rows = stride_departure.receipts(folder)
    spec = production["settings"]
    if lyrics_for_edit(["30a"], subtitle_rows(WORDS)):
        raise ValueError("The departure must fall within the instrumental ending")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as raw:
        wd = Path(raw)
        picture = encode(folder, wd, False, count=len(rows), firsts=[1])
        door = wd / "kanpai-stride-departure.mp4"
        excerpt(base, {"30a": picture}, door)
        note(
            door,
            shot="30a",
            frames=len(rows),
            source_frames=BOUNDS["30a"],
            fps=FPS,
            dimensions=[1280, 720],
            renderer=spec["engine"],
            device=spec["device"],
            samples=spec["samples"],
            shutter=spec["shutter"],
            lyrics=False,
            audio="excerpt, 25 ms fade in and 160 ms fade out",
            soundtrack=sound(door),
            source_sha256=meta["sha256"],
            settings_sha256=fingerprint(spec),
        )
        report = summary(production, rows)
        report["edit"] = dict(source=meta["sha256"], insert_sha256=digest(door), windows=[])
        deliver(out, wd / "stride-30a.json", report, door)


def film(out, base=BASE):
    out, base = out.resolve(), base.resolve()
    meta = verify_master(base)
    inserts = {
        "23": out / "kanpai-stride-river-lyrics.mp4",
        "30a": out / "kanpai-stride-departure.mp4",
    }
    for shot, src in inserts.items():
        part = read(src.with_suffix(".json"))
        record = read(out / f"stride-{shot}.json")
        if (
            part["source_sha256"] != meta["sha256"]
            or part["shot"] != shot
            or part["sha256"] != digest(src)
            or record["edit"]["insert_sha256"] != part["sha256"]
            or record["settings_sha256"] != part["settings_sha256"]
            or part["source_frames"] != list(BOUNDS[shot])
            or part["lyrics"] != (["ja", "zh-Hant"] if shot == "23" else False)
        ):
            raise ValueError(f"Unverified insert for {shot}")
    movie = out / "kanpai-stride-mv.mp4"
    conform_shots(base, inserts, movie)
    report = read(movie.with_suffix(".json"))
    if report["unmodified_frames"] != TOTAL - COUNT - stride_departure.COUNT:
        raise ValueError("Outside frame count changed")
    print("MASTER", movie.name, report["sha256"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    ops = p.add_subparsers(required=True)
    for name, func in (("river", river), ("departure", departure), ("film", film)):
        cmd = ops.add_parser(name)
        cmd.set_defaults(run=func)
        if name != "film":
            cmd.add_argument("folder", type=Path)
        cmd.add_argument("out", type=Path)
        if name == "river":
            cmd.add_argument("exposure", type=Path)
        cmd.add_argument("--base", type=Path, default=BASE)
    args = vars(p.parse_args())
    args.pop("run")(**args)

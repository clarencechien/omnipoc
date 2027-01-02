"""Conform native retakes onto the verified 'lift' edition. No audio retiming."""

import argparse, json, shutil, tempfile, subprocess
from cut_motion import FF
from pathlib import Path
from cut_motion import (
    BOUNDS,
    copy_range,
    COLOUR,
    FPS,
    HERE,
    LENGTH,
    digest,
    excerpt,
    frame_hashes,
    lyrics_for_edit,
    note,
    run,
    sound,
    subtitle_rows,
    video_check,
)
from burn_lyrics import WORDS, require_fonts, typeset
from izakaya_edit import check_text, conform_shots
from sweep_render import confirm, compression

BASE = HERE / "kanpai-lift-mv.mp4"
SOURCE = "f8e389376626877b49f0048235cdb902a5d9938c104447455a2bacbbfc520230"


def interleave(folder, shot, wd):
    """Use closed, complete GOPs for all cuts. Require all native sources."""
    next_frame = 1
    rows = []
    batches = []
    lines = []
    paths = sorted(folder.glob(f"{shot}-???-???.mp4"))
    for i, path in enumerate(paths):
        info = json.loads(path.with_suffix(".json").read_bytes())
        if info["lo"] != next_frame or info["engine"] != "CYCLES":
            raise ValueError(f"Source gap {path}")
        checked = confirm(path, shot, info["lo"], info["hi"], info["spp"])
        rows.extend(checked["frames"])
        batches.append({k: info[k] for k in ("lo", "hi", "bytes", "sha256")})
        next_frame = info["hi"] + 1
        src = wd / f"clip-{i:02}.mp4"
        src.symlink_to(path.resolve())
        lines.append(f'file {src.name}\nduration {len(checked["frames"])/FPS:.4f}\n')
    if next_frame != LENGTH[shot] + 1:
        raise ValueError(f"Missing frames of {shot}")
    movie = wd / "clean.mp4"
    (wd / "take.txt").write_text("".join(lines))
    run(
        [
            "-f",
            "concat",
            "-i",
            "take.txt",
            "-map",
            "0:v",
            "-c",
            "copy",
            "-video_track_timescale",
            "12800",
            str(movie),
        ],
        cwd=wd,
    )
    if frame_hashes(movie) != sum((frame_hashes(p) for p in paths), []):
        raise ValueError("Batch join")
    return movie, batches, rows


def ordered_pickups(folder, shot, length):
    """Allow a second close insert within a revised wide shot, in that order."""
    covered = set()
    for insert, root in ((False, folder), (True, folder / "inserts")):
        last = 0
        for path in sorted((root / "pickups").glob(f"{shot}-???-???.mp4")):
            j = json.loads(path.with_suffix(".json").read_bytes())
            lo, hi = j["lo"], j["hi"]
            if not last < lo <= hi <= length or j["engine"] != "CYCLES":
                raise ValueError("Invalid pickup sequence")
            span = range(lo, hi + 1)
            if insert and not covered.issuperset(span):
                raise ValueError("An insert must replace a checked pickup")
            covered.update(span)
            last = hi
            yield path, j, insert


def patch_frames(folder, shot, wd, source, rows, batches):
    """Swap entire separately photographed frames, preserving untouched YUV.

    This is an uncompressed, fixed-size intermediate in the working tmpfs.
    The SHA-256 of every decoded frame is compared before any titles are added.
    """
    paths = list(ordered_pickups(folder, shot, len(rows)))
    if not paths:
        return source
    expected = frame_hashes(source)
    if len(expected) != len(rows):
        raise ValueError("Unexpected source duration")
    raw = wd / "retake.y4m"
    run(["-i", str(source), "-map", "0:v:0", "-pix_fmt", "yuv420p", "-f", "yuv4mpegpipe", str(raw)])
    size = 1280 * 720 * 3 // 2
    with raw.open("rb+") as f:
        header = f.readline()
        start = f.tell()
        if b"W1280 H720" not in header or b"C420" not in header:
            raise ValueError(header)
        if raw.stat().st_size != start + (size + 6) * len(rows):
            raise ValueError("Y4M frame stride")
        for path, j, insert in paths:
            lo, hi = j["lo"], j["hi"]
            data = confirm(path, shot, lo, hi, j["spp"])
            rows[lo - 1 : hi] = data["frames"]
            expected[lo - 1 : hi] = frame_hashes(path)
            batches.append(dict(pickup=True, lo=lo, hi=hi, bytes=j["bytes"], sha256=j["sha256"]))
            with subprocess.Popen(
                FF + ["-i", str(path), "-pix_fmt", "yuv420p", "-f", "rawvideo", "pipe:1"],
                stdout=subprocess.PIPE,
            ) as inp:
                for i in range(lo - 1, hi):
                    yuv = inp.stdout.read(size)
                    f.seek(start + (size + 6) * i)
                    if f.read(6) != b"FRAME\n" or len(yuv) != size:
                        raise ValueError("Short YUV frame")
                    f.write(yuv)
                if inp.stdout.read(1) or inp.wait():
                    raise ValueError("Wrong pickup length")
            if insert:
                batches[-1]["insert"] = True
    if frame_hashes(raw) != expected:
        raise ValueError("Unintended picture change")
    return raw


def lap_summary(rows):
    """Require the waist check throughout each take with a seated coat."""
    from sweep_lap import MEASURED

    if rows[0]["shot"] not in MEASURED:
        return None
    touched = []
    for row in rows:
        senior = row["clearances"]["Senior"]
        if "lap" not in senior:
            raise ValueError((row["shot"], row["index"], "Missing trouser check"))
        for panel, hits in senior["lap"]:
            touched.append([row["index"], panel, hits])
    if touched:
        raise ValueError(("Inspect coat on trousers", touched[:5]))
    return dict(actor="Senior", checked=len(rows), panel_pairs=6 * len(rows), touch=touched)


def table_summary(rows):
    proof = {}
    for row in rows:
        for who, record in row.get("clearances", {}).items():
            entry = proof.setdefault(who, dict(checked=0, touch=[]))
            entry["checked"] += 1
            if "mm" in record and ("mm" not in entry or record["mm"] < entry["mm"]):
                entry.update(mm=record["mm"], nearest=record["nearest"], frame=row["index"])
            for observation in record.get("touch", []):
                entry["touch"].append([row["index"], *observation])
    return proof


def seating_checks(rows):
    """A good sleeve or a clear lap cannot overrule a hit on the table."""
    from sweep_table import PUB, BARS

    for row in rows:
        k = row["shot"]
        if k in PUB or k in BARS:
            actors = set(row.get("sleeve_rays", {}))
            if not actors or actors != set(row.get("clearances", {})):
                raise ValueError((k, row["index"], "Missing table check"))
    tables = table_summary(rows)
    for who, record in tables.items():
        if record["touch"]:
            raise ValueError((rows[0]["shot"], who, "Inspect table edge", record["touch"][:5]))
    return tables, lap_summary(rows)


def lens_summary(rows, field="sleeve_rays"):
    proof = {}
    for row in rows:
        for who, spots in row.get(field, {}).items():
            entry = proof.setdefault(who, dict(checked=0, review=[]))
            entry["checked"] += 1
            if spots:
                entry["review"].append([row["index"], spots])
    return proof


def settings(row):
    """Record the legacy wide/insert test even though it predates the live ray log."""
    if "config" in row:
        config = dict(row["config"])
    elif row["shot"] == "21" and row["spp"] == 8 and row["threshold"] == 0.107:
        config = dict(
            first_fitting=True,
            minimum=4,
            bounces=5,
            diffuse=2,
            glossy=3,
            limit=None,
            subdivision=None,
        )
    else:
        raise ValueError("Render settings missing")
    config.update(spp=row["spp"], threshold=row["threshold"])
    return config


def review_paths(shots, jump=None, matches=()):
    paths = {}
    for k, path in ([("21", jump)] if jump else []) + list(matches):
        if k not in shots or k in paths:
            raise ValueError((k, "Unknown or repeated review shot"))
        paths[k] = Path(path).resolve()
    return paths


def review_spans(takes):
    """Map the picture in a review reel to its original positions in the song."""
    spans = []
    cursor = 0
    for key in takes:
        start, end = BOUNDS[key]
        if spans and start < spans[-1]["song"][1]:
            raise ValueError("Keep each reviewed cut once in song order")
        spans.append(dict(shot=key, review=[cursor, cursor + LENGTH[key]], song=[start, end]))
        cursor += LENGTH[key]
    return spans


def review_offset(shot, info):
    """Locate one picture range. A compilation needs explicit edit points."""
    takes = info.get("takes")
    if (
        not isinstance(takes, list)
        or shot not in takes
        or any(k not in BOUNDS for k in takes)
        or set(info.get("retakes", {})) != set(takes)
        or info.get("languages") != ["ja", "zh-Hant"]
        or info.get("dimensions") != [1280, 720]
        or info.get("fps") != FPS
        or info.get("frames") != sum(LENGTH[k] for k in takes)
    ):
        raise ValueError((shot, "Expected a bilingual standalone excerpt"))
    spans = review_spans(takes)
    if "picture_spans" in info:
        if info["picture_spans"] != spans or any(
            (info["retakes"][k].get("start"), info["retakes"][k].get("count"))
            != (BOUNDS[k][0], LENGTH[k])
            for k in takes
        ):
            raise ValueError((shot, "Review edit points changed"))
    elif any(BOUNDS[a][1] != BOUNDS[b][0] for a, b in zip(takes, takes[1:])):
        # Only continuous reels can be read from the old metadata.
        raise ValueError((shot, "Missing picture offsets for non-contiguous cuts"))
    return spans[takes.index(shot)]["review"][0]


def review_frames(shot, path):
    info = json.loads(path.with_suffix(".json").read_bytes())
    offset = review_offset(shot, info)
    frames = frame_hashes(path)
    if len(frames) != info["frames"]:
        raise ValueError((shot, "Truncated review"))
    return frames[offset : offset + LENGTH[shot]]


def reviewed(shot, path, parts):
    """Tie a published clip to its camera, pickup batches and bilingual timeline."""
    info = json.loads(path.with_suffix(".json").read_bytes())
    review_offset(shot, info)
    take = info["retakes"][shot]
    if (
        digest(path) != info["sha256"]
        or take["sources"] != parts
        or take["start"] != BOUNDS[shot][0]
        or take["count"] != LENGTH[shot]
        or take["first_fitting_ticks"]
    ):
        raise ValueError((shot, "Excerpt is stale or uses other renders"))
    return info["sha256"]


def match_review(shot, path, parts, dest):
    review_hash = reviewed(shot, path, parts)
    start = review_offset(shot, json.loads(path.with_suffix(".json").read_bytes()))
    copy_range(path, start, LENGTH[shot], dest)
    if review_frames(shot, path) != frame_hashes(dest):
        raise ValueError((shot, "Picture mismatch after removing excerpt audio"))
    return review_hash


def caption_layout(shot):
    """The two self-contained platform cues must leave space for the shoes."""
    return (956, 704) if shot == "22" else (640, 60)


def chapter(folder, out, shot, *, reference=None, crf=None, preset="medium"):
    dest = out / (shot + ".mp4")
    with tempfile.TemporaryDirectory(prefix="sweep-cut-") as tmp:
        wd = Path(tmp)
        clean, parts, rows = interleave(folder, shot, wd)
        clean = patch_frames(folder, shot, wd, clean, rows, parts)
        count = LENGTH[shot]
        from sweep_roll import require_pull

        require_pull(shot, [settings(row) for row in rows])
        if shot == "10":
            import sweep_platter

            platter_ticks = sweep_platter.ticks(rows)
        if shot == "20":
            import sweep_notices

            import sweep_rally

            turn = [settings(row) for row in rows]
            sweep_notices.require(shot, turn)
            sweep_rally.require(turn)
        from sweep_reverse import ticks as reverse_ticks

        held = reverse_ticks(shot, rows) if shot == "27" else []
        import sweep_place

        if shot in sweep_place.GLASSES:
            sweep_place.require_settings(shot, [settings(row) for row in rows])
            for row in rows:
                sweep_place.require_frame(shot, row)
        import sweep_axis

        axis_review = sweep_axis.summary(shot, rows)
        tables, lap = seating_checks(rows)
        import sweep_collar

        collars = sweep_collar.summary(rows)
        import sweep_stock

        stock = sweep_stock.summary(shot, rows)
        if len({r["sha256"] for r in rows}) != count:
            raise ValueError("Duplicate render")
        lyrics = lyrics_for_edit([shot], subtitle_rows(WORDS))
        require_fonts(lyrics)
        center_x, clear_left = caption_layout(shot)
        content, windows = typeset(lyrics, center_x=center_x)
        (wd / "lyrics.ass").write_text(content, encoding="utf-8")
        picture = wd / "title.mp4"
        matched = None
        encoded_crf = None
        if reference:
            matched = match_review(shot, reference, parts, picture)
        elif windows or clean.suffix == ".y4m" or crf is not None:
            # An explicit delivery budget also covers shots without subtitles.
            # Matched excerpts and the other seven chapters stay byte copies.
            encoded_crf = compression(crf) if crf is not None else (15.5 if shot == "21" else 16.8)
            run(
                [
                    "-i",
                    str(clean),
                    "-map",
                    "0:v:0",
                    "-filter_threads",
                    "1",
                    "-vf",
                    "ass=lyrics.ass" if windows else "null",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    preset,
                    "-threads",
                    "3",
                    "-crf",
                    str(encoded_crf),
                    "-pix_fmt",
                    "yuv420p",
                    "-g",
                    "48",
                    "-profile:v",
                    "high",
                    "-level:v",
                    "3.1",
                    "-maxrate",
                    "9100k",
                    "-bufsize",
                    "5700k",
                    *COLOUR,
                    "-video_track_timescale",
                    "12800",
                    "-movflags",
                    "+faststart",
                    str(picture),
                ],
                cwd=wd,
            )
        else:
            shutil.copyfile(clean, picture)
        video_check(picture, count)
        if len(set(frame_hashes(picture))) != count:
            raise ValueError("Duplicate encoded frame")
        proof = check_text(clean, picture, wd, windows, count=count, clear_left=clear_left)
        proof.update(center_x=center_x, clear_left=clear_left)
        with picture.open("rb") as src, dest.open("xb") as f:
            shutil.copyfileobj(src, f)
    note(
        dest,
        shot=shot,
        start=BOUNDS[shot][0],
        **({"keyboard_mm": [r.get("keyboard_mm") for r in rows]} if shot == "04" else {}),
        count=count,
        windows=windows,
        lines=proof,
        seconds=round(sum(r["seconds"] for r in rows), 1),
        sources=parts,
        **({"upper_arm": axis_review} if axis_review else {}),
        matched_excerpt=matched,
        chapter_crf=encoded_crf,
        chapter_preset=preset if encoded_crf is not None else None,
        tables=tables,
        **({"coaster_frames": count} if shot in sweep_place.GLASSES else {}),
        **({"platter_ticks": platter_ticks} if shot == "10" else {}),
        lap=lap,
        collars=collars,
        **stock,
        **(
            {"wave_ticks": [r["index"] for r in rows if settings(r).get("wave")]}
            if shot == "19"
            else {}
        ),
        barrel_ticks=[r["index"] for r in rows if settings(r).get("clink_barrel")],
        lining_ticks=[r["index"] for r in rows if settings(r).get("elbow_backing")],
        office_ticks=[r["index"] for r in rows if settings(r).get("right_jacket")],
        reverse_ticks=held,
        applause_pad_ticks=[r["index"] for r in rows if r.get("applause_pad") is True],
        foreground_candidates={r["index"]: r["blocked"] for r in rows if r.get("blocked")},
        sleeves=lens_summary(rows),
        hems=lens_summary(rows, "hems"),
        device="cpu",
        samples=sorted(set(r["spp"] for r in rows)),
        first_fitting_ticks=[r["index"] for r in rows if settings(r)["first_fitting"]],
        geometry=[1280, 720],
        fps=FPS,
        settings=[
            json.loads(x) for x in sorted({json.dumps(settings(r), sort_keys=True) for r in rows})
        ],
    )
    return dest


def publish(
    work, out, shots, *, movie=False, reel=None, jump=None, matches=(), crf=None, preset="medium"
):
    references = review_paths(shots, jump, matches)
    if digest(BASE) != SOURCE:
        raise ValueError("Wrong master")
    if len(set(shots)) != len(shots):
        raise ValueError("Repeated take")
    if not movie and not reel:
        raise ValueError("Select a master, an excerpt, or both")
    if reel and not reel.replace("-", "").isalnum():
        raise ValueError("Invalid excerpt name")
    out.mkdir(parents=True, exist_ok=True)
    info = {}
    with tempfile.TemporaryDirectory(prefix="sweep-publish-") as tmp:
        temp = Path(tmp)
        titles = {}
        for shot in sorted(shots, key=lambda k: BOUNDS[k]):
            print("VERIFY", shot, flush=True)
            title = titles[shot] = chapter(
                work, temp, shot, reference=references.get(shot), crf=crf, preset=preset
            )
            info[shot] = json.loads(title.with_suffix(".json").read_bytes())
        if movie:
            name = "kanpai-sweep-mv.mp4"
            master = temp / name
            conform_shots(BASE, titles, master)
            data = json.loads(master.with_suffix(".json").read_text())
            if sound(master) != sound(BASE):
                raise ValueError("Audio mismatch")
            data["retakes"] = info
            master.with_suffix(".json").write_text(
                json.dumps(data, indent=2, allow_nan=False) + "\n"
            )
            for path in (master, master.with_suffix(".json")):
                with path.open("rb") as src, (out / path.name).open("xb") as f:
                    shutil.copyfileobj(src, f)
        if reel:
            dest = out / f"kanpai-sweep-{reel}.mp4"
            if dest.exists():
                raise FileExistsError(dest)
            excerpt(BASE, titles, dest)
            note(
                dest,
                frames=sum(LENGTH[k] for k in titles),
                dimensions=[1280, 720],
                fps=FPS,
                takes=list(titles),
                picture_spans=review_spans(titles),
                audio="source excerpts with fades at the ends of noncontiguous runs",
                languages=["ja", "zh-Hant"],
                retakes=info,
            )
    print("VERIFIED", len(info), "takes", sum(LENGTH[k] for k in info), "frames", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("shots", nargs="+")
    p.add_argument(
        "--crf",
        type=compression,
        help="x264 quality for new encodes only. Matched excerpts are copied.",
    )
    p.add_argument(
        "--preset",
        choices=["medium", "slow", "slower"],
        default="medium",
        help="x264 preset for newly encoded chapters",
    )
    p.add_argument("--movie", action="store_true")
    p.add_argument("--reel")
    p.add_argument(
        "--match-jump", type=Path, help="Copy the reviewed 21 picture and recheck both lyric lines"
    )
    p.add_argument(
        "--match",
        action="append",
        nargs=2,
        metavar=("SHOT", "CLIP"),
        default=[],
        help="Reuse the checked pictures of one bilingual clip. Repeat for each shot.",
    )
    args = p.parse_args()
    publish(
        args.folder.resolve(),
        args.output.resolve(),
        args.shots,
        movie=args.movie,
        reel=args.reel,
        jump=args.match_jump,
        matches=args.match,
        crf=args.crf,
        preset=args.preset,
    )

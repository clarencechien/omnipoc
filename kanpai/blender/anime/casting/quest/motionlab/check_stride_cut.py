"""Audit the downloadable walking release with FFmpeg and Git LFS files alone.

Run in motionlab or pass an export folder. The original bilingual master
must be available locally too. No Blender working directory is required.
"""

import argparse
from itertools import combinations
from pathlib import Path
import json

from cut_motion import (
    BOUNDS,
    FPS,
    HERE,
    TOTAL,
    chapter_list,
    check_picture,
    digest,
    frame_hashes,
    inspect,
    sound,
)
from stride_edit import BASE, WINDOWS, verify_master
from stride_stage import POSE, fingerprint, read
from stride_departure import COSTUMES, PLAYERS, SIGNATURE
from stride_dress import WEARERS, OFFSET
from stride_review import TOTAL as REVIEW_FRAMES
from stride_take import LANDINGS


def movie(folder, name):
    path = folder / f"kanpai-stride-{name}.mp4"
    report = read(path.with_suffix(".json"))
    if report["sha256"] != digest(path) or report["bytes"] != path.stat().st_size:
        raise ValueError(f"Wrong or partial file. Check Git LFS for {path.name}")
    return path, report


def exposed(report, shot, poses, frames):
    """Test actual character counts as well as separation over the shutter."""
    per_actor = report["actors"]
    pairs = report["projected_sole_and_heel_separation"]
    expected = {"same_actor": frames * 3 * len(poses)}
    if len(poses) > 1:
        expected["different_actors"] = frames * 3 * 4 * len(poses) * (len(poses) - 1) // 2
    if (
        report["shot"] != shot
        or report["shutter_deg"] != 126
        or report["offsets"] != OFFSET
        or set(per_actor) != set(poses)
        or set(pairs) != set(expected)
        or any(
            v["pose"] != poses[who]
            or v["samples"] != frames * 3
            or v["penetration_samples"]
            or v["flight_samples"]
            or not 0 <= v["min_clearance_mm"] <= v["max_lower_sole_mm"] <= 3
            for who, v in per_actor.items()
        )
        or any(
            v["checks"] != expected[k] or v["unseparated"] or not v["minimum_mm"] > 0
            for k, v in pairs.items()
        )
    ):
        raise ValueError(f"Review exposure and footwear for {shot}")


def wardrobe(report, poses):
    """Audit this release without relying on local Blender caches or geometry."""
    tests = report["checks"]
    if set(tests) != set(WEARERS) or set(poses) != set(PLAYERS):
        raise ValueError("Missing a walker")
    fitted = []
    for actor, data in tests.items():
        if (
            data["shot"] != "30a"
            or data["actor"] != actor
            or data["pose"] != poses[actor]
            or data["frames"] != 72
            or data["samples"] != 216
            or data["checks_each"] != 432
            or data["offsets"] != OFFSET
        ):
            raise ValueError(f"Wrong ankle exposure for {actor}")
        for tag in ("before", "after"):
            hits = data["hits"][tag]
            if (
                data["intersects"][tag] != sorted({v[0] for v in hits})
                or len({tuple(row[:3]) for row in hits}) != len(hits)
                or any(
                    not 1 <= frame <= 72 or dt not in OFFSET or side not in ("L", "R") or n <= 0
                    for frame, dt, side, n in hits
                )
            ):
                raise ValueError(f"Invalid ankle record for {actor}")
        if data["hits"]["before"]:
            if data["hits"]["after"]:
                raise ValueError(f"Check the ankle for {actor}")
            fitted.append(actor)
    nearby = report["neighbours"]
    pieces = nearby["meshes"]
    keys = list(combinations(PLAYERS, 2))
    if set(pieces) != set(poses) or any(not v or len(set(v)) != len(v) for v in pieces.values()):
        raise ValueError("Missing or repeated garment geometry")
    pairs = {f"{a}/{b}": 216 * len(pieces[a]) * len(pieces[b]) for a, b in keys}
    seen = nearby["narrow_phase"]
    if (
        "Lead" not in fitted
        or sorted(report["actors"]) != sorted(fitted)
        or report["unchanged_pumps"] != "Bob"
        or nearby["shot"] != "30a"
        or nearby["poses"] != poses
        or nearby["frame_numbers"] != list(range(1, 73))
        or nearby["offsets"] != OFFSET
        or nearby["samples"] != 216
        or nearby["actor_pairs"] != 10
        or nearby["checks"] != sum(pairs.values())
        or set(seen) != set(pairs)
        or any(not 0 <= v <= pairs[k] for k, v in seen.items())
        or nearby["hits"]
    ):
        raise ValueError("Review fitted garments and actor spacing")


def contacts(parts):
    river = parts["23"]["production"]
    motion = river["checks"]["motion"]
    proof = river["sock_fit"]
    cuff = proof["test"]
    group = parts["30a"]["production"]["checks"]
    actors = group["group"]["actors"]
    poses = {name: data["pose"] for name, data in actors.items()}
    exposed(parts["23"]["exposure"], "23", {"Lead": motion["pose"]}, 116)
    exposed(group["exposure"], "30a", poses, 72)
    wardrobe(group["wardrobe"], poses)
    if (
        motion["after"]["shared_frames"] != LANDINGS
        or motion["unchanged_from"] != 65
        or motion["framing"]["after"]["cropped"]
        or motion["pose"] != POSE
        or cuff != read(HERE / "stride-ankles-23.json")
        or cuff["pose"] != motion["pose"]
        or cuff["checks_each"] != 696
        or cuff["hits"]["after"]
        or proof["visibility"]["first_reused"] != 84
        or proof["visibility"]["margin_px"] < 56
        or parts["23"]["retake"] != {"refilmed": 83, "retained": 33}
        or proof["close_up_sha256"]
        != {str(v["frame"]): v["sha256"] for v in parts["23"]["native_frames"][83:]}
        or fingerprint(proof) != river["settings"]["sock_fit"]
        or parts["30a"]["production"]["costumes"] != COSTUMES
        or set(parts["30a"]["production"]["cloth"]) != set(PLAYERS)
        or fingerprint(poses) != SIGNATURE
        or fingerprint(group) != parts["30a"]["production"]["settings"]["checks"]
        or sum(len(v["landings"]) for v in actors.values()) != 29
        or sum(len(v["after"]["double"]) for v in actors.values()) != 30
        or any(set(v["landings"]) - set(v["after"]["double"]) for v in actors.values())
        or group["shoe_meshes"] != read(HERE / "stride-shoes-after.json")
        or group["shoe_meshes"]["intersecting_frames"]
        or group["scarf"]["intersections"]
        or set(group["arms"]) != set(poses)
        or any(r["hits"] or r["take"] != poses[k] for k, r in group["arms"].items())
    ):
        raise ValueError("Review foot or garment contact")
    return motion, cuff, group


def validate(folder, prior):
    base = verify_master(prior)
    film, out = movie(folder, "mv")
    if any(
        out[k] != base[k]
        for k in (
            "frames",
            "fps",
            "chapters",
            "cues",
            "languages",
            "mode",
            "lyric_frames",
            "lyrics_sha256",
            "soundtrack",
            "subtitle_streams",
        )
    ):
        raise ValueError("Review the version of the bilingual master")
    if (
        out["source_sha256"] != base["sha256"]
        or out["frames"] != TOTAL
        or out["fps"] != FPS
        or out["replaced"] != {s: list(BOUNDS[s]) for s in ("23", "30a")}
        or out["unmodified_frames"] != 4752
    ):
        raise ValueError("Unexpected camera cuts")
    check_picture(film, TOTAL)
    if sound(prior) != sound(film) or sound(film) != out["soundtrack"]:
        raise ValueError("The original AAC stream was changed")
    chapters = chapter_list(film)
    if len(chapters) != 36 or chapter_list(prior) != chapters:
        raise ValueError("Review chapter timing")
    original = frame_hashes(prior)
    actual = frame_hashes(film)
    if not len(actual) == len(original) == TOTAL:
        raise ValueError("Unexpected frame count")
    expected = original[:]
    native_count = 0
    parts = {}
    for shot, name in (("23", "river-lyrics"), ("30a", "departure")):
        clip, metadata = movie(folder, name)
        start, end = BOUNDS[shot]
        inspect(clip, 1280, 720, end - start)
        report = read(folder / f"stride-{shot}.json")
        parts[shot] = report
        spec = report["production"]["settings"]
        rows = report["native_frames"]
        if (
            out["inserts_sha256"][shot] != metadata["sha256"]
            or metadata["source_sha256"] != base["sha256"]
            or metadata["source_frames"] != [start, end]
            or report["edit"]["insert_sha256"] != metadata["sha256"]
            or metadata["settings_sha256"] != fingerprint(spec)
            or spec["shot"] != shot
            or spec["engine"] != "CYCLES"
            or spec["device"] != "CPU"
            or spec["shutter"] != 126
            or [spec["width"], spec["height"], spec["fps"]] != [1280, 720, 25]
            or metadata["samples"] != spec["samples"]
            or [v["frame"] for v in rows] != list(range(1, end - start + 1))
            or len({v["sha256"] for v in rows}) != end - start
            or report["hair"]["after"]
            or report["hair"]["peak_after_um"]
        ):
            raise ValueError(f"Review production and native frame records in {shot}")
        new = frame_hashes(clip)
        if new == original[start:end] or actual[start:end] != new:
            raise ValueError(f"Film does not contain the checked new shot {shot}")
        expected[start:end] = new
        native_count += end - start
    if expected != actual:
        bad = next(i for i in range(TOTAL) if expected[i] != actual[i])
        raise ValueError(f"Unexpected change at master frame {bad+1}")
    river, clean = movie(folder, "river")
    typed, title = movie(folder, "river-lyrics")
    inspect(river, 1280, 720, 116)
    if (
        sound(river) != sound(typed)
        or title["lyrics"] != ["ja", "zh-Hant"]
        or clean["lyrics"]
        or title["windows"] != [list(x) for x in WINDOWS]
        or title["pixel_checks"]["captioned_frames"] != 94
        or title["pixel_checks"]["all_frames"] != 116
        or title["lyric_x"] != 944
        or max(title["pixel_checks"]["max_error_by_line"]) > 0.25
    ):
        raise ValueError("Review river captions or excerpt audio")
    motion, cuff, group = contacts(parts)
    comparison, cmp = movie(folder, "compare")
    inspect(comparison, 1280, 720, REVIEW_FRAMES, audio=False)
    if (
        cmp["before"] != base["sha256"]
        or cmp["after"] != out["sha256"]
        or cmp["angles"][0]["ankle_fit"] != cuff["algorithm"]
        or cmp["angles"][0]["pose"]["after"]["pose"] != motion["pose"]
        or cmp["angles"][1]["pose"]["after"] != group["shoe_meshes"]["poses"]
    ):
        raise ValueError("Inconsistent comparison")
    print(
        json.dumps(
            dict(
                frames=TOTAL,
                inserted=native_count,
                unchanged=TOTAL - native_count,
                unchanged_toast=actual[slice(*BOUNDS["28d"])] == original[slice(*BOUNDS["28d"])],
                original_aac=True,
                chapters=len(chapters),
                cues=out["cues"],
                sha256=out["sha256"],
            )
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", default=HERE, type=Path)
    p.add_argument("--prior", type=Path, default=BASE)
    args = p.parse_args()
    validate(args.folder.resolve(), args.prior.resolve())

"""Assemble uninterrupted, one-person side takes of the six grips.

This is a separate camera study. Music runs continuously up to the end of
28d, while each hand is seen from 32 frames before to 12 after its accent.
Check its rig and scene provenance against the actual ensemble production.
"""

import argparse
import json
from pathlib import Path
import sys
import tempfile

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
from cut_motion import digest, FPS, frame_hashes, inspect, note, run, sound
from izakaya_edit import BASE, END, STILL_HEADER, encode, receipts
from izakaya_lens import ALL
from izakaya_refine import verify as verify_hair
from toast_acting import ACCENT

ORDER = ("Bob", "Junior", "Pony", "Host", "Lead", "Senior")
OFFSETS = range(-32, 13)
COUNT = len(OFFSETS) * len(ORDER)


def matched(spec, main, name, before=False, camera="side"):
    keys = (
        "blender",
        "device",
        "engine",
        "fps",
        "width",
        "height",
        "passes",
        "shutter",
        "set_sha256",
    )
    if any(spec[k] != main[k] for k in keys):
        raise ValueError(f"Different scene or exposure for {name}")
    if (
        spec["device"] != "CPU"
        or spec["engine"] != "CYCLES"
        or spec["samples"] < 1
        or spec["fps"] != 25
    ):
        raise ValueError(f"Expected a CPU render for {name}")
    if (spec["width"], spec["height"]) != (1280, 720):
        raise ValueError("Expected native 720p")
    if spec["actor"] != name or spec["motion"] != main["motion"][name]:
        raise ValueError(f"Changed actor or motion for {name}")
    if spec["camera"] != camera:
        raise ValueError(f"Unexpected angle for {name}")
    if spec["version"] != ("before" if before else "after"):
        raise ValueError(f"Wrong rig version for {name}")
    if spec["hand"] != (None if before else main["pads"][name]):
        raise ValueError(f"Wrong contact solve for {name}")
    scripts = {**main["scripts"], "toast_detail.py": digest(M / "toast_detail.py")}
    if spec["scripts"] != scripts:
        raise ValueError(f"Different rig, camera or set code for {name}")


def receipt(folder, name, i, before=False):
    file = folder / name / f"{i:04}.png"
    row = json.loads(file.with_suffix(".json").read_bytes())
    with file.open("rb") as stream:
        if stream.read(len(STILL_HEADER)) != STILL_HEADER:
            raise ValueError(f"Expected native 720p PNG {file}")
    if row["frame"] != i or digest(file) != row["sha256"]:
        raise ValueError(f"Missing or stale receipt {file}")
    if not 0 <= row["deviation"] < (90 if before else 10) or row["focus_m"] <= 0:
        raise ValueError(f"Invalid angle or focus {file}")
    if not before:
        fibre = row["hairs"]
        verify_hair(fibre, row["settings"]["passes"])
        if fibre["frame"] != i or not fibre["audit_pairs"] or fibre["over_50um"]:
            raise ValueError(f"Incomplete fibre pass {file}")
    return file, row


def sequence(folder, stage, work):
    spec = stage[0]["settings"]
    if set(ORDER) != set(ALL):
        raise ValueError("Incomplete cast")
    shots = {}
    seen = set()
    spp = set()
    for name in ORDER:
        rows = []
        a = ACCENT[name]
        first = len(seen) + 1
        for j in OFFSETS:
            file, row = receipt(folder, name, a + j)
            same_frame = stage[a + j - 1]
            if same_frame["frame"] != a + j or same_frame["hairs"][name] != row["hairs"]:
                raise ValueError(f"Different hair simulation at the side camera: {file}")
            if not rows:
                matched(row["settings"], spec, name)
                spp.add(row["settings"]["samples"])
            if row["sha256"] in seen or (rows and row["settings"] != rows[0]["settings"]):
                raise ValueError(f"Mixed or repeated insert {file}")
            rows.append(row)
            seen.add(row["sha256"])
            # Number by editorial order, with no second image encode.
            (work / f"{len(seen):04}.png").symlink_to(file.resolve())
        shots[name] = dict(
            source_first=a + OFFSETS.start,
            source_last=a + OFFSETS.stop - 1,
            cut_first=first,
            cut_last=len(seen),
            peak_angle_deg=max(r["deviation"] for r in rows),
            accent_angle_deg=rows[-OFFSETS.start]["deviation"],
            peak_after_um=max(r["hairs"]["peak_after_um"] for r in rows),
            stage_frames=[stage[r["frame"] - 1]["sha256"] for r in rows],
            side_frames=[r["sha256"] for r in rows],
            refinements={
                r["frame"]: r["hairs"]["refinement"] for r in rows if "refinement" in r["hairs"]
            },
            seconds=round(sum(r["seconds"] for r in rows), 3),
        )
    if len(spp) != 1 or len(seen) != COUNT:
        raise ValueError("Mixed sampling or missing frames")
    return shots, spp.pop()


def replay(folder, ensemble, dest, base=BASE):
    dest = dest.resolve()
    dest.parent.mkdir(exist_ok=True, parents=True)
    stage = receipts(ensemble)
    production = stage[0]["settings"]
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        shots, samples = sequence(folder, stage, work)
        silent = encode(
            work, work, False, count=COUNT, firsts=[x["cut_first"] for x in shots.values()]
        )
        audio = (
            f"atrim=start={(END-COUNT)/FPS:.4f}:end={END/FPS:.4f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.025,afade=t=out:st={COUNT/FPS-.16:.4f}:d=0.160"
        )
        delivery = work / "side.mp4"
        run(
            [
                "-i",
                str(silent),
                "-i",
                str(base),
                "-map",
                "0:v:0",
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
                str(delivery),
            ]
        )
        inspect(delivery, 1280, 720, COUNT)
        if frame_hashes(delivery) != frame_hashes(silent):
            raise ValueError("Picture changed at mux")
        note(
            delivery,
            shot="28d",
            device="CPU",
            renderer="CYCLES",
            samples=samples,
            shutter=production["shutter"],
            dimensions=[1280, 720],
            frames=COUNT,
            fps=FPS,
            sequence=shots,
            numbering="Frames start at 1 and include both ends.",
            music="Continuous music bed. Each actor's isolated side view returns to the same lift.",
            music_range=[END - COUNT, END],
            soundtrack=sound(delivery),
        )
        delivery.replace(dest)
        delivery.with_suffix(".json").replace(dest.with_suffix(".json"))
    return shots


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("ensemble", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--base", type=Path, default=BASE)
    args = p.parse_args()
    print(json.dumps(replay(args.folder, args.ensemble, args.dest, args.base), indent=2))

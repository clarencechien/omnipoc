"""Photograph the two portrait performances in Cycles. No audio or score."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from duet import N, FPS, PLAYERS, Portrait, illuminate


def inspect_pose(a, bounds):
    """Measure the moving lips, lid surface and gaze in skull coordinates."""
    import bpy
    from inspect_face import mesh_positions

    skin, mouth, eyes = bounds
    graph = bpy.context.evaluated_depsgraph_get()
    values = a.ctrl.evaluated_get(graph)
    mesh = mesh_positions(skin.evaluated_get(graph))
    origin = a.anchor.evaluated_get(graph).matrix_world.inverted()
    scores = []
    contacts = 0
    highlights = 0
    aperture = []
    for side, border in eyes.items():
        intersections, _, glints = border.band.measure(mesh, values["blink"], graph, origin)
        highlights += len(glints)
        contacts += len(intersections)
        iris = bpy.data.objects["Limbus | chestnut" + side].evaluated_get(graph)
        point = origin @ (iris.matrix_world @ iris.data.vertices[0].co)
        gap, margin = border.measure(mesh, point)
        aperture.append(float(gap.min()))
        if values["blink"] <= 0.08 and values["cheek"] <= 0.90:
            scores.append(margin)
    return dict(
        lid_hits=contacts,
        catchlight_hits=highlights,
        lid_min_mm=round(min(aperture), 6),
        lip_min_mm=round(float(mouth.measure(mesh).min()), 6),
        pupil_margin_mm=round(min(scores), 5) if scores else None,
    )


def exposures(scene, frames, hair):
    """Prepare exactly one future hair sample while the camera is busy.

    Hair.pose copies all strand positions into Blender on the calling
    thread. Only after that copy can Hair.prepare write to its own scratch
    buffer again. That job uses NumPy and native code, never the scene.
    """
    assert frames and all(1 <= f <= N for f in frames)
    with ThreadPoolExecutor(max_workers=1) as worker:
        next_sample = None
        for i, f in enumerate(frames):
            start = time.monotonic()
            scene.frame_set(f)
            contacts = hair.pose(f, next_sample.result() if next_sample else None)
            assert contacts["frame"] == f and contacts["audit_pairs"] > 0
            if i + 1 < len(frames):
                next_sample = worker.submit(hair.prepare, frames[i + 1])
            yield f, contacts, start


def shoot_negative(work, out, who, samples, frames=(), scale=1.0):
    import bpy
    import numpy as np
    from sequence import compact_pages
    from actor import Actor
    from inspect_face import borders
    from performer import bake, check
    from wisp import Hair
    from studio import clear, configure, shoot

    compact_pages(12.0)
    s = clear()
    configure(s, samples)
    s.frame_start = 1
    s.frame_end = N
    a = Actor(who, shot="study").setup()
    t = Portrait(a)
    bake(a, t)
    check(s, a, [1, 18, 32, 50, 73, 91, N])
    illuminate(s, a)
    bounds = borders(a)
    proof = bool(frames)
    hair = Hair(a, work)
    out.mkdir(parents=True, exist_ok=True)
    # On a partial proof, only photograph the selected frames. Every
    # guide trajectory is still simulated over the entire performance.
    frames = frames or range(1, N + 1)
    suffix = ".jpg" if proof else ".png"
    rows = []
    for f, contacts, start in exposures(s, frames, hair):
        bpy.context.view_layer.update()
        face = inspect_pose(a, bounds)
        h = a.anchor.matrix_world
        eye = s.camera.matrix_world.inverted() @ h.translation
        assert np.isfinite(np.array(eye)).all() and eye.z < 0
        path = out / (f"{who}-{f:03d}" + suffix)
        shoot(s, path, round(640 * scale), round(720 * scale), denoise=samples >= 4, quality=97)
        assert path.exists() and path.stat().st_size > 1024
        row = dict(
            frame=f,
            **face,
            eye=[round(v, 6) for v in eye],
            seconds=round(time.monotonic() - start, 3),
            pairs=contacts["audit_pairs"],
            residual=contacts["after"],
            peak_um=contacts["peak_after_um"],
        )
        rows.append(row)
        print("REACTION", who, json.dumps(row), flush=True)
    (out / (who + ".json")).write_text(
        json.dumps(dict(actor=who, setup=hair.summary, frames=rows), indent=2) + "\n"
    )


def join(work, folder, output, spp):
    from deliver import FF, inspect, digest

    command = FF.copy()
    results = {}
    for who in PLAYERS:
        data = json.loads((folder / (who + ".json")).read_text())
        assert [r["frame"] for r in data["frames"]] == list(range(1, N + 1))
        results[who] = data
        command += [
            "-framerate",
            str(FPS),
            "-start_number",
            "1",
            "-i",
            str(folder / (who + "-%03d.png")),
        ]
    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_name("." + output.stem + ".partial.mp4")
    layout = "[0:v][1:v]hstack=inputs=2,drawbox=x=638:y=0:w=4:h=ih:color=0x382723:t=fill,"
    layout += "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    subprocess.run(
        command
        + [
            "-filter_complex",
            layout,
            "-an",
            "-frames:v",
            str(N),
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "4",
            "-preset",
            "slow",
            "-crf",
            "16.3",
            "-maxrate",
            "5700k",
            "-bufsize",
            "2400k",
            "-video_track_timescale",
            "12800",
            "-movflags",
            "+faststart",
            str(partial),
        ],
        check=True,
    )
    inspect(partial, N, 1280)
    partial.replace(output)
    ledger = dict(spp=spp, fps=FPS, shutter=104, actors=results, sha256=digest(output))
    (work / "reactions-frames.json").write_text(json.dumps(ledger, indent=2) + "\n")
    summarize(work, output)
    print("STUDY", output, output.stat().st_size, flush=True)


def summarize(work, output):
    """Validate the decoded split screen and the two original camera ledgers."""
    import numpy as np
    from deliver import FF, digest, inspect, probe

    ledger = json.loads((work / "reactions-frames.json").read_text())
    assert ledger["fps"] == FPS and ledger["sha256"] == digest(output)
    assert set(ledger["actors"]) == set(PLAYERS)
    assert len(probe(output)) == 1
    stream = inspect(output, N, 1280)
    assert stream["color_space"] == "bt709"
    pts = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_frames",
            "-show_entries",
            "frame=pts_time",
            "-of",
            "json",
            str(output),
        ]
    )
    ticks = np.array([float(f["pts_time"]) for f in json.loads(pts)["frames"]])
    np.testing.assert_allclose(ticks, np.arange(N) / FPS, rtol=0.0, atol=1.0e-6)
    raw = subprocess.check_output(
        FF + ["-xerror", "-i", str(output), "-vf", "scale=320:180,format=gray", "-f", "rawvideo", "-"]
    )
    pixels = np.frombuffer(raw, "u1").reshape(N, 180, 320).astype("f")
    results = {}
    for index, name in enumerate(PLAYERS):
        # Exclude the narrow centre divider. Test both sources so a
        # frozen image cannot be concealed by movement in the other half.
        film = pixels[:, :, 160 * index + 2 : 160 * (index + 1) - 2]
        change = np.abs(np.diff(film, axis=0)).mean(axis=(1, 2))
        assert film.std(axis=(1, 2)).min() > 7 and change.min() > 0
        log = ledger["actors"][name]
        rows = log["frames"]
        assert log["actor"] == name
        assert [r["frame"] for r in rows] == list(range(1, N + 1))
        assert all(r["pairs"] > 0 and r["seconds"] > 0 for r in rows)
        pupils = [v["pupil_margin_mm"] for v in rows if v["pupil_margin_mm"] is not None]
        assert pupils and min(pupils) > 0
        assert all(
            r["lid_hits"] == r["catchlight_hits"] == 0
            and r["lid_min_mm"] > -0.001
            and r["lip_min_mm"] > 0
            for r in rows
        )
        results[name] = dict(
            frames=len(rows),
            strands=log["setup"]["strands"],
            segment_pairs=sum(r["pairs"] for r in rows),
            remaining_pairs_over_1um=sum(r["residual"] for r in rows),
            max_residual_um=max(r["peak_um"] for r in rows),
            catchlight_samples=4 * len(rows),
            catchlight_intersections=sum(r["catchlight_hits"] for r in rows),
            eyelid_samples=2 * len(rows),
            lid_intersections=sum(r["lid_hits"] for r in rows),
            lip_gap_min_mm=min(r["lip_min_mm"] for r in rows),
            open_eye_frames=len(pupils),
            min_pupil_margin_mm=min(pupils),
            min_frame_difference=round(float(change.min()), 4),
            peak_change_frame=int(change.argmax()) + 2,
        )
    data = dict(
        filename=output.name,
        sha256=ledger["sha256"],
        frames=N,
        fps=FPS,
        seconds=N / FPS,
        width=1280,
        height=720,
        audio=False,
        spp=ledger["spp"],
        shutter=ledger["shutter"],
        players=results,
    )
    output.with_suffix(".json").write_text(json.dumps(data, indent=2) + "\n")
    return data


def main():
    if "--" in sys.argv:
        raw = sys.argv[sys.argv.index("--") + 1 :]
        work, folder, who, spp, scale, *frames = raw
        shoot_negative(Path(work), Path(folder), who, int(spp), list(map(int, frames)), float(scale))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path, help="Destination MP4, or proof directory with --frames")
    parser.add_argument("--threads", type=int, default=int(os.environ.get("THREADS", 4)))
    parser.add_argument("--spp", type=int, default=20)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Recheck a rendered pair and refresh the compact JSON report",
    )
    parser.add_argument("--frames", type=int, nargs="+")
    parser.add_argument("--scale", type=float, default=1.0, help="Proof size multiplier")
    args = parser.parse_args()
    if args.check_only:
        if args.frames:
            parser.error("--check-only needs the finished movie")
        print(json.dumps(summarize(args.work, args.output), indent=2))
        return
    if args.spp < 1 or args.threads < 1:
        parser.error("samples and threads must be positive")
    if args.scale <= 0 or (not args.frames and args.scale != 1.0):
        parser.error("--scale is for proof renders only and must be positive")
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="expressions-") as tmp:
        folder = args.output.resolve() if args.frames else Path(tmp)
        for name in PLAYERS:
            subprocess.run(
                [
                    os.environ.get("BLENDER", "blender"),
                    "-b",
                    "--factory-startup",
                    "-t",
                    str(args.threads),
                    "--python-exit-code",
                    "1",
                    "-P",
                    str(Path(__file__).resolve()),
                    "--",
                    str(work),
                    str(folder),
                    name,
                    str(args.spp),
                    str(args.scale),
                    *map(str, args.frames or []),
                ],
                check=True,
            )
        if not args.frames:
            join(work, folder, args.output.resolve(), args.spp)


if __name__ == "__main__":
    main()

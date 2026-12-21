"""Render the edit in recoverable sections. Requires Blender, ffmpeg, ffprobe."""

from pathlib import Path
import argparse, hashlib, json, subprocess, tempfile, time
from collections import deque
from timeline import CUTS, DURATIONS, FPS, TOTAL

D = Path(__file__).resolve().parent
AUDIO = D.parent / "stitch" / "four.mp4"
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024**2):
            h.update(chunk)
    return h.hexdigest()


def sound(p):
    return subprocess.check_output(
        FF + ["-i", str(p), "-map", "0:a:0", "-c", "copy", "-f", "hash", "-hash", "sha256", "-"],
        text=True,
    ).strip()


def probe(p):
    return json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(p)])
    )["streams"]


def inspect(p, n, width, audio=False):
    streams = probe(p)
    v = streams[0]
    assert v["codec_name"] == "h264" and v["width"] == width and v["height"] == width * 9 // 16, p
    assert int(v["nb_frames"]) == n and v["avg_frame_rate"] == f"{FPS}/1", p
    for stream in streams:
        assert (
            float(stream["start_time"]) == 0.0 and abs(float(stream["duration"]) - n / FPS) < 0.0001
        ), p
    if audio:
        a = streams[1]
        assert a["codec_name"] == "aac" and a["sample_rate"] == "48000" and a["channels"] == 2, p
        assert sound(p) == sound(AUDIO), p
    return v


def sections(shot, chunk=40):
    """Return complete, disjoint ranges for local and remote workers.

    The last two office angles can run in separate GPU time slots. Keep the
    earlier checkpoints stable and split at a keyframe the editor already uses.
    A custom chunk size (e.g. 39) still produces even, unmodified runs.
    """
    length = DURATIONS[shot]
    count = (length + chunk - 1) // chunk
    cuts = {i * length // count + 1 for i in range(count + 1)}
    if shot == "19" and chunk == 40:
        cuts.add(CUTS[shot][-1])
    ordered = sorted(cuts)
    for lo, hi in zip(ordered, ordered[1:]):
        yield range(lo, hi)


def encode(folder, shot, frames, dest, crf=16.3, bitrate=8800):
    """The encoder sees a constant frame rate and a keyframe at every camera cut."""
    stamps = sorted(set([0] + [j - frames.start for j in CUTS[shot] if j in frames]))
    subprocess.run(
        FF
        + [
            "-framerate",
            str(FPS),
            "-start_number",
            str(frames.start),
            "-i",
            str(folder / (shot + "-%03d.png")),
            "-frames:v",
            str(len(frames)),
            "-an",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(crf),
            "-maxrate",
            str(bitrate) + "k",
            "-bufsize",
            "3200k",
            "-sc_threshold",
            "0",
            "-force_key_frames",
            ",".join(str(n / FPS) for n in stamps),
            "-video_track_timescale",
            "12800",
            "-threads",
            "4",
            str(dest),
        ],
        check=True,
    )


def combine(parts, target, width):
    temp = target.with_name("." + target.stem + ".partial.mp4")
    target.parent.mkdir(parents=True, exist_ok=True)
    assert target.resolve() != AUDIO.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "clips.txt"

        def entry(path):
            return "file '" + str(path.resolve()).replace("'", "'\\''") + "'\n"

        file.write_text("".join(map(entry, parts)))
        subprocess.run(
            FF
            + [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(file),
                "-i",
                str(AUDIO),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                "-video_track_timescale",
                "12800",
                str(temp),
            ],
            check=True,
        )
    v = inspect(temp, TOTAL, width, True)
    temp.replace(target)
    print(
        "CUT",
        target,
        digest(target),
        v["nb_frames"],
        v["duration"],
        v["bit_rate"],
        sound(target),
        flush=True,
    )


def read_ledger(folder, shot, frames, width, spp, shutter=0.0):
    runs = {}
    setup = {}
    for path in sorted(folder.glob("run-*.jsonl")):
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            row = r["row"]
            j = row["edit"]
            assert (
                j in frames
                and row["shot"] == shot
                and row["w"] == width
                and row["spp"] == spp
                and row["shutter"] == shutter
            )
            setup.update(r.get("setup", {}))
            dest = folder / f"{shot}-{j:03}.png"
            if dest.is_file() and dest.stat().st_size == row["bytes"]:
                runs[j] = {"frame": row, "hair": r["hair"]}
    return runs, setup


def record(work, folder, shot, frames, args, spp):
    t = time.monotonic()
    last = 0
    shutter = args.shutter[list(DURATIONS).index(shot)]
    for attempt in range(len(frames) + 3):
        done, setup = read_ledger(folder, shot, frames, args.width, spp, shutter)
        if len(done) == len(frames):
            return {
                "setup": setup,
                "frames": [done[i] for i in frames],
                "elapsed": round(time.monotonic() - t, 3),
            }
        need = [str(i) for i in frames if i not in done]
        if attempt > 0 and len(done) == last:
            if attempt > 2:
                raise RuntimeError((shot, "repeated failure", need[:3]))
        last = len(done)
        output = folder / f"run-{attempt:03d}.jsonl"
        cmd = [
            args.blender,
            "-b",
            "--factory-startup",
            "-t",
            str(args.threads),
            "--python-exit-code",
            "1",
            "-P",
            str(D / "sequence.py"),
            "--",
            str(work),
            shot,
            str(folder),
            "--frames",
            *need,
            "--width",
            str(args.width),
            "--spp",
            str(spp),
            "--shutter",
            str(shutter),
            "--ledger",
            str(output),
            "--ceiling",
            str(args.ceiling),
        ]
        if args.preview:
            cmd += ["--preview"]
        print("ROLL", shot, need[0], need[-1], spp, attempt, flush=True)
        tail = deque(maxlen=18)
        with subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
        ) as p:
            for line in p.stdout:
                if line.startswith(("CAST ", "READY ", "FRAME ", "FINISH ", "PAUSE ")):
                    print(line.rstrip(), flush=True)
                elif not line.startswith(("Fra:", "Saved:")) and line.strip():
                    tail.append(line.rstrip()[-400:])
        if p.returncode:
            print("RECOVER", shot, p.returncode, *tail, sep="\n", flush=True)
    raise RuntimeError(shot)


def take_inputs(work, shot):
    """Pin the actual starting scene and the solved motion for each performer."""
    layout = D.parent / "atelier" / "shots" / (shot + ".blend")
    motion = sorted((work / "motion").glob(shot + "-*.npz"))
    if not motion:
        raise FileNotFoundError(f"Run prepare before rendering {shot} in {work}")
    return dict(scene=digest(layout), motion={p.stem: digest(p) for p in motion})


def section(args, shot, frames, spp):
    ident = f"{shot}-{frames[0]:03}-{frames[-1]:03}"
    out = args.parts / (ident + ".mp4")
    dest = out.with_suffix(".json")
    config = dict(
        shot=shot,
        first=frames[0],
        last=frames[-1],
        width=args.width,
        preview=args.preview,
        spp=spp,
        crf=args.crf,
        bitrate=args.bitrate,
        shutter=args.shutter[list(DURATIONS).index(shot)],
        source=args.source,
        inputs=args.inputs[shot],
    )
    if out.is_file() and dest.is_file() and not args.redo:
        info = json.loads(dest.read_text())
        if info["config"] != config or digest(out) != info["sha256"]:
            raise ValueError(
                f"{out} differs from requested settings or expected checksum. Use a different --parts directory, or --redo."
            )
        inspect(out, len(frames), args.width)
        print("RESUME", ident, flush=True)
        return out
    if args.join_only:
        raise FileNotFoundError(out)
    temp = out.with_suffix(".partial.mp4")
    with tempfile.TemporaryDirectory(prefix="cast-" + ident + "-") as path:
        folder = Path(path)
        info = record(args.work, folder, shot, frames, args, spp)
        encode(folder, shot, frames, temp, args.crf, args.bitrate)
        inspect(temp, len(frames), args.width)
    info.update(sha256=digest(temp), config=config)
    t = dest.with_suffix(".partial.json")
    t.write_text(json.dumps(info, separators=(",", ":")) + "\n")
    temp.replace(out)
    t.replace(dest)
    print("PART", ident, info["elapsed"], out.stat().st_size, info["sha256"], flush=True)
    return out


def render_sources():
    """Hash the local renderer, tailoring tables and the shared scoring data.

    Changes to the Blender build or external dependencies
    still require a fresh --parts directory.
    """
    sources = []
    for group in ("*.py", "*.cpp", "data/*.npz", "data/grip.json"):
        sources.extend(sorted(D.glob(group)))
    sources.extend(
        [
            D.parent / "voice.py",
            D.parent / "stitch" / "tracking.py",
            D.parent / "stitch" / "fingers.npy",
        ]
    )
    ignore = {
        "verify.py",
        "test_casting.py",
        "deliver.py",
        "proofs.py",
        "export.py",
        "viewer.py",
        "compare.py",
        "review_pack.py",
        "inspect_face.py",
        "inspect_lens.py",
        "inspect_body.py",
        "inspect_seats.py",
        "inspect_layers.py",
        "inspect_hands.py",
        "inspect_toast.py",
        "rig_pack.py",
        "rigs.py",
    }
    h = hashlib.sha256()
    for path in sources:
        if path.name in ignore:
            continue
        h.update(path.relative_to(D.parent).as_posix().encode("utf-8"))
        h.update(digest(path).encode("ascii"))
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument(
        "--spp", type=int, nargs=4, default=[8, 8, 8, 12], metavar=("PUB", "OFFICE", "TOAST", "SNOW")
    )
    p.add_argument(
        "--shutter",
        type=float,
        nargs=4,
        default=[110.0, 100.0, 110.0, 119.0],
        metavar=("PUB", "OFFICE", "TOAST", "SNOW"),
    )
    p.add_argument("--chunk", type=int, default=40)
    p.add_argument(
        "--only", choices=DURATIONS, nargs="+", help="render selected shots without assembly"
    )
    p.add_argument("--preview", action="store_true", help="fast meshes and lock volumes only")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument(
        "--ceiling",
        type=float,
        default=13.6,
        help="Restart Blender above this memory use, GiB (0 disables)",
    )
    p.add_argument("--blender", default="blender")
    p.add_argument("--crf", type=float, default=16.3)
    p.add_argument("--bitrate", type=int, default=8800)
    p.add_argument("--parts", type=Path)
    p.add_argument("--redo", action="store_true")
    p.add_argument("--join-only", action="store_true")
    args = p.parse_args()
    assert args.width % 32 == 0 and args.chunk > 0 and min(args.spp) > 0
    assert min(args.shutter) >= 0.0 and max(args.shutter) <= 320.0
    args.source = render_sources()
    args.work = args.work.resolve()
    args.parts = (args.parts or args.work / "parts").resolve()
    args.parts.mkdir(exist_ok=True, parents=True)
    args.inputs = {s: take_inputs(args.work, s) for s in (args.only or DURATIONS)}
    parts = []
    for shot, spp in zip(DURATIONS, args.spp):
        if args.only and shot not in args.only:
            continue
        for frames in sections(shot, args.chunk):
            parts.append(section(args, shot, frames, spp))
    if args.source != render_sources():
        raise ValueError("Renderer changed during photography. Check before joining.")
    for shot, before in args.inputs.items():
        if before != take_inputs(args.work, shot):
            raise ValueError(f"Scene or motion changed during photography of {shot}.")
    if not args.only:
        combine(parts, args.output.resolve(), args.width)


if __name__ == "__main__":
    main()

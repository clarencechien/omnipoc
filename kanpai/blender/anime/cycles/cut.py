"""Edit on the original 25 fps song clock. Never retime already exposed frames."""

from pathlib import Path
import argparse, subprocess, sys, tempfile

D = Path(__file__).resolve().parent
MV = D.parents[2] / "results" / "gpt-image" / "mv"
sys.path[:0] = [str(D.parent / "ensemble"), str(MV / "src")]
from beats import TAKES, BOUNDS, FPS


def run(inputs, graph, streams, target, frames, preset="fast", quality=15, copy=False):
    parts = ["ffmpeg", "-v", "error", "-xerror", "-y", "-filter_complex_threads", "3", *inputs]
    if graph:
        parts += ["-filter_complex", ";".join(graph)]
    for name in streams:
        parts += ["-map", name]
    parts += [
        "-t",
        str(frames / FPS),
        "-r",
        str(FPS),
        "-fps_mode",
        "cfr",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        preset,
        "-crf",
        str(quality),
        "-pix_fmt",
        "yuv420p",
    ]
    parts += ["-c:a", "copy"] if copy else ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    subprocess.run(parts + ["-movflags", "+faststart", str(target)], check=True)
    print(target, flush=True)


def movie(work, track, out):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        total = 0
        graph = ["[1:a]asplit=4[s0][s1][s2][s3]"]
        for i, cut in enumerate(TAKES):
            a, b = BOUNDS[cut]
            for j in range(b - a):
                frame = (work / "frames" / cut / f"{j+1:04}.png").resolve(strict=True)
                (Path(tmp) / f"{total:04}.png").symlink_to(frame)
                total += 1
            graph.append(
                f"[s{i}]atrim=start={a/FPS}:end={b/FPS},asetpts=PTS-STARTPTS,afade=in:d=0.015,afade=out:st={(b-a)/FPS-.025:.3f}:d=0.025[a{i}]"
            )
        graph.append("[a0][a1][a2][a3]concat=n=4:v=0:a=1[audio]")
        assert total == 523
        graph.append("[0:v]scale=1280:720:flags=lanczos,setsar=1[video]")
        run(
            [
                "-framerate",
                "25",
                "-start_number",
                "0",
                "-i",
                str(Path(tmp) / "%04d.png"),
                "-i",
                str(track),
            ],
            graph,
            ["[video]", "[audio]"],
            out,
            total,
        )


def compare(movie, old, out):
    font = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
    graph = []
    for i, label in enumerate(("上一版", "Cycles  ·  骨架與布料修正")):
        f = (
            f"fontfile={font}:text='{label}'"
            if font.exists()
            else "font='DejaVu Sans':text='" + ("Previous", "New cast")[i] + "'"
        )
        band = "0x181f28" if i == 0 else "0x12272c"
        graph.append(
            f"[{i}:v]scale=800:450,setsar=1,pad=iw:ih+50:0:0:{band},drawtext={f}:fontsize=23:fontcolor=white:x=(w-text_w)/2:y=h-38[v{i}]"
        )
    graph.append("[v0][v1]hstack=inputs=2:shortest=1,settb=1/25,setpts=N[v]")
    run(["-i", str(old), "-i", str(movie)], graph, ["[v]", "1:a"], out, 523, "veryfast", 16, True)


def full(movie, source, out):
    from overlay import write_overlays

    with tempfile.TemporaryDirectory(dir=out.parent.resolve()) as tmp:
        write_overlays(Path(tmp), MV.parents[2] / "data" / "timeline_v2.json")
        ass = Path(tmp) / "lyrics.ass"
        ass.write_text(
            "".join(
                line
                for line in ass.read_text().splitlines(True)
                if not line.startswith("Dialogue:") or line.startswith("Dialogue: 2,")
            )
        )
        graph = ["[1:v]split=4[c0][c1][c2][c3]"]
        source_layer = "[0:v]"
        cursor = 0
        for i, cut in enumerate(TAKES):
            a, b = BOUNDS[cut]
            graph.append(
                f"[c{i}]trim=start_frame={cursor}:end_frame={cursor+b-a},settb=1/25,setpts=N+{a},scale=1280:720,setsar=1[v{i}]"
            )
            graph.append(
                f"{source_layer}[v{i}]overlay=enable='between(n,{a},{b-1})':eof_action=pass:repeatlast=0[out{i}]"
            )
            source_layer = f"[out{i}]"
            cursor += b - a
        graph.append(f"{source_layer}ass=filename='{ass}'[subtitled]")
        run(
            ["-i", str(source), "-i", str(movie)],
            graph,
            ["[subtitled]", "0:a"],
            out,
            4940,
            "veryfast",
            17,
            True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--mp3", type=Path)
    p.add_argument("--compare", action="store_true")
    p.add_argument("--full", action="store_true")
    p.add_argument("--reuse", action="store_true")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    song = MV / "kanpai-quest-mv-720p.mp4"
    m = args.out / "four.mp4"
    if not args.reuse:
        movie(args.work, args.mp3 or song, m)
    if args.compare:
        compare(m, D.parent / "reel" / "four.mp4", args.out / "compare.mp4")
    if args.full:
        full(m, song, args.out / "mv.mp4")

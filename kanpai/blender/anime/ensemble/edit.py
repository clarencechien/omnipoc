"""Edit from packed audio and Cycles frames. Optional previous film inputs stay read-only."""

from pathlib import Path
import argparse, subprocess, tempfile, wave
from beats import TAKES, timing, source_frames, BOUNDS, FPS


def ff(inputs, graph, streams, out, frames):
    opts = ["-filter_complex", graph] if graph else []
    for stream in streams:
        opts += ["-map", stream]
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-filter_complex_threads",
            "3",
            *inputs,
            *opts,
            "-t",
            str(frames / FPS),
            "-r",
            str(FPS),
            "-fps_mode",
            "cfr",
            "-c:v",
            "libx264",
            "-crf",
            "14",
            "-threads",
            "4",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )


def title(chinese, fallback):
    cjk = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
    if cjk.exists():
        font = "fontfile=" + str(cjk)
        txt = chinese
    else:
        font = "font='DejaVu Sans'"
        txt = fallback
    return f"pad=iw:ih+52:0:0:0x171924,drawtext={font}:text='{txt}':fontsize=24:fontcolor=white:x=(w-text_w)/2:y=h-39"


def assemble(args):
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        total = 0
        with wave.open(str(root / "mix.wav"), "wb") as mix:
            mix.setparams((2, 2, 48000, 0, "NONE", ""))
            for cut in TAKES:
                _, n = timing(cut)
                with wave.open(str(args.frames / cut / "mix.wav")) as track:
                    assert track.getparams()[:4] == (2, 2, 48000, n * 1920)
                    mix.writeframes(track.readframes(n * 1920))
                for i in range(n):
                    frame = (args.frames / cut / f"{i+1:04}.png").resolve(strict=True)
                    (root / f"{total+i:04}.png").symlink_to(frame)
                total += n
        base = [
            "-framerate",
            "25",
            "-start_number",
            "0",
            "-i",
            str(root / "%04d.png"),
            "-i",
            str(root / "mix.wav"),
        ]
        ff(base, "", ["0:v", "1:a"], args.out / "four.mp4", total)
        if args.compare:
            indices = []
            start = 0
            for cut, (first, last, _) in TAKES.items():
                indices.extend(start + f - first for f in source_frames(cut))
                start += last - first + 1
            assert len(set(indices)) == total
            # FFmpeg limits expression depth. Only eight source frames are skipped.
            skip = sorted(set(range(start)).difference(indices))
            reject = "+".join(f"eq(n,{i})" for i in skip) or "0"
            select = f"lt(n,{start})*not({reject})"
            graph = (
                f"[2:v]select='{select}',setpts=N/({FPS}*TB),scale=800:450,{title('原四鏡版','Original')}[left];"
                f"[0:v]scale=800:450,{title('新版主角','New lead')}[right];[left][right]hstack=inputs=2:shortest=1,settb=1/25,setpts=N[v]"
            )
            ff(
                base + ["-i", str(args.compare)],
                graph,
                ["[v]", "1:a"],
                args.out / "compare.mp4",
                total,
            )
        if args.context:
            # The original short already uses the exact 25fps song timeline.
            # Put only these new frames in it, leave the other four-shot footage unchanged.
            graph = ["[0:v]split=4" + "".join(f"[cut{i}]" for i in range(4))]
            head = insert = 0
            stream = "[2:v]"
            for i, cut in enumerate(TAKES):
                offset, length = timing(cut)
                lo = head + offset
                graph.append(
                    f"[cut{i}]trim=start_frame={insert}:end_frame={insert+length},setpts=PTS-STARTPTS+{lo}/({FPS}*TB),scale=1920:1080[detail{i}]"
                )
                graph.append(
                    f"{stream}[detail{i}]overlay=enable='between(n,{lo},{lo+length-1})':eof_action=pass:repeatlast=0[edit{i}]"
                )
                stream = f"[edit{i}]"
                insert += length
                a, b = BOUNDS[cut]
                head += b - a
            ff(
                base + ["-i", str(args.context)],
                ";".join(graph),
                [stream, "2:a"],
                args.out / "in-context.mp4",
                head,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("frames", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--compare", type=Path, help="Previous faces.mp4")
    p.add_argument("--context", type=Path, help="Previous kanpai-anime.mp4")
    assemble(p.parse_args())

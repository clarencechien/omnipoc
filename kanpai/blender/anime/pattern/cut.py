"""Frame-aligned A/B, native cut and a six-up 3D head study."""

import json, subprocess, sys
from pathlib import Path
from PIL import Image

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "ensemble"), str(D.parent / "cycles")]
from beats import TAKES, BOUNDS, timing
from bones import FONT

BASE = D.parent / "atelier"
PREV = BASE / "four.mp4"


def ff(*opts):
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-y", *map(str, opts)], check=True)


def read(p):
    return json.loads(p.read_text())


def sheet(work):
    result = Image.new("RGB", (1536, 1024))
    for i, who in enumerate(("Lead", "Junior", "Senior", "Bob", "Pony", "Host")):
        with Image.open(work / "studies/28d" / (who + ".jpg")) as im:
            assert im.size == (1280, 720)
            face = im.crop((280, 0, 1000, 720)).resize((512, 512), Image.Resampling.LANCZOS)
            result.paste(face, (512 * (i % 3), 512 * (i // 3)))
    result.save(D / "heads.jpg", quality=96, subsampling=0)


def edit(work, dest=D, previous=PREV, label="參考圖對位建模", compare_crf=20, *, cast_frame=46):
    manifest = work / "takes.txt"
    manifest.write_text("".join(f"file '{cut}.mp4'\n" for cut in TAKES))
    movie = dest / "four.mp4"
    ff(
        "-f",
        "concat",
        "-safe",
        1,
        "-i",
        manifest,
        "-i",
        previous,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        movie,
    )
    graph = []
    for i, label in enumerate(("上一版", label)):
        graph.append(
            f"[{i}:v]scale=640:360:flags=lanczos,setsar=1,pad=640:408:0:48:0x151723,"
            f"drawtext=fontfile={FONT}:text='{label}':fontsize=21:fontcolor=white:x=(w-text_w)/2:y=11[v{i}]"
        )
    graph.append("[v0][v1]hstack=inputs=2:shortest=1[v]")
    ff(
        "-i",
        previous,
        "-i",
        movie,
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[v]",
        "-map",
        "1:a",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-crf",
        compare_crf,
        "-threads",
        3,
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        dest / "compare.mp4",
    )
    cast_photo(work, dest, cast_frame)


def cast_photo(work, dest, frame):
    ff(
        "-i",
        work / "28d.mp4",
        "-vf",
        f"select=eq(n\\,{frame-1})",
        "-frames:v",
        1,
        "-q:v",
        2,
        dest / "cast.jpg",
    )


def verify(path, w, h, previous=PREV):
    data = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(path)]
        )
    )
    video, audio = data["streams"]
    assert video["codec_type"] == "video" and audio["codec_type"] == "audio"
    assert (video["width"], video["height"]) == (w, h)
    assert int(video["nb_read_frames"]) == 523 and video["avg_frame_rate"] == "25/1"
    assert abs(float(video["duration"]) - 20.92) < 0.001
    assert abs(float(audio["duration"]) - 20.92) < 0.04

    def sound(p):
        return subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(p),
                "-map",
                "0:a",
                "-c",
                "copy",
                "-f",
                "hash",
                "-",
            ]
        )

    assert sound(path) == sound(previous)
    ff("-i", path, "-f", "null", "-")


def report(work, dest=D, base=BASE):
    old = read(base / "checks.json")
    records = {}
    for cut in TAKES:
        a, b = BOUNDS[cut]
        frames = read(work / (cut + "-contacts.json"))
        rig = read(work / (cut + "-audit.json"))
        assert len(frames) == b - a and rig["source_frames"] == TAKES[cut][2]
        assert max(rig["max_gap_mm"].values()) < 0.05
        assert not rig["lead_jaw_contacts"], rig["lead_jaw_contacts"]
        fit = read(work / (cut + "-fit.json"))
        assert fit.keys() == rig["actors"].keys()
        start, count = timing(cut)
        probes = {}
        for f, row in enumerate(frames, 1):
            close = start <= f - 1 < start + count
            assert row["camera"] == ("Detail" if close else "Master")
            assert row["spp"] == (3 if close else 2)
            assert set(row["contacts"]) == {"Strands " + actor for actor in fit}
            for who, detail in row["contacts"].items():
                assert len(detail[1]) == 5
                if len(detail) == 3:
                    probes.setdefault(f, {})[who] = detail[2]
        pairs = {
            f: {base.name: v[base.name], dest.name: probes[int(f)]["Strands Lead"]}
            for f, v in old[cut]["lead_same_frames"].items()
        }
        records[cut] = dict(
            frames=len(frames),
            closeups=count,
            rig=rig,
            fit=fit,
            hair_probes=probes,
            lead_same_frames=pairs,
        )
    for name in (base.name, dest.name):
        print(
            name,
            [
                sum(v[name][i] for row in records.values() for v in row["lead_same_frames"].values())
                for i in (0, 1)
            ],
        )
    verify(dest / "four.mp4", 1280, 720, base / "four.mp4")
    verify(dest / "compare.mp4", 1280, 408, base / "four.mp4")
    (dest / "checks.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    sheet(work)
    edit(work)
    report(work)

"""Extract the short, approved shot 03 from an alternate without recompression."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from recut import FF, TAG, FPS, FIRST, LAST, LENGTH, copy_range, load, locked_chapter
from edit import frame_hashes, sound
from spool import digest


def publish(movie, welcome, output):
    meta, offset = load(movie)
    take, _ = load(welcome)
    edit = meta["alternate"]
    if (
        not meta["master"] or take["shots"] != [TAG] or take["reference"]
        or take["sha256"] != edit["welcome"] or sound(welcome) != take["soundtrack"]
        or edit["insert_frames_inclusive"] != [FIRST, LAST]
    ):
        raise ValueError("Expected the full recut and the matching welcome take")
    if output.suffix != ".mp4" or output.exists() or output.with_suffix(".json").exists():
        raise ValueError("Choose a new MP4 name")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        picture = Path(folder) / "picture.mp4"
        clip = Path(folder) / "clip.mp4"
        copy_range(movie, offset, LENGTH[TAG], picture)
        # Use the already-trimmed audition AAC. The complete film keeps its original audio.
        subprocess.run(
            FF + [
                "-i", str(picture), "-i", str(welcome),
                "-map", "0:v:0", "-map", "1:a:0",
                "-map_chapters", "-1", "-map_metadata", "-1",
                "-c", "copy", "-video_track_timescale", "12800",
                "-metadata", "title=乾杯クエスト | 預留的座位",
                "-movflags", "+faststart", str(clip),
            ], check=True,
        )
        if frame_hashes(picture) != frame_hashes(clip):
            raise ValueError("Pictures changed during audio mux")
        info = dict(
            shots=[TAG], frames=LENGTH[TAG], fps=FPS, start=offset,
            bytes=clip.stat().st_size, sha256=digest(clip), soundtrack=sound(clip),
            original=edit["original"], welcome=take["sha256"], alternate=meta["sha256"],
            ffmpeg=subprocess.check_output(FF[:1] + ["-version"], text=True).split()[2],
        )
        side = clip.with_suffix(".json")
        side.write_text(json.dumps(info, indent=2) + "\n")
        locked_chapter(clip, edit["original"], take["sha256"], take["soundtrack"])
        clip.rename(output)
        side.rename(output.with_suffix(".json"))
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alternate", type=Path)
    parser.add_argument("welcome", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    print(publish(options.alternate, options.welcome, options.output))

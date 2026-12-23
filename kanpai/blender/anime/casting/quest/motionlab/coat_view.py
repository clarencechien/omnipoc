"""Repeat the hand and coat detail with one camera, one light rig and one background."""

import argparse
from pathlib import Path
import subprocess
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_swing import performance, dress
from stage import setup, lamp, point_camera
from studio import shoot
from shoulder import caption
import tailoring
import textiles


def render(work, output, before, offset, samples):
    folder = work if before else work / "layers"
    t = performance(folder, "30a", "Lead", before)
    scene, cam = setup("30a", (0.19, 0.32, 0.46), -0.38)
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene["glow"] = 0.11
    actor = dress(scene, folder, t)
    textiles.apply(actor, work / "textiles")
    scene.frame_set(63)
    mat = t.world[62]

    def pos(x, y, z):
        return mat[:3, :3] @ np.array([x, y, z]) + mat[:3, 3]

    at = pos(0.222, 0.037, 0.761)
    lamp(scene, "Top", pos(1.10, -1.38, 1.98), at, 111, (1.52, 1.65), (1, 0.81, 0.70))
    lamp(scene, "Fill", pos(-0.61, -1.45, 0.848), at, 44, (1.35, 1.53), (0.73, 0.84, 1.0))
    lamp(scene, "Edge", pos(0.37, 1.36, 1.59), at, 91, (0.71, 1.9), (1.0, 0.82, 0.64))
    point_camera(cam, pos(0.222 + offset, -1.03, 0.68), at, 122.0, 10.0)
    cam.data.dof.use_dof = False
    bpy.context.view_layer.update()
    shoot(scene, output, 576, 576)


def panel(left, right, dest):
    labels = [
        caption("手指為什麼會穿進西裝？", 24, 26, 36, bold=True),
        caption("乾杯クエスト   /   第 30a 鏡    第 63 格", 739, 37, 23, "bdcdd5"),
        caption("校正前    指尖穿入左前片", 22, 684, 25, "f4c282", True),
        caption("校正後    上臂向外轉 2.15°", 614, 684, 25, "7de0cc", True),
        caption(
            "同一個手型與鏡位。整條左臂隨肩關節轉動，再用新姿勢重算衣服。", 23, 741, 21, "c3d1d8"
        ),
    ]
    graph = (
        "[0:v]format=rgb24,pad=592:576:0:0:0x101e28[l];[l][1:v]hstack,pad=1216:788:24:86:0x101e28,"
        + ",".join(labels)
    )
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-threads",
            "1",
            "-i",
            left,
            "-threads",
            "1",
            "-i",
            right,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            graph,
            "-frames:v",
            "1",
            "-threads",
            "1",
            dest,
        ],
        check=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--offset", type=float, default=0.0)
    p.add_argument("--samples", type=int, default=24)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    tailoring.install()
    left, right = [args.work / ("coat-" + key + ".png") for key in ("before", "after")]
    render(args.work, left, True, args.offset, args.samples)
    render(args.work, right, False, args.offset, args.samples)
    panel(left, right, args.dest)

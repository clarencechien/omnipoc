"""Silent, synchronous second camera for the 30a contact review.

The only model edits are identifying colours on the shoe uppers. Both lanes
use their actual rig, heel and sole geometry in a common orthographic view.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import source
from apply_take import load, source_digest
from stride_stage import read, sha
from actor import Actor
from performer import bake
from lasts import pair
from shapes import material
from scenery import Parts
from stage import setup
from studio import shoot

WIDTH, HEIGHT = 1280, 360
ANGLE = np.deg2rad(-61.2)
RIGHT = np.array([np.cos(ANGLE), np.sin(ANGLE), 0.0])
SIZE = 2.2
MARKS = {"Pony": "d56831", "Lead": "106273"}


def ground():
    stone = material("Stone", "d5d1c9", 0.81)
    ink = material("Ten centimetres", "b2afa7", 0.85)
    p = Parts()
    p.box(stone, (0, 0, -0.0065), (14, 14, 0.02))
    for x in np.arange(-6, 6, 0.10):
        p.box(ink, (x, 0, 0.00351), (0.0018, 12, 0.00002))
        p.box(ink, (0, x, 0.00352), (12, 0.0018, 0.00002))
    for obj in p.bake("Ruler"):
        obj.rotation_euler[2] = ANGLE


def bind(s, t, dx, finish):
    t.world[:, :3, 3] += dx * RIGHT
    a = Actor(t.who, shot=t.shot)
    bake(a, t, props=False)
    before = set(s.objects)
    pair(a)
    uppers = 0
    for o in s.objects:
        if o in before or o.type != "MESH":
            continue
        if o.name.startswith(("Shoe upper.", "Ankle", "Bit loafer", "Oxford")):
            o.data.materials[0] = finish
            uppers += 1
    if uppers < 2:
        raise ValueError("No visible shoe uppers")


def stage(original, work, spp):
    scene, cam = setup("30a", (0.41, 0.48, 0.54), -0.15)
    scene.cycles.device = "CPU"
    scene.cycles.samples = spp
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.render.use_motion_blur = False
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2 * SIZE
    cam.data.dof.use_dof = False
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (0, 0, ANGLE)
    poses = {}
    roots = []
    materials = {k: material(k + " | leather", c, 0.44, coat=0.21) for k, c in MARKS.items()}
    actors = read(work / "stride-group.json")["actors"]
    for lane, base, offset in [("before", original, -0.5), ("after", work, 0.5)]:
        poses[lane] = {}
        for who, finish in materials.items():
            t = load(source(base, "30a", who), base)
            poses[lane][who] = source_digest(t)
            if poses[lane][who] != actors[who]["source" if lane == "before" else "pose"]:
                raise ValueError(f"Wrong actor {who} in {lane}")
            roots.append(t.world_at("Pelvis").copy())
            bind(scene, t, offset * SIZE, finish)
    ground()
    scene["glow"] = 0.0
    light = bpy.data.lights.new("Overcast", "SUN")
    light.angle = 0.42
    light.energy = 1.95
    light.color = (1.0, 0.93, 0.8)
    sun = bpy.data.objects.new("Yokocho", light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (0.37, 0.285, ANGLE)
    mean = np.mean(roots, axis=0)
    travel = np.linspace(mean[0], mean[-1], 72)
    travel[:, 2] = 4.19
    return scene, cam, travel, poses


def render(original, work, dest, samples, still):
    scene, cam, travel, poses = stage(original, work, samples)

    def frame(i, img):
        scene.frame_set(i)
        cam.location = travel[i - 1]
        bpy.context.view_layer.update()
        shoot(scene, img, WIDTH, HEIGHT, denoise=True)
        print("OVERHEAD", i, flush=True)

    dest = dest.resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if still:
        if not 1 <= still <= 72 or dest.suffix != ".png":
            raise ValueError("Choose a frame from 1 through 72 and a PNG destination")
        frame(still, dest)
        return
    if dest.suffix != ".mp4" or samples < 8:
        raise ValueError("Expected a movie at 8 samples per pixel or higher")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        img = Path(tmp) / "sample.png"
        result = Path(tmp) / "proof.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-n",
            "-threads",
            "1",
            "-f",
            "image2pipe",
            "-framerate",
            "25",
            "-c:v",
            "png",
            "-i",
            "pipe:0",
            "-an",
            "-filter_threads",
            "1",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-crf",
            "10",
            "-preset",
            "fast",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_range",
            "tv",
            "-movflags",
            "+faststart",
            str(result),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for i in range(1, 73):
                frame(i, img)
                proc.stdin.write(img.read_bytes())
            proc.stdin.close()
            if proc.wait():
                raise ValueError("Overhead encoder failed")
        result.replace(dest)
    info = dict(
        shot="30a",
        frames=72,
        fps=25,
        pose=poses,
        renderer="CYCLES",
        device="CPU",
        camera="orthographic",
        lane_width_m=SIZE,
        shoe_colours=MARKS,
        grid_mm=100,
        dimensions=[WIDTH, HEIGHT],
        samples=samples,
        sha256=sha(dest),
    )
    dest.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("original", "work", "dest"):
        p.add_argument(key, type=Path)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--still", type=int)
    render(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))

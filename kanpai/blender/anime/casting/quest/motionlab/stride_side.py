"""Shoot the released and edited river walks together from a low side angle.

Both lanes get the same orthographic projection, world-space floor, timing
and light. No motion blur, so heel and toe contacts remain visible on pause.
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
from stride_stage import POSE, read, sha
from stride_take import RELEASE, LANDINGS
from plant import gaps
from motion_guide import source
from apply_take import load, source_digest
from check_swing import dress
from shapes import material
from scenery import Parts
from stage import setup
from studio import shoot
import tailoring

WIDTH, HEIGHT = 1280, 360
LANE, PITCH, FLOOR = 1.1, 6.0, -0.002
FRAMES = 64


def ground():
    stone = material("Studio floor", "b5b6ae", 0.74)
    ink = material("Ten centimetres", "8e958d", 0.8)
    wall = material("Cove", "bdcac9", 0.81)
    p = Parts()
    p.box(stone, (0, 0, FLOOR - 0.05), (12, 9, 0.10))
    p.box(wall, (0, 1.24, 1.98), (12, 0.04, 4.0))
    for x in np.arange(-5, 5, 0.1):
        p.box(ink, (x, 0, FLOOR + 0.00001), (0.0025, 3, 0.00002))
    p.bake("Ruler")


def side_lights(scene):
    for name, power, color, rot in (
        ("Window", 2.36, (1.0, 0.89, 0.76), (0.61, -0.31, 0.0)),
        ("Sky", 1.36, (0.67, 0.85, 1.0), (-0.87, 0.28, 0.0)),
    ):
        lamp = bpy.data.lights.new(name, "SUN")
        lamp.angle = 0.35
        lamp.energy = power
        lamp.color = color
        ob = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(ob)
        ob.rotation_euler = rot


def stage(original, work, tmp, samples):
    scene, cam = setup("23", (0.40, 0.50, 0.54), -0.02)
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.render.use_motion_blur = False
    scene["glow"] = 0.0
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2 * LANE
    cam.data.dof.use_dof = False
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (np.deg2rad(90 - PITCH), 0, 0)
    tailoring.install()
    poses = {}
    roots = []
    with np.load(original / "soles.npz") as z:
        soles = dict(z)
    import stride_cuff

    for lane, base, sign, expected in (("before", original, -1, RELEASE), ("after", work, 1, POSE)):
        t = load(source(base, "23", "Lead"), base)
        if source_digest(t) != expected:
            raise ValueError(f"Different performance in {lane}")
        z = gaps(t, soles)[:, :FRAMES]
        double = (np.flatnonzero((z < 0.003).all(0)) + 1).tolist()
        if (
            double != (LANDINGS if sign > 0 else [])
            or np.min(z) < 0.0
            or np.min(z, axis=0).max() >= 0.003
        ):
            raise ValueError("Check the support reference")
        poses[lane] = dict(pose=expected, double=double, gap_mm=(z.T * 1000).round(4).tolist())
        roots.append(t.world.copy())
        # Move the entire rig, never individual shoes or knees.
        t.world[:, 0, 3] += sign * LANE * 0.5
        dest = tmp / lane
        dest.mkdir()
        if lane == "after":
            stride_cuff.install()
        dress(scene, dest, t)
        poses[lane]["cloth"] = read(dest / "cloth/23-Lead.json")
    if not np.array_equal(*roots):
        raise ValueError("Walking paths changed")
    ground()
    side_lights(scene)
    positions = roots[0][:FRAMES, :3, 3].copy()
    positions[:, 0] += 0.09
    positions[:, 1] -= 3.4
    positions[:, 2] = 0.190 + 3.4 * np.tan(np.deg2rad(PITCH))
    return scene, cam, positions, poses


def render(original, work, dest, samples, still):
    if samples < 8 or dest.suffix != (".png" if still else ".mp4"):
        raise ValueError("Check samples and extension")
    if still and not 1 <= still <= FRAMES:
        raise ValueError("Frame outside the comparison range")
    dest = dest.resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as root:
        tmp = Path(root)
        scene, cam, travel, poses = stage(original, work, tmp, samples)

        def frame(i, img):
            scene.frame_set(i)
            cam.location = travel[i - 1]
            bpy.context.view_layer.update()
            shoot(scene, img, WIDTH, HEIGHT, denoise=True)
            print("SIDE", i, flush=True)

        if still:
            frame(still, dest)
            return
        img = tmp / "frame.png"
        result = tmp / "side.mp4"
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
            "-vcodec",
            "png",
            "-i",
            "-",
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
            for i in range(1, FRAMES + 1):
                frame(i, img)
                proc.stdin.write(img.read_bytes())
            proc.stdin.close()
            if proc.wait():
                raise ValueError("Side encoder failed")
        result.replace(dest)
    info = dict(
        shot="23",
        frames=FRAMES,
        fps=25,
        pose=poses,
        renderer="CYCLES",
        device="CPU",
        camera="orthographic",
        pitch_deg=PITCH,
        lane_width_m=LANE,
        grid_mm=100,
        ankle_fit=sha(Path(__file__).with_name("stride_cuff.py")),
        dimensions=[WIDTH, HEIGHT],
        samples=samples,
        sha256=sha(dest),
    )
    dest.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("original", "work", "dest"):
        p.add_argument(key, type=Path)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--still", type=int)
    render(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))

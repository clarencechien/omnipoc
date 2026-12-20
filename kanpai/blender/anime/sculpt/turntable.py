"""Open the packed Lead.blend with Blender, validate the action and film it."""

import bpy
import sys
import subprocess
import tempfile
from pathlib import Path
from math import isclose

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from exposure import render


def verify(scene):
    axis = scene.objects["Turntable / camera"]
    ctrl = scene.objects["Face controls"]
    assert scene.frame_end == 150 and scene.render.fps == 25

    def key(name, label):
        obj = next(o for o in scene.objects if o.name.startswith(name))
        return obj.data.shape_keys.key_blocks[label].value

    values = []
    for i in range(1, 152):
        scene.frame_set(i)
        angle = axis.rotation_euler.z
        for part in ("Head /", "Lip seam"):
            assert (
                abs(
                    key(part, "Cheek raise and smile" if part == "Head /" else "Corner pull")
                    - ctrl["smile"]
                )
                < 1e-5
            )
        for side in ("L", "R"):
            for lid in ("Upper lid.", "Lower lid.", "Lash line."):
                closed = sum(j * key(lid + side, "Closed %d" % j) / 6 for j in range(1, 7))
                assert abs(closed - ctrl["blink"]) < 1e-5
            eye = scene.objects["Eye." + side]
            assert (
                abs(eye.rotation_euler.z - ctrl["look_x"] * 0.30 + (0.084 if side == "L" else -0.084))
                < 1e-5
            )
            assert abs(eye.rotation_euler.x + ctrl["look_up"] * 0.21 + 0.017) < 1e-5
        assert abs(scene.objects["Brow arch"].location.z - 0.036 * ctrl["brows"]) < 1e-5
        values.append((angle, ctrl["blink"], ctrl["smile"], scene.objects["Smile corner"].location.z))
    assert all(a[0] >= b[0] for a, b in zip(values, values[1:]))
    assert isclose(values[75][0], -3.14159265, abs_tol=1e-4)
    assert isclose(values[-1][0], -6.28318531, abs_tol=1e-4)
    assert values[8][1] > 0.999 and values[124][1] > 0.999
    assert values[21][2] > 0.97 and values[21][3] - values[0][3] > 0.025
    assert all(abs(a - b) < 1e-4 for a, b in zip(values[0][1:], values[-1][1:]))
    for ob in [*bpy.data.objects, *bpy.data.shape_keys]:
        if ob.animation_data:
            assert all(fc.driver.is_valid for fc in ob.animation_data.drivers), ob.name
    scene.frame_set(1)
    print("Verified 150 frames and loop endpoint", flush=True)


def film(scene, dest):
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.cycles.samples = 10
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        for frame in range(1, 151):
            scene.frame_set(frame)
            render(scene, work / f"{frame:03d}.png")
            print("EXPOSED", frame, flush=True)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                "25",
                "-i",
                str(work / "%03d.png"),
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-preset",
                "slow",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "15",
                "-movflags",
                "+faststart",
                str(dest),
            ],
            check=True,
        )


if __name__ == "__main__":
    scene = bpy.context.scene
    verify(scene)
    if "--" in sys.argv:
        film(scene, Path(sys.argv[sys.argv.index("--") + 1]).resolve())

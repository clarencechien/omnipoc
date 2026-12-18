"""Temporary Workbench light rigs. No installation in the user's preferences."""

from tempfile import TemporaryDirectory
from pathlib import Path
import bpy
from mathutils import Vector

# Ambient then (direction, colour, wrap, highlight).
BAR = (
    (0.122, 0.068, 0.088),
    ((-0.65, 0.82, 0.70), (1.05, 0.69, 0.38), 0.45, 0.13),
    ((0.62, 0.28, 0.73), (0.41, 0.37, 0.42), 0.52, 0.045),
    ((0.35, 0.53, -0.98), (1.75, 0.60, 0.21), 0.21, 0.29),
    ((-0.87, -0.14, -0.76), (0.57, 0.55, 0.78), 0.22, 0.16),
)
DAY = (
    (0.14, 0.16, 0.23),
    ((0.98, 0.72, 0.42), (1.15, 0.92, 0.68), 0.39, 0.14),
    ((-0.86, 0.23, 0.84), (0.35, 0.43, 0.5), 0.6, 0.025),
    ((0.68, 0.64, -0.8), (1.6, 1.23, 0.81), 0.14, 0.34),
    ((-0.67, 0.29, -0.85), (0.32, 0.40, 0.65), 0.32, 0.12),
)
NIGHT = (
    (0.066, 0.081, 0.15),
    ((-0.65, 0.6, 0.34), (0.53, 0.65, 1.12), 0.25, 0.09),
    ((0.45, 0.15, 0.73), (0.17, 0.21, 0.29), 0.68, 0.025),
    ((0.73, 0.87, -0.96), (2.1, 1.12, 0.38), 0.22, 0.38),
    ((-0.82, 0.14, -0.82), (0.61, 0.80, 1.32), 0.11, 0.28),
)


def setup_light(scene):
    conf = {"30b": NIGHT, "19": DAY}.get(scene.name, BAR)
    text = ["version 1"]

    def vec(key, coords):
        text.extend(f"{key}.{axis} {c:.6f}" for axis, c in zip("xyz", coords))

    vec("light_ambient", conf[0])
    for i, (direction, color, smooth, glint) in enumerate(conf[1:]):
        k = f"light[{i}]"
        text.extend([k + ".flag 1", k + f".smooth {smooth:.6f}"])
        vec(k + ".col", color)
        vec(k + ".spec", Vector(color) * glint)
        vec(k + ".vec", Vector(direction).normalized())
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / ("Kanpai" + scene.name + ".sl")
        f.write_text("\n".join(text) + "\n")
        lib = bpy.context.preferences.studio_lights
        light = lib.get(f.name) or lib.load(str(f), "STUDIO")
        sh = scene.display.shading
        sh.studio_light = light.name
        sh.show_specular_highlight = True
        sh.curvature_ridge_factor = 0.08
        sh.curvature_valley_factor = 0.85

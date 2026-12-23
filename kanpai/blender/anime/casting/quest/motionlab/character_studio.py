"""CPU-only cast photography. Offset units are fractions of the original lens width."""

import argparse, sys
from pathlib import Path

M = Path(__file__).resolve().parent
sys.path[:0] = [str(M), str(M.parent), str(M.parents[1])]
import bpy
import numpy as np
from studio import clear, configure, lamp, key, aim, shoot
from viewer import frames
from actor import Actor
from performer import lip_contact
from character import CharacterHead
from mathutils import Vector
from math import radians
from mathutils import Matrix

LENS = {
    "Lead": (0.061, -0.023, 1.024, 9, -1),
    "Junior": (0.017, -0.016, 0.954, -1, 0),
    "Senior": (-0.012, 0.005, 1.048, 1, 0),
    "Bob": (0.006, 0.005, 0.993, 3, 1),
    "Pony": (-0.002, 0.002, 0.985, 6, -1),
    "Host": (-0.004, -0.019, 1.034, 4, 0),
}


def fabric():
    # The ribbed knit should carry the colour of the original drawing
    # without sampling a sparkling bump at distances under one pixel.
    for m in bpy.data.materials:
        if m.get("weave") != "jersey":
            continue
        for node in m.node_tree.nodes:
            if node.type == "VALTORGB":
                for el in node.color_ramp.elements:
                    el.color = tuple(np.array(el.color) * [1.06, 0.94, 0.72, 1])
            if node.type == "BUMP":
                node.inputs["Strength"].default_value *= 0.39


def lights(s, center, scale):
    fabric()
    key(s, center, scale)
    lamp(
        s,
        "Silk",
        center + [0, -0.56 * scale, 0.13 * scale],
        center,
        3.15 * scale**2,
        0.68 * scale,
        (1, 0.78, 0.49),
    )
    for o in s.objects:
        if o.type != "LIGHT":
            continue
        if o.name.startswith(("Wrap", "Halo")):
            o.location += Vector((-0.078 * scale, 0, 0.053 * scale))
            o.data.energy *= 1.4
            aim(o, center)
        if o.name == "Window":
            o.data.size *= 1.14
    for node in s.world.node_tree.nodes:
        if node.type == "VALTORGB":
            for e in node.color_ramp.elements:
                r, g, b, a = e.color
                e.color = (1.14 * r, 0.87 * g, 0.68 * b, a)


def pose(s, a, where):
    frames(s, a, where, 1.0)
    c = a.ctrl
    if where == "cast":
        x, z, k, degrees, tilt = LENS[a.who]
        sc = s.camera.data.ortho_scale
        s.camera.location.x += sc * x
        s.camera.location.z += sc * z
        s.camera.data.ortho_scale *= k
        # Turn the torso without swinging the face away from its mark.
        a.rig.rotation_euler.z -= radians(degrees)
        p = a.rig.pose.bones["Skull"]
        rest = p.bone.matrix_local.to_3x3()
        correction = Matrix.Rotation(radians(degrees), 3, "Z") @ Matrix.Rotation(
            radians(tilt), 3, "Y"
        )
        p.rotation_quaternion = (
            rest.inverted() @ correction @ rest @ p.rotation_quaternion.to_matrix()
        ).to_quaternion()
    c["press"] = float(c["jaw"] == 0)
    for i in "lr":
        c["close_" + i] = c["blink"]
        c["squeeze_" + i] = c["cheek"]
        c["apple_" + i] = c["cheek"]
        c["inner_" + i] = 0.042
        c["outer_" + i] = 0.105
    c.update_tag()
    s.frame_set(s.frame_current)


def build(folder, name, samples, width, expressions=False):
    s = clear()
    configure(s, samples)
    s.cycles.device = "CPU"
    a = Actor(name, detail=1).setup(head_type=CharacterHead)
    lights(s, a.xyz(a.block.head), a.scale * a.block.zoom * 1000)
    lip_contact(a)
    poses = ["cast"]
    if expressions and not a.male:
        poses += ["soft:0", "open:0", "laugh:-28" if name == "Bob" else "laugh:-27"]
    for where in poses:
        pose(s, a, where)
        path = folder / (name + "-" + where.replace(":", "-") + ".jpg")
        shoot(s, path, width, width, quality=98)
        print("EXPOSED", path, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("names", nargs="*")
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--expressions", action="store_true")
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    opt.folder.mkdir(exist_ok=True, parents=True)
    for name in opt.names or LENS:
        build(opt.folder, name, opt.samples, opt.width, opt.expressions)

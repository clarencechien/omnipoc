"""Non-destructive close-up sculpt on an animated lead. Keep the source shots intact."""

from pathlib import Path
import sys
import argparse
import bpy
import numpy as np


def points(data):
    p = np.empty((len(data), 3), "f")
    data.foreach_get("co", p.ravel())
    return p


def resculpt(ob, fn):
    m = ob.data
    if m.users > 1:
        ob.data = m.copy()
        m = ob.data
    values = points(m.vertices)
    fn(values)
    m.vertices.foreach_set("co", values.ravel())
    if m.shape_keys:
        for key in m.shape_keys.key_blocks:
            values = points(key.data)
            fn(values)
            key.data.foreach_set("co", values.ravel())
    m.update()


def structure(p):
    x, y, z = p.T
    z0 = z.copy()
    # Lengthen the lower facial third. Build a chin plane behind the lower lip.
    f = np.clip((-z - 0.082) / 0.14, 0, 1)
    x *= 1 - 0.054 * f
    z -= f * f * 0.011
    y -= (0.011 * np.exp(-(((z0 + 0.201) / 0.029) ** 2)) + 0.005 * f) * np.clip(
        (-y - 0.02) / 0.096, 0, 1
    )
    # A deeper corner on the near side and a steeper lift on the opposite side.
    q = np.clip(-y * 9, 0, 1) * np.exp(-(((z0 + 0.123) / 0.041) ** 2))
    edge = np.exp(-(((np.abs(x) - 0.071) / 0.022) ** 2))
    z += q * (
        (0.004 + 0.026 * x) * edge
        + 0.046 * x
        + 0.004 * (abs(x) / 0.076) ** 2 * np.exp(-((x / 0.096) ** 6))
    )
    y += q * (0.006 * edge - 0.006 * np.exp(-(((abs(x) - 0.092) / 0.021) ** 2)))
    x *= 1 - 0.078 * q


def refine(scene):
    head = next(q for q in scene.objects["Lead.Head"].children if q.name.startswith("Portrait"))
    if head.get("refined"):
        return
    head["refined"] = True
    head.scale.x *= 0.978
    head.scale.z *= 1.032
    for o in head.children_recursive:
        name = o.name.split(".")[0]
        if name in {"Face", "Teeth", "Mouth", "Tongue"}:
            resculpt(o, structure)
            if name == "Teeth":

                def arch(p):
                    a = p.reshape(3, -1, 3)
                    t = np.linspace(0, np.pi, a.shape[1])
                    crown = np.cos(4 * np.pi * np.cos(t)) ** 12
                    a[:, :, 1] += 0.0014 * crown
                    a[2, :, 2] += 0.00155 * crown + 0.0003

                resculpt(o, arch)
        if name == "Brow":
            # Offset each inner brow independently. Lift one tail when he notices a friend.
            sign = np.sign(np.mean(points(o.children[0].data.vertices)[:, 0]))
            o.delta_location.z = -0.009 if sign < 0 else -0.002
            o.delta_rotation_euler.y = -0.065 * sign
        if name == "Sclera":
            o["optics"][3] = 1.7
        if name == "Lid pivot":
            o.delta_scale.z = 1.35
        if name == "Eyelid":

            def socket(p):
                t = np.arange(len(p)) % 6 / 5
                p[:, 2] += 0.35 * (p[:, 2] + 0.010) * (1 - t) ** 1.6
                p[:, 1] += 0.0044 * np.sin(t * np.pi)

            resculpt(o, socket)
        if name == "Gaze":
            o.delta_location.z = 0.002
            o.delta_location.x = 0.002
        if name == "Coiffure":
            o.scale = (0.992, 0.993, 0.984)
        if name == "Hair fibres":
            o.scale.z = 1.015
    if scene.name == "30b":
        # The longer chin needs more clearance when looking down. Lower
        # the front of the knit, open the wrap and leave its rear knot fixed.
        for obj in scene.objects:
            if not obj.name.startswith("Cashmere") or obj.data.shape_keys:
                continue

            def clearance(p):
                x, y, z = p.T
                front = np.clip((-y + 0.03) / 0.182, 0, 1)
                side = np.clip((-y + 0.085) / 0.168, 0, 1)
                z -= 0.038 * front**2
                y -= 0.027 * side**2
                x *= 1 + 0.044 * side

            resculpt(obj, clearance)
    scene.frame_set(scene.frame_current)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=Path, default=Path(__file__).resolve().parent / "shots")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="+", default=["11", "19", "28d", "30b"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.out.mkdir(exist_ok=True, parents=True)
    for cut in args.only:
        src = (args.shots / (cut + ".blend")).resolve()
        dst = (args.out / (cut + ".blend")).resolve()
        if src == dst:
            parser.error("Choose an output folder distinct from the input folder")
        bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False)
        refine(bpy.context.scene)
        bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True)

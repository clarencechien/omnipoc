from pathlib import Path
import sys, argparse

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent)]
import bpy
import numpy as np
from math import pi
from anatomy import Pose, makeup, shell
from forms import S, colors, grain, material, mesh, obj, patch, pigment, tube
from details import features, lashes, oral
from style import complexion, tailoring, tavern
from math import radians as rad
from mathutils import Vector


def palette():
    m = {
        name: material(name, rgb, r, ss)
        for name, rgb, r, ss in [
            ("Face", (0.62, 0.304, 0.164), 0.46, 0.21),
            ("Ear", (0.65, 0.233, 0.118), 0.49, 0.35),
            ("Shadow", (0.115, 0.028, 0.012), 0.65, 0.12),
            ("Mouth", (0.063, 0.008, 0.006), 0.69, 0),
            ("Tongue", (0.52, 0.102, 0.071), 0.4, 0.22),
            ("Brow", (0.034, 0.013, 0.008), 0.51, 0),
            ("Tortoise", (0.038, 0.014, 0.009), 0.205, 0),
            ("Gold", (0.78, 0.49, 0.188), 0.29, 0),
            ("Hair", (0.025, 0.009, 0.003), 0.44, 0),
            ("Skin", (0.51, 0.216, 0.109), 0.53, 0.21),
            ("Shirt", (0.83, 0.741, 0.63), 0.65, 0),
            ("Coat", (0.027, 0.038, 0.069), 0.68, 0),
            ("Tie", (0.17, 0.012, 0.019), 0.53, 0),
        ]
    }
    m["Gold"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.76
    skin = m["Face"]
    pigment(skin)
    grain(skin, 183, 0.00025, 0.21)
    return m


def make(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    root = obj("Portrait")
    root.scale = (S,) * 3
    head = obj("Head turn", None, root)
    head.scale = (1.085, 1.025, 1.018)
    mats = palette()
    pts, faces, tags, seams = shell(p, True)
    skin = mesh("Face", head, pts, faces, mats["Face"], 1)
    colors(skin.data, makeup(pts, tags))
    complexion(skin, pts)
    patch("Cavity", head, oral(seams[0], p), mats["Mouth"], 1, False)
    for s in [-1, 1]:
        arc = lashes(seams[s])
        tube(
            "Lash",
            head,
            arc,
            0.14 + 1.1 * np.sin(np.linspace(0, pi, len(arc))),
            mats["Brow"],
            False,
            7,
        )
    eyes, brows, tongue = features(head, mats)
    for s, eye, b in zip([-1, 1], eyes, brows):
        eye.rotation_euler.z = p.gaze - 0.05 * s
        eye.rotation_euler.x = -p.up
        b.location.z = p.brow * 9 + 4 * p.skew * s
    tongue.location.z -= 9 * p.jaw
    tailoring(root, mats)
    return sc, root, head, mats


def studio(sc, args):
    sc.world = bpy.data.worlds.new("Air")
    sc.world.color = (0.043, 0.055, 0.082)

    def aim(ob, at, target):
        ob.location = Vector(at) * S
        ob.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()

    cam = obj("Portrait 80", bpy.data.cameras.new("Lens"))
    cam.data.lens = 67
    cam.data.clip_start = 0.01
    aim(cam, (0, -1660, 26), (0, 0, -79))
    sc.camera = cam
    for name, at, size, watts, color in [
        ("Key", (-460, -580, 550), 342, 8.7, (1, 0.768, 0.567)),
        ("Fill", (510, -424, 145), 615, 2.45, (0.58, 0.728, 1.0)),
        ("Edge", (-420, 295, 405), 209, 17, (1, 0.478, 0.172)),
        ("Sky", (490, 260, 490), 277, 17, (0.51, 0.665, 1.0)),
        ("Silk", (0, -554, -294), 420, 0.82, (1, 0.65, 0.46)),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy = 0.31 * watts
        light.color = color
        light.shape = "DISK"
        light.size = size * S
        aim(obj(name, light), at, (0, 0, 0))
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.cycles.sample_clamp_indirect = 3
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * 1.125)
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"


def output(s, args):
    if args.oidn:
        import tempfile
        import subprocess

        s.view_layers[0].cycles.denoising_store_passes = True
        s.use_nodes = True
        tree = s.node_tree
        inputs = next(q for q in tree.nodes if q.type == "R_LAYERS")
        with tempfile.TemporaryDirectory() as tmp:
            outfile = tree.nodes.new("CompositorNodeOutputFile")
            outfile.format.file_format = "OPEN_EXR"
            outfile.format.color_depth = "16"
            outfile.base_path = tmp
            outfile.file_slots.clear()
            for label in ["Albedo", "Normal"]:
                socket = outfile.file_slots.new(label)
                tree.links.new(inputs.outputs["Denoising " + label], socket)
            s.render.filepath = str(Path(tmp) / "raw.exr")
            s.render.image_settings.file_format = "OPEN_EXR"
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(s.render.filepath)
            w, h = image.size
            rgba = np.empty((h, w, 4), "f")
            image.pixels.foreach_get(rgba.ravel())
            rgb = np.ascontiguousarray(rgba[:, :, :3])
            raw, clean = Path(tmp) / "input.npy", Path(tmp) / "clean.npy"
            np.save(raw, rgb)
            tree.nodes.remove(outfile)
            for name in ["Albedo", "Normal"]:
                aux = bpy.data.images.load(str(next(Path(tmp).glob(name + "*.exr"))))
                guide = np.empty_like(rgba)
                aux.pixels.foreach_get(guide.ravel())
                np.save(Path(tmp) / (name + ".npy"), guide[:, :, :3].copy())
                bpy.data.images.remove(aux)
            subprocess.run(["python3", str(ROOT / "filter_passes.py"), str(tmp)], check=True)
            filtered = np.load(clean)
            rgba[:, :, :3] = 0.93 * filtered + 0.07 * np.minimum(rgb, filtered * 1.9 + 0.09)
            image.pixels.foreach_set(rgba.ravel())
            s.render.image_settings.file_format = "PNG"
            image.save_render(str(args.out.resolve()), scene=s)
            bpy.data.images.remove(image)
    else:
        s.render.filepath = str(args.out.resolve())
        bpy.ops.render.render(write_still=True)


def main(args):
    p = Pose(smile=0.93, jaw=0.94, upper=0.97, blink=0.32, skew=0.46) if args.laugh else Pose()
    if args.refine:
        if args.laugh:
            p.blink = 0.27
            p.up = 0.095
            p.gaze = 0.08
            p.brow = 0.56
        else:
            p.blink = 0.17
            p.up = 0.09
            p.gaze = -0.052
            p.skew = 0.77
            p.brow = 0.57
    sc, root, h, mats = make(p)
    from hair import groom

    groom(h, mats)
    studio(sc, args)
    if args.warm:
        tavern(sc)
    if args.refine:
        from beauty import refine

        refine(sc)
        sc.objects["Breath"].rotation_euler.z = rad(args.angle * 0.74)
    h.rotation_euler = (rad(args.tilt), rad(-7), rad(args.angle))
    output(sc, args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--warm", action="store_true")
    parser.add_argument("--refine", action="store_true")
    parser.add_argument("--oidn", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--angle", type=float, default=10)
    parser.add_argument("--tilt", type=float, default=-6)
    parser.add_argument("--laugh", action="store_true")
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--width", type=int, default=464)
    main(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))

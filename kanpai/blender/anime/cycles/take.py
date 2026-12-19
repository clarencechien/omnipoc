"""Render a deterministic Cycles exposure for every frame of the song edit."""

from pathlib import Path
import bpy, sys, time, argparse, subprocess, tempfile, json, ctypes as C
import numpy as np

D = Path(__file__).resolve().parent
ROOT = D.parent
sys.path[:0] = [str(D), str(ROOT / "hero"), str(ROOT / "ensemble"), str(ROOT)]
from stagecraft import configure
from fibers import Groom
from beats import TAKES, timing, BOUNDS


def output(s, dest, worker, tmp):
    s.render.filepath = str(tmp / "raw.exr")
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_depth = "16"
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(s.render.filepath)
    w, h = image.size
    rgba = np.ones((h, w, 4), "f")
    buf = np.empty((3, h, w, 3), "f")
    for i, label in enumerate(["raw", "Albedo", "Normal"]):
        path = next(tmp.glob(label + "*.exr"))
        aux = bpy.data.images.load(str(path)) if i else image
        aux.pixels.foreach_get(rgba.ravel())
        buf[i] = rgba[:, :, :3]
        if i:
            bpy.data.images.remove(aux)
        path.unlink()
    worker.stdin.write(buf)
    worker.stdin.flush()
    filtered = np.empty_like(buf[0])
    assert worker.stdout.readinto(filtered) == filtered.nbytes
    rgba[:, :, :3] = 0.94 * filtered + 0.06 * np.minimum(buf[0], filtered * 1.9 + 0.09)
    rgba[:, :, 3] = 1
    image.pixels.foreach_set(rgba.ravel())
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.color_mode = "RGB"
    image.save_render(str(dest.resolve()), scene=s)
    bpy.data.images.remove(image)


def expose(cut, args):
    bpy.ops.wm.open_mainfile(
        filepath=str((args.work / "shots" / (cut + ".blend")).resolve()), load_ui=False
    )
    s = bpy.context.scene
    configure(s, args.width, args.samples)
    path = args.out / cut
    path.mkdir(parents=True, exist_ok=True)
    start, count = timing(cut)
    a, b = BOUNDS[cut]
    lib = C.CDLL(str((args.work / "contact.so").resolve()))
    grooms = [
        Groom(o, lib, 6 if o.name == "Combed Lead" else 4)
        for o in list(s.objects)
        if "strands" in o
    ]
    s.view_layers[0].cycles.denoising_store_passes = True
    s.use_nodes = True
    tree = s.node_tree
    inputs = next(q for q in tree.nodes if q.type == "R_LAYERS")
    outfile = tree.nodes.new("CompositorNodeOutputFile")
    outfile.format.file_format = "OPEN_EXR"
    outfile.format.color_depth = "16"
    outfile.file_slots.clear()
    for label in ["Albedo", "Normal"]:
        socket = outfile.file_slots.new(label)
        tree.links.new(inputs.outputs["Denoising " + label], socket)
    cmd = ["python3", str(D / "filter_worker.py"), str(args.width), str(s.render.resolution_y)]
    with tempfile.TemporaryDirectory() as tmp, subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as worker:
        outfile.base_path = tmp
        for f in args.frames or range(1, b - a + 1):
            dest = path / f"{f:04}.png"
            if dest.exists():
                continue
            t = time.monotonic()
            s.camera = s.objects["Detail" if start <= f - 1 < start + count else "Master"]
            s.frame_set(1 + round((f - 1) * s.frame_end / (b - a)))
            dg = bpy.context.evaluated_depsgraph_get()
            contacts = {g.o.name: [g.count, g.set(dg, s.frame_current)] for g in grooms}
            tt = time.monotonic()
            print("GROOM", cut, f, round(tt - t, 2), contacts["Combed Lead"], flush=True)
            output(s, dest, worker, Path(tmp))
            dest.with_suffix(".json").write_text(json.dumps(contacts))
            print("EXPOSED", cut, f, round(time.monotonic() - t, 2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("cuts", nargs="+", choices=TAKES)
    p.add_argument("--work", type=Path, default=D)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--frames", type=int, nargs="+")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for cut in args.cuts:
        expose(cut, args)

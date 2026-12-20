"""Native resolution path trace using the final animated rigs and groom."""

from pathlib import Path
import bpy, sys, time, argparse, tempfile, subprocess, json, ctypes as C
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
from take import output
from beats import BOUNDS, timing
from stagecraft import configure
from groom720 import Hair, measure


def expose(args, cut):
    root = args.work.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(root / "shots" / f"{cut}.blend"), load_ui=False)
    s = bpy.context.scene
    s.frame_set(1)
    configure(s, 1280, 3)
    s.objects["Detail"].data.dof.aperture_fstop = 7.5
    lib = C.CDLL(str(root / "contact.so"))
    hair = [Hair(o, lib) for o in s.objects if "source" in o and o.type == "CURVES"]
    assert hair
    path = args.out / cut
    path.mkdir(parents=True, exist_ok=True)
    start, count = timing(cut)
    a, b = BOUNDS[cut]
    s.view_layers[0].cycles.denoising_store_passes = True
    s.use_nodes = True
    tree = s.node_tree
    inputs = next(q for q in tree.nodes if q.type == "R_LAYERS")
    outfile = tree.nodes.new("CompositorNodeOutputFile")
    outfile.format.file_format = "OPEN_EXR"
    outfile.format.color_depth = "16"
    outfile.file_slots.clear()
    for label in ["Albedo", "Normal"]:
        tree.links.new(inputs.outputs["Denoising " + label], outfile.file_slots.new(label))
    cmd = ["python3", str(D.parent / "cycles" / "filter_worker.py"), "1280", "720"]
    with tempfile.TemporaryDirectory() as tmp, subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as worker:
        outfile.base_path = tmp
        for f in args.frames or range(1, b - a + 1):
            dest = path / f"{f:04}.png"
            if dest.exists() and dest.with_suffix(".json").exists():
                continue
            t = time.monotonic()
            near = start <= f - 1 < start + count
            s.cycles.samples = args.samples or (3 if near else 2)
            s.camera = s.objects["Detail" if near else "Master"]
            # Evaluate the two preceding poses even when resuming mid-shot.
            for j in (max(1, f - 2), max(1, f - 1), f):
                s.frame_set(1 + round((j - 1) * s.frame_end / (b - a)))
                if j != f:
                    for g in hair:
                        x = np.array(g.o.matrix_world)[:3, 3]
                        g.previous = (x if g.previous is None else g.previous[1], x)
            if f == 1:
                for g in hair:
                    g.previous = None
            info = {}
            for g in hair:
                stats, p = g.frame(s)
                info[g.o.name] = [len(p) // 11, stats]
                if hasattr(g, "verified"):
                    info[g.o.name].append(g.verified)
                elif f in [1, 13, 35, 54, 64, 83, 105, 129, b - a]:
                    info[g.o.name].append(measure(lib, p, g.r))
            output(s, dest, worker, Path(tmp))
            dest.with_suffix(".json").write_text(
                json.dumps(dict(camera=s.camera.name, spp=s.cycles.samples, contacts=info))
            )
            print("EXPOSED", cut, f, round(time.monotonic() - t, 2), flush=True)
    for g in hair:
        g.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("cuts", nargs="+")
    p.add_argument("--work", type=Path, default=D)
    p.add_argument("--samples", type=int)
    p.add_argument("--frames", type=int, nargs="+")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for cut in args.cuts:
        expose(args, cut)

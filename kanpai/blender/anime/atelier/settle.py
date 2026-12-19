"""Optional bind relaxation for the new side part, before the usual dynamic solve."""

import sys, json, ctypes as C
from pathlib import Path
import bpy, numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "native"))
import render
from groom720 import solve, measure


def settle(o, lib):
    # Work in metres after applying the new, nonuniform head scale.
    scale = np.asarray(o.matrix_world.to_scale(), "f")
    attrs = o.data.attributes
    r = np.empty(len(o.data.points), "f")
    p = np.empty((len(r), 3), "f")
    attrs["position"].data.foreach_get("vector", p.ravel())
    attrs["radius"].data.foreach_get("value", r)
    p *= scale
    r *= scale.mean()
    original = p.copy()
    weights = np.ones_like(r)
    for _ in range(6):
        solve(lib, p, weights, r, 6)
    shift = np.linalg.norm(p - original, axis=1) * 1000
    attrs["position"].data.foreach_set("vector", (p / scale).ravel())
    o.data.update_tag()
    return dict(mean_mm=float(shift.mean()), max_mm=float(shift.max()))


class SettledHair(render.Hair):
    def __init__(self, o, lib):
        if o.name == "Strands Lead":
            self.shift = settle(o, lib)
        super().__init__(o, lib)


def test(work):
    lib = C.CDLL(str(work / "contact.so"))
    report = {}
    for cut, frames in json.loads((D.parent / "native/probes.json").read_text()).items():
        bpy.ops.wm.open_mainfile(filepath=str(work / "shots" / f"{cut}.blend"), load_ui=False)
        s = bpy.context.scene
        s.frame_set(1)
        obj = s.objects["Strands Lead"]
        hair = SettledHair(obj, lib)
        a, b = render.BOUNDS[cut]
        record = report[cut] = dict(displacement=hair.shift, probes={})
        for f in map(int, frames):
            hair.previous = None
            for j in (f - 2, f - 1, f):
                s.frame_set(1 + round((j - 1) * s.frame_end / (b - a)))
                if j != f:
                    x = np.array(obj.matrix_world)[:3, 3]
                    hair.previous = (x if hair.previous is None else hair.previous[1], x)
            stats, p = hair.frame(s)
            record["probes"][f] = measure(lib, p, hair.r)
        hair.close()
        print("RELAXED", cut, record, flush=True)
    (D / "relaxed.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(root).resolve()
    if not cuts:
        test(work)
    else:
        sys.path.insert(0, str(D))
        import film

        render.Hair = SettledHair
        for cut in cuts:
            film.movie(work, cut)

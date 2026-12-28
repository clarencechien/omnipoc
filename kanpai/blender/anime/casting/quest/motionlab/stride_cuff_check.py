"""Compare single-bone and blended socks against the same moving trouser mesh.

At each shutter sample the two cuffs are tested against the outer and inner faces
of the simulated trouser shell. Shoe uppers at the hem are outside this test.
"""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import load, source_digest
from check_swing import dress
from motion_guide import source
from studio import clear
from joints import point
from stride_clearance import SAMPLES
from stride_cuff import fit
from stride_stage import sha
import lasts
import tailoring


class Mesh:
    def __init__(self, obj):
        self.obj = obj
        self.faces = None
        for m in obj.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels

    def sample(self, graph):
        ob = self.obj.evaluated_get(graph)
        geo = ob.data
        p = np.empty((len(geo.vertices), 3), dtype=np.float32)
        geo.vertices.foreach_get("co", p.ravel())
        if self.faces is None:
            f = np.empty(len(geo.loop_triangles) * 3, dtype=np.int32)
            geo.loop_triangles.foreach_get("vertices", f)
            self.faces = f.reshape(-1, 3)
        self.xyz = point(np.asarray(ob.matrix_world), p)

    def tree(self, max_height=None):
        p = self.xyz
        tri = self.faces
        if max_height is not None:
            active = p[:, 2] <= max_height
            tri = tri[np.any(active[tri], axis=1)]
            keep, ix = np.unique(tri.ravel(), return_inverse=True)
            p = p[keep]
            tri = ix.reshape(-1, 3)
        return BVHTree.FromPolygons(p.tolist(), tri.tolist(), all_triangles=True)


def inspect(work, shot, who, dest, *, step=1):
    scene = clear()
    t = load(source(work, shot, who), work)
    tailoring.install()
    pair = {}
    previous = lasts.closed

    def probe(a, name, q, mat, weights, sub=1, paint=None):
        ob = previous(a, name, q, mat, weights, sub, paint)
        if name == "Ankle":
            s = weights[-2:]
            pts, w = fit(a.block.ankle, a.block.knee, s, q)
            new = previous(a, "Shin blend" + s, pts, mat, w, sub, paint)
            pair[s] = (Mesh(ob), Mesh(new))
        return ob

    lasts.closed = probe
    try:
        actor = dress(scene, work, t)
    finally:
        lasts.closed = previous
    if set(pair) != {".L", ".R"}:
        raise ValueError("Expected two ankle bridges")
    shell = Mesh(actor.surfaces["Trousers"])
    peak = 0.0
    hits = {"before": [], "after": []}
    samples = 0
    order = list(range(1, t.F + 1, step))
    for i in order:
        for dt in SAMPLES:
            frame = int(np.floor(i + dt))
            scene.frame_set(frame, subframe=float(i + dt - frame))
            graph = bpy.context.evaluated_depsgraph_get()
            shell.sample(graph)
            for bridges in pair.values():
                for b in bridges:
                    b.sample(graph)
            top = max(x.xyz[:, 2].max() for parts in pair.values() for x in parts)
            pants = shell.tree(top + 1e-5)
            for side, bridges in pair.items():
                p, q = bridges
                peak = max(peak, np.linalg.norm(p.xyz - q.xyz, axis=1).max())
                for tag, b in zip(hits, bridges):
                    n = len(b.tree().overlap(pants))
                    if n:
                        hits[tag].append([i, round(float(dt), 4), side[1], n])
            samples += 1
        if i == 1 or i % 10 == 0:
            print("CUFF", shot, who, i, samples, [len(x) for x in hits.values()], flush=True)
    report = dict(
        shot=shot,
        actor=who,
        pose=source_digest(t),
        frames=len(order),
        samples=samples,
        offsets=SAMPLES.tolist(),
        checks_each=samples * 2,
        peak_change_mm=round(float(peak) * 1000, 3),
        intersects={k: sorted({row[0] for row in val}) for k, val in hits.items()},
        hits=hits,
        algorithm=sha(Path(__file__).with_name("stride_cuff.py")),
        scope="Two ankle tubes against trouser shell only. F, F-0.175, F+0.175.",
    )
    dest.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "HEM", shot, who, report["checks_each"], len(hits["before"]), len(hits["after"]), flush=True
    )
    if hits["after"]:
        raise ValueError("Review remaining sock intersections")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("shot", choices=("23", "30a"))
    p.add_argument("who")
    p.add_argument("dest", type=Path)
    p.add_argument("--step", type=int, default=1)
    inspect(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))

"""Compare the old ankle binding to the released stride_cuff on the retakes.

Use the actual two-layer trousers, in the presentation clock of each cut.
Only ankle to trouser intersections are counted. Test shoe soles and heel
contacts separately with sweep_steps.
"""

import argparse
from pathlib import Path
import sys, json
from unittest.mock import patch
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_audit import takes
from sweep_probe import prepare
from sweep_gait import WALK
from sweep_stage import leg_layers, hem_contact
from stride_cuff_check import Mesh
from stride_cuff import fit
import lasts
from score import LENGTH


def inspect(work, t, step, ticks=None):
    capture = {}
    closed = lasts.closed

    def ankle(a, name, q, mat, weights, sub=1, paint=None):
        ob = closed(a, name, q, mat, weights, sub, paint)
        if name == "Ankle":
            tag = weights[-2:]
            p, w = fit(a.block.ankle, a.block.knee, tag, q)
            bridge = closed(a, "Bridge" + tag, p, mat, w, sub, paint)
            capture[tag] = (Mesh(ob), Mesh(bridge))
        return ob

    with patch.object(lasts, "closed", ankle):
        a = prepare(t, work)
    if set(capture) != {".L", ".R"}:
        raise ValueError("Unexpected footwear")
    shell, lining = leg_layers(a)
    original = shell.copy()
    bpy.context.scene.collection.objects.link(original)
    hem_contact(shell, lining, [pair[1].obj for pair in capture.values()])
    cloth = [Mesh(o) for o in (original, shell, lining)]
    keep = {part.obj for pair in capture.values() for part in pair} | {original, shell, lining}
    for ob in a.rig.children:
        if ob.type == "MESH" and ob not in keep:
            ob.hide_set(True)
    count = LENGTH[t.shot]
    frames = sorted(ticks) if ticks else sorted(set(range(1, count + 1, step)) | {count})
    if frames[0] < 1 or frames[-1] > count:
        raise ValueError("Invalid tick")
    result = {k: [] for k in ("original", "stride", "outer", "lining")}
    peak = 0.0
    for j, i in enumerate(frames):
        tick = 1 + (i - 1) * t.F / count
        bpy.context.scene.frame_set(int(tick), subframe=tick - int(tick))
        graph = bpy.context.evaluated_depsgraph_get()
        for part in cloth:
            part.sample(graph)
        for pair in capture.values():
            for part in pair:
                part.sample(graph)
        top = max(m.xyz[:, 2].max() for pair in capture.values() for m in pair)
        trees = [part.tree(top + 1.0e-5) for part in cloth]
        for tag, pair in capture.items():
            peak = max(peak, np.linalg.norm(pair[0].xyz - pair[1].xyz, axis=1).max())
            old, new = [obj.tree() for obj in pair]
            for name, tree, foot in zip(result, [trees[0], *trees], [old, new, new, new]):
                hits = len(tree.overlap(foot))
                if hits:
                    result[name].append([i, tag, hits])
        if j % 50 == 0:
            print("HEM", t.shot, t.who, i, flush=True)
    return dict(actor=t.who, frames=frames, peak_mm=round(1.0e3 * float(peak), 3), hits=result)


def run(work, out, shots, step, ticks=None):
    data = {}
    for item in shots:
        k, *names = item.split(":")
        group = {}
        for t in takes(work, k):
            if t.who == "Bob":
                continue
            if names:
                if t.who not in names:
                    continue
            elif k in WALK and t.who != ("Junior" if k == "18" else "Lead"):
                continue
            row = group[t.who] = inspect(work, t, step, ticks)
            print(
                "ANKLES",
                k,
                t.who,
                len(row["frames"]),
                {n: len(r) for n, r in row["hits"].items()},
                flush=True,
            )
        if not group:
            raise ValueError(f"No trouser hems in {item}")
        data[k] = group
        out.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("shots", nargs="+")
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--ticks", type=int, nargs="+")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out, args.shots, args.step, args.ticks)

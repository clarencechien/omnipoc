"""Fit lining allowances against evaluated surfaces, including tightly raised sleeves."""

import json, sys
from pathlib import Path
import bpy, numpy as np
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
from cloth720 import write, coords, skin_pose
from bind import bind_skin


def pattern(p, kind, amount):
    # The free lining is drawn towards the bone at folded sleeve caps.
    # Redistribute, rather than discard, material along its length.
    q = p.copy()
    r = np.arange(len(q))
    if kind == "Wool":
        shift = 6.9 * amount
        v = r + shift * np.maximum(0, 1 - r / 9)
        j = np.minimum(v.astype(int), len(q) - 2)
        q = p[j] + (p[j + 1] - p[j]) * (v - j)[:, None, None]
        compression = 0.235 * np.minimum(1, amount * 3) * np.clip((10 - r) / 5, 0, 1)
        q += compression[:, None, None] * (q.mean(1, keepdims=True) - q)
    elif kind == "Tailoring":
        q = q + (q.mean(1, keepdims=True) - q) * amount * 0.075
        q[0, :, 2] += 0.012 * amount
        q[1, :, 2] += 0.011 * amount
        q[-3:, :, 2] -= 0.014 * amount
    return q


def fit(s, cut):
    layers = [o for o in s.objects if "under" in o]
    mats = {
        (o.parent, g.name): np.empty((s.frame_end, 4, 4))
        for o in layers
        for g in o.vertex_groups
        if o.parent.type == "ARMATURE"
    }
    for f in range(s.frame_end):
        s.frame_set(f + 1)
        for (rig, key), a in mats.items():
            a[f] = rig.pose.bones[key].matrix @ rig.data.bones[key].matrix_local.inverted()
    report = {}
    for under in layers:
        shell = s.objects[under["under"]]
        kind = shell.name.split(".")[0]
        if kind == "Trouser":
            continue
        skins = kind == "Wool"

        def load(o):
            return skin_pose(o, mats) if skins else coords(o).reshape(s.frame_end, -1, 28, 3)

        old = load(under)
        surface = load(shell)
        polygons = [p.vertices[:] for p in shell.data.polygons]

        def tree(x):
            return BVHTree.FromPolygons(x.reshape(-1, 3), polygons)

        amplitude = np.zeros(s.frame_end)
        before = after = 0
        for i, (p, q) in enumerate(zip(old, surface)):
            outer = tree(q)
            hits = outer.overlap(tree(p))
            if not hits:
                continue
            before += len(hits)
            for v in [0.22, 0.43, 0.63, 0.8, 0.94, 1.0]:
                if not outer.overlap(tree(pattern(p, kind, v))):
                    break
            amplitude[i] = v
        if not before:
            continue
        # Pre-empt a tight bend by up to six frames, avoiding sudden pressure changes.
        distances = np.arange(len(old))
        amp = np.max(amplitude[None, :] - 0.026 * (distances[:, None] - distances[None, :]) ** 2, 1)
        amp = np.minimum(
            1,
            np.maximum(amp, np.convolve(np.pad(amp, 4, "edge"), np.ones(9) / 9, mode="valid"))
            + 0.025,
        )
        corrected = []
        for i, (p, q) in enumerate(zip(old, surface)):
            outer = tree(q)
            u = pattern(p, kind, amp[i])
            contacts = outer.overlap(tree(u))
            if contacts:
                for v in np.linspace(amp[i], 1, 6)[1:]:
                    alt = pattern(p, kind, v)
                    hits = outer.overlap(tree(alt))
                    if len(hits) < len(contacts):
                        contacts = hits
                        u = alt
                    if not hits:
                        break
            after += len(contacts)
            corrected.append(u)
        data = np.array(corrected).reshape(len(old), -1, 3)
        if skins:
            data = bind_skin(under, data, mats)
        write(under, data)
        report[shell.name] = [before, after, round(float(amp.max()), 3)]
        print("LINING", cut, shell.name, report[shell.name], flush=True)
    s.frame_set(1)
    return report


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    root = Path(root).resolve()
    bpy.context.preferences.filepaths.save_version = 0
    (root / "final" / "shots").mkdir(parents=True, exist_ok=True)
    for cut in cuts:
        bpy.ops.wm.open_mainfile(filepath=str(root / "shots" / f"{cut}.blend"), load_ui=False)
        s = bpy.context.scene
        out = fit(s, cut)
        (root / (cut + "-fitting.json")).write_text(json.dumps(out, indent=2))
        bpy.ops.wm.save_as_mainfile(
            filepath=str(root / "final" / "shots" / f"{cut}.blend"), compress=True
        )
        print("FIT", cut, flush=True)

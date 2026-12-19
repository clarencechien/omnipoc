"""Inspect evaluated animation in all four saved files, including frames skipped by the edit."""

import json, sys
from pathlib import Path
import bpy, numpy as np
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent), str(D.parent / "ensemble")]
from beats import TAKES, BOUNDS, timing
from dynamics3d import family
from voice import SCORE


def coords(o, dg):
    data = o.evaluated_get(dg).data
    v = np.empty((len(data.vertices), 3), "f")
    data.vertices.foreach_get("co", v.ravel())
    return v


def xyz(o, points):
    m = np.asarray(o.matrix_world)
    return points @ m[:3, :3].T + m[:3, 3]


def check(sc):
    root = sc.objects["Salaryman"]
    face = sc.objects["New sculpt"]
    assert root.parent.name == "Lead.Head" and face.parent == root
    assert sc.frame_end == TAKES[sc.name][2]
    assert all(sc.objects[name].type == "CAMERA" for name in ("Master", "Detail"))
    cast = [o for o in sc.objects if o.type == "ARMATURE"]
    hair = [o for o in sc.objects if "strands" in o]
    lining = [o for o in sc.objects if "under" in o]
    assert len(hair) == len(cast) and len(lining) == 5 * len(cast)
    assert all(o["contacts"] > 0 and o.data.shape_keys for o in hair)
    assert all(sc.objects[o["under"]].data.shape_keys for o in lining)
    coat = next(o for o in sc.objects["Lead.Spine"].children if family(o) == "Tailoring")
    sleeves = [o for o in sc.objects["Rig.Lead"].children if family(o) == "Wool"]
    assert len(sleeves) == 2
    clothes = [
        o
        for o in sc.objects["Lead.Spine"].children
        if family(o) in ("Shirt collar", "Lapel", "Silk", "Cashmere") and not o.hide_render
    ]
    polys = [[p.vertices[:] for p in o.data.polygons] for o in clothes]
    rest = coords(face, bpy.context.evaluated_depsgraph_get())
    lower = [p.vertices[:] for p in face.data.polygons if rest[p.vertices[0], 2] < -111]
    hits = {}
    seam = []
    lips = []
    blink = []
    travel = []
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        p = coords(face, dg)
        assert np.isfinite(p).all()
        jaw = BVHTree.FromPolygons(xyz(face, p), lower)
        for o, fc in zip(clothes, polys):
            tree = BVHTree.FromPolygons(xyz(o, coords(o, dg)), fc)
            if jaw.overlap(tree):
                hits.setdefault(o.name, []).append(f)
        suit = xyz(coat, coords(coat, dg))
        travel.append(suit[0])
        for sleeve in sleeves:
            cuff = xyz(sleeve, coords(sleeve, dg))[:18]
            seam.append(np.linalg.norm(cuff - suit[list(sleeve["seam_indices"])], axis=1).max())

        def gap(n, end):
            v = p[end - n : end if end else None]
            i = np.arange(1, n // 2)
            return float(np.abs(v[i, 2] - v[-i, 2]).max() * 0.794)

        lips.append(gap(168, 0))
        blink.append(max(gap(116, -16 * (168 + 116 * k)) for k in (0, 1)))
    a, b = BOUNDS[sc.name]
    seals = []
    for t, syllable, phon in SCORE[sc.name]:
        if phon != "P":
            continue
        i = round(t * 25 * sc.frame_end / (b - a))
        if i < len(lips):
            seals.append(round(min(lips[max(i - 1, 0) : i + 2]), 3))
    return dict(
        frames=sc.frame_end,
        cast=len(cast),
        lining_panels=len(lining),
        hair_guides=sum(o["strands"] for o in hair),
        hair_contacts=sum(o["contacts"] for o in hair),
        jaw_hits=hits,
        shoulder_seam_mm=round(float(max(seam) * 1000), 5),
        lip_gaps_mm=seals,
        blink_mm=round(min(blink), 3),
        hem_motion_mm=np.round(np.ptp(travel, axis=0) * 1000, 1).tolist(),
    )


if __name__ == "__main__":
    work = Path(sys.argv[sys.argv.index("--") + 1])
    stats = {}
    for cut in sys.argv[sys.argv.index("--") + 2 :] or TAKES:
        bpy.ops.wm.open_mainfile(
            filepath=str((work / "shots" / f"{cut}.blend").resolve()), load_ui=False
        )
        stats[cut] = check(bpy.context.scene)
        print(cut, json.dumps(stats[cut]), flush=True)
    (work / "checks.json").write_text(json.dumps(stats, indent=2))
    for cut, record in stats.items():
        assert not record["jaw_hits"], cut
        assert record["shoulder_seam_mm"] < 0.01, cut
        assert record["blink_mm"] < 0.1, cut
        assert all(v < 0.1 for v in record["lip_gaps_mm"]), cut

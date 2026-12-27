"""Shape the six shirt cuffs in shot 28d before rigging and draping the suits."""

from contextlib import contextmanager
from unittest.mock import patch
import numpy as np

# Minimum exterior cloth-to-arm gap in mm for 17 groups of four warp
# columns. Take 4 cross sections, from the hidden turn to the open edge.
# The watch is on Senior.L. Keep room beneath that turned seam.
GAP = {
    "Junior.L": (
        8.7,
        7.0,
        6.1,
        6.4,
        7.7,
        8.4,
        8.0,
        7.8,
        8.0,
        9.9,
        12.8,
        15.9,
        15.6,
        14.0,
        12.4,
        12.1,
        10.3,
    ),
    "Junior.R": (
        7.8,
        6.8,
        6.0,
        6.5,
        7.5,
        8.6,
        7.3,
        6.1,
        5.9,
        7.1,
        9.7,
        14.0,
        15.2,
        14.0,
        12.4,
        11.8,
        9.1,
    ),
    "Lead.L": (
        11.7,
        9.9,
        7.8,
        7.2,
        7.8,
        9.5,
        9.7,
        7.1,
        6.0,
        5.9,
        7.5,
        12.2,
        16.5,
        15.4,
        13.9,
        13.6,
        12.8,
    ),
    "Lead.R": (
        10.4,
        9.4,
        8.0,
        8.1,
        8.8,
        9.8,
        8.5,
        7.5,
        7.3,
        8.8,
        11.6,
        15.6,
        17.0,
        15.4,
        13.9,
        13.7,
        11.4,
    ),
    "Senior.L": (
        14.6,
        14.9,
        15.4,
        15.9,
        16.3,
        16.5,
        16.5,
        17.3,
        14.0,
        13.4,
        14.4,
        17.6,
        17.0,
        16.2,
        15.0,
        14.5,
        14.3,
    ),
    "Senior.R": (
        14.7,
        15.2,
        15.6,
        16.3,
        17.2,
        17.9,
        15.0,
        11.9,
        11.7,
        13.5,
        15.4,
        17.1,
        18.3,
        16.9,
        15.5,
        14.6,
        14.6,
    ),
}
ROWS = (0, 5, 10, 15)
WATCH = (
    "Watch band.L",
    "Watch back.L",
    "Watch case.L",
    "Watch dial.L",
    *(f"Watch hour {i:02}.L" for i in range(12)),
    "Watch hand 0.L",
    "Watch hand 1.L",
    "Watch pivot.L",
)


# The band approaches from columns 7–10. The case projects further
# under columns 11–14. Millimetres of permissible intake at each of
# the 17 stations, measured against the unaltered watch and casing.
WATCH_LIMIT = (9, 9, 9, 9, 9, 9, 8.3, 7.25, 5.9, 5.6, 3.7, 1.17, 1.18, 1.77, 3.05, 5.93, 7.85)


def band(name):
    # Periodic cubic B-spline. Keep both sides of the placket smooth,
    # avoiding seventeen little creases at the measured stations.
    gap = np.asarray(GAP[name])
    slack = 5.25 if name == "Senior.L" else 4.62
    trim = np.clip(0.86 * (gap - slack), 0.55, 10.6)
    if name == "Senior.L":
        trim = np.minimum(trim, WATCH_LIMIT)
    u = (np.arange(68) + 0.5) / 4
    j = np.floor(u).astype(int)
    t = u - j
    a, b, c, d = [trim[(j + s) % len(trim)] for s in range(-1, 3)]
    return (
        a * (1 - t) ** 3
        + b * (3 * t**3 - 6 * t**2 + 4)
        + c * (-3 * t**3 + 3 * t**2 + 3 * t + 1)
        + d * t**3
    ) / 6


def fit(q, axes, name):
    if q.shape != (16, 68, 3) or not np.isfinite(q).all():
        raise ValueError("Expected the original barrel pattern")
    middle = q.mean(1, keepdims=True)
    u = middle[-1] - middle[0]
    axis = u / np.linalg.norm(u)
    radial = q - middle
    radial -= np.sum(radial * axis, axis=-1, keepdims=True) * axis
    radius = np.linalg.norm(radial * axes, axis=-1) * 1000
    f = np.linspace(0, 1, 16)[:, None]
    amount = band(name)[None, :] * (0.58 + 0.42 * f * f * (3 - 2 * f))
    if not np.all(radius > amount + 8):
        raise ValueError("Invalid cuff radius or units")
    # Alter the cloth in the plane normal to the forearm. The forward
    # slant of the opening and each character's sleeve length stay intact.
    return q - radial * (amount / radius)[:, :, None]


@contextmanager
def shirts():
    import tailor

    make = tailor.facing

    def face(actor, label, q, *args, **kwargs):
        if label.startswith("Barrel cuff"):
            # The cutter reuses this grid for the piping and inside facing.
            # Change it in place before those pieces are cut.
            q[:] = fit(q, actor.axes, actor.who + label[-2:])
        return make(actor, label, q, *args, **kwargs)

    with patch.object(tailor, "facing", face):
        yield


def stats(offset):
    return dict(
        min=round(float(np.min(offset)), 3),
        median=round(float(np.median(offset)), 3),
        max=round(float(np.max(offset)), 3),
    )


def summarize(distances):
    from cheers_cuff import FITTINGS

    if distances.shape != (len(FITTINGS), len(ROWS), 68) or not np.isfinite(distances).all():
        raise ValueError("Incomplete wrist samples")
    # The 68 original grid columns retain their order on the subdivided
    # surface. The last ring is the visible edge, nearest the hand.
    sectors = np.roll(distances, 2, axis=2).reshape(len(FITTINGS), len(ROWS), 17, 4)
    return dict(
        sector_min_mm=sectors.min(axis=(0, 1, 3)).round(3).tolist(),
        whole_mm=stats(distances),
        opening_mm=stats(distances[:, -1]),
        openings_by_frame_mm={str(f): stats(row[-1]) for f, row in zip(FITTINGS, distances)},
    )


def check(data):
    from cheers_cuff import FITTINGS

    if (
        list(FITTINGS) != list(data["frames"])
        or tuple(data["rows"]) != ROWS
        or data["columns"] != 68
    ):
        raise ValueError("Wrong cuff topology or sample times")
    cuts = data["cuts"]
    if set(cuts) != {"original", "fitted"} or any(set(cut) != set(GAP) for cut in cuts.values()):
        raise ValueError("Expected both arms on all three suits")
    for name, measures in GAP.items():
        a, b = cuts["original"][name], cuts["fitted"][name]
        np.testing.assert_allclose(a["sector_min_mm"], measures, atol=0.076, rtol=0)
        if len(b["sector_min_mm"]) != 17 or not np.min(b["sector_min_mm"]) > 2:
            raise ValueError("Too tight at the wrist for " + name)
        for row in (a, b):
            if row.get("panels") != ["piping", "return", "shell"]:
                raise ValueError("Cuff trim and lining must be tested with the shell")
            if name == "Senior.L":
                watch = row.get("watch", [])
                if set(watch) != set(WATCH) or len(watch) != len(WATCH):
                    raise ValueError("Check every piece of the left wristwatch")
            by_frame = row["openings_by_frame_mm"]
            if set(by_frame) != set(map(str, FITTINGS)):
                raise ValueError("Incomplete coverage for " + name)
            for sample in [row["opening_mm"], row["whole_mm"], *by_frame.values()]:
                if not 0 < sample["min"] <= sample["median"] <= sample["max"] < 45:
                    raise ValueError("Invalid cuff sample for " + name)
            for metric, func in (("min", min), ("max", max)):
                if row["opening_mm"][metric] != func(r[metric] for r in by_frame.values()):
                    raise ValueError("Inconsistent opening measurements")
        for part in ("opening_mm", "whole_mm"):
            if any(b[part][k] >= a[part][k] for k in ("median", "max")):
                raise ValueError("Expected a closer fit for " + name)


def gauge(actor, scene):
    import bpy
    from mathutils.bvhtree import BVHTree
    from cheers_cuff import FITTINGS
    from izakaya_palm import read

    report = {}
    for tag in (".L", ".R"):
        name = actor.who + tag
        arm = actor.surfaces["Arm" + tag]
        sleeve = actor.surfaces["Barrel cuff" + tag]
        if len(sleeve.data.vertices) != 16 * 68:
            raise ValueError(name)
        rows = []
        for f in FITTINGS:
            scene.frame_set(f)
            g = bpy.context.evaluated_depsgraph_get()
            skin = BVHTree.FromObject(arm, g)
            post = sleeve.evaluated_get(g)
            np.testing.assert_allclose(
                post.matrix_world, arm.evaluated_get(g).matrix_world, atol=1e-6
            )

            def local(obj):
                np.testing.assert_allclose(
                    post.matrix_world, obj.evaluated_get(g).matrix_world, atol=1e-6
                )
                return BVHTree.FromObject(obj, g)

            cloth = {
                "shell": local(sleeve),
                "piping": local(actor.cuff_edges[tag]),
                "return": local(actor.surfaces["Shirt sleeve lining" + tag]),
            }
            for label, surface in cloth.items():
                if skin.overlap(surface):
                    raise ValueError(("Cuff crosses the arm", label, name, f))
            if name == "Senior.L":
                for piece, watch in actor.timepiece.items():
                    part = local(watch)
                    for label, surface in cloth.items():
                        if surface.overlap(part):
                            raise ValueError(("Cuff against watch", label, piece, name, f))
            vertices = read(post.data)[: 16 * 68].reshape(16, 68, 3)[list(ROWS)]
            rows.append([[skin.find_nearest(p)[3] * 1000 for p in line] for line in vertices])
        report[name] = summarize(np.asarray(rows))
        report[name]["panels"] = sorted(cloth)
        if name == "Senior.L":
            report[name]["watch"] = sorted(actor.timepiece)
        print("BARREL", name, report[name]["opening_mm"], flush=True)
    return report


def compare(work, cache, out):
    from contextlib import nullcontext
    from pathlib import Path
    import json
    from studio import clear
    from cheers_cuff import FITTINGS
    from cheers_exchange import perform, table

    stage = table.stage
    names = ("Junior", "Lead", "Senior")
    report = dict(
        frames=FITTINGS,
        rows=ROWS,
        columns=68,
        scripts={
            k: stage.sha(Path(__file__).with_name(k))
            for k in ("cheers_tailoring.py", "cheers_exchange.py", "cheers_sight.py")
        },
        pads={p: stage.sha(cache / (p + "-pads.npz")) for p in names},
        cuts={},
    )
    with perform(refit=False):
        for label in ("original", "fitted"):
            report["cuts"][label] = {}
            for name in names:
                scene = clear()
                scene.frame_end = 146
                t = stage.take(work, name)
                a = stage.jacket(stage.Actor(name, detail=1, shot="28d"))
                with shirts() if label == "fitted" else nullcontext():
                    a.setup(["skin", "clothes"])
                stage.bake(a, t, world=False)
                stage.hands(a, t, cache)
                stage.polish(a)
                stage.wardrobe(scene, a, cache)
                report["cuts"][label].update(gauge(a, scene))
    check(report)
    out.mkdir(parents=True, exist_ok=True)
    (out / "cheers-shirts.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    import sys

    m = Path(__file__).resolve().parent
    sys.path[:0] = [str(p) for p in (m, m.parent, m.parents[1], m.parents[1] / "study")]
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "cache", "out"):
        parser.add_argument(name, type=Path)
    cli = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    compare(cli.work, cli.cache, cli.out)

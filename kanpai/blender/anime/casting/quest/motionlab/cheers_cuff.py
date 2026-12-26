"""Fit the indigo roll to the proprietor's elbow in shot 28d.

Two static, asymmetrical pattern corrections in the cutting room. These
precede the armature, the two-layer solve, and the final skin clearance
modifier. Do not scale an already moving ring about its object origin.
"""

from contextlib import contextmanager
from unittest.mock import patch

import numpy as np

# Minimum inner return / roll to skin, mm, in twelve 30° sectors. Measured
# on the original 28d deformation (both sleeves, at the frames below).
# Sector zero starts three vertices before column zero of a 72-column ring.
FITTINGS = (1, 12, 25, 33, 44, 52, 61, 75, 85, 91, 97, 107, 114, 127, 137, 146)
CLEARANCE = {
    1: (31.0, 27.2, 18.7, 12.5, 12.1, 11.0, 10.4, 12.1, 21.2, 33.1, 37.1, 36.9),
    -1: (30.6, 25.4, 17.7, 12.9, 13.0, 15.1, 16.4, 20.4, 23.3, 31.4, 37.5, 37.0),
}


def intake(side, cols):
    # Cubic B-spline in the direction of the weft. A convex combination
    # keeps the periodic join smooth without overshooting either extreme.
    v = np.asarray(CLEARANCE[side])
    x = (np.arange(cols, dtype=float) + 0.5) * len(v) / cols
    i = np.floor(x).astype(int)
    u = x - i
    gap = (
        (1 - u) ** 3 * v[(i - 1) % len(v)]
        + (4 - 6 * u * u + 3 * u**3) * v[i]
        + (1 + 3 * u + 3 * u * u - 3 * u**3) * v[(i + 1) % len(v)]
        + u**3 * v[(i + 2) % len(v)]
    ) / 6
    return 0.87 * np.maximum(0, gap - 8.0)


def cut(q, side, axes):
    """Shape cloth and turn-back in the same arm-relative coordinates."""
    cols = q.shape[1]
    if side not in (-1, 1) or q.ndim != 3 or q.shape[2] != 3 or cols != 72:
        raise ValueError("Expected the indigo sleeve draft")
    # Pattern coordinates are in the atelier's drawing units, Y points
    # forward, Z down. Measure along the inclined axis of the upper arm.
    p = np.linspace(-np.pi, np.pi, cols, endpoint=False)[None]
    sn, cs = np.sin(p), np.cos(p)
    along = 395 + ((q[..., 2] - 395) + 0.338 * (side * q[..., 0] - 164.34)) / (1 + 0.338**2)
    u = np.clip((along - 338.0) / 105.0, 0, 1)
    u = u * u * (3 - 2 * u)
    radial = np.stack((side * sn, cs, -0.338 * sn), axis=-1)
    axial = np.array([side * 0.338, 0, 1.0])

    def mm(v):
        return v / np.linalg.norm(v * axes * 1000, axis=-1, keepdims=True)

    # Catch the cloth across the elbow. Let its bias vary around each
    # cuff, with a shallower ridge where the outside of the arm stretches.
    tuck = intake(side, cols)[None] * u
    slack = np.exp(-(((along - 397.0) / 41.0) ** 2)) * u
    fold = (
        1.67 * np.sin(4 * p + 0.054 * along) + 1.17 * np.cos(7 * p - 0.036 * along + side)
    ) * slack
    heave = u * (2.8 * np.sin(2 * p + side) + 2.13 * np.cos(5 * p - 0.71 * side))
    return q + (fold - tuck)[..., None] * mm(radial) + heave[..., None] * mm(axial)


@contextmanager
def tailor():
    import armscye
    import izakaya

    set_in, sew = armscye.prepare, izakaya.ring

    def prepare(actor, side, q):
        if actor.who == "Host":
            q = cut(q, side, actor.axes)
        return set_in(actor, side, q)

    def ring(actor, name, q, mat, weights, sub=1):
        if actor.who != "Host" or not name.startswith("Kitchen cuff"):
            return sew(actor, name, q, mat, weights, sub)
        side = {".L": 1, ".R": -1}[name[-2:]]
        # The facing and piping are cut from this very same grid by rolled().
        q[:] = cut(q, side, actor.axes)
        ob = sew(actor, name, q, mat, weights, sub)
        lap = izakaya.cloth("Indigo | lap", "3a374f", "linen")
        edge = izakaya.cloth("Indigo | crease", "292841", "linen")
        ob.data.materials.append(lap)
        ob.data.materials.append(edge)
        for face in ob.data.polygons:
            row = min(face.vertices) // q.shape[1]
            if row in (4, 5, 16):
                face.material_index = 1
            elif row in (6, 15):
                face.material_index = 2
        return ob

    with patch.object(armscye, "prepare", prepare), patch.object(izakaya, "ring", ring):
        yield


def check_reports(reports, face, shutter, name):
    """Reject an open seam or a lost contact on either side of the exposure."""
    from izakaya_audit import validate

    expected = {"center": 0, "open": -shutter / 720.0, "close": shutter / 720.0}
    if set(reports) != set(expected):
        raise ValueError("All three phases of the refitted sleeves are required")
    for phase, offset in expected.items():
        r = reports[phase]
        if (
            r["actor"] != name
            or r["side"] != (".L" if name in ("Host", "Senior", "Pony") else ".R")
            or r["offset"] != offset
            or r["shutter"] != shutter
            or r["cloth"] != reports["center"]["cloth"]
            or r["signature"] != reports["center"]["signature"]
            or (
                name == "Host"
                and not {"Indigo sleeve.L", "Indigo sleeve.R"}.issubset(
                    r["surface"]["sheet_pairs"]
                )
            )
        ):
            raise ValueError(f"Mismatched sleeves for {name}, {phase}")
        validate(r, face)


def verify(opt, face, name):
    """Repeat the production arm, skin, cup and lining probes on this cut alone."""
    from copy import copy
    from pathlib import Path
    import json
    import shutil
    from tempfile import TemporaryDirectory
    from grip_exposure import surfaces

    local = copy(opt)
    local.step = 1
    local.verbose = False
    opt.out.mkdir(parents=True, exist_ok=True)
    # Keep the original outfit and its proof intact. Only the articulation
    # and pressure caches are identical between these two performances.
    with TemporaryDirectory(dir=opt.out) as temp:
        local.cache = Path(temp)
        for k in (name + "-pads.npz", name + "-load.npz"):
            shutil.copyfile(opt.cache / k, local.cache / k)
        surfaces(local, name)
        reports = {}
        for phase in ("center", "open", "close"):
            prefix = name if phase == "center" else name + "-" + phase
            reports[phase] = json.loads(
                (local.cache / "validation" / (prefix + ".json")).read_bytes()
            )
    check_reports(reports, face, opt.shutter, name)
    return reports


def gauge(actor, scene):
    """Distances in mm from the roll's original vertex grid to moving skin.

    Blender keeps the original grid vertices first on the evaluated Catmull-
    Clark mesh. The first 72 vertices of the facing describe its inner lip.
    Check intersections against the complete triangulated surfaces as well.
    """
    import bpy
    from mathutils.bvhtree import BVHTree
    from izakaya_palm import read

    result = {}
    for sign, tag in ((1, ".L"), (-1, ".R")):
        arm = actor.surfaces["Arm" + tag]
        lap = next(o for o in actor.rig.children if o.name.startswith("Kitchen cuff" + tag))
        inside = actor.surfaces["Inside turn-up" + tag]
        n, m = 32, 72
        sectors = []
        lip = []
        for frame in FITTINGS:
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            skin = BVHTree.FromObject(arm, graph)
            origin = np.asarray(arm.evaluated_get(graph).matrix_world)
            for ob in (lap, inside):
                obj = ob.evaluated_get(graph)
                np.testing.assert_allclose(obj.matrix_world, origin, atol=1e-6)
                if len(ob.data.vertices) != n * m or skin.overlap(BVHTree.FromObject(ob, graph)):
                    raise ValueError(("Indigo fit", frame, ob.name))
                grid = read(obj.data)[: n * m]
                d = np.array([skin.find_nearest(tuple(p))[3] for p in grid]).reshape(n, m) * 1000
                sectors.append(np.roll(d, 3, axis=1).reshape(n, 12, 6).min(axis=(0, 2)))
                if ob == inside:
                    lip.append(d[0].copy())

        def stats(x):
            return dict(
                min=round(float(np.min(x)), 3),
                median=round(float(np.median(x)), 3),
                max=round(float(np.max(x)), 3),
            )

        result[tag] = dict(
            sector_min_mm=np.min(sectors, axis=0).round(3).tolist(),
            facing_lip_mm=stats(lip),
            facing_lip_at_97_mm=stats(lip[FITTINGS.index(97)]),
        )
    return result


def check_measurements(data):
    if list(data["frames"]) != list(FITTINGS) or data["vertices_per_lip"] != 72:
        raise ValueError("Different sleeve samples")
    for sign, tag in ((1, ".L"), (-1, ".R")):
        base, after = (data["cuts"][k][tag] for k in ("original", "fitted"))
        np.testing.assert_allclose(base["sector_min_mm"], CLEARANCE[sign], rtol=0, atol=0.075)
        if min(after["sector_min_mm"]) < 4.0:
            raise ValueError("Too tight at the elbow")
        for when in ("facing_lip_mm", "facing_lip_at_97_mm"):
            a, b = base[when], after[when]
            if not (
                0 < b["min"] <= b["median"] <= b["max"] < a["max"] and b["median"] < a["median"]
            ):
                raise ValueError(("Expected a closer fit", tag, when))


def compare(work, cache, out):
    """Fit and measure the same moving character with both sleeve patterns."""
    from contextlib import nullcontext
    from pathlib import Path
    import json
    from studio import clear
    import cheers_stage
    import izakaya_stage as stage

    out.mkdir(parents=True, exist_ok=True)
    data = dict(
        actor="Host",
        frames=FITTINGS,
        vertices_per_lip=72,
        script_sha256=stage.sha(Path(__file__)),
        pads_sha256=stage.sha(cache / "Host-pads.npz"),
        cuts={},
    )
    with cheers_stage.performance():
        for name in ("original", "fitted"):
            scene = clear()
            scene.frame_end = 146
            t = stage.take(work, "Host")
            a = stage.jacket(stage.Actor("Host", detail=1, shot="28d"))
            with tailor() if name == "fitted" else nullcontext():
                a.setup(["skin", "clothes"])
            stage.bake(a, t, world=False)
            stage.hands(a, t, cache)
            stage.polish(a)
            stage.wardrobe(scene, a, cache)
            data["cuts"][name] = gauge(a, scene)
            print("SLEEVE", name, data["cuts"][name], flush=True)
    check_measurements(data)
    (out / "cheers-sleeves.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    import sys

    m = Path(__file__).resolve().parent
    sys.path[:0] = [str(p) for p in (m, m.parent, m.parents[1], m.parents[1] / "study")]
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("work", "cache", "out"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    compare(args.work, args.cache, args.out)

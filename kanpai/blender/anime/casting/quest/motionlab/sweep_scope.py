"""Fit the loose stethoscope between the collar, lapels and moving jaw in 15.

Lengths in the drafting functions are millimetres in the chest driver's
local coordinates. Geometric inspection uses the final posed triangles.
"""

from pathlib import Path
import numpy as np
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
REVISION = "resting stethoscope v1"


def hermite(path, n=6):
    """Round the tube without rounding the end positions."""
    a = np.asarray(path, float)
    if a.ndim != 2 or a.shape[1] != 3 or len(a) < 2 or n < 1:
        raise ValueError("Need two or more 3D points")
    h = np.linalg.norm(np.diff(a, axis=0), axis=1)
    if h.min() < 0.01 or not np.isfinite(h).all():
        raise ValueError("Check tube knots")
    length = np.r_[0, h.cumsum()]
    m = np.gradient(a, length, axis=0)
    u = np.arange(n)[None, :, None] / n
    d = h[:, None, None]
    y = a[:-1, None] + u * u * (3 - 2 * u) * (a[1:, None] - a[:-1, None])
    y += u * (1 - u) * d * ((1 - u) * m[:-1, None] - u * m[1:, None])
    return np.vstack((y.reshape(-1, 3), a[-1]))


def tubing(path, radius, sides=12, *, samples=False):
    """Transport a circular section around the neck without a pole flip."""
    p = np.asarray(path, float) if samples else hermite(path)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    x = np.empty_like(t)
    a = np.eye(3)[np.argmin(abs(t[0]))]
    for i, axis in enumerate(t):
        a = a - axis * (axis @ a)
        if np.linalg.norm(a) < 0.1:
            raise ValueError("Increase resolution at the bend")
        a /= np.linalg.norm(a)
        x[i] = a
    v = np.cross(t, x)
    angles = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None, :, None]
    return 0.001 * (
        p[:, None] + radius * (x[:, None] * np.cos(angles) + v[:, None] * np.sin(angles))
    )


def loadcase(tick):
    """Fit both shoulders separately. The paper arm stays high after the insert."""
    if not 1 <= tick <= 116:
        raise ValueError("Use frames 1 to 116")
    # Sliding the shoulder rests with the cloth avoids a rigid bridge under the chin.
    key = [1, 15, 24, 32, 42, 52, 57, 67, 74, 81, 88, 96, 101, 108, 112, 116]
    a = np.interp(
        tick + np.arange(-3, 4),
        key,
        [0, 0.21, 0.49, 0.74, 0.85, 0.9, 0.92, 0.95, 0.98, 1, 1, 1, 1, 0.99, 0.97, 0.96],
    )
    b = np.interp(
        tick + np.arange(-3, 4),
        key,
        [
            0,
            0.29,
            0.56,
            0.74,
            0.79,
            0.835,
            0.865,
            0.935,
            0.98,
            1,
            0.99,
            0.93,
            0.88,
            0.834,
            0.821,
            0.82,
        ],
    )
    # Soften velocity changes between the sampled contact poses.
    taps = np.array([1, 6, 15, 20, 15, 6, 1]) / 64.0
    return float(a @ taps), float(b @ taps)


def drape(tick):
    r, l = loadcase(tick)
    # arc from the ear-tube fork up the doctor's right shoulder and down
    # the other side to the stem of the chest piece.
    return np.array(
        [
            [-78, -145, -119 + 14 * r],
            [-92, -135, -85 + 7 * r],
            [-108, -125, -58 + 4 * r],
            [-117, -111, -40 + 16 * r],
            [-124, -94, -21 + 22 * r],
            [-129, -66, 1 + 24 * r],
            [-132, -32, 11 + 14 * r],
            [-135, 3, 17 + 10 * r],
            [-133, 35, 20 + 8 * r],
            [-124, 73, 24 + 6 * r],
            [-113, 108, 31],
            [-100, 137, 35],
            [-76, 170, 37],
            [-45, 193, 36],
            [0, 205, 34],
            [47, 193, 36],
            [78, 170, 36],
            [105, 139, 31],
            [128, 103, 21 + 10 * l],
            [148, 71, 16 + 27 * l],
            [163, 39, 16 + 48 * l],
            [170, 1, 18 + 62 * l],
            [167, -36, 18 + 60 * l],
            [157, -64, 10 + 55 * l],
            [145, -87, -8 + 41 * l],
            [129, -105, -31 + 28 * l],
            [117, -128, -54 + 17 * l],
            [112, -146, -84 + 9 * l],
            [105, -154, -116],
            [96, -165, -149],
            [86, -180, -187],
        ]
    )


def path(tick):
    line = drape(tick)
    stem = hermite(line)
    span = np.r_[0, np.linalg.norm(np.diff(stem, axis=0), axis=1).cumsum()]
    length = 1090.0
    if span[-1] < length:
        raise ValueError("Stethoscope too short for this collar")
    # Slide across the chest rather than growing as the left arm rises.
    return np.array([np.interp(np.linspace(0, length, 221), span, axis) for axis in stem.T]).T


def branches(tick):
    shift = path(tick)[0] - [-78, -143, -119]
    return (
        np.asarray(
            (
                [
                    [-78, -143, -119],
                    [-98, -150, -144],
                    [-111, -151, -169],
                    [-118, -153, -197],
                    [-119, -163, -224],
                    [-112, -173, -244],
                    [-94, -180, -252],
                ],
                [
                    [-78, -143, -119],
                    [-60, -155, -147],
                    [-46, -171, -176],
                    [-40, -187, -204],
                    [-41, -194, -232],
                    [-50, -196, -249],
                    [-64, -195, -255],
                ],
            )
        )
        + shift
    )


def form(tick, dark, silver, ink):
    from stage import Parts, xr, zr

    p = Parts()
    centre = path(tick)
    p.panel(dark, tubing(centre, 5.5, sides=16, samples=True))
    p.oval(dark, centre[0] * 0.001, [0.010, 0.0081, 0.0105], n=20)
    for branch in branches(tick):
        p.panel(dark, tubing(branch[:3], 5.1))
        p.panel(silver, tubing(branch[2:], 3.64))
        p.oval(silver, branch[2] * 0.001, [0.0058, 0.0059, 0.0063])
        p.oval(dark, branch[-1] * 0.001, [0.010, 0.0075, 0.0075], n=20)
    # Chest piece. The hose is inserted in a short metal stem on the rim.
    end = centre[-1]
    p.panel(silver, tubing([end + [0.5, 1, 3], end + [-2, -5, -9]], 5.9))
    p.local((end + [-4, -8, -26]) * 0.001, zr(-0.13) @ xr(1.26))
    p.lathe(
        silver,
        [(-0.009, 0.017), (-0.007, 0.023), (-0.004, 0.025), (0.006, 0.025), (0.008, 0.023)],
        n=48,
    )
    p.ring(dark, (0.0, 0.0, -0.005), 0.024, 0.00185)
    p.lathe(ink, [(0.007, 0.021), (0.009, 0.021)])
    p.ring(silver, (0.0, 0.0, 0.009), 0.012, 0.0009)
    p.lathe(silver, [(0.008, 0.005), (0.011, 0.004)])
    return p


class Scope:
    def create(self):
        from stage import blank, mat

        self.root = blank("Stethoscope")
        self.root["fitting"] = REVISION
        self.finish = (
            mat("Auscultation tubing", "103455", 0.459),
            mat("Stainless steel", "cee7ed", 0.207, 0.54, metal=0.831),
            mat("Diaphragm", "36536b", 0.338, metal=0.28),
        )
        self.objects = form(1, *self.finish).bake("Auscultation", self.root)
        return self.root

    def pose(self, tick):
        from shapes import setco

        p = form(tick, *self.finish)
        if len(self.objects) != len(p.segments):
            raise ValueError("Check stethoscope finishes")
        for ob, (finish, pieces) in zip(self.objects, p.segments.items()):
            v = np.concatenate([a for a, _, _ in pieces])
            if ob.data.materials[0] != finish or len(ob.data.vertices) != len(v):
                raise ValueError("Check stethoscope mesh")
            setco(ob.data.vertices, v)
            ob.data.update()
        self.tick = tick


def checkshell(ob, graph, inverse, box):
    """Clip by a triangle AABB in prop space. Keep every crossing face, even
    if no vertex lies inside the box. Use the evaluated, subdivided geometry.
    """
    ev = ob.evaluated_get(graph)
    m = inverse @ np.asarray(ev.matrix_world)

    def local(x):
        return np.asarray(x) @ m[:3, :3].T + m[:3, 3]

    b = local(ev.bound_box)
    if np.any(box[0] > b.max(0)) or np.any(box[1] < b.min(0)):
        return None
    data = ev.data
    v = np.empty((len(data.vertices), 3), "f")
    data.vertices.foreach_get("co", v.ravel())
    q = local(v)
    f = np.empty((len(data.loop_triangles), 3), dtype=np.int32)
    data.loop_triangles.foreach_get("vertices", f.ravel())
    return bound(q, f, box)


def bound(q, f, box):
    mask = np.ones(len(f), bool)
    for i in range(3):
        mask &= (q[:, i] >= box[0, i])[f].any(1) & (q[:, i] <= box[1, i])[f].any(1)
    if not np.any(mask):
        return None
    ids, flat = np.unique(f[mask], return_inverse=True)
    return q[ids], flat.reshape(-1, 3)


def record(work, ticks):
    import bpy
    import sweep_stage
    from sequence import compact_pages
    from sweep_render import build
    from sweep_probe import cast_of
    from sweep_contact import tree, mesh, parts
    from clinic import stethoscope

    compact_pages(14)
    stage = build(work, "15")
    try:
        actor = cast_of(stage)["Senior"]
        (jaw,) = [
            m
            for m in actor.anchor.children
            if m.name.startswith("Face | orbital") and not m.hide_render
        ]
        flank = [m for m in actor.rig.children if m.type == "MESH" and not m.hide_render]
        old = stethoscope()
        old_items = parts(old)
        current = stage.scope
        if len(old_items) != 2 or len(current.objects) != 3 or len(flank) < 15:
            raise ValueError("Check the two instruments and doctor")
        out = []
        for tick in ticks:
            stage.goto(tick, (tick - 1) / 115.0)
            old.matrix_world = current.root.matrix_world.copy()
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            inv = np.linalg.inv(np.asarray(current.root.evaluated_get(graph).matrix_world))
            if current.tick != tick or not np.allclose(
                np.asarray(old.evaluated_get(graph).matrix_world) @ inv, np.eye(4), atol=1e-6
            ):
                raise ValueError("Mismatched chest anchors")
            blocks = [
                [mesh(ob, graph, inv) for ob in prop] for prop in (old_items, current.objects)
            ]
            instruments = [tree(section) for section in blocks]
            v = np.vstack([u for section in blocks for u, _ in section])
            box = np.array([v.min(0) - 0.001, v.max(0) + 0.001])
            face = tree([mesh(jaw, graph, inv)])
            facial = [len(prop.overlap(face)) for prop in instruments]
            probe = blocks[1][0][0][: 221 * 16]
            contact = [0, 0]
            amount = 0
            for ob in flank:
                shell = checkshell(ob, graph, inv, box)
                if shell is None:
                    continue
                amount += 1
                target = tree([shell])
                for index, prop in enumerate(instruments):
                    hits = len(prop.overlap(target))
                    contact[index] += hits
                    if index and hits:
                        print("CHECK", tick, ob.name, hits, flush=True)
            # Sample the main hose only, against the entire face.
            gap = round(1000 * min(face.find_nearest(q)[-1] for q in probe), 3)
            row = [tick, *facial, *contact, amount, gap]
            out.append(row)
            print("SCOPE", *row, flush=True)
        return dict(shot="15", revision=REVISION, fields=FIELDS, rows=out)
    finally:
        stage.close()


FIELDS = [
    "tick",
    "jaw_before",
    "jaw_after",
    "rig_before",
    "rig_after",
    "tested_meshes",
    "hose_to_face_mm",
]


def check(data):
    if data.get("shot") != "15" or data.get("revision") != REVISION or data.get("fields") != FIELDS:
        raise ValueError("Check instrument and measurement columns")
    rows = data["rows"]
    if len(rows) != 116 or [r[0] for r in rows] != list(range(1, 117)):
        raise ValueError("Check the consultation including both cutaways")
    for tick, jaw, newjaw, rig, newrig, count, gap in rows:
        if not (
            all(type(n) is int and n >= 0 for n in [jaw, newjaw, rig, newrig, count])
            and newjaw == newrig == 0
            and count >= 10
            and 0.1 < gap < 100.0
        ):
            raise ValueError(("Check instrument contact", tick))
    if rows[-1][1] == 0 or not any(r[3] for r in rows):
        raise ValueError("Reproduce both problems on the original scope")
    return len(rows)


def require(take, doc):
    total = check(doc)
    if (
        take["count"] != total
        or not take["settings"]
        or any(s.get("reaction", {}).get("instrument") != REVISION for s in take["settings"])
    ):
        raise ValueError("Render the checked instrument")
    rows = doc["rows"]
    return (
        f"第 15 鏡[聽診器與下巴](kanpai-sweep-scope.json)同一個胸前固定點，"
        f"原來有 {sum(r[1]>0 for r in rows)} 格穿過臉部。沿肩線重新掛好後，"
        f"{total} 格都沒有查到和臉、頸部以及受測衣片相交。"
    )


if __name__ == "__main__":
    import json, argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--ticks", nargs="+", type=int)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    d = record(args.work, args.ticks or range(1, 117))
    args.out.write_text(json.dumps(d, indent=1) + "\n")
    if not args.ticks:
        print("VERIFIED", check(d), flush=True)

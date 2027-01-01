"""Match the cherry boards and the bottom of each coaster to the table guard.

Keep the underside, apron, seats, arm solves, drinks and serving height fixed.
Measure the evaluated set. The original boards stand 1 mm above the tabletop
used for fitting, enough for a hand resting lightly on it to enter the wood.
"""

import numpy as np
from sweep_table import PUB_TABLE

GLASSES = {"03": 5, "09": 3, "10": 2, "12": 2, "13": 2, "26": 2, "28b": 2, "28c": 2}
CAKE = {"10", "26"}


def profile(shot):
    return dict(
        boards=10,
        top_mm=720,
        underside_mm=660,
        glass_mm=728,
        coasters=GLASSES[shot],
        stand=shot in CAKE,
    )


def require_settings(k, configs):
    if k in GLASSES and (not configs or any(c.get("setting") != profile(k) for c in configs)):
        raise ValueError((k, "Missing seated cups or hands were fitted to the wrong plane"))


def bounds(obj, graph):
    ev = obj.evaluated_get(graph)
    m = np.asarray(ev.matrix_world)
    p = np.asarray(ev.bound_box) @ m[:3, :3].T + m[:3, 3]
    return np.array([p.min(0), p.max(0)])


def check(actual, expected, name):
    if not np.allclose(actual, expected, rtol=0, atol=0.000003):
        raise ValueError((name, actual, expected))


def align(obj, lo, hi, graph):
    """Apply a world-space vertical affine transform, including pivot offsets."""
    from mathutils import Matrix

    a, b = bounds(obj, graph)[:, 2]
    scale = (hi - lo) / (b - a)
    adjust = Matrix.Identity(4)
    adjust[2][2] = scale
    adjust[2][3] = lo - a * scale
    obj.matrix_world = adjust @ obj.matrix_world


def register(stage):
    import bpy, party
    from location import label

    shot = stage.shot
    desc = profile(shot)
    top = PUB_TABLE.top
    base = PUB_TABLE.base
    mugs = stage.welcome_mugs if shot == "03" else stage.mugs
    if shot not in CAKE:
        stage.mats = party.place_mats("Reserved cork", mugs, top)
    (table,) = [ob for ob in stage.old if label(ob) == "Tabletop"]
    boards = [ob for ob in stage.old if label(ob) == "Cherry"]
    if (
        len(boards) != desc["boards"]
        or len(mugs) != len(stage.beers)
        or len(mugs) != desc["coasters"]
    ):
        raise ValueError((shot, "Incomplete long table"))
    bpy.context.view_layer.update()
    g = bpy.context.evaluated_depsgraph_get()
    dim = [[PUB_TABLE.left, PUB_TABLE.low, base], [PUB_TABLE.right, PUB_TABLE.high, top]]
    check(bounds(table, g), dim, table.name)
    # The visible boards are the last millimetre of the collision volume.
    align(table, base, top - 0.001, g)
    for ob in boards:
        check(bounds(ob, g)[:, 2], [top - 0.005, top + 0.001], ob.name)
        align(ob, top - 0.006, top, g)
    bpy.context.view_layer.update()
    g = bpy.context.evaluated_depsgraph_get()
    check(bounds(table, g)[:, 2], [base, top - 0.001], table.name)
    for ob in boards:
        check(bounds(ob, g)[:, 2], [top - 0.006, top], ob.name)
    (pad,) = stage.mats
    check(bounds(pad, g)[:, 2], [top, 0.728], pad.name)
    ev = pad.evaluated_get(g)
    m = np.asarray(ev.matrix_world)
    points = np.empty((len(ev.data.vertices), 3), "f")
    ev.data.attributes["position"].data.foreach_get("vector", points.ravel())
    points = points @ m[:3, :3].T + m[:3, 3]
    # Check each drink against the actual upper cork face, including its centre.
    for root, (x, y, _) in zip(stage.beers, mugs):
        (foot,) = [o for o in root.children if o.name.startswith("Tankard | foot")]
        b = bounds(foot, g)
        check(b.mean(axis=0)[:2], [x, y], foot.name)
        check(b[0, 2], 0.728, foot.name)
        check_disc(points, x, y, 0.069, b[0, 2], foot.name)
    if shot in CAKE:
        check_disc(
            points, *party.cast.CAKE_POSITION[:2], 0.104, party.cast.CAKE_POSITION[2], "cake"
        )
    return desc


def check_disc(points, x, y, radius, height, name):
    d = np.linalg.norm(points[:, :2] - [x, y], axis=1)
    ring = np.abs(d - (radius - 0.001)) < 3e-6
    for z in (PUB_TABLE.top, height):
        face = points[ring & (np.abs(points[:, 2] - z) < 3e-6)]
        if len(face) < 80:
            raise ValueError((name, "Check support", z, len(face)))
        check(face.mean(0), [x, y, z], name)


class Coasters:
    """Only query triangles near the mats, after armature and cloth modifiers."""

    def __init__(self, stage):
        import bpy
        from inspect_scarf import surfaces
        from inspect_fives import Surface

        (pad,) = stage.mats
        entries = surfaces(
            (o.name, o) for o in stage.s.objects if o.name.startswith("Evening service") or o == pad
        )
        graph = bpy.context.evaluated_depsgraph_get()
        cork = Surface(*entries.pop(pad.name), graph)
        if not entries:
            raise ValueError("Missing evening service")
        for name, pair in entries.items():
            if cork.overlaps(Surface(*pair, graph)):
                raise ValueError((stage.shot, name, "Overlapping place settings"))
        self.low, self.high, self.tree = cork.lo, cork.hi, cork.tree()

    def contacts(self, mesh, points):
        from mathutils.bvhtree import BVHTree
        from sweep_probe import face_candidates
        from sweep_table import crossing_mesh

        if np.any(points.min(0) > self.high) or np.any(points.max(0) < self.low):
            return 0
        if not face_candidates(mesh, points, self.low, self.high):
            return 0
        tri = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", tri.ravel())
        v, p = crossing_mesh(points, tri, self.low, self.high)
        if not len(p):
            return 0
        shape = BVHTree.FromPolygons(v, p, all_triangles=True)
        return len(shape.overlap(self.tree))


def require_frame(k, row):
    if k not in GLASSES:
        return
    seats = {"Junior", "Senior", "Bob", "Pony"} if k == "03" else {"Junior", "Senior", "Lead"}
    if k == "10" and row["index"] <= 61:
        seats.add("Host")
    checked = {who for who, v in row.get("clearances", {}).items() if v.get("cork") is True}
    if checked != seats or any(v.get("touch") for v in row.get("clearances", {}).values()):
        raise ValueError((k, row["index"], "Inspect cork and table contact", checked, seats))

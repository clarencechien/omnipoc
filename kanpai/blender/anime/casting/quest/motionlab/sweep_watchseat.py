"""Allow Senior's left wrist to bend inside the actual leather strap.

The shape of the watch and the wrist target stay fixed. Compress skin only
beneath the strap, after skinning and subdivision, within a narrow window
on the original forearm. Coordinates match izakaya_watch.fit_watch.
"""

import numpy as np
from joints import unit, point, mul, smooth, length

PULL_MM = 32.0
REVISION = "senior wristwatch v1"
SEAT = -0.0068
RADII = (0.0397, 0.0437)
GAP = 0.00072


def axes(t):
    w = t.rest["Wrist.L"][0]
    d = unit(t.bone("Twist.L"))
    x = unit([1, 0, 0] - d * d[0])
    basis = np.stack((x, unit(np.cross(d, x)), d))
    turn = t.D["Twist.L"]
    return point(turn, w + d * SEAT), turn[:, :3, :3] @ basis.T


def region(base, wrist, shaft):
    offset = base - wrist
    d = unit(shaft)
    z = offset @ d
    radial = length(offset - z[:, None] * d)
    return smooth((0.065 - radial) / 0.013) * smooth((0.050 - np.abs(z - SEAT)) / 0.015)


def fit(a):
    from stage import turn_cuff
    from sweep_foldcheck import require_keys
    from performer import keys
    import bpy
    from cheers_tailoring import WATCH

    if a.who != "Senior" or set(a.timepiece) != set(WATCH):
        raise ValueError("Expected Senior's complete watch")
    t = a.take
    turn_cuff(a, np.ones(t.F), distance=PULL_MM * 0.001)
    require_keys(a)
    skin = a.surfaces["Arm.L"]
    base = np.empty((len(skin.data.vertices), 3), "f")
    skin.data.vertices.foreach_get("co", base.ravel())
    mask = region(base, t.rest["Wrist.L"][0], t.bone("Twist.L"))
    key = skin.data.attributes.new("watch_seat", "FLOAT", "POINT")
    key.data.foreach_set("value", mask.astype("f"))
    origin, frame = axes(t)
    mod = skin.modifiers.new("Wrist | leather pressure", "NODES")
    g = mod.node_group = bpy.data.node_groups.new("Seat | inside strap", "GeometryNodeTree")
    for io in ("INPUT", "OUTPUT"):
        g.interface.new_socket(name="Geometry", in_out=io, socket_type="NodeSocketGeometry")

    def plug(q, pin):
        if isinstance(q, np.ndarray):
            pin.default_value = q[0]
            keys(g, "default_value", q, "Strap axes", pin)
        elif isinstance(q, (float, int)):
            pin.default_value = q
        else:
            g.links.new(q, pin)

    def node(kind, x, y):
        n = g.nodes.new(kind)
        n.location = (x * 196, y * 149)
        return n

    def vector(op, x, y, a, b):
        n = node("ShaderNodeVectorMath", x, y)
        n.operation = op
        plug(a, n.inputs[0])
        plug(b, n.inputs[3] if op == "SCALE" else n.inputs[1])
        return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def math(op, x, y, *args):
        n = node("ShaderNodeMath", x, y)
        n.operation = op
        for j, v in enumerate(args):
            plug(v, n.inputs[j])
        return n.outputs[0]

    pos = node("GeometryNodeInputPosition", 0, 0)
    d = vector("SUBTRACT", 1, 0, pos.outputs[0], origin)
    xx, yy, zz = [vector("DOT_PRODUCT", 2, 2 - i * 2, d, frame[:, :, i]) for i in range(3)]
    squares = []
    for y, axis, r in ((2, xx, RADII[0]), (0, yy, RADII[1])):
        fact = math("DIVIDE", 3, y, axis, r - GAP)
        squares.append(math("MULTIPLY", 4, y, fact, fact))
    radius = math("SQRT", 6, 2, math("ADD", 5, 2, *squares))
    cap = math("SMOOTH_MIN", 7, 2, radius, 1.0, 0.043)
    # Division by zero returns zero in a math node. The radial vector
    # also vanishes on the axis. Round off the pressure at both edges.
    amount = math("DIVIDE", 9, 2, math("SUBTRACT", 8, 2, cap, radius), radius)
    band = node("ShaderNodeMapRange", 5, -1)
    band.interpolation_type = "SMOOTHSTEP"
    plug(math("ABSOLUTE", 4, -1, zz), band.inputs[0])
    for i, v in enumerate((0.009, 0.026, 1.0, 0.0), 1):
        band.inputs[i].default_value = v
    attr = node("GeometryNodeInputNamedAttribute", 6, 0)
    attr.data_type = "FLOAT"
    attr.inputs["Name"].default_value = key.name
    gain = math("MULTIPLY", 7, 0, attr.outputs[0], band.outputs[0])
    weight = math("MULTIPLY", 10, 1, amount, gain)
    axis = vector("SCALE", 3, -3, frame[:, :, 2], zz)
    radial = vector("SUBTRACT", 9, -2, d, axis)
    offset = vector("SCALE", 11, 1, radial, weight)
    move = node("GeometryNodeSetPosition", 12, 3)
    plug(node("NodeGroupInput", 11, 3).outputs[0], move.inputs["Geometry"])
    plug(offset, move.inputs["Offset"])
    plug(move.outputs[0], node("NodeGroupOutput", 13, 3).inputs[0])
    a.watch_seat = REVISION


LAYERS = {"shirt", "facing", "edge", "sleeve", "inside", "hem", "arm"}


def confirm(a):
    from cheers_tailoring import WATCH
    from sweep_foldcheck import require_keys

    if (
        a.who != "Senior"
        or getattr(a, "watch_seat", None) != REVISION
        or set(a.timepiece) != set(WATCH)
    ):
        raise ValueError("Missing the left wristwatch fit")
    require_keys(a)
    return REVISION


def contacts(a, graph, trees, pose, tick):
    from cheers_tailoring import WATCH
    from mathutils.bvhtree import BVHTree

    if set(trees) != LAYERS or set(a.timepiece) != set(WATCH):
        raise ValueError("Incomplete cuff, watch or skin")
    tests = 0
    for name, ob in a.timepiece.items():
        if not np.allclose(ob.evaluated_get(graph).matrix_world, pose, atol=1.0e-6):
            raise ValueError(("Watch has a different reference frame", name))
        item = BVHTree.FromObject(ob, graph)
        for part, mesh in trees.items():
            tests += 1
            if hits := mesh.overlap(item):
                raise ValueError(("Watch interference", a.shot, tick, part, name, len(hits)))
    return tests


def receipt(rows, ticks):
    from cheers_tailoring import WATCH

    n = len(WATCH) * len(LAYERS)
    if [r["tick"] for r in rows] != list(ticks) or any(r.get("watch") != n for r in rows):
        raise ValueError("Check the entire left wristwatch")
    return dict(
        revision=REVISION,
        pull_mm=PULL_MM,
        parts=sorted(WATCH),
        layers=sorted(LAYERS),
        checked=len(rows),
        tests=len(rows) * n,
    )


def check(record, frames):
    from cheers_tailoring import WATCH

    if record != dict(
        revision=REVISION,
        pull_mm=PULL_MM,
        parts=sorted(WATCH),
        layers=sorted(LAYERS),
        checked=frames,
        tests=len(WATCH) * len(LAYERS) * frames,
    ):
        raise ValueError("Check every watch component against the sleeve and wrist")
    return record["tests"]

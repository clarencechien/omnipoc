"""28d. Ease dense elbow folds and preserve independent lining motion.

The two XPBD sheets already have separate position fields. A material
point gap alone does not bound the gap between finished *surfaces*. The
fold correction is applied to both sheets. The lining contact constraint
uses the actual posed outer normals, with allowance for the facing.
"""

import bpy
import numpy as np

from deform import cache, skin
from joints import smooth, unit, dot, length


def gather(a, s, q):
    """Fit the ribbed end to the bind forearm, retaining a flared entrance.

    The facing and the piping are cut from this same ring. Measure the
    change at the skin first, then filter only the change around the weft
    so that the little ribs in the knit survive.
    """
    from mathutils.bvhtree import BVHTree
    from izakaya_palm import read

    tag = ".L" if s > 0 else ".R"
    arm = a.surfaces["Arm" + tag].data
    body = BVHTree.FromPolygons(read(arm).tolist(), [tuple(p.vertices) for p in arm.polygons])
    world = a.xyz(q)
    points = world.reshape(-1, 3)
    closest = np.array([body.find_nearest(p)[0] for p in points])
    v = (points - closest).reshape(world.shape)
    amount = np.linspace(0, 1, len(q))[:, None]
    change = unit(v) * ((0.00845 - length(v)) * smooth((amount - 0.057) / 0.83))[..., None]
    for _ in range(17):
        change = 0.52 * change + 0.24 * (np.roll(change, 1, axis=1) + np.roll(change, -1, axis=1))
    return a.art(world + change)


def jacket(actor):
    # Set this on the pattern, before Actor.setup cuts the armhole.
    # The earlier short gathered sleeves ended close to the elbow crease.
    actor.cuff_drop_m = {"Bob": 0.049, "Pony": 0.044}.get(actor.who, 0.0)
    if not actor.male:
        actor.shape_band = gather
    return actor


def fair(rows, columns, k):
    # Bending regularizer along the grain, with fixed armhole and cuff.
    # The transverse regularizer is periodic across the underarm dart.
    r = np.eye(rows)
    d = np.diff(r, n=2, axis=0)
    B = d.T @ d
    B[[0, -1]] = 0.0
    along = np.linalg.inv(r + k[0] * B)
    c = np.eye(columns)
    b = np.roll(c, 1, 0) - 2 * c + np.roll(c, -1, 0)
    across = np.linalg.inv(c + k[1] * (b.T @ b))
    return along, across


def press(q, guides):
    # q: frame, rows, columns, xyz.
    along, across = guides
    r = along @ q.reshape(len(q), len(along), -1)
    r = r.reshape(q.shape)
    r[:, 1:-1] = np.einsum("ij,frjk->frik", across, r[:, 1:-1], optimize=True)
    return r


def unfold(q, shrink, support, strength=670.0, steps=48, across=11.0):
    """Keep a strip of compressed sleeve from turning inside out.

    Use the local orientation of a wider patch as the support plane.
    Each quad contributes signed area along its smoothed normal. Its two
    material derivatives give the four corner gradients. Solve for a
    nonnegative pressure, with a bending penalty along and across the
    grain. The full cuff and armhole are pinned, and circumferential
    indexing wraps. Lengths are in metres except shrink (mm).
    """
    count, cols = q.shape[:2]
    E = np.eye(count)
    D = np.diff(E, axis=0)
    d = np.diff(E, n=2, axis=0)
    H = E + strength * (d.T @ d)
    inverse = np.zeros_like(H)
    inverse[1:-1, 1:-1] = np.linalg.inv(H[1:-1, 1:-1])
    F = np.eye(cols)
    c = np.roll(F, 1, 0) + np.roll(F, -1, 0) - 2 * F
    transverse = np.linalg.inv(F + across * (c.T @ c))

    def filt(a, l, w):
        along = (l @ a.reshape(len(a), -1)).reshape(a.shape)
        return np.einsum("ij,fjk->fik", w, along, optimize=True)

    def edges(z):
        prev = np.roll(z, -1, 1)
        mid = 0.5 * (z + prev)
        return mid[1:] - mid[:-1], 0.5 * ((prev - z)[1:] + (prev - z)[:-1])

    u, v = edges(q)
    # Smooth the oriented areas to estimate the forward turning of the material
    g = np.diff(E[:-1, :-1], axis=0)
    b = g.T @ g
    A = np.linalg.inv(np.eye(count - 1) + support * 1170 * (b @ b))
    B = np.linalg.inv(F + support * 93 * (c @ c))
    normal = unit(filt(np.cross(u, v), A, B))
    Dv = np.roll(F, 1, 0) - F
    rate = 0.35 / (
        np.linalg.eigvalsh(D @ inverse @ D.T)[-1]
        + 0.5 * np.linalg.eigvalsh(Dv @ transverse @ Dv.T)[-1]
    )
    un = np.zeros_like(u[..., 0])
    active = un
    z = q
    for k in range(steps):
        gu = np.cross(v, normal)
        gv = np.cross(normal, u)
        mag = np.maximum(0.004, np.sqrt(length(gu) ** 2 + 0.5 * length(gv) ** 2))
        proj = dot(gu, u) / mag
        val = np.maximum(0, active + rate * (shrink * 0.001 - proj))
        active = val + (val - un) * (k / (k + 3))
        un = val
        gu *= 0.5 * (active / mag)[..., None]
        gv *= 0.5 * (active / mag)[..., None]
        x = gu + np.roll(gu, 1, 1)
        y = np.roll(gv, 1, 1) - gv
        h = np.zeros_like(q)
        h[1:] += y + x
        h[:-1] += y - x
        z = q + filt(h, inverse, transverse)
        u, v = edges(z)
    distance = length(z - q)
    if not np.all(np.isfinite(distance)) or distance.max() > 0.080:
        raise ValueError(f"Unstable sleeve pressure {distance.max()}")
    return z


def ease(a, p, outer):
    # Reconstruct the same dense pose as the dual-quaternion armature
    # followed by the material-coordinate sampler, before subdivision.
    from joints import angle

    t = a.take
    name = p.name
    w = next(data[3] for data in a.seams if data[0] == name)
    rows, cols = p.q.shape[:2]
    xyz = skin(t, p.q, w)
    ix, uv = p.interpolator
    u, v = uv.T
    stencil = np.stack(((1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v), axis=0)
    lookup = p.assign.ravel()[ix]
    x = xyz.reshape(t.F, -1, 3)
    for j, b in enumerate(stencil):
        x += outer[:, lookup[:, j]] * b[None, :, None]
    q = x.reshape(t.F, rows, cols, 3)
    row = np.linspace(0.0, 1.0, rows)
    r = q.copy()
    if not a.male:
        # At deep flexion the inside of a gathered sleeve reverses
        # direction while the outside is still in tension. Ease just the
        # compressed meridians across the crook, with the hem held firm.
        side = name[-2:]
        sh, el, wr = [t.at(k + side) for k in ("Arm", "Forearm", "Wrist")]
        bend = np.degrees(angle(el - sh, wr - el))
        front = np.cos(np.arange(cols) * np.pi * 2 / cols - np.pi)
        fade = smooth((front + 0.25) / 0.92)
        lo = round(rows * 0.36)
        u = smooth((row - 0.28) / 0.24)
        span = (row - row[lo]) / (1 - row[lo])
        chord = q[:, lo : lo + 1] + span[None, :, None, None] * (q[:, -1:] - q[:, lo : lo + 1])
        factor = (0.865 if a.who == "Bob" else 0.596) * smooth((bend - 43) / 52)
        r += (chord - q) * (factor[:, None, None] * u[None, :, None] * fade[None, None, :])[
            ..., None
        ]
    body, cap = (
        ((180.0, 5.0), (2200.0, 48.0))
        if not a.male
        else (((13.0, 1.2), (565.0, 11.0)) if a.host else ((4.0, 0.28), (127.0, 4.0)))
    )
    result = press(r, fair(rows, cols, body))
    soft = press(result, fair(rows, cols, cap))
    result += (soft - result) * smooth((0.51 - row) / 0.23)[None, :, None, None]
    if a.male:
        shrink, support = (1.94, 5.5) if a.host else (1.67, 3.35)
        if a.senior:
            shrink, support = (2.02, 17.0) if name.endswith(".R") else (1.85, 6.62)
        result = np.stack([unfold(x, shrink, support) for x in result])
    elif a.who == "Bob":
        # Preserve the gathers at the elasticated wrist. The allowance at
        # the armhole needs a little room for the lining during the lift.
        for x in result:
            x[:48] = unfold(x[:48], 0.87, 4.8, strength=340.0, across=42.0)
    change = result - q
    change[:, (0, -1)] = 0.0
    return change.reshape(t.F, -1, 3).astype("f")


def prepare(a, panels, outer):
    a.fold_rails = {p.ob: (p, ease(a, p, outer)) for p in panels if p.sleeve}


def group(name, slots):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    for pin, dtype in [("Geometry", "Geometry"), *slots]:
        tree.interface.new_socket(name=pin, in_out="INPUT", socket_type="NodeSocket" + dtype)
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = x, y
        return n

    link = tree.links.new
    src = node("NodeGroupInput", -1580, 510)
    sink = node("NodeGroupOutput", 1280, 420)
    obj = node("GeometryNodeObjectInfo", -1330, 190)
    obj.transform_space = "ORIGINAL"
    link(src.outputs[1], obj.inputs["Object"])
    return tree, node, link, src, sink, obj.outputs["Geometry"]


def attach(ob, tree, values, before=()):
    mod = ob.modifiers.new(tree.name, "NODES")
    mod.node_group = tree
    for socket in tree.interface.items_tree:
        if socket.name in values:
            mod[socket.identifier] = values[socket.name]
    for i, q in enumerate(ob.modifiers):
        if q.name.startswith(before) or q.type in ("SUBSURF", "SOLIDIFY"):
            ob.modifiers.move(len(ob.modifiers) - 1, i)
            break


def follow(ob, source, index):
    name = "Ease | Sleeve compression"
    attr = "Warp rail"
    tree = bpy.data.node_groups.get(name)
    if tree is None:
        tree, node, link, src, sink, geometry = group(name, [("Sample", "Object")])
        coord = node("GeometryNodeInputPosition", -915, -180)
        ids = node("GeometryNodeInputNamedAttribute", -965, -294)
        ids.data_type = "INT"
        ids.inputs["Name"].default_value = attr
        tap = node("GeometryNodeSampleIndex", -677, 27)
        tap.data_type = "FLOAT_VECTOR"
        tap.domain = "POINT"
        link(geometry, tap.inputs["Geometry"])
        link(coord.outputs[0], tap.inputs["Value"])
        link(ids.outputs["Attribute"], tap.inputs["Index"])
        move = node("GeometryNodeSetPosition", -296, 403)
        sink.location = (12, 368)
        link(src.outputs[0], move.inputs[0])
        link(tap.outputs["Value"], move.inputs["Offset"])
        link(move.outputs[0], sink.inputs[0])
    label = ob.data.attributes.new(attr, "INT", "POINT")
    label.data.foreach_set("value", np.ascontiguousarray(index, "i4"))
    attach(
        ob, tree, {"Sample": source}, ("Contact | ", "Subdivision", "Solidify", "Ease | Bunched")
    )


def stitch(a, ob, lining):
    p, delta = a.fold_rails.pop(ob)
    source = cache(p.name + " | press " + a.who, delta)
    for part in (ob, lining):
        follow(part, source, np.arange(len(ob.data.vertices)))
    if a.male:
        for seam in a.rig.children:
            if not seam.name.startswith("Sleeve seam" + p.name[-2:]):
                continue
            xyz = np.empty((len(seam.data.vertices), 3), "f")
            seam.data.vertices.foreach_get("co", xyz.ravel())
            rows, cols = p.q.shape[:2]
            tube = xyz.reshape(rows, -1, 3)
            miss = np.linalg.norm(p.q - tube.mean(1)[:, None], axis=2).max(0)
            j = int(miss.argmin())
            if miss[j] > 1.0e-6:
                raise ValueError(seam.name)
            follow(seam, source, np.repeat(np.arange(rows) * cols + j, tube.shape[1]))


def lining_group():
    name = "Lining | Material contact"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    tree, node, link, src, sink, surface = group(
        name, [("Shell", "Object"), ("Clearance", "Float"), ("Slip", "Float")]
    )
    normal = node("GeometryNodeInputNormal", -1600, -190)
    blur = node("GeometryNodeBlurAttribute", -1370, -258)
    blur.data_type = "FLOAT_VECTOR"
    blur.inputs["Iterations"].default_value = 4
    link(normal.outputs[0], blur.inputs["Value"])
    coord = node("GeometryNodeInputPosition", -1333, -491)
    index = node("GeometryNodeInputIndex", -1322, -604)

    def tap(field, y):
        n = node("GeometryNodeSampleIndex", -1060, y)
        n.data_type = "FLOAT_VECTOR"
        n.domain = "POINT"
        link(surface, n.inputs["Geometry"])
        link(field, n.inputs["Value"])
        link(index.outputs[0], n.inputs["Index"])
        return n.outputs["Value"]

    def math(op, u, v, x, y):
        n = node("ShaderNodeMath", x, y)
        n.operation = op
        for j, value in enumerate((u, v)):
            if isinstance(value, float):
                n.inputs[j].default_value = value
            else:
                link(value, n.inputs[j])
        return n.outputs[0]

    def vec(op, u, v, x, y):
        n = node("ShaderNodeVectorMath", x, y)
        n.operation = op
        link(u, n.inputs[0])
        if v is not None:
            link(v, n.inputs[3 if op == "SCALE" else 1])
        return n.outputs[1 if op in ("DOT_PRODUCT", "LENGTH") else 0]

    # Use the same material point, avoiding a switch to the opposite
    # fold when two ridges pass close to one another. Project only the
    # part of the thickness field outside the feasible interval.
    x = tap(coord.outputs[0], 115)
    n = vec("NORMALIZE", tap(blur.outputs["Value"], -190), None, -833, -178)
    delta = vec("SUBTRACT", x, coord.outputs[0], -829, 117)
    depth = vec("DOT_PRODUCT", n, delta, -603, -60)
    inside = math("MAXIMUM", depth, src.outputs["Clearance"], -360, 180)
    limit = math("ADD", src.outputs["Clearance"], 0.00245, -369, 386)
    sep = math("MINIMUM", inside, limit, -140, 338)
    offset = vec("SCALE", n, sep, 87, 298)
    push = vec("SCALE", n, depth, -383, -134)
    slide = vec("SUBTRACT", delta, push, -152, -122)
    extent = vec("LENGTH", slide, None, 55, -190)
    amount = math("DIVIDE", src.outputs["Slip"], extent, 248, -195)
    amount = math("MINIMUM", amount, 0.398, 446, -166)
    slip = vec("SCALE", slide, amount, 655, -41)
    inner = vec("SUBTRACT", x, offset, 488, 347)
    target = vec("SUBTRACT", inner, slip, 836, 198)
    move = node("GeometryNodeSetPosition", 1045, 450)
    link(src.outputs[0], move.inputs[0])
    link(target, move.inputs["Position"])
    link(move.outputs[0], sink.inputs[0])
    return tree


def line(a):
    a.sheets = {}
    tree = lining_group()
    for ob in a.interlining:
        under = bpy.data.objects["Lining | " + ob.name]
        if ob in a.fold_rails:
            stitch(a, ob, under)
            if a.host:
                # The indigo wrap leaves the upper arm open inside its
                # armhole. A far query beyond that cut can return an
                # inverted normal and tug on the sewn shoulder. Keep
                # contact local to the skin and turned hem.
                for panel in (ob, under):
                    for contact in panel.modifiers:
                        if contact.name.startswith("Contact | Arm"):
                            for socket in contact.node_group.interface.items_tree:
                                if socket.name == "Band":
                                    contact[socket.identifier] = 0.016
                            panel.update_tag()
        if ob.name.startswith(("Gathered", "Cardigan", "Trouser")):
            # Redistribute dense gathers before computing the lining offset.
            where = next(
                (i for i, m in enumerate(ob.modifiers) if m.type in ("SUBSURF", "SOLIDIFY")), None
            )
            mod = ob.modifiers.new("Ease | Interlining", "SMOOTH")
            mod.factor = 0.718
            mod.iterations = 4
            if where is not None:
                ob.modifiers.move(len(ob.modifiers) - 1, where)
        # The input vertex order still corresponds on both sides here.
        # Keep all pose, contact and ease modifiers on the collider.
        shell = ob.copy()
        shell.name = "Cut | " + ob.name
        for mod in list(shell.modifiers):
            if mod.type in ("SUBSURF", "SOLIDIFY"):
                shell.modifiers.remove(mod)
        bpy.context.scene.collection.objects.link(shell)
        shell.hide_render = True
        shell.hide_set(True)
        shell.display_type = "WIRE"
        thickness = next((mod for mod in ob.modifiers if mod.type == "SOLIDIFY"), None)
        # The original Solidify modifier also produced a third surface
        # on the reverse side of the garment. The simulated lining now
        # forms that surface. Retain only the turned edge on the outer.
        if thickness:
            thickness.offset = -1.0
            thickness.use_rim_only = True
            thickness.thickness = min(0.00112, 0.42 * thickness.thickness)
        gap = (1.5 * thickness.thickness if thickness else 0.0015) + 0.00190
        attach(under, tree, {"Shell": shell, "Clearance": gap, "Slip": 0.00023})
        a.sheets[ob] = under
    if a.fold_rails:
        raise ValueError("Unused sleeve correction")

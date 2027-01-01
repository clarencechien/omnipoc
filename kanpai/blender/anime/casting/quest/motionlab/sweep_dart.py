"""Use the simulated sleeve's two sewn contours to fit an elbow in motion.

Near a deep bend, the inside seam has only a fraction of the fabric length
needed on the outside. Each line of material gets its own curve, twisted
between the two fitted boundaries. The moving cuff and shoulder stay pinned.
"""

import numpy as np
from joints import unit, smooth

START = 32


def loft(rings, bones, who):
    sh, e, w = bones
    u, v = unit(e - sh), unit(w - e)
    n = unit(np.cross(u, v))
    b, c = np.cross(n, u), np.cross(n, v)
    t = np.linspace(0, 1, 77 - START)[:, None, None]
    a, z = rings - e
    # Project each point along the humerus and ulna. Allow extra travel on
    # the outside of the bend, short but non-zero tangents in the fold.
    sweep = np.linalg.norm(u - v) / max(0.5, np.linalg.norm(u + v))
    ca, cz = a @ b, z @ c
    mean = (ca + cz) * 0.5
    balance = (1 + np.clip(mean / 0.044, -1, 1)) * 0.5
    scale = 0.73 - 0.28 * balance
    p = a + (scale * np.maximum(0.012, -a @ u - mean * sweep))[:, None] * u
    q = z - (scale * np.maximum(0.012, z @ v - mean * sweep))[:, None] * v
    curve = (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * p + 3 * t * t * (1 - t) * q + t**3 * z
    # The gathered blouse keeps more room than the ribbed cardigan. Sample
    # along the turn so the silhouette can follow the cloth grain and twist.
    tangent = unit((1 - t) * u + t * v)
    towards = np.cross(n, tangent)
    away = unit(
        (1 - t) * (ca[:, None] * towards + (a @ n)[:, None] * n)
        + t * (cz[:, None] * towards + (z @ n)[:, None] * n)
    )
    inside = (away * towards).sum(axis=2)
    depth, breadth = (0.019, 0.017) if who == "Bob" else (0.011, 0.010)
    add = breadth + (depth - breadth) * (away @ n) ** 2
    extra = (
        (16 * t * t * (1 - t) ** 2) * ((1 - 0.94 * smooth((inside + 0.03))) * add)[..., None] * away
    )
    return curve + extra + e


def anchors(a, panels, outer):
    from deform import skin

    if a.who not in ("Bob", "Pony"):
        return
    panel = next(p for p in panels if p.sleeve and p.name.endswith(".L"))
    rest = panel.q
    n, m = rest.shape[:2]
    if n != 77 or panel.ob.hide_render or len(panel.ob.data.vertices) != n * m:
        raise ValueError("Use the full left sleeve pattern")
    ids = np.r_[np.arange(START * m, (START + 1) * m), np.arange((n - 1) * m, n * m)]
    cloth = panel.ob
    names = {v.index: v.name for v in cloth.vertex_groups if v.name in a.take.R}
    groups = {}
    for k, ix in enumerate(ids):
        for link in cloth.data.vertices[int(ix)].groups:
            if link.group in names:
                groups.setdefault(names[link.group], np.zeros(2 * m))[k] = link.weight
    poses = skin(a.take, rest[[START, -1]], groups)
    indices, uv = panel.interpolator
    loc = panel.assign.ravel()[indices[ids]]
    u, v = uv[ids].T
    f = np.stack(((1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v), 1)
    slip = np.einsum("frci,rc->fri", outer[:, loc], f)
    a.wave_pattern = (cloth, poses + slip.reshape(poses.shape))


def bind(a):
    import bpy
    from deform import cache

    shell, rings = a.wave_pattern
    bones = np.stack([a.take.at(k + ".L") for k in ("Arm", "Forearm", "Wrist")], axis=1)
    target = np.asarray([loft(curve, frame, a.who) for curve, frame in zip(rings, bones)], "f")
    if not np.allclose(target[:, [0, -1]], rings, atol=1.0e-6):
        raise ValueError("Check the attachment and the cuff")
    f, n, m, _ = target.shape
    sample = cache("Elbow | " + a.who, target.reshape(f, n * m, 3))
    # Keep playback on the full-resolution material grid. A correction
    # interpolated from the simulation cage reintroduces a pinch between knots.
    mesh = shell.data
    v = np.arange(77) - START
    blend = np.repeat(smooth(v / 10), m).astype("f")
    blend[-m:] = 0
    anchor = mesh.attributes.new("Sleeve | reach", "FLOAT", "POINT")
    anchor.data.foreach_set("value", blend)
    mix = shell.modifiers.new("Wave | ease elbow", "NODES")
    tree = mix.node_group = bpy.data.node_groups.new("Ease inside elbow", "GeometryNodeTree")
    for d in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=d, socket_type="NodeSocketGeometry")

    def node(kind, x, y):
        ob = tree.nodes.new(kind)
        ob.location = (x, y)
        return ob

    link = tree.links.new
    inp = node("NodeGroupInput", -860, 420)
    info = node("GeometryNodeObjectInfo", -905, -75)
    info.transform_space = "ORIGINAL"
    info.inputs["Object"].default_value = sample
    tap = node("GeometryNodeSampleIndex", -372, -75)
    tap.data_type = "FLOAT_VECTOR"
    tap.domain = "POINT"
    link(info.outputs["Geometry"], tap.inputs["Geometry"])
    pos = node("GeometryNodeInputPosition", -646, -160)
    link(pos.outputs[0], tap.inputs["Value"])
    minus = node("ShaderNodeMath", -660, -330)
    minus.operation = "SUBTRACT"
    index = node("GeometryNodeInputIndex", -920, -330)
    link(index.outputs[0], minus.inputs[0])
    minus.inputs[1].default_value = m * START
    link(minus.outputs[0], tap.inputs["Index"])
    fade = node("GeometryNodeInputNamedAttribute", -665, 219)
    fade.data_type = "FLOAT"
    fade.inputs["Name"].default_value = anchor.name
    interp = node("ShaderNodeMix", 2, -25)
    interp.data_type = "VECTOR"
    # The hands are already moving in the reverse angle, and the elbows
    # remain bent after the wave. Fit this seam throughout the performance.
    link(fade.outputs["Attribute"], interp.inputs[0])
    link(pos.outputs[0], interp.inputs[4])
    link(tap.outputs["Value"], interp.inputs[5])
    move = node("GeometryNodeSetPosition", 221, 360)
    link(inp.outputs["Geometry"], move.inputs["Geometry"])
    link(interp.outputs[1], move.inputs["Position"])
    out = node("NodeGroupOutput", 466, 400)
    link(move.outputs["Geometry"], out.inputs[0])
    index = next(k for k, o in enumerate(shell.modifiers) if o.name.startswith("Ease the crown"))
    shell.modifiers.move(len(shell.modifiers) - 1, index)
    return mix

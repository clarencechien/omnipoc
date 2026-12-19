"""Swept sleeve and trouser construction on the evaluated IK chains."""

import numpy as np, bpy
from math import pi
from bind import bind_skin
from rigging import unit
from stagecraft import name
from groom720 import smooth


def coords(o):
    keys = o.data.shape_keys.key_blocks
    x = np.empty((len(keys), len(o.data.vertices), 3), "f")
    for key, v in zip(keys, x):
        key.data.foreach_get("co", v.ravel())
    return x


def write(o, x):
    assert np.isfinite(x).all()
    for key, v in zip(o.data.shape_keys.key_blocks, x, strict=True):
        key.data.foreach_set("co", np.ascontiguousarray(v, "f").ravel())
    o.data.update()


def chain(p, leg, edge, old, under):
    frames = len(p)
    a, b, c = p.transpose(1, 0, 2)
    A = unit(b - a)
    B = unit(c - b)
    N = unit(np.cross(A, B))
    I = np.cross(N, A)
    theta = np.arccos((A * B).sum(-1).clip(-1, 1))
    # A tangent circular fillet replaces the collapsed miter on the inside of a bend.
    radius = np.minimum(
        0.148 if leg else 0.096, (0.265 if leg else 0.191) / np.maximum(0.001, np.tan(theta * 0.5))
    )
    offset = radius * np.tan(0.5 * theta)
    first = b - A * offset[:, None]
    center = first + radius[:, None] * I
    last = b + B * offset[:, None]
    left = np.linspace(0, 1, 11)[None, :, None]
    right = np.array([0.11, 0.22, 0.34, 0.46, 0.57, 0.68, 0.77, 0.84, 0.90, 0.96, 1])[None, :, None]
    angle = theta[:, None] * np.linspace(0.11111111, 1, 9)[None, :]
    arcdir = np.cos(angle[:, :, None]) * I[:, None] - np.sin(angle[:, :, None]) * A[:, None]
    curve = center[:, None] - arcdir * radius[:, None, None]
    a0 = a - A * 0.036 if leg else a
    c0 = c - B * (0.008 if leg else 0.021)
    centers = np.concatenate(
        [
            a0[:, None] + left * (first - a0)[:, None],
            curve,
            last[:, None] + right * (c0 - last)[:, None],
        ],
        axis=1,
    )
    # Ten straight stations, nine around the pivot, eleven towards the cuff.
    centers = np.delete(centers, 10, axis=1)
    V = np.concatenate(
        [np.repeat(I[:, None], 10, axis=1), arcdir, np.repeat(np.cross(N, B)[:, None], 11, axis=1)],
        axis=1,
    )
    # Start with the armhole's winding and transport its phase down the limb.
    seed = edge if not leg else old[:, 3]
    seed = seed - seed.mean(axis=1, keepdims=True)
    x = np.sum(seed * N[:, None], axis=-1)
    y = np.sum(seed * I[:, None], axis=-1)
    q = x + 1j * y
    u = np.arange(18) * 2 * pi / 18
    sign = 1 if np.mean((np.roll(q, -1, axis=1) * q.conj()).imag) >= 0 else -1
    phase = np.angle((q * np.exp(-1j * sign * u)).sum(1))
    U = (phase[:, None] + u * sign)[:, None, :]
    k = np.linspace(0, 1, 30)[None, :, None]
    rad = np.interp(
        np.arange(30),
        [0, 1, 3, 6, 9, 13, 16, 19, 23, 26, 28, 29],
        (
            [0.034, 0.075, 0.095, 0.097, 0.081, 0.073, 0.078, 0.082, 0.078, 0.071, 0.064, 0.063]
            if leg
            else [
                0.077,
                0.089,
                0.093,
                0.083,
                0.073,
                0.070,
                0.072,
                0.074,
                0.065,
                0.056,
                0.052,
                0.050,
            ]
        ),
    )[None, :, None]
    pressure = (1 - np.cos(theta))[:, None, None]

    # Inherit the simulated ripple in the original shell and lining as separate
    # radial displacements, instead of inheriting their folded-over triangles.
    def wrinkles(source):
        r = np.linalg.norm(source - source.mean(2, keepdims=True), axis=-1)
        return (r - r.mean(-1, keepdims=True)).clip(-0.007, 0.007)

    wr = wrinkles(old)
    taper = np.exp(-(((k - 0.5) / 0.22) ** 2))
    compression = 0.65 * pressure * taper * np.maximum(0, np.sin(U))
    phase = 1.5 * np.sin(2 * U) + k * 67 + wr * 190
    R = rad + 0.52 * wr + 0.0045 * taper * np.cos(phase) * (0.6 + compression)
    R += 0.0022 * np.cos(3 * U + k * 14)
    R -= 0.009 * compression
    inner_limit = radius[:, None, None] * 0.87
    R -= np.maximum(0, R - inner_limit) * np.maximum(0, np.sin(U))
    vector = N[:, None, None, :] * np.cos(U)[..., None] + V[:, :, None, :] * np.sin(U)[..., None]
    out = centers[:, :, None, :] + vector * R[..., None]
    if not leg:
        # Lift at the deltoid and let tension fall off into the upper arm.
        d = (np.arange(7) / 7)[None, :, None, None]
        radial = unit(edge - edge.mean(1, keepdims=True))
        start = out[:, 7]
        cap = unit(radial + 0.7 * vector[:, 7] + np.array([0, 0, 0.45]))
        out[:, :7] = (
            edge[:, None] * (1 - d) + start[:, None] * d + np.sin(pi * d) * 0.026 * cap[:, None]
        )
    lining = centers[:, :, None, :] + vector * (R - 0.011 + wrinkles(under) * 0.32)[..., None]
    if not leg:
        # Set in the inner sleeve on a rounded arm cap. It starts along
        # the humeral axis, inside the armhole, not on the folded seam.
        s = np.linspace(0.36, 0.77, 8)[None, :, None]
        cap = a[:, None] + (first - a)[:, None] * s
        r = np.array([0.043, 0.048, 0.052, 0.055, 0.056, 0.057, 0.058, 0.060])
        lining[:, :8] = cap[:, :, None] + vector[:, :8] * r[None, :, None, None]
    else:
        lining[:, 0] += 0.013 * A[:, None]
    lining[:, -1] -= 0.009 * B[:, None]
    return out, lining


def skin_pose(o, skin):
    # Ring weights are uniform; evaluate them once per cross-section.
    x = coords(o).reshape(-1, 30, 18, 3)
    weights = np.zeros((30, 3))
    for i in range(30):
        for g in o.data.vertices[i * 18].groups:
            weights[i, g.group] = g.weight
    mats = np.stack([skin[o.parent, g.name] for g in o.vertex_groups], axis=1)
    f = np.einsum("vk,fkij->fvij", weights, mats)
    return x @ f[:, :, :3, :3].transpose(0, 1, 3, 2) + f[:, :, None, :3, 3]


def tailor(s, rigs, pose, skin, spine):
    inners = {o["under"]: o for o in s.objects if "under" in o}
    for rig in rigs:
        who = rig.name[4:]
        coat = next(o for o in s.objects[who + ".Spine"].children if name(o) == "Tailoring")
        layer = inners[coat.name]
        p = coords(coat).reshape(-1, 10, 28, 3)
        under = coords(layer).reshape(p.shape)
        # Retain the original hem dynamics and relax sharp, isolated folds.
        p[:, :4] = 0.65 * p[:, :4] + 0.175 * (np.roll(p[:, :4], 1, 2) + np.roll(p[:, :4], -1, 2))
        for sign, k in [(1, ".L"), (-1, ".R")]:
            m = spine[rig]
            loc = np.einsum("fji,fj->fi", m[:, :3, :3], pose[rig, "arm", k][:, 0] - m[:, :3, 3])
            w = smooth((sign * p[:, :, :, 0] - 0.055) / 0.128) * smooth(
                (p[:, :, :, 2] - 0.26) / 0.185
            )
            # The top line follows the clavicle. The high point is medial
            # to the socket, rather than on the outside of the sleeve.
            p[:, :, :, 2] += w * (0.56 * (loc[:, 2, None, None] - 0.397) - 0.014)
            p[:, :, :, 1] += w * loc[:, 1, None, None] * 0.36
        p[:, 7:9, :, 2] += 0.003
        write(coat, p.reshape(len(p), -1, 3))
        ctr = p.mean(2, keepdims=True)
        L = ctr + (p - ctr) * 0.88 + 0.10 * (under - p)
        L[:, 0, :, 2] = p[:, 0, :, 2] + 0.013
        L[:, 1, :, 2] = np.maximum(L[:, 1, :, 2], L[:, 0, :, 2] + 0.012)
        L[:, -1, :, 2] = p[:, 8, :, 2].min(1)[:, None] - 0.008
        L[:, -2, :, 2] = L[:, -1, :, 2] - 0.009
        L[:, 7, :, 2] = np.minimum(L[:, 7, :, 2], L[:, -2, :, 2] - 0.007)
        write(layer, L.reshape(len(p), -1, 3))
        for o in list(rig.children):
            tag = name(o)
            if tag not in ("Wool", "Trouser"):
                continue
            leg = tag == "Trouser"
            key = o.vertex_groups[1].name[-2:]
            m = spine[rig]
            edge = None
            if not leg:
                edge = p.reshape(len(p), -1, 3)[:, list(o["seam_indices"])]
                edge = edge @ m[:, :3, :3].transpose(0, 2, 1) + m[:, None, :3, 3]
            inner = inners[o.name]
            xyz = pose[rig, "leg" if leg else "arm", key]
            outer, lining = chain(xyz, leg, edge, skin_pose(o, skin), skin_pose(inner, skin))
            for ob, q in [(o, outer), (inner, lining)]:
                write(ob, bind_skin(ob, q.reshape(len(p), -1, 3), skin))
        join(s, rig, coat)


def join(s, rig, coat):
    # Live welded render surface, downstream of both skinning and shape keys.
    obj = bpy.data.objects.new("Suit " + rig.name[4:], bpy.data.meshes.new("Jacket"))
    s.collection.objects.link(obj)
    obj.parent = rig
    group = bpy.data.node_groups.new("Seam " + rig.name, "GeometryNodeTree")
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    output = group.nodes.new("NodeGroupOutput")
    join = group.nodes.new("GeometryNodeJoinGeometry")
    for o in [coat] + [o for o in rig.children if name(o) == "Wool"]:
        source = group.nodes.new("GeometryNodeObjectInfo")
        source.transform_space = "RELATIVE"
        source.inputs["Object"].default_value = o
        group.links.new(source.outputs["Geometry"], join.inputs["Geometry"])
        o.hide_render = True
        o.hide_set(True)
    seam = group.nodes.new("GeometryNodeMergeByDistance")
    seam.inputs["Distance"].default_value = 0.000006
    group.links.new(join.outputs[0], seam.inputs["Geometry"])
    group.links.new(seam.outputs[0], output.inputs[0])
    obj.modifiers.new("Armhole stitch", "NODES").node_group = group
    sub = obj.modifiers.new("Press", "SUBSURF")
    sub.levels = sub.render_levels = 1

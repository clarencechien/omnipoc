"""Sewing primitives. Pattern panels carry bind, seam and simulation data."""

import numpy as np
from math import pi
from shapes import col, material, vec, unit, tube, ball, grid, thick
from actor import bind


def angles(n):
    return np.linspace(-pi, pi, n, endpoint=False)[None]


def rows(n):
    return np.linspace(0, 1, n)[:, None]


def section(a, r, w, front, back, e=1.0):
    c = np.cos(a)
    d = (front + back) * 0.5 + (front - back) * 0.5 * np.sign(c) * abs(c) ** e
    return vec(w * np.sin(a), d, r)


def cloth(label, hex, kind="twill"):
    # Surface response of the outer fibres is separate from the fabric base.
    rough, spec, fuzz, noise = {
        "twill": (0.603, 0.154, 0.214, (185, 0.372, 0.000159)),
        "silk": (0.423, 0.276, 0.289, (278, 0.167, 0.000071)),
        "wool": (0.789, 0.147, 0.272, (232, 0.447, 0.000243)),
        "linen": (0.706, 0.152, 0.195, (206, 0.443, 0.000202)),
        "jersey": (0.687, 0.072, 0.094, (256, 0.413, 0.000183)),
        "shirt": (0.574, 0.185, 0.136, (288, 0.265, 0.000121)),
    }[kind]
    m = material(label, hex, rough, spec, sheen=fuzz * 0.761, bump=noise)
    tree = m.node_tree
    tex = next(o for o in tree.nodes if o.type == "TEX_NOISE")
    # Use the rest position before skinning, in metres, so threads stay
    # fixed on the garment and have the same scale at a lapel and a sleeve.
    m["weave"] = kind
    attrib = tree.nodes.new("ShaderNodeAttribute")
    attrib.attribute_name = "Loom"
    attrib.location = (-1670, 80)
    tree.links.new(attrib.outputs["Vector"], tex.inputs["Vector"])
    tex.inputs["Scale"].default_value = dict(silk=879, linen=533, jersey=726, wool=689, twill=667).get(
        kind, 738
    )
    tex.inputs["Detail"].default_value = 2.7
    bs = tree.nodes.get("Principled BSDF")
    fleck = tree.nodes.new("ShaderNodeValToRGB")
    fleck.location = (-530, 338)
    strength = dict(jersey=0.334, linen=0.322, silk=0.181, wool=0.296).get(kind, 0.23)
    for k, element in enumerate(fleck.color_ramp.elements):
        element.position = (0.348, 0.652)[k]
        element.color = (*col(hex) * (0.929 + (2 * k - 1) * strength), 1.0)

    # Two bias-cut yarns alternate over/under. Micro slubs vary their
    # response. The normal and colour follow the same thread pattern.
    def new(name, x, y):
        n = tree.nodes.new("ShaderNode" + name)
        n.location = (x, y)
        return n

    link = tree.links.new

    def scalar(op, l, r, x, y):
        b = new("Math", x, y)
        b.operation = op
        for j, p in enumerate((l, r)):
            if isinstance(p, (int, float)):
                b.inputs[j].default_value = p
            else:
                link(p, b.inputs[j])
        return b.outputs[0]

    pitch = dict(
        wool=0.00159, jersey=0.00199, linen=0.00185, shirt=0.00116, silk=0.0012, twill=0.00157
    )[kind]
    paths = []
    for j, axis in enumerate(((0.37, 0.303, 1.0), (0.861, 0.597, -0.412))):
        dot = new("VectorMath", -1370, 512 + j * 260)
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = np.array(axis) * 2 * pi / pitch
        link(attrib.outputs["Vector"], dot.inputs[0])
        wave = scalar("SINE", dot.outputs["Value"], 0, -1120, 512 + j * 216)
        paths.append(wave)
    surface = scalar("MULTIPLY", *paths, -898, 639)
    strength = scalar("MULTIPLY", surface, 0.073 if kind != "shirt" else 0.046, -673, 624)
    combined = scalar("ADD", tex.outputs["Fac"], strength, -652, 379)
    link(combined, fleck.inputs["Fac"])
    link(combined, next(o for o in tree.nodes if o.type == "BUMP").inputs["Height"])
    color = fleck.outputs[0]
    if kind == "jersey":
        # A pigmented highlight at the tips of the wool helps the saffron
        # dye retain its colour even under the largest softbox.
        bs.inputs["Specular Tint"].default_value = (1.0, 0.726, 0.284, 1.0)
        # A round knitted rib hides the bottom of each purl valley. Wale
        # direction is stored on the sewing pieces, including the return.
        yarn = tree.nodes.new("ShaderNodeAttribute")
        yarn.attribute_name = "Purl"
        yarn.location = (-1038, 986)
        groove = scalar("MULTIPLY", yarn.outputs["Fac"], yarn.outputs["Fac"], -797, 928)
        shadow = new("MixRGB", -236, 631)
        shadow.blend_type = "MULTIPLY"
        link(groove, shadow.inputs[0])
        link(color, shadow.inputs[1])
        shadow.inputs[2].default_value = (0.782, 0.731, 0.401, 1.0)
        color = shadow.outputs[0]
    tree.links.new(color, bs.inputs["Base Color"])
    return m


def closed(a, name, q, mat, weights, sub=1, paint=None):
    ob = a.panel(name, q, mat, paint, caps=True, sub=sub)
    return bind(ob, a.rig, weights(q) if callable(weights) else weights)


def piping(a, label, path, r, mat, weights, depth=1, axis=(0, 1, 0), segments=7):
    return closed(a, label, tube(path, r, segments, axis, depth), mat, weights)


def facing(a, name, q, mat, weights, sub=1, thickness=0.5, flip=True, loop=True, *, sim=False, parts=2):
    shape = q.shape
    assert np.isfinite(q).all() and shape[-1] == 3
    if name.startswith(("Gathered blouse", "Cardigan", "Coat forepart", "Jinbei")):
        from armscye import openings

        keep = openings(a, name, q, loop)
        faces = np.array(grid(*q.shape[:2], loop, False, flip))[keep.ravel()]
        ob = a.mesh(name + " | " + a.who, q, faces.tolist(), mat, sub=sub, recalc=False)
    else:
        ob = a.panel(name + " | " + a.who, q, mat, sub=sub, caps=False, loop=loop, flip=flip)
    w = weights(q) if callable(weights) else weights
    bind(ob, a.rig, w)
    if a.who == "Pony" and mat.get("weave", "") == "jersey":
        reps = {"Cardigan": 58, "Bound neckline": 69, "Bunched sleeve": 30, "Smocked cuff": 34}.get(
            name.split(".")[0]
        )
        if reps:
            n, m = q.shape[:2]
            v = angles(m)
            theta = reps * v + 0.086 * np.sin(4 * rows(n) + 3 * v)
            shade = 0.5 - 0.5 * np.cos(theta)
            ob.data.attributes.new("Purl", "FLOAT", "POINT").data.foreach_set(
                "value", shade.astype("f").ravel()
            )
    if thickness > 0:
        thick(ob, a.scale * thickness, -0.8)
    a.surfaces[name] = ob
    if sim:
        a.seams.append((name, ob, q, w, thickness, parts, loop))
        ob["drape"] = name
    return ob


def medallion(a, name, c, r, depth, finish, w, normal=(0, 1, 0), rim=None, hole=None):
    n = unit(np.array(normal))
    x = unit(np.cross(n, [0.0, 0.0, 1.0]))
    v = np.cross(x, n)

    def local(p):
        return np.asarray(c) + p @ np.stack([x, n, v])

    closed(a, name, local(ball([0, 0, 0], [r, depth, r], 11, 20)), finish, w)
    if rim:
        f = np.linspace(0, 2 * pi, 28)
        path = vec(0.79 * r * np.cos(f), depth * 0.716, 0.79 * r * np.sin(f))
        closed(a, name + " rim", local(tube(path, r * 0.122, 7)), rim, w, 1)
    if hole:
        for s in (-1, 1):
            closed(
                a,
                name + " bore",
                local(ball([s * r * 0.225, depth, 0.0], [0.107 * r, 0.106 * r, 0.107 * r], 6, 8)),
                hole,
                w,
                0,
            )


def ring(a, name, q, mat, w, sub=1):
    n, m = q.shape[:2]
    ids = np.arange(n * m).reshape(n, m)
    faces = (
        grid(n, m) + np.stack([ids[-1], np.roll(ids[-1], -1), np.roll(ids[0], -1), ids[0]], 1).tolist()
    )
    ob = a.mesh(name + " | " + a.who, q, faces, mat, sub=sub)
    return bind(ob, a.rig, w(q) if callable(w) else w)


def ribbing(u, t, repeat):
    # Soft wales with a narrow purl valley, in material coordinates.
    p = repeat * u + 0.086 * np.sin(4 * t + 3 * u)
    return 0.66 * np.cos(p) - 0.233 * np.cos(2 * p) + 0.017 * np.sin(3 * p)

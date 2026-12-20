"""Rebuild selected quad strips while interpolating the animated mesh in every key."""

import bpy, bmesh
import numpy as np
from math import pi
from stagecraft import name, points
from likeness import reshape
from groom720 import smooth
from measure import MARKS

# Front elevation, in source pixels. Corner pair, visible iris diameter,
# cheek breadth correction, left/right smile bias and root lift (head units).
LANDMARKS = {
    "Lead": ((222, 186, 273, 185), 18, 0.968, 0.85, 36),
    "Junior": ((235, 173, 280, 173), 18, 0.949, -0.68, 42),
    "Senior": ((254, 187, 324, 187), 17, 1.037, 0.55, 33),
    "Bob": ((296, 174, 335, 174), 21, 0.943, -0.32, 21),
    "Pony": ((287, 157, 326, 157), 18, 0.955, 0.67, 34),
    "Host": ((274, 169, 338, 169), 18, 1.024, -0.49, 17),
}


def refine(o, strips):
    mesh = o.data
    old = len(mesh.vertices)
    bm = bmesh.new()
    bm.from_mesh(mesh, use_shape_key=False)
    bm.verts.ensure_lookup_table()
    split = []
    for start, step, n in strips:
        for a in range(start, start + n):
            e = bm.edges.get((bm.verts[a], bm.verts[a + step]))
            assert e is not None, (o.name, a, step)
            split.append(e)
    keys = bm.verts.layers.shape
    assert len(keys) == len(mesh.shape_keys.key_blocks)
    bmesh.ops.subdivide_edges(bm, edges=split, cuts=1, use_grid_fill=True)
    dead = [v for v in bm.verts if not v.link_edges]
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="VERTS")
    assert not any(len(f.verts) not in (4, 128) for f in bm.faces)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert len(mesh.vertices) == old + len(split) - len(dead)
    assert all(len(key.data) == len(mesh.vertices) for key in mesh.shape_keys.key_blocks)
    return [old, len(dead), len(split), len(mesh.vertices)]


def resculpt(s, h, who):
    hero = who == "Lead"
    fem = who in ("Bob", "Pony")
    mark = MARKS[who]
    (x0, z0, x1, z1), iris, slender, bias, _ = LANDMARKS[who]
    smile = (x1 - x0) * 164 / mark[5]
    spacing = mark[6] * 164 / mark[5]
    rest = 66 if hero else (70 if who == "Host" else 64)
    offset = float(np.clip((spacing - rest) * 0.46, -2.5, 4.5))
    level = 0 if hero else -16 if fem else -12
    width = np.clip(smile / (84 if hero else 74), 0.912, 0.982)
    unit = 1 if hero else 1000
    stats = {}

    def model(p):
        p *= unit
        x, y, z = p.T
        a = abs(x)
        face = smooth((-y - 64) / 63)

        def g(cx, cz, sx, sz):
            return np.exp(-(((a - cx) / sx) ** 2) - ((z - cz) / sz) ** 2) * face

        # Restrict orbital changes to the mobile skin over the globe.
        zone = smooth((58 - abs(a - rest)) / 22) * smooth((55 - abs(z - level)) / 24) * face
        if hero:
            x += np.sign(x) * offset * zone
        taper = smooth((-z - 43) / 123) * smooth((a - 44) / 64)
        x *= 1 + (slender - 1) * taper
        cheek = g(89, -72, 43, 33)
        y -= 3.0 * cheek
        y += 0.64 * g(86, -30, 30, 10)
        z += 2.3 * cheek
        # A low, soft tip and a rounded nasal wing.
        y += g(0, -74, 19, 16) * (8 if hero else 13.5)
        y -= g(18, -80, 13, 14) * 2.4
        # Roll the tip into both alae in profile, keeping the nose in
        # front of the upper lip. Apply the same map to the nostrils.
        crest = g(0, -78, 34, 25)
        cap = -185 if hero else -194
        y += crest * 6.7 * np.logaddexp(0, (cap - y) / 6.7)
        y -= 1.5 * g(14, -74, 15, 21)
        lip = smooth((-z - 82) / 23) * smooth((z + 209) / 43) * smooth((110 - a) / 39) * face
        x *= 1 + (width - 1) * lip
        curl = (a / (67 if hero else 58)).clip(0, 1)
        z += lip * (-0.86 * curl**2 + 1.68 * bias * x / 60 + (3 if hero else 1))
        y += 1.4 * g(66 if hero else 55, -115, 10, 10)
        # Round the mandibular corner but keep chin volume.
        y -= 3.1 * g(0, -184, 30, 26)
        z += smooth((-z - 128) / 72) * smooth((a - 31) / 67) * (8 if fem else 5)
        p /= unit

    for ob in list(h.children_recursive):
        tag = name(ob)
        if tag in ("Face", "New sculpt", "Throat", "Lash", "Mouth", "Teeth", "Nostril") or (
            not hero and tag == "Tongue"
        ):
            reshape(ob, model)
        if tag in ("New sculpt", "Face"):
            skin = ob
            loops = []
            if hero:
                for start in (41040, 42896):
                    loops.extend((start + 116 * i, 116, 116) for i in (3, 6, 8, 10, 12, 14))
                start, n, L = 44752, 168, 16
            else:
                n = int(ob["lip_vertices"])
                start, L = len(ob.data.vertices) - 11 * n, 11
            loops.extend((start + i * n, n, n) for i in range(2, L - 1))

            # Form the lip rolls inside the old oral border. Leave the last
            # contact loop in registration with teeth, tongue and mouth bag.
            def lips(p):
                rings = p[start:].reshape(L, n, 3)
                v = np.sin(np.arange(n) * 2 * pi / n)[None, :]
                u = np.linspace(0, 1, L)[:, None]
                roll = np.exp(-(((u - 0.74) / 0.17) ** 2)) * np.sin(u * pi)
                rings[:, :, 1] -= roll * (1.4 + 1.3 * abs(v)) / unit
                rings[:, :, 2] += roll * v * 1.75 / unit
                if hero:
                    for side in (41040, 42896):
                        eye = p[side : side + 1856].reshape(16, 116, 3)
                        t = np.linspace(0, 1, 16)[:, None]
                        q = np.sin(np.arange(116) * 2 * pi / 116)[None, :]
                        eye[:, :, 1] += (
                            abs(q)
                            * np.sin(t * pi)
                            * (
                                2.8 * np.exp(-(((t - 0.36) / 0.14) ** 2))
                                - 2.1 * np.exp(-(((t - 0.62) / 0.18) ** 2))
                            )
                        )

            reshape(ob, lips)
            if hero:
                tint = ob.data.color_attributes["Tone"].data
                color = np.empty((len(tint), 4), "f")
                tint.foreach_get("color", color.ravel())
                x, y, z = points(ob.data).T
                fade = np.exp(-(((abs(x) - 68) / 48) ** 2) - ((z + 18) / 13) ** 2) * smooth(
                    (-y - 81) / 42
                )
                color[:, :3] = (
                    color[:, :3] * (1 - 0.52 * fade[:, None])
                    + np.array([0.67, 0.377, 0.243]) * 0.52 * fade[:, None]
                )
                tint.foreach_set("color", color.ravel())
            stats["skin"] = refine(ob, loops)
        elif tag == "Eyelid":

            def eyelid(p):
                strip = p.reshape(37, 6, 3)
                arc = np.sin(np.linspace(0, pi, 37))[:, None]
                q = np.arange(6)[None, :] / 5
                strip[:, :, 1] += 0.0017 * arc * np.sin(q * pi) * np.cos(q * pi * 2.5)
                strip[:, :, 0] += np.sign(strip[:, :, 0]) * offset / 1000

            reshape(ob, eyelid)
            stats.setdefault("lids", []).append(
                refine(ob, [(i * 6 + j, 1, 1) for i in range(37) for j in (0, 1, 2, 3)])
            )
        elif tag == "Smile crease":
            ob.delta_location.x += (
                np.sign(next(iter(ob.children)).data.vertices[0].co.x) * offset / 1000
            )
        elif tag == "Lid pivot":
            sign = np.sign(next(t["optics"][0] for t in ob.children if "optics" in t))
            ob.delta_location.x += sign * offset / 1000
            scl = next(t for t in ob.children if name(t) == "Sclera")
            for node in scl.active_material.node_tree.nodes:
                if node.type == "VECT_MATH" and node.operation == "MULTIPLY":
                    node.inputs[1].default_value = np.array(node.inputs[1].default_value) * np.clip(
                        16 / iris, 0.855, 0.95
                    )
        elif tag == "Eye aim":
            ob.delta_location.x += np.sign(ob.location.x) * offset
        elif tag == "Eye light":
            reshape(
                ob, lambda a: a.__setitem__((slice(None), 0), a[:, 0] + np.sign(a[:, 0]) * offset)
            )
        elif tag == "Incisor":
            ob.delta_location.z += 3.4
            ob.location.x *= width
            ob.scale.x *= width
        elif tag == "Tongue" and hero:
            ob.delta_location.z += 3
        elif tag == "Brows" or (tag == "Ink" and name(ob.parent) == "Brow"):

            def brow(p):
                x, y, z = p.T
                u = (abs(x) * unit - 64) / 52
                z += (3.6 - 6.1 * u * u - 3.1 * u) / unit
                y -= 1.2 / unit

            reshape(ob, brow)
    # Even the cheek-to-chin transition while protecting the wet line
    # and the oral seal. The modifier follows the animated shape keys.
    x, y, z = points(skin.data).T * unit
    weight = smooth((-y - 65) / 52) * np.maximum.reduce(
        [
            np.exp(-(((abs(x) - 65) / 24) ** 2) - ((z + 97) / 19) ** 2),
            np.exp(-(((z + 186) / 24) ** 2)) * smooth((122 - abs(x)) / 49),
            np.exp(-((x / 28) ** 2) - ((z + 74) / 18) ** 2),
            np.exp(-(((abs(x) - 69) / 43) ** 2) - ((z + 22) / 16) ** 2) * 0.56,
        ]
    )
    weight *= 1 - 0.98 * smooth((33 - abs(z + 133)) / 15) * smooth((89 - abs(x)) / 24)
    group = skin.vertex_groups.new(name="Cheek fat pad")
    for i in range(1, 11):
        ids = np.flatnonzero(np.round(10 * weight) == i).tolist()
        if ids:
            group.add(ids, i * 0.1, "REPLACE")
    relax = skin.modifiers.new("Soft transition", "SMOOTH")
    relax.vertex_group = group.name
    relax.iterations = 8 if hero else 4
    relax.factor = 0.73
    stats["target"] = [float(smile), float(spacing)]
    stats["keys"] = len(skin.data.shape_keys.key_blocks)
    print("TOPOLOGY", who, stats, flush=True)
    return stats

"""Welded cuffs and mapped garment details on the animated trunk."""

import bpy, bmesh
import numpy as np
from stagecraft import name
from cloth720 import coords, write
from measure import CUT
from math import pi


def sewing_direction(o):
    return {
        (a, b)
        for face in o.data.polygons
        for a, b in zip(face.vertices[:], face.vertices[1:] + face.vertices[:1])
    }


def orient(s, who):
    torso = next(o for o in s.objects[who + ".Spine"].children if name(o) == "Tailoring")
    edge = sewing_direction(torso)
    flipped = []
    for o in s.objects["Rig." + who].children:
        if name(o) != "Wool":
            continue
        ids = list(o["seam_indices"])
        pairs = [
            (ids[a], ids[b])
            for a, b in sewing_direction(o)
            if a < 18 and b < 18 and (a - b) % 18 in (1, 17)
        ]
        n = sum(p in edge for p in pairs)
        assert len(pairs) == 18 and n in (0, 18)
        if n:
            o.data.flip_normals()
            o.data.update()
            flipped.append(o.name)
    return flipped


def validate(s, who):
    ob = s.objects["Suit " + who]
    mods = [m for m in ob.modifiers if m.type != "NODES" and m.show_viewport]
    for m in mods:
        m.show_viewport = False
    b = bmesh.new()
    b.from_object(ob, bpy.context.evaluated_depsgraph_get())
    faults = sum(e.is_manifold and not e.is_contiguous for e in b.edges)
    borders = sum(e.is_boundary for e in b.edges)
    b.free()
    for m in mods:
        m.show_viewport = True
    assert not faults and borders == 36, (who, faults, borders)
    return dict(reversed_edges=faults, cuff_edges=borders)


def draft(s, who, p):
    f, b, d, w, v, belt, hem = CUT[who]
    ratios = (w + v) / (f + b)
    # Local projection at waist and lower ribs, preserving the armholes.
    target = 0.196 * (0.53 * ratios + 0.47)
    p[:, 3, :, 0] *= target / np.max(abs(p[:, 3, :, 0]), axis=1)[:, None]
    p[:, 3, :, 1] *= np.clip(d * 2 / (f + b) * 1.27, 0.895, 1.13)
    if who in ("Pony", "Bob"):
        a = np.linspace(0, 2 * pi, 28, endpoint=False)
        p[:, 3, :, 1] += 0.004 * np.sin(8 * a)
    if s.name == "28d" and who in ("Junior", "Pony", "Bob"):
        # Turn the blouse hem under the waistband. Leave the trousers and
        # the skirt separate, without a second skirt made by the shirt shell.
        if who != "Junior":
            p[:, :2, :, :2] *= 0.79
            p[:, 0, :, 2] = 0.012
            p[:, 1, :, 2] = 0.033
            p[:, 2, :, 2] = 0.052
        else:
            # Lift only the front of the open jacket at the crotch.
            p[:, :2, :, 2] += (
                0.032 * np.exp(-((p[:, :2, :, 0] / 0.105) ** 4)) * (p[:, :2, :, 1] < 0)
            )
    if who in ("Lead", "Senior", "Junior"):
        # A lower and wider notch at the base of the neck.
        p[:, 8, :, 2] += 0.009
        p[:, 9, :, 2] += 0.018


def finish(s, who):
    root = s.objects[who + ".Spine"]
    rig = s.objects["Rig." + who]
    p = next(o for o in root.children if name(o) == "Tailoring")
    mat = p.active_material
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Sheen Weight"].default_value = 0.071
    if who in ("Lead", "Junior", "Senior"):
        for o in root.children:
            if name(o) == "Shirt collar":
                # Reduce the white tabs that previously spanned the shoulder.
                for v in o.data.vertices:
                    if v.co.z > 0.34:
                        v.co.x *= 0.84
                        v.co.z += 0.018 * np.clip((0.46 - v.co.z) / 0.077, 0, 1)
    if who in ("Pony", "Bob") and s.name == "28d":
        for o in root.children:
            if name(o) == "Seat":
                for v in o.data.vertices:
                    v.co.y *= 1.13
                    v.co.x *= 1.044
                    v.co.z += 0.038
    if who == "Bob" and s.name == "28d":
        # Shape the calf beneath the separate pleated skirt. Re-use the
        # existing skin weights at the knee and the ankle in every pose.
        from forms import material
        from stagecraft import assign

        hosiery = material("Sheer stockings", (0.42, 0.236, 0.168), 0.64)
        scale = np.interp(
            np.arange(30),
            [0, 5, 9, 13, 17, 20, 22, 24, 27, 29],
            [1, 0.87, 0.755, 0.729, 0.68, 0.79, 0.83, 0.68, 0.52, 0.54],
        )
        for leg in rig.children:
            if name(leg) != "Trouser":
                continue
            x = coords(leg).reshape(-1, 30, 18, 3)
            center = x.mean(2, keepdims=True)
            x = center + (x - center) * scale[None, :, None, None]
            write(leg, x.reshape(len(x), -1, 3))
            assign(leg, hosiery)
    if who in ("Bob", "Pony", "Host"):
        for o in rig.children:
            if name(o) != "Wool":
                continue
            x = coords(o).reshape(-1, 30, 18, 3)
            c = x.mean(2, keepdims=True)
            # Sleeve fullness and an eased cuff roll above the wrist.
            u = np.linspace(0, 1, 30)[None, :, None, None]
            if who == "Bob":
                scale = 0.165 * np.exp(-(((u - 0.63) / 0.22) ** 2))
            else:
                scale = 0.059 * np.sin(u * 72) * np.exp(-(((u - 0.61) / 0.186) ** 2))
            x[:, 8:] += ((x - c) * scale)[:, 8:]
            write(o, x.reshape(len(x), -1, 3))


def trousers(s, who):
    """Fit a common rise to the two live, skinned leg tubes of the standing cast."""
    if s.name != "28d" or who not in ("Junior", "Pony"):
        return
    r = s.objects["Rig." + who]
    root = s.objects[who + ".Spine"]
    for o in root.children:
        if name(o) == "Seat":
            o.hide_render = True
            o.hide_set(True)
    legs = [v for v in r.children if name(v) == "Trouser"]
    # Skin matrices from the posed skeleton, in the garment coordinate frame.
    keys = {g.name for o in legs for g in o.vertex_groups}
    rest = {k: r.data.bones[k].matrix_local.inverted() for k in keys}
    transforms = {k: [] for k in keys}
    for i in range(1, s.frame_end + 1):
        s.frame_set(i)
        m = root.matrix_world.inverted() @ r.matrix_world
        for k in keys:
            transforms[k].append(np.asarray(m @ r.pose.bones[k].matrix @ rest[k]))
    s.frame_set(1)
    for o in legs:
        raw = coords(o)
        n = 6 * 18
        w = np.zeros((n, len(o.vertex_groups)))
        for i in range(n):
            for g in o.data.vertices[i].groups:
                w[i, g.group] = g.weight
        m = np.einsum("vg,gfij->fvij", w, np.array([transforms[g.name] for g in o.vertex_groups]))
        p = (np.einsum("fvij,fvj->fvi", m[:, :, :3, :3], raw[:, :n]) + m[:, :, :3, 3]).reshape(
            len(raw), 6, 18, 3
        )
        sign = np.sign(p[:, 2, :, 0].mean())
        k = (np.arange(18) + 9) % 18 - 9
        u = np.clip(k, -7, 7) * pi / 14
        inner = abs(k) > 7
        for j, blend in enumerate([1, 1, 1, 0.84, 0.48, 0.16]):
            curve = p[:, j]
            t = np.zeros_like(curve)
            t[:, :, 0] = [0.158, 0.177, 0.186, 0.194, 0.193, 0.19][j] * sign * np.cos(u)
            t[:, :, 1] = (
                -[0.118, 0.145, 0.153, 0.142, 0.131, 0.125][j] * np.sin(u) * sign
                - [0.003, 0.01, 0.018, 0.026, 0.034, 0.042][j]
            )
            t[:, inner, 0] = -sign * 0.004
            t[:, inner, 1] = np.linspace(-0.063, 0.063, 3) * sign - 0.023
            t[:, :, 2] = [0.092, 0.048, -0.003, -0.048, -0.086, -0.131][j] - 0.021 * (
                abs(k) / 9
            ) ** 2
            if j >= 2:
                t[:, inner, 2] -= 0.022
            # Crease down the front of the fabric at the fly.
            t[:, :, 1] += 0.006 * (abs(k) == 7)
            if who == "Junior":
                t[:, :, 2] -= [0.062, 0.051, 0.029, 0.011, 0.005, 0][j]
                t[:, :, 0] -= sign * 0.012 * (abs(k) >= 6)
                t[:, :, 1] -= [0.000, 0.001, 0.001, 0, 0, 0][j]
            curve += blend * (t - curve)
        raw[:, :n] = np.linalg.solve(
            m[:, :, :3, :3], (p.reshape(len(raw), n, 3) - m[:, :, :3, 3])[..., None]
        )[..., 0]
        write(o, raw)

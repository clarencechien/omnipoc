"""Match the adult female cast to their turnarounds in the existing shot rigs."""

import bpy, numpy as np
from math import pi, sin
from frame import hide, surf, weave
from stagecraft import name
from forms import material
from palms import unit
import fabric


def polish(s, cast):
    for who in ("Bob", "Pony"):
        if who not in cast:
            continue
        short = who == "Bob"
        for obj in s.objects[who + ".Spine"].children:
            if name(obj) == "Fastener":
                hide(obj)
        anchor = s.objects[who + " / cranium"]
        strands(anchor, short)
        anchor.scale.x *= 1.142 if short else 1.166
        anchor.scale.y *= 1.122
        anchor.scale.z *= 1.116
        anchor.location.z += 0.032
        # Enlarge the whole orbital area including the driven lid shapes.
        for o in anchor.children_recursive:
            if o.name.startswith("Orbit"):
                o.scale *= 1.09
                o.location.z -= 0.014
            if o.name.startswith(("Upper lid", "Lower lid", "Outer lash", "Lash line", "Head / oral")):
                face = o.name.startswith("Head")
                meshes = [o.data.vertices]
                if o.data.shape_keys:
                    meshes += [k.data for k in o.data.shape_keys.key_blocks]
                for mesh in meshes:
                    v = np.empty(len(mesh) * 3, dtype="f")
                    mesh.foreach_get("co", v)
                    x, y, z = v.reshape(-1, 3).T
                    d = abs(x) - 0.293
                    w = (
                        np.exp(
                            -((d / 0.246) ** 6 + ((z + 0.009) / 0.198) ** 6 + ((y + 0.68) / 0.47) ** 6)
                        )
                        if face
                        else 1
                    )
                    x += np.sign(x) * d * w * 0.09
                    y += (y + 0.567) * w * 0.09
                    z += ((z + 0.009) * 0.09 - 0.014) * w
                    if face:
                        # Round the cheek above the jaw without widening the temples.
                        x += (
                            np.sign(x)
                            * 0.021
                            * np.exp(-(((z + 0.284) / 0.196) ** 2) - ((abs(x) - 0.482) / 0.135) ** 2)
                        )
                    mesh.foreach_set("co", v)
            if o.name.startswith("Pearl stud"):
                o.scale *= 1.37
            if o.name.startswith("Catchlight"):
                o.scale *= 1.25
        ctrl = cast[who]
        for fc in ctrl.animation_data.action.fcurves:
            for key in fc.keyframe_points:
                t, v = key.co
                if fc.data_path == '["smile"]':
                    key.co.y = min(0.88, 0.91 * v + 0.183 + 0.044 * sin(0.105 * t + int(short)))
                elif fc.data_path == '["brows"]':
                    key.co.y = 0.69 * v + 0.073
                elif fc.data_path == '["jaw"]':
                    key.co.y = v * 0.89
            fc.update()
        for f in range(1, s.frame_end + 1, 3):
            anchor.rotation_euler.y = (0.029 if short else -0.032) + 0.028 * sin(
                0.078 * f + int(short) * 1.7
            )
            anchor.keyframe_insert("rotation_euler", frame=f)
    s.frame_set(1)


def waist(s, r, p, stats, q):
    who = r.name[4:]
    if who not in ("Bob", "Pony") or s.name != "28d":
        return
    root = s.objects[who + ".Spine"]
    for o in list(root.children):
        if name(o) in ("Box pleats", "Seat"):
            hide(o)
    # A fitted high rise. Fade lumbar rotation towards the hem so it hangs vertically.
    if who == "Pony":
        fabric.close_rise(r)
        return
    mat = weave("Espresso twill", (0.061, 0.037, 0.037), 0.106)
    n = 20
    a = (np.arange(56) * pi / 28)[None, None, :]
    u = np.linspace(0, 1, n)[None, :, None]
    length = 0.629
    w = np.interp(u, [0, 0.07, 0.20, 0.49, 1], [0.155, 0.158, 0.180, 0.207, 0.249])
    d = np.interp(u, [0, 0.18, 0.55, 1], [0.117, 0.146, 0.168, 0.190])
    hem = u**0.72 * (0.016 * np.cos(8 * a + 0.4) + 0.009 * np.cos(11 * a + 0.7 * u))
    x = (w + hem) * np.cos(a)
    y = (d + hem) * np.sin(a) - 0.029 * u
    z = 0.068 - length * u + u**3 * np.cos(a * 4) * (0.004)
    target = np.stack([x, y, z], -1) + np.zeros((len(q), 1, 1, 1))
    waist = q[:, 1].mean(1)
    target[:, :, :, :2] += waist[:, None, None, :2] * (1 - u[..., None])
    # Blend from the torso frame into the hip frame.
    inv = np.linalg.inv(p["root"])
    down = inv[:, :3, 2]
    target -= (length * u[..., None]) * (down[:, None, None] - [0, 0, 1])
    # Keep a soft, level hem as the torso leans over a planted foot.
    height = (target * p["root"][:, None, None, 2, :3]).sum(-1)
    target[..., 2] -= 0.82 * u**1.7 * (height - height.mean(2, keepdims=True))
    norm = unit(target - target.mean(2, keepdims=True))
    lining = target - 0.006 * norm
    fabric.drape(s, who, "skirt", target - 0.014 * norm, norm, lining, target, stats)
    surf(who + " / faced hem", root, target, mat, thick=0.0028, reverse=True)
    surf(who + " / inner hem", root, lining, mat, reverse=True, hidden=True)


def trim(p, who, base, cloth, white):
    bob = who == "Bob"
    a = np.arange(112) / 4
    rib = weave("Satin binding" if bob else "Cuffed rib", base * 1.03, 0.20)
    for start, end in ([(7.55, 8.49)] if bob else [(7.85, 8.59), (0.37, 1.71)]):
        z = np.linspace(start, end, 6)[:, None]
        d = 0.006 + 0.003 * np.sin(pi * (z - start) / (end - start)) + 0.001 * np.cos(a * 3 * pi)
        p.parts.append((p.point(z, a, d), rib, True, False))
    if bob:
        pearl = material("Nacre", (0.994, 0.855, 0.715), 0.21)
        if bpy.context.scene.name == "28d":
            # Rest the strand above a continuous gathered yoke. Ease folds out
            # at the bust, then let the lower cloth tuck back into the belt.
            for angle in np.linspace(-5.65, 5.65, 17):
                p.button(7.31 + 0.18 * abs(angle), angle, 0.019, 0.0093, pearl)
            z = np.linspace(1.5, 7.69, 24)[:, None]
            x = np.linspace(-5.7, 5.7, 112)[None]
            phase = x * 5.75 + 0.79 * np.sin(2.1 * x) + 0.56 * np.sin(0.86 * z + x)
            fall = 0.0065 * np.exp(-(((z - 6.7) / 1.31) ** 2)) + 0.0059 * np.exp(
                -(((z - 2.83) / 1.11) ** 2)
            )
            d = 0.005 + fall * (0.72 + 0.69 * np.cos(phase)) + 0.0018 * np.sin(3.75 * x + 0.2 * z)
            d *= np.minimum(1, np.maximum(0, 5.65 - abs(x)))
            d -= 0.006 * np.exp(-(((z - 1.5) / 0.24) ** 2))
            p.parts.append((p.point(z, x, d), cloth, False, False))
        else:
            for angle in np.linspace(-5.5, 5.5, 23):
                p.button(8.12 + 0.117 * abs(angle), angle, 0.014, 0.0099, pearl)
    else:
        p.panel([(0.53, -0.34, 0.34), (3.7, -0.35, 0.35), (8.11, -0.46, 0.46)], 0.010, rib, roll=0.0034)
        for z in [1.36, 2.97, 3.97, 5.03, 6.94]:
            p.button(z, 0, 0.015, 0.0124, white)
            p.button(z, 0, 0.020, 0.007, cloth)
        standing = bpy.context.scene.name == "28d"
        if standing:
            # Knit ribs share a backing surface so they cannot read as separate cords.
            z = np.linspace(1.47, 7.87, 18)[:, None]
            x = np.linspace(-6.15, 6.15, 201)[None]
            d = 0.0041 + 0.0013 * np.cos(x * 24.7 + 0.11 * np.sin(1.35 * z))
            d = d + 0.0019 * np.cos(5 * x + 0.56 * z) * np.exp(-(((z - 2.5) / 0.94) ** 2))
            d *= np.clip(6.05 - abs(x), 0, 1)
            p.parts.append((p.point(z, x, d), cloth, False, False))
        else:
            for x in np.linspace(-6.1, 6.1, 49):
                if abs(x) < 0.45:
                    continue
                p.panel(
                    [(1.52, x, x + 0.08), (4.1, x, x + 0.08), (7.79, x * 0.97, x * 0.97 + 0.08)],
                    0.0004,
                    cloth,
                    roll=0.00075,
                    steps=3,
                )
    if bpy.context.scene.name == "28d":
        leather = material("Espresso belt", (0.047, 0.019, 0.009), 0.41)
        clasp = material("Brass", (0.888, 0.461, 0.093), 0.28)
        clasp.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.68
        # Draft the belt on its own level band to clear the gathered blouse.
        profile = p.q.copy()
        u = np.arange(28) * pi / 14
        for j in range(3):
            p.q[:, j, :, 0] = profile[:, 1, :, 0].mean(1)[:, None] + 0.152 * np.cos(u)
            p.q[:, j, :, 1] = profile[:, 1, :, 1].mean(1)[:, None] + 0.116 * np.sin(u)
            p.q[:, j, :, 2] = 0.028 + 0.033 * j
        z = np.linspace(0.11, 1.39, 7)[:, None]
        p.parts.append((p.point(z, a, 0.009), leather, True, False))
        p.panel([(0.135, -0.73, 0.73), (1.47, -0.73, 0.73)], 0.015, clasp)
        p.panel([(0.277, -0.577, 0.577), (1.33, -0.577, 0.577)], 0.018, leather)
        p.panel([(0.76, 0, 0.66), (0.89, 0, 0.66)], 0.020, clasp)
        for side in [-1, 1]:
            for k in [1.52, 4.47]:
                p.panel([(0.02, k, k + 0.225), (1.59, k, k + 0.225)], 0.013, leather, side)
        p.q[:] = profile
    p.finish()


def strands(anchor, short):
    """Preserve each character's distinct groom. Break up specular bands on the locks."""
    done = set()
    for obj in anchor.children_recursive:
        if not obj.name.startswith(("Groom / sweep", "Filaments /")):
            continue
        mat = obj.active_material
        if obj.type == "CURVE":
            obj.data.bevel_depth *= 1.38
        if mat in done:
            continue
        done.add(mat)
        tree = mat.node_tree
        shader = tree.nodes["Principled BSDF"]
        if obj.type == "MESH":
            shader.inputs["Roughness"].default_value = 0.53
            for node in tree.nodes:
                if node.type == "MIX_RGB":
                    rgb = np.asarray(node.inputs[2].default_value[:3])
                    rgb *= [1.24, 1.21, 0.99] if short else [0.69, 0.95, 1.09]
                    node.inputs[1].default_value = (*(0.045 * rgb), 1)
                    node.inputs[2].default_value = (*rgb, 1)
                elif node.type == "VECT_MATH":
                    node.inputs[1].default_value = (89, 3.8, 1)
        else:
            pigment = shader.inputs["Base Color"]
            rgb = np.asarray(pigment.default_value[:3])
            pigment.default_value = (*(rgb * ([1.38, 1.26, 1.04] if short else [0.82, 1.0, 1.03])), 1.0)

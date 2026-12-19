"""Map two oblique guide views to per-character facial controls in head space."""

import numpy as np
from guides import FACE
from stagecraft import name, assign
from likeness import reshape, tint
from groom720 import smooth


def layout(who):
    left, right, nose, a, b, chin, span = FACE[who]
    axis = np.subtract(right, left).astype(float)
    center = np.add(left, right) * 0.5
    width = np.linalg.norm(axis)
    down = np.array([-axis[1], axis[0]]) / width

    def height(point):
        return float((np.array(point) - center) @ down) * 328 / span

    return dict(
        eye_spacing=width * 328 / span,
        nose=height(nose),
        lip=height(np.add(a, b) * 0.5),
        chin=height(chin),
        mouth=np.linalg.norm(np.subtract(b, a)) * 328 / span,
    )


def warmer(o):
    m = o.active_material.copy()
    assign(o, m)
    t = m.node_tree
    bs = t.nodes["Principled BSDF"]
    bs.inputs["Subsurface Weight"].default_value = 0.107
    bs.inputs["Subsurface Scale"].default_value = 0.0037
    bs.inputs["Specular IOR Level"].default_value = 0.26
    c = bs.inputs[0]
    mul = t.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1
    if c.links:
        t.links.new(c.links[0].from_socket, mul.inputs[1])
    else:
        mul.inputs[1].default_value = c.default_value
    mul.inputs[2].default_value = (1.08, 0.918, 0.777, 1)
    t.links.new(mul.outputs[0], c)


def fit(s, h, who):
    ref = layout(who)
    hero = who == "Lead"
    # The reference poses include yaw and an open or closed mouth. Limit
    # single-view corrections and retain the existing moving mouth seal.
    ratios = {
        "Lead": (0.955, 1.004, 1.012),
        "Junior": (0.971, 0.992, 0.98),
        "Senior": (1.015, 1.06, 1.135),
        "Pony": (0.977, 1.057, 0.97),
        "Bob": (0.994, 1.038, 0.976),
        "Host": (0.974, 1.064, 1.086),
    }
    width, height, jaw = ratios[who]
    h.scale.x *= width
    h.scale.z *= height
    h.scale.y *= 0.95 if hero else 0.909
    if hero and s.name in ("11", "19"):
        h.delta_location.z -= 0.016
    spacing = 132 if hero else (140 if who == "Host" else 128)
    shift = float(np.clip((ref["eye_spacing"] - spacing) * 0.34, -2, 4))
    mouthwide = float(np.clip(ref["mouth"] / (122 if hero else 104), 1.03, 1.18))
    nose = float(np.clip((76 if hero else 59) - ref["nose"], -4, 7))
    lip = float(np.clip((132 if hero else 108) - ref["lip"], -5, 7))
    chin = float(np.clip((232 if hero else 214) - ref["chin"], -7, 8))

    def change(p):
        u = 1 if hero else 1000
        p *= u
        x, y, z = p.T
        a = abs(x)
        face = smooth((-y - 55) / 55)
        nose_zone = np.exp(-((x / 42) ** 2) - ((z + 74) / 30) ** 2) * face
        mouth = smooth((110 - a) / 42) * smooth((-z - 78) / 32) * smooth((z + 219) / 32) * face
        lower = smooth((-z - 75) / 104)
        # End the cheek pad above the mouth corner and taper the lower face.
        x *= 1 + (jaw - 1) * lower * smooth((a - 32) / 66)
        if s.name == "28d" and who in ("Senior", "Host"):
            # Correct the flattened jaw corner seen from below in the toast.
            x *= 1 - 0.087 * smooth((a - 65) / 59) * smooth((-z - 71) / 88)
            z += 9 * smooth((a - 58) / 61) * smooth((-z - 103) / 48)
        x *= 1 + mouth * (mouthwide - 1)
        y += nose_zone * (-8 if hero else 12)
        if hero:
            # Soften the point in profile and carry the bridge into both alae.
            y += 7 * np.exp(-((x / 17) ** 2) - ((z + 74) / 14) ** 2) * face
            y -= 2.4 * np.exp(-(((a - 17) / 12) ** 2) - ((z + 74) / 19) ** 2) * face
        y -= 4.7 * np.exp(-(((a - 97) / 38) ** 2) - ((z + 58) / 30) ** 2) * face
        z += nose * nose_zone + lip * mouth + (chin + 12) * smooth((-z - 157) / 78)
        if hero:
            eye = smooth((57 - abs(a - 66)) / 23) * smooth((55 - abs(z)) / 19) * face
            x += np.sign(x) * shift * eye
            dz = eye * (z * 0.117 - 4.8)
            y += dz * z / 43
            z += dz
        p /= u

    for o in list(h.children_recursive):
        k = name(o)
        if k in ("New sculpt", "Face", "Mouth", "Teeth", "Throat", "Lash", "Nostril") or (
            k == "Tongue" and not hero
        ):
            reshape(o, change)
            if k in ("New sculpt", "Face"):
                warmer(o)
        elif k == "Incisor":
            o.location.x *= mouthwide
            o.scale.x *= mouthwide
            o.delta_location.z += lip - 0.9
        elif k == "Tongue" and hero:
            o.scale.x *= mouthwide
            o.delta_location.z += lip
        elif k == "Eye aim":
            o.delta_location.x += np.sign(o.location.x) * shift
            o.delta_rotation_euler.x += 0.087
        elif k == "Eye light":

            def light(p):
                p[:, 0] += np.sign(p[:, 0]) * shift

            reshape(o, light)
        elif k == "Brows":

            def arch(p):
                x, y, z = p.T
                v = (abs(x) - 68) / 51
                z += 20 * v - 6 * v**2 + 3
                y -= 1.8

            reshape(o, arch)
        elif k == "Acetate":

            def rims(p):
                q = p.reshape(88, 12, 3)
                c = q.mean(1, keepdims=True)
                q[:] = c + 1.26 * (q - c)

            reshape(o, rims)
            tint(o, (0.028, 0.011, 0.007), 0.27)
        elif k in ("Lid pivot", "Smile crease"):
            side = (
                np.sign(next(i["optics"][0] for i in o.children if "optics" in i))
                if k == "Lid pivot"
                else 0
            )
            o.delta_location.x = side * shift * 0.001
            o.delta_location.y = -0.001
            if k == "Lid pivot":
                o.delta_scale.z = 1.4 if who in ("Bob", "Pony") else 1.39
                # Counter the pivot scale in the iris coordinates.
                gaze = next(i for i in o.children if name(i) == "Gaze")
                gaze.delta_scale.z = 0.89
                gaze.delta_scale.x = 1.016
                iris = next(i for i in o.children if name(i) == "Sclera")
                for node in iris.active_material.node_tree.nodes:
                    if node.type == "VECT_MATH" and node.operation == "MULTIPLY":
                        node.inputs[1].default_value = (
                            np.asarray(node.inputs[1].default_value) * 0.848
                        )
        elif k == "Eyelid":

            def widen(p):
                p[:, 0] += np.sign(p[:, 0]) * shift * 0.001
                p[:, 1] -= 0.001

            reshape(o, widen)
            tint(o, (0.725, 0.351, 0.21) if who != "Host" else (0.56, 0.239, 0.132), 0.54)
        elif k == "Ink" and name(o.parent) == "Brow":

            def arch2(p):
                x, y, z = p.T
                z += 0.006 - 0.006 * ((abs(x) - 0.069) / 0.054) ** 2
                y -= 0.004

            reshape(o, arch2)
        elif k == "Ink" and o.parent == h:
            reshape(o, change)
        elif k == "Freckle":
            o.hide_render = True
    return ref

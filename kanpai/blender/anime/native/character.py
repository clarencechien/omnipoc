"""Acting correctives, neck transition, moving costume and hand controls."""

import bpy, numpy as np
from math import sin, cos, exp, pi
from mathutils import Matrix, Vector
from stagecraft import name, points
from forms import mesh, material
from cloth720 import tailor
from groom720 import smooth


def surface(parent, tag, data, mat, wrap=True):
    r, n = data.shape[:2]
    faces = []
    for i in range(r - 1):
        for j in range(n if wrap else n - 1):
            a = i * n + j
            b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    return mesh(tag, parent, data, faces, mat)


def keyshape(o, seq):
    for i, v in enumerate(seq):
        key = o.shape_key_add(name=f"Pose {i+1:03}", from_mix=False)
        keys = o.data.shape_keys
        keys.use_relative = False
        key.interpolation = "KEY_LINEAR"
        key.data.foreach_set("co", np.ascontiguousarray(v, "f").ravel())
        keys.eval_time = key.frame
        keys.keyframe_insert("eval_time", frame=i + 1)


def neck(s, who, motion):
    parent = s.objects[who + ".Spine"]
    old = next(o for o in parent.children if name(o) == "Neck")
    old.hide_set(True)
    old.hide_render = True
    col = np.array(old.active_material.diffuse_color[:3])
    if who == "Lead":
        col = np.array([0.565, 0.246, 0.153])
    mat = material("Warm neck " + who, col, 0.55, 0.055)
    # A continuously tapered neck led by the moving base of the skull.
    top = motion[:, :3, 3] + motion[:, :3, :3] @ np.array([0, 0.014, -0.073])
    top[:, :2] *= 0.78
    t = np.linspace(0, 1, 14)[None, :, None]
    a = np.arange(40)[None, None, :] * 2 * pi / 40
    width = np.interp(t, [0, 0.18, 0.38, 0.58, 0.8, 1], [0.098, 0.079, 0.066, 0.061, 0.067, 0.08])
    x = width * np.cos(a) + top[:, None, 0:1] * t**1.55
    y = width * np.sin(a) * 0.95 + top[:, None, 1:2] * t**1.45 - 0.004 * np.sin(t * pi)
    z = 0.444 + (top[:, None, 2:3] - 0.444) * t + 0.012 * t * np.sin(a)
    q = np.stack([x, y, z], axis=-1)
    collar = surface(parent, "Throat bridge", q[0], mat)
    keyshape(collar, q)
    for o in list(parent.children):
        if name(o) == "Seam" and max(v.co.z for v in o.data.vertices) > 0.397:
            o.hide_render = True
            o.hide_set(True)
        if name(o) == "Trim" and abs(o.location.z - 0.507) < 0.003:
            o.hide_render = True
            o.hide_set(True)
        if name(o) == "Shirt collar" and len(o.data.vertices) == 112:
            o.hide_render = True
            o.hide_set(True)
            a = np.linspace(-pi / 2 + 0.31, 3 * pi / 2 - 0.31, 64)[None, :]
            v = np.linspace(0, 1, 7)[:, None]
            x = (0.097 - 0.018 * v) * np.cos(a)
            y = (0.091 - 0.013 * v) * np.sin(a) - 0.005
            z = 0.453 + 0.047 * v + 0.006 * np.sin(a) * v - 0.004 * np.cos(2 * a) * v
            new = surface(
                parent, "Shirt collar", np.stack([x, y, z], axis=-1), o.active_material, False
            )
            mod = new.modifiers.new("Folded poplin", "SOLIDIFY")
            mod.thickness = 0.003
        elif name(o) == "Shirt collar" and len(o.data.vertices) == 36:
            p = points(o.data)
            if p[:, 2].min() < 0.32:
                for key in o.data.shape_keys.key_blocks:
                    key.data.foreach_get("co", p.ravel())
                    p[:9, 1] -= 0.014
                    p[:9, 2] += 0.017
                    p[:9, 0] *= 0.95
                    key.data.foreach_set("co", p.ravel())
            if p[:, 2].min() > 0.32:
                for key in o.data.shape_keys.key_blocks:
                    key.data.foreach_get("co", p.ravel())
                    x, y, z = p.T
                    x *= 0.97
                    z -= 0.006 * smooth((z - 0.42) / 0.076)
                    z += 0.012 * smooth((0.426 - z) / 0.052)
                    key.data.foreach_set("co", p.ravel())
                sub = o.modifiers.new("Collar edge", "SUBSURF")
                sub.levels = sub.render_levels = 1
                o.modifiers.new("Stitch", "SOLIDIFY").thickness = 0.0025


def scarf(s):
    parent = s.objects["Lead.Spine"]
    old = [
        o for o in parent.children if name(o) == "Cashmere" and len(o.data.vertices) in (140, 288)
    ]
    base = next(o for o in old if len(o.data.vertices) == 140)
    for o in old:
        o.hide_render = True
        o.hide_set(True)
    # A continuous knit loop with a hollow top. The overlapping folds vary
    # in height around the throat. Keep the hanging animated tails and knot.
    a = np.arange(88)[None, :] * 2 * pi / 88
    h = np.linspace(0, 1, 28)[:, None]
    r = np.interp(
        h, [0, 0.1, 0.32, 0.52, 0.77, 0.90, 1], [0.118, 0.167, 0.182, 0.171, 0.17, 0.126, 0.084]
    )
    ridge = 0.008 * np.sin(5.8 * pi * h + 2.4 * np.cos(a) + 0.7 * np.sin(a * 4)) * np.sin(pi * h)
    r = r + ridge + 0.005 * np.cos(5 * a + h * 4)
    x = r * np.cos(a)
    y = r * np.sin(a) * 0.92
    z = (
        0.417
        + 0.115 * h
        + 0.012 * np.cos(2 * a + h * 5)
        + 0.012 * np.sin(a)
        + 0.011 * np.sin(3 * a + h * 3)
        + 0.011 * np.cos(a + h * 3)
    )
    seq = []
    for block in base.data.shape_keys.key_blocks:
        v = np.empty((140, 3), "f")
        block.data.foreach_get("co", v.ravel())
        ceil = v[:, 2].max()
        zz = z + (0.45 - h) * 0.003 * sin(block.frame * 0.012)
        zz -= 0.006 + 0.009 * np.cos(a) * h
        zz = np.minimum(zz, ceil + 0.19 * y - 0.008)
        seq.append(np.stack([x, y, zz], axis=-1))
    obj = surface(parent, "Cashmere", seq[0], base.active_material)
    keyshape(obj, seq)
    sub = obj.modifiers.new("Knitted folds", "SUBSURF")
    sub.levels = sub.render_levels = 1
    obj.modifiers.new("Hem", "SOLIDIFY").thickness = 0.003


def face(s):
    skin = s.objects["New sculpt"]
    p = points(skin.data)
    x, y, z = p.T
    a = abs(x)
    gate = smooth((-y - 75) / 48)

    def spot(center, h, w, d):
        return np.exp(-(((a - center) / w) ** 2) - ((z - h) / d) ** 2) * gate

    cheek = spot(94, -57, 47, 35)
    laugh = spot(61, -131, 28, 23)
    skew = spot(62, -129, 36, 31) * np.sign(x)
    brow = spot(65, 54, 54, 21)
    # Local cheek shortening, corner pull and brow compression. Keep paired
    # lip coordinates coincident when singing bilabials.
    shape = []
    for tag, dx, dy, dz in [
        ("Duchenne", np.sign(x) * laugh * 6, -5.6 * cheek - 1.5 * laugh, cheek * 7.2 + laugh * 8),
        ("Half smile", skew * 2, -skew * 2.6, skew * 5.5),
        ("Forehead", -np.sign(x) * brow * 1.5, -brow * 3, brow * 4.7),
    ]:
        k = skin.shape_key_add(name=tag, from_mix=False)
        k.slider_min = -1
        pts = np.empty_like(p)
        skin.data.shape_keys.key_blocks[0].data.foreach_get("co", pts.ravel())
        val = np.stack([dx, dy, dz], axis=-1)
        val[-168:] = (val[-168:] + val[-168:][(-np.arange(168)) % 168]) * 0.5
        k.data.foreach_set("co", (pts + val).astype("f").ravel())
        shape.append(k)
    return shape


def perform(s, work):
    fcount = s.frame_end
    # Keep moving seams attached to the upper surface when the collar rolls.
    for ob in s.objects:
        if name(ob) == "Brows":
            q = points(ob.data)
            q[:, 2] = (q[:, 2] - q[:, 2].mean()) * 0.87 + q[:, 2].mean()
            ob.data.vertices.foreach_set("co", q.ravel())
        if name(ob) == "Seam" and ob.parent and ".Cuff." in ob.parent.name:
            ob.hide_render = True

    rig = [o for o in s.objects if o.type == "ARMATURE"]
    lead = s.objects["Salaryman"]
    keys = face(s)
    motions = {}
    pose = {}
    spine = {}
    skin = {}
    hands = []
    brows = []
    eyes = []
    for r in rig:
        who = r.name[4:]
        motions[who] = np.empty((fcount, 4, 4))
        spine[r] = np.empty((fcount, 4, 4))
        for k in (".L", ".R"):
            for tag in ("arm", "leg"):
                pose[r, tag, k] = np.empty((fcount, 3, 3))
            for b in ("Spine", "Hand" + k, "Foot" + k, "Elbow" + k, "Knee" + k):
                skin[r, b] = np.empty((fcount, 4, 4))
            wrist = s.objects[who + ".Hand" + k]
            obj = next(o for o in wrist.children if name(o) in ("Palm roll", "Grip roll"))
            digits = sorted(
                [c for c in obj.children if name(c) in ("Knuckle", "Grip joint")],
                key=lambda c: c.location.x,
            )
            hands.append((wrist, who, k, digits, name(obj) == "Grip roll"))
    for o in lead.children:
        if name(o) == "Brow expression":
            brows.append(o)
        if name(o) == "Eye aim":
            eyes.append(o)
    for i in range(fcount):
        f = i + 1
        s.frame_set(f)
        t = i / (fcount - 1)

        def beat(c, w):
            return exp(-(((t - c) / w) ** 2))

        mid, direction = {"11": (0.177, -1), "19": (0.57, 1), "28d": (0.535, -1), "30b": (0.64, 1)}[
            s.name
        ]
        joy = {
            "11": 0.75 * beat(0.16, 0.083) + 0.83 * beat(0.51, 0.136) + 0.47 * beat(0.87, 0.11),
            "19": -0.18 + 0.95 * beat(0.61, 0.13) + 0.39 * beat(0.83, 0.15),
            "28d": 0.36 + 0.57 * beat(0.60, 0.16),
            "30b": 0.06 + 0.54 * beat(0.71, 0.16),
        }[s.name]
        surprise = beat(mid - 0.066, 0.054) - 0.35 * beat(mid + 0.065, 0.078)
        side = direction * (beat(mid - 0.042, 0.145) - 0.62 * beat(mid + 0.18, 0.12))
        for k, v in zip(keys, (joy, side, surprise)):
            k.value = v
            k.keyframe_insert("value", frame=f)
        for o in brows:
            sign = -1 if o.children[0].data.vertices[0].co.x < 0 else 1
            o.delta_rotation_euler.y = sign * (0.072 * surprise - 0.049 * joy)
            o.keyframe_insert("delta_rotation_euler", frame=f)
            o.delta_location.z += 6 * surprise + side * sign * 3.6 - 3 * joy
            o.keyframe_insert("delta_location", frame=f)
        for o in eyes:
            o.delta_rotation_euler.z += direction * (
                0.071 * beat(mid - 0.084, 0.032) - 0.05 * beat(mid + 0.11, 0.022)
            )
            o.delta_rotation_euler.x -= 0.041 * surprise
            o.keyframe_insert("delta_rotation_euler", frame=f)
        lead.delta_rotation_euler.y += 0.033 * side
        lead.delta_rotation_euler.z += direction * (
            0.034 * beat(mid, 0.13) - 0.021 * beat(mid + 0.26, 0.19)
        )
        lead.delta_rotation_euler.x -= joy * 0.019
        lead.keyframe_insert("delta_rotation_euler", frame=f)
        for j, (wrist, who, k, digits, grip) in enumerate(hands):
            if s.name == "19" and who not in ("Bob", "Pony"):
                continue
            sign = 1 if k == ".L" else -1
            phase = j * 0.81
            pulse = beat(0.36 + 0.013 * (j % 4), 0.08) - 0.73 * beat(0.5, 0.16)
            angle = 12 * pi * t if s.name == "30b" else 10 * t
            amount = 0.016 if grip else 0.041
            wrist.delta_rotation_euler = (
                amount * (sin(angle + phase) + pulse),
                sign * amount * 0.66 * cos(angle + phase),
                sign * amount * 0.58 * sin(angle + phase + 0.67),
            )
            wrist.keyframe_insert("delta_rotation_euler", frame=f)
            for z, o in enumerate(digits):
                offset = z * 0.33
                if grip:
                    o.delta_rotation_euler.z = 0.031 * sign * (sin(angle + phase - offset) - pulse)
                else:
                    o.delta_rotation_euler.x = -0.094 * (0.4 + sin(angle + phase - offset))
                    o.delta_rotation_euler.y = 0.032 * (z - 1.5) * sin(0.74 * angle + phase)
                    for a in o.children:
                        if name(a) == "Finger joint":
                            a.delta_rotation_euler.x = -0.12 * sin(angle + phase - offset - 0.27)
                            a.keyframe_insert("delta_rotation_euler", frame=f)
                o.keyframe_insert("delta_rotation_euler", frame=f)
        for r in rig:
            who = r.name[4:]
            chest = s.objects[who + ".Spine"]
            head = s.objects[who + ".Head"]
            motions[who][i] = chest.matrix_world.inverted() @ head.matrix_world
            spine[r][i] = r.matrix_world.inverted() @ chest.matrix_world
            for k in (".L", ".R"):
                for tag, names in [
                    ("arm", ("Sleeve", "Cuff", "Hand")),
                    ("leg", ("Thigh", "Shin", "Foot")),
                ]:
                    pose[r, tag, k][i] = [tuple(r.pose.bones[b + k].head) for b in names]
        for (r, key), mat in skin.items():
            mat[i] = r.pose.bones[key].matrix @ r.data.bones[key].matrix_local.inverted()
    s.frame_set(1)
    for who, m in motions.items():
        neck(s, who, m)
    if s.name == "30b":
        scarf(s)
    print("PERFORMANCE", s.name, flush=True)
    tailor(s, rig, pose, skin, spine)
    print("COSTUME", s.name, flush=True)

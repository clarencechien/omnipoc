"""Continuous palm and finger surfaces with articulated opposition and grip contact.
Construction units are millimetres in the animated palm (free) or handle (grip).
"""

import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from forms import mesh, material
from character import keyshape
from bind import bind_skin


def unit(x):
    return x / np.maximum(1.0e-9, np.linalg.norm(x, axis=-1, keepdims=True))


def transform(m, p):
    return (p @ m[:, :3, :3].transpose(0, 2, 1)) + m[:, None, :3, 3]


def curve(action, bone, path, q):
    for i, a in enumerate(q.T):
        fc = action.fcurves.new(bone.path_from_id(path), index=i, action_group=bone.name)
        fc.keyframe_points.add(len(a))
        fc.keyframe_points.foreach_set(
            "co", np.column_stack((np.arange(1, len(a) + 1), a)).astype("f").ravel()
        )
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.update()


def rig_controls(r, segments, poses):
    """Keep the source wrist action. Solve changing local transforms through
    the parent rest spaces. Stretch is local to each phalanx."""
    bpy.context.view_layer.objects.active = r
    r.hide_set(False)
    r.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = r.data.edit_bones
    for k, (parent, m, l) in segments.items():
        bone = eb.new(k)
        bone.head = m[0, :3, 3]
        bone.tail = m[0, :3, 3] + m[0, :3, 1] * l[0]
        bone.parent = eb[parent]
        bone.align_roll(Vector(m[0, :3, 2]))
        bone.inherit_scale = "NONE"
    bpy.ops.object.mode_set(mode="POSE")
    skin = {}
    evaluated = {}
    for k, (parent, m, l) in segments.items():
        b = r.pose.bones[k]
        b.rotation_mode = "QUATERNION"
        rest = np.array(b.bone.matrix_local)
        rel = np.linalg.inv(rest) @ np.array(b.parent.bone.matrix_local)
        origin = poses[parent] if parent in poses else segments[parent][1]
        # Blender still scales the offset of a child when inheriting
        # translation, even with inherit_scale NONE. Invert that same map.
        if parent in evaluated:
            basis = np.array(
                [
                    b.bone.convert_local_to_pose(
                        Matrix(x),
                        b.bone.matrix_local,
                        parent_matrix=Matrix(p),
                        parent_matrix_local=b.parent.bone.matrix_local,
                        invert=True,
                    )
                    for x, p in zip(m, evaluated[parent])
                ]
            )
        else:
            basis = rel @ np.linalg.inv(origin) @ m
        scale = np.ones((len(m), 3))
        scale[:, 1] = l / b.bone.length
        quats = np.array([Matrix(x[:3, :3]).to_quaternion()[:] for x in basis])
        for i in range(1, len(m)):
            if quats[i] @ quats[i - 1] < 0:
                quats[i] *= -1
        for path, q in [
            ("location", basis[:, :3, 3]),
            ("rotation_quaternion", quats),
            ("scale", scale),
        ]:
            curve(r.animation_data.action, b, path, q)
        deform = m.copy()
        deform[:, :3, 1] *= scale[:, 1, None]
        evaluated[k] = deform
        skin[r, k] = deform @ np.linalg.inv(rest)
    bpy.ops.object.mode_set(mode="OBJECT")
    r.select_set(False)
    for b in r.data.bones:
        if b.name.startswith("Digit."):
            b.hide = True
    return skin


def basis(path, guide):
    y = unit(np.diff(path, axis=1))
    z = unit(np.cross(guide, y))
    return np.stack((np.cross(y, z), y, z), -1)


def connect(faces, old, new):
    for j in range(len(old)):
        faces.append((old[j - 1], old[j], new[j], new[j - 1]))


def box(w, h):
    return (
        [(i, 0) for i in range(w)]
        + [(w, k) for k in range(h)]
        + [(i, h) for i in range(w, 0, -1)]
        + [(0, k) for k in range(h, 0, -1)]
    )


def make(s, r, pose, side, segments):
    who = r.name[4:]
    sign = 1 if side == ".R" else -1
    grip = "Digit.5.1" + side in pose
    fitted = s.get("silhouette_fit", False)
    if fitted:
        import dexterity
    typing = s.name == "19" and who in ("Lead", "Senior", "Junior")
    if not grip and s.get("palm_dorsal_out"):
        # Local +Z is dorsal in the anatomical hanging-hand frame.
        sign = -sign
    parent = ("Hand" if grip else "Palm") + side
    tracked = s.get("sewn", False)
    if tracked:
        import tracking

        joint_data = tracking.channels(s, who, side, grip, typing)
    ref = pose[parent]
    F = len(ref)

    def local(k):
        return (np.linalg.inv(ref) @ pose[k])[:, :3, 3] * 1000

    wrist = unit(local("Cuff" + side))
    scale = {"Senior": 1.08, "Host": 1.065, "Bob": 0.91, "Pony": 0.92, "Junior": 0.967}.get(who, 1)
    off = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"].index(who) * 0.71
    t = np.linspace(0, 1, F)
    pressure = np.exp(-(((t - (0.37 if s.name == "11" else 0.46)) / 0.105) ** 2))
    breath = np.sin(t * 8 + off)
    if s.get("human_capture"):
        # Couple the closing grip to changes in wrist speed, and relax
        # the fingers in order on a free backswing.
        travel = np.gradient(ref[:, :3, 3], axis=0) * F
        effort = np.tanh(np.linalg.norm(travel, axis=1) * 0.69)
        pressure = pressure * 0.69 + effort * 0.31
        breath = 0.55 * breath + 0.45 * np.tanh(travel[:, 1])
    if grip:
        glass = next(o for o in s.objects[who + ".Hand" + side].children if o.name.startswith("Mug"))
        handle = next(o for o in glass.children if o.name.startswith("Handle"))
        vs = np.array([v.co[:] for v in handle.data.vertices])
        pipe = transform(np.linalg.inv(ref) @ pose["handle" + side], vs) * 1000
        pipe = pipe.reshape(F, -1, 7, 3)
        center = pipe.mean(2)
        radius = np.linalg.norm(pipe - center[:, :, None], axis=-1).max()
        assert 9 < radius < 14
    # The 16 perimeter divisions at each socket are shared by the palm
    # and its finger. A separate side opening is reserved for the thumb.
    palm = {}
    faces = []
    verts = []
    weights = []
    nails = []
    tips = []

    def vert(q, weight):
        weights.append(weight)
        verts.append(np.broadcast_to(q, (F, 3)))
        return len(verts) - 1

    def xyz(x, y, z):
        return np.stack(np.broadcast_arrays(x, y, z, np.zeros(F))[:3], -1)

    def note(i):
        return "Ray." + str(min(4, 1 + i // 4)) + side

    perimeter = box(16, 4)
    for j in range(10):
        u = [-0.64, -0.35, -0.08, 0.08, 0.235, 0.41, 0.58, 0.74, 0.90, 1][j]
        for i, k in perimeter + ([(a, b) for a in [4, 8, 12] for b in [1, 2, 3]] if j == 9 else []):
            if i == 0 and 3 < j < 7 and 0 < k < 4:
                continue
            x = i / 8 - 1
            z = k / 2 - 1
            w = [29, 27, 26, 29, 35, 38, 40, 41, 40, 39.5][j]
            thick = [25, 22, 19, 18, 18, 17, 15, 13, 12, 10][j]
            xx = x * w * (1 - 0.098 * z * z)
            bulge = 4.8 * np.exp(-(((x + 0.62) / 0.43) ** 2) - ((u - 0.38) / 0.33) ** 2)
            height = z * thick * (1 - 0.25 * x * x) - bulge * (1 - z) * 0.5 - 3 * x * x
            if fitted:
                p = dexterity.palm(x, z, u, j, sign, grip, typing, wrist, scale, pressure, breath)
            elif grip:
                # Bridge the cuff to the back of the hand around the handle.
                p = xyz(sign * (-62 + u * 37 + 0.48 * height), -xx, -15 + u * 19 - height)
                p[:, 0] -= sign * 3 * pressure * np.exp(-(((u - 0.5) / 0.45) ** 2))
                if u < 0.235:
                    wgt = min(1.0, (0.235 - u) / 0.46)
                    toward = unit(wrist * 0.78 + np.array([-0.22 * sign, 0, 0]))
                    c = np.array([sign * (-62 + u * 37), 0, -15 + u * 19])
                    p += wgt * (toward * (63 - 53 * u) - c)
            else:
                p = xyz(
                    -sign * xx,
                    57 * u - u**3 * (6 * x * x + 2 * x) if u > 0 else 0,
                    height + 1.15 * breath * x,
                )
                if typing:
                    p[:, 2] *= -1
                p *= scale
                if u <= 0:
                    p += wrist * (-u * 78)
            if tracked:
                p = tracking.pads(x, z, u, grip, typing, sign, p)
            palm[j, i, k] = vert(p, {note(i): max(0, min(1, u)), parent: 1 - max(0, min(1, u))})
        if j:
            for a, b in zip(perimeter, perimeter[1:] + perimeter[:1]):
                if a[0] == b[0] == 0 and 4 <= j <= 7:
                    continue
                faces.append(tuple(palm[q, *pt] for q, pt in [(j - 1, a), (j - 1, b), (j, b), (j, a)]))
    faces.append(tuple(palm[0, *a] for a in perimeter))

    def register(path, guide, labels, base):
        matrices = basis(path, guide)
        for i, k in enumerate(labels):
            m = np.tile(np.eye(4), (F, 1, 1))
            m[:, :3, :3] = matrices[:, i]
            m[:, :3, 3] = path[:, i] / 1000
            length = np.linalg.norm(path[:, i + 1] - path[:, i], axis=1) / 1000
            segments[k] = (base, ref @ m, length)
            base = k

    for digit in range(5):
        thumb = digit == 4
        if thumb:
            mouth = [palm[3 + i, 0, k] for i, k in box(4, 4)]
        else:
            mouth = [palm[9, 4 * digit + i, k] for i, k in box(4, 4)]
        first = np.mean([verts[index] for index in mouth], axis=0)
        names = [f'{("Index","Middle","Ring","Little","Thumb")[digit]}.{j+1}' + side for j in range(3)]
        wave = np.sin(t * 10 + off - 0.19 * digit)
        if s.get("human_capture") and not grip and not typing:
            wave = 0.48 * wave + 0.52 * np.interp(np.arange(F) - 0.5 * digit, np.arange(F), breath)
        if grip:
            force = pressure * 0.69 - wave * 0.31
            if thumb:
                path = [
                    first,
                    xyz(sign * (-27 + 2 * wave), 44 + 1.6 * wave, -22),
                    xyz(-sign * 6, 43, -26 + force * 2),
                    xyz(sign * 14, 34 - 4 * force, -19 + force),
                ]
                guide = [sign, 0, 0]
            else:
                y = [32, 11, -10, -30][digit]
                reach = [0, 1.5, 0.5, -2][digit]
                path = [
                    first,
                    xyz(sign * (-6 + wave), y + 1, 25 + reach - force * 1.5),
                    xyz(sign * (17 + reach), y, 16 - 2 * force),
                    xyz(sign * (22 + reach - 1.2 * force), y - 2 + wave, -5 - 2 * force + digit),
                ]
                guide = [0, -1, 0]
        elif thumb:
            opposition = 0.5 + 0.32 * wave + 0.15 * np.sin(16 * t + sign)
            path = [
                first,
                scale * xyz(45 * sign, 32, -14 - 6 * opposition),
                scale * xyz((54 - 4 * opposition) * sign, 49, -22 - 11 * opposition),
                scale * xyz((56 - 11 * opposition) * sign, 63, -26 - 14 * opposition),
            ]
            if typing:
                for pt in path[1:]:
                    pt[:, 2] *= -0.67
            guide = [0, 1, 0]
        else:
            path = [first]
            for j in range(3):
                n = "Digit.%d.%d%s" % (digit + 1, j + 1, side)
                base = local(n)
                target = (np.linalg.inv(ref) @ pose[n])[:, :3, 1] * r.data.bones[n].length * 1000 + base
                arc = unit(target - base)
                arc[:, 0] += sign * (1.5 - digit) * 0.014
                # Offset the distal curl and stagger the fingertips on a grip release.
                arc[:, 2] += (
                    (0.072 * wave - 0.067 * digit) * (j + 1) * 0.36 if s.name != "19" else 0.012 * wave
                )
                length = [28.2, 19.3, 15.5][j] * [1, 1.064, 1, 0.84][digit]
                path.append(path[-1] + length * scale * unit(arc))
            guide = [-sign, 0, 0]
        path = np.stack(path, 1)
        if fitted:
            path, guide = dexterity.motion(
                grip, typing, sign, thumb, digit, first, scale, wave, pressure, t, xyz, path
            )
            if grip and thumb and s.name == "11":
                # At the table the four outer guests reach across the lens
                # axis. Open the MCP angle as the wrist rotates toward the bar.
                extension = np.clip((-wrist[:, 2] - 0.42) / 0.34, 0, 1)
                path[:, 1, 0] += 1.45 * sign * extension
                path[:, 2, 1] += 2.6 * extension
        if tracked:
            path = tracking.curves(path, joint_data, digit, sign, grip, typing)
        if typing and not thumb:
            # Different strokes land in turn. Solve distal elevation from
            # the top of the actual keys in world space.
            beat = t * 46 + off + digit * 2.36 + sign * 0.93
            if s.get("human_capture"):
                beat += 0.7 * np.sin(8 * t + off) + 0.35 * np.sin(17 * t + sign) + 0.44 * breath
            strike = np.maximum(0, np.cos(beat)) ** 4
            elevation = (np.array(r.matrix_world) @ ref)[:, 2]
            target_z = 761.4 + 13.8 * (1 - strike) + 0.36 * wave
            change = (
                target_z - 1000 * elevation[:, 3] - (path[:, -1] * elevation[:, :3]).sum(-1)
            ) / elevation[:, 2]
            path[:, :, 2] += change[:, None] * np.array([0, 0.12, 0.53, 1])
        ray = parent
        if not thumb:
            ray = note(4 * digit)
            at = np.mean([verts[palm[3, 4 * digit + 2, k]] for k in [0, 4]], axis=0)
            register(np.stack([at, first], 1), guide, [ray], parent)
        register(path, guide, names, ray)
        # Orient the cross-section to meet the same edges as its socket.
        offsets = np.asarray(box(4, 4)) - 2
        ang = np.arctan2(offsets[:, 1], offsets[:, 0])
        steps = np.array(
            [0.14, 0.38, 0.72, 0.93, 1, 1.11, 1.36, 1.79, 1.94, 2, 2.14, 2.39, 2.68, 2.88, 3.01, 3.13]
        )
        tangent = np.gradient(path, axis=1)
        idx = np.floor(steps).astype(int).clip(0, 2)
        a = (steps - idx)[None, :, None]
        pts = (
            path[:, idx]
            + (path[:, idx + 1] - path[:, idx]) * (a * a * (3 - 2 * a))
            + a * (1 - a) * ((1 - a) * tangent[:, idx] - a * tangent[:, idx + 1])
        )
        fwd = unit(np.gradient(pts, axis=1))
        if fitted:
            pts, fwd = dexterity.fillet(path, steps)
        across = unit(np.cross(np.cross(fwd, guide), fwd))
        up = unit(np.cross(across, fwd))
        flip = np.mean(np.sum((verts[mouth[10]] - verts[mouth[2]]) * up[:, 0], axis=1))
        up *= np.sign(flip)
        if fitted:
            across, up = dexterity.frames(fwd, verts, mouth)
        widths = np.array(
            [
                1.03,
                1,
                0.94,
                1,
                1.015,
                0.985,
                0.902,
                0.86,
                0.883,
                0.91,
                0.859,
                0.82,
                0.815,
                0.73,
                0.53,
                0.255,
            ]
        )
        radius0 = ([9.3, 9.4, 9.0, 8.18, 11.35][digit]) * (1 if grip else scale)
        if grip and thumb:
            radius0 = 10.3
        if fitted:
            radius0 = [9.0, 9.27, 8.91, 7.89, 10.87][digit] * (1 if grip else scale)
            widths = np.array(
                [
                    0.866,
                    0.921,
                    0.914,
                    0.959,
                    0.968,
                    0.948,
                    0.87,
                    0.83,
                    0.875,
                    0.886,
                    0.84,
                    0.791,
                    0.8,
                    0.74,
                    0.57,
                    0.31,
                ]
            )
        old = mouth
        start = len(verts)
        for j, u in enumerate(steps):
            rad = radius0 * widths[j]
            w = np.clip(1 - np.abs(np.arange(3) + 0.5 - u) * 1.45, 0, 1)
            if u < 0.5:
                w[0] = 1
            if u > 2.5:
                w[2] = 1
            w /= w.sum()
            inherit = max(0, 0.51 - u)
            mix = {ray: inherit, **{k: q * (1 - inherit) for k, q in zip(names, w) if q}}
            new = []
            for angle in ang:
                h = np.sin(angle)
                flatten = 0.91 if u < 2.3 else 0.83
                if fitted:
                    flatten = 0.928 if u < 2.32 else 0.873
                    h = h * (1.0 + 0.068 * (1 if typing else -1) * h)
                if tracked:
                    flatten *= tracking.pad_shape(u, h, grip, thumb)
                v = pts[:, j] + rad * (np.cos(angle) * across[:, j] + h * flatten * up[:, j])
                new.append(vert(v, mix))
            if 2.38 < u < 3.05:
                nails.extend(
                    [
                        len(faces) + k
                        for k in (
                            [0, 1, 2, 3]
                            if typing and not fitted
                            else [8, 9, 10, 11] if fitted else [9, 10, 11, 12]
                        )
                    ]
                )
            connect(faces, old, new)
            old = new
        faces.append(tuple(old))
        tips.append((start, len(verts)))
    xyz = np.stack(verts, 1)
    audit = {"mode": "grip" if grip else "free", "bones": 19, "skin_vertices": len(verts)}
    if tracked:
        audit["capture"] = "Ultraleap / Generic Hand"
        audit["local_excursion_deg"] = np.round(
            np.degrees(np.ptp(joint_data[..., 0], axis=0)), 2
        ).tolist()
    if typing:
        w = transform(np.array(r.matrix_world) @ ref, xyz * 0.001) * 1000
        # Keep the entire pad above the keyboard between strokes, even
        # for a larger hand. A soft pad compresses at the key plane.
        plane = 0.759
        delta = np.maximum(plane * 1000 + 0.22 - w[:, :, 2], 0)
        xyz += delta[..., None] * (np.array(r.matrix_world) @ ref)[:, None, 2, :3]
        w = transform(np.array(r.matrix_world) @ ref, xyz * 0.001) * 1000
        audit["key_plane_min_mm"] = round(float(w[..., 2].min() - 759), 2)
        audit["stroke_min_mm"] = [round(float(w[:, a:b, 2].min() - 759), 2) for a, b in tips]
    if grip:
        audit.update(contact(xyz, center, radius, tips, fitted))
    return transform(ref, xyz * 0.001), faces, nails, weights, parent, audit


def contact(xyz, c, radius, tips, fitted=False):
    """Project onto swept capsules of the actual handle in wrist space.
    A small support margin accounts for subdivision between control points."""

    def closest(q):
        dist = np.full(q.shape[:2], np.inf)
        best = np.zeros_like(q)
        for i in range(c.shape[1] - 1):
            p = c[:, i : i + 1]
            seg = c[:, i + 1 : i + 2] - p
            dot = lambda a, b: np.einsum("fvi,fvi->fv", a, b)
            h = (dot(q - p, seg) / dot(seg, seg)).clip(0, 1)
            v = q - p - seg * h[..., None]
            d = dot(v, v)
            best = np.where((d < dist)[..., None], v, best)
            dist = np.minimum(d, dist)
        return np.sqrt(dist) - radius, best

    raw, delta = closest(xyz)
    # Seat a pad on the grip before projecting. Spread the small
    # displacement over the surrounding skin, leaving the web stationary.
    for a, b in tips:
        gap = raw[:, a:b]
        minimum = gap.min(1, keepdims=True)
        slide = np.exp(-(((gap - minimum) / 8) ** 2))
        slide *= np.clip(np.arange(b - a) / 48, 0.15, 1)[None]
        slide /= np.maximum(0.1, slide.max(1, keepdims=True))
        xyz[:, a:b] -= unit(delta[:, a:b]) * ((minimum - 0.28) * slide)[..., None]
    d, delta = closest(xyz)
    clearance = np.full_like(d, 0.42)
    if fitted:
        # The proximal segment of a curling finger spans the handle
        # between two rings. Reserve the chord's sagitta before subdividing.
        for a, b in tips[:4]:
            u = np.arange(b - a) // 16
            clearance[:, a:b] += 0.94 * np.exp(-(((u - 1.6) / 1.44) ** 2))
    xyz += unit(delta) * np.maximum(clearance - d, 0)[..., None]
    gap, _ = closest(xyz)
    return {
        "before_mm": round(float(raw.min()), 3),
        "after_mm": round(float(gap.min()), 3),
        "pad_min_mm": [round(float(gap[:, a:b].min()), 3) for a, b in tips],
    }


def fit(s, r, pose, stats):
    who = r.name[4:]
    segments = {}
    sides = {side: make(s, r, pose, side, segments) for side in (".R", ".L")}
    if s.name == "19" and who in ("Lead", "Senior", "Junior"):
        # The keyboards in this set run along world Y. Non-overlapping
        # projected intervals guarantee that the hands are separated.
        a, b = [
            transform(np.broadcast_to(np.array(r.matrix_world), (s.frame_end, 4, 4)), q[0])[:, :, 1]
            for q in sides.values()
        ]
        if a.mean() > b.mean():
            a, b = b, a
        gap = b.min(1) - a.max(1)
        stats["hand_separation_mm"] = round(float(gap.min() * 1000), 2)
        assert gap.min() > 0, stats
    for v in r.children:
        if v.type == "MESH" and v.name.startswith(
            ("Grip.", "Palm.", "Thenar.", "Thumb.", "Flex ", "Digit.")
        ):
            v.hide_render = True
            v.hide_set(True)
    skin = rig_controls(r, segments, pose)
    col = np.array([0.88, 0.456, 0.264]) * {
        "Senior": 0.90,
        "Host": 0.89,
        "Bob": 1.07,
        "Pony": 1.04,
    }.get(who, 1)
    mat = material("Dermis " + who, col, 0.53, 0.085)
    nail = material("Nail bed " + who, col * [1, 1.10, 1.23], 0.33, 0.045)
    for side, (q, faces, nails, weights, parent, audit) in sides.items():
        skin[r, parent] = pose[parent] @ np.linalg.inv(np.array(r.data.bones[parent].matrix_local))
        hand = mesh("Hand skin " + who + side, r, q[0], faces, mat)
        hand.data.materials.append(nail)
        for i in nails:
            hand.data.polygons[i].material_index = 1
        bm = bmesh.new()
        bm.from_mesh(hand.data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert len(bm.verts) - len(bm.edges) + len(bm.faces) == 2
        bm.to_mesh(hand.data)
        bm.free()
        if s.get("silhouette_fit"):
            import dexterity

            dexterity.pigment(hand, mat, col)
            nail.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
                *list(np.array([0.98, 0.62, 0.46])),
                1.0,
            )
        audit["closed"] = True
        for i, wt in enumerate(weights):
            for label, v in wt.items():
                if v > 0:
                    g = hand.vertex_groups.get(label) or hand.vertex_groups.new(name=label)
                    g.add([i], v, "REPLACE")
        keyshape(hand, bind_skin(hand, q, skin))
        sub = hand.modifiers.new("Knuckles and pads", "SUBSURF")
        sub.levels = sub.render_levels = 1
        stats[side] = audit
        audit["max_error_mm"] = 0.0
    for f in [1, s.frame_end // 2, s.frame_end]:
        s.frame_set(f)
        for side, (q, *rest) in sides.items():
            o = s.objects["Hand skin " + who + side]
            mod = o.modifiers[-1]
            mod.show_viewport = False
            raw = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            x = np.empty(q.shape[1:], dtype="f")
            raw.vertices.foreach_get("co", x.ravel())
            mod.show_viewport = True
            error = 1000 * np.linalg.norm(x - q[f - 1], axis=-1).max()
            stats[side]["max_error_mm"] = round(max(stats[side]["max_error_mm"], float(error)), 4)
    print("HANDS", who, stats, flush=True)
    s.frame_set(1)

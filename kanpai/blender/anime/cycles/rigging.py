"""Reconstruct the elbow/knee arcs without changing any effector positions."""

from mathutils import Vector, Quaternion
import numpy as np
from math import sin, exp
import bpy


def unit(x):
    return x / np.maximum(1e-10, np.linalg.norm(x, axis=-1, keepdims=True))


def circle(v, upper, lower, side, floor):
    a, b, c = v.transpose(1, 0, 2)
    line = unit(c - a)
    length = np.linalg.norm(c - a, axis=1, keepdims=True)
    # Preserve a little flex even at maximum extension.
    upper = max(upper, float(length.max() + 0.005 + upper - lower) * 0.5)
    lower = max(lower, float(length.max() + 0.005 - upper))
    x = (length**2 + upper**2 - lower**2) / (2 * length)
    radius = np.sqrt(np.maximum(0.0, upper**2 - x**2))
    center = a + line * x

    def plane(r):
        return r - line * np.sum(line * r, 1, keepdims=True)

    pole = unit(plane(b - a))
    if floor is not None:
        vertical = plane(np.array([0, 0, 1]))
        h = unit(vertical)
        tangent = unit(np.cross(h, line)) * side
        # Keep the elbow on the outer side of the chest when the
        # table pushes it sideways. Blend through near-vertical reaches.
        orient = np.where(tangent[:, 0:1] * side < 0, -1.0, 1.0)
        tangent *= orient
        s = (h * pole).sum(1, keepdims=True)
        lim = (floor - center[:, 2:3]) / np.maximum(0.001, radius * h[:, 2:3])
        q = np.clip(np.maximum(lim, s), -0.999, 0.999)
        constrained = q * h + np.sqrt(1 - q * q) * tangent
        bias = np.clip((lim - s + 0.025) * 8, 0, 1)
        pole = unit((1 - bias) * pole + bias * constrained)
    for _ in range(3):
        p = np.pad(pole, ((1, 1), (0, 0)), mode="edge")
        pole = unit(plane((p[2:] + p[:-2] + 2 * p[1:-1]) * 0.25))
    return center + radius * pole


def record(s, rigs):
    tracks = {}
    for rig in rigs:
        for suffix in [".L", ".R"]:
            for kind in ["Knee", "Elbow"]:
                names = ("Thigh", "Shin", "Foot") if kind == "Knee" else ("Sleeve", "Cuff", "Hand")
                tracks[rig, kind + suffix] = [tuple(rig.pose.bones[n + suffix] for n in names), []]
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for bones, seq in tracks.values():
            seq.append([tuple(b.head) for b in bones])
    return {k: np.asarray(x) for k, (_, x) in tracks.items()}


def redirects(s, rigs):
    tracks = record(s, rigs)
    shift = {}
    for (rig, name), v in tracks.items():
        leg = name.startswith("Knee")
        side = 1 if name.endswith("L") else -1
        floor = None
        if leg:
            lengths = (
                (0.407, 0.42)
                if s.name in ["11", "19"] and rig.name != "Rig.Host"
                else (0.438, 0.427)
            )
        else:
            lengths = (0.305, 0.282)
            if s.name in ["11", "19"]:
                floor = 1.105 if rig.name == "Rig.Host" else (0.824 if s.name == "11" else 0.815)
        target = circle(v, *lengths, side, floor)
        if s.name == "30b" or (s.name == "28d" and not leg):
            target = v[:, 1]
        shift[rig, name] = target - v[:, 1]
    # The controls are in armature space (knee) or parented to the spine.
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for (rig, name), delta in shift.items():
            b = rig.pose.bones[name]
            m = b.matrix.copy()
            m.translation += Vector(delta[f - 1])
            loc = rig.convert_space(
                pose_bone=b, matrix=m, from_space="POSE", to_space="LOCAL"
            ).translation
            b.location = loc
            b.keyframe_insert("location", frame=f)
    for rig in rigs:
        rig.show_in_front = True
        rig.data.display_type = "OCTAHEDRAL"
    return shift


def performance(s, rigs):
    head = s.objects["Salaryman"]
    head.scale.z *= 0.969
    head.scale.x *= 0.986
    # Correct the contour, keeping the moving lip and eyelid seams together.
    mesh = s.objects["New sculpt"].data
    p = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", p.ravel())

    def smooth(x):
        u = x.clip(0, 1)
        return u * u * (3 - 2 * u)

    dz = smooth((-p[:, 2] - 166) / 78) * 7.2
    dx = -p[:, 0] * smooth((-p[:, 2] - 63) / 135) * smooth((abs(p[:, 0]) - 66) / 61) * 0.052
    for block in mesh.shape_keys.key_blocks:
        block.data.foreach_get("co", p.ravel())
        p[:, 2] += dz
        p[:, 0] += dx
        block.data.foreach_set("co", p.ravel())
    free = []
    for i, rig in enumerate(rigs):
        who = rig.name.split(".")[1]
        for k in [".L", ".R"]:
            wrist = s.objects[who + ".Hand" + k]
            palm = next((o for o in wrist.children if o.name.startswith("Palm roll")), None)
            if palm:
                free.append((palm, wrist, rig, k))
    eyes = [o for o in head.children if o.name.startswith("Eye aim")]
    brows = [o for o in head.children if o.name.startswith("Brow expression")]
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        t = (f - 1) / (s.frame_end - 1)

        def pulse(x, d):
            return exp(-(((t - x) / d) ** 2))

        mid, dir = {"11": (0.16, -1), "19": (0.57, 1), "28d": (0.53, -1), "30b": (0.63, 1)}[s.name]
        turn = dir * (pulse(mid, 0.138) - 0.53 * pulse(mid + 0.22, 0.09))
        nod = (
            0.031 * pulse(mid - 0.04, 0.054)
            - 0.046 * pulse(mid + 0.054, 0.072)
            + 0.013 * sin(18 * t)
        )
        head.delta_rotation_euler = (nod, 0.032 * turn + 0.012 * sin(12 * t), 0.057 * turn)
        head.keyframe_insert("delta_rotation_euler", frame=f)
        glance = dir * (pulse(mid - 0.095, 0.051) - 0.6 * pulse(mid + 0.15, 0.06))
        for eye in eyes:
            eye.delta_rotation_euler = (0.021 * sin(15 * t), 0, 0.07 * glance + 0.014 * sin(17 * t))
            eye.keyframe_insert("delta_rotation_euler", frame=f)
        for brow in brows:
            side = 1 if brow.children[0].data.vertices[0].co.x > 0 else -1
            brow.delta_location.z = (
                4.8 * pulse(mid - 0.046 + 0.013 * side, 0.07) + 2 * side * turn - 2.4
            )
            brow.keyframe_insert("delta_location", frame=f)
        for palm, wrist, rig, k in free:
            # +Z goes down the metacarpals. Keep the thumb twist, and limit
            # extension relative to the moving forearm, not the world axes.
            arm = wrist.matrix_world.to_3x3().inverted() @ (
                rig.matrix_world.to_3x3() @ rig.pose.bones["Cuff" + k].vector
            )
            q = palm.rotation_euler.to_quaternion()
            aim = q @ Vector((0, 0, 1))
            rot = aim.rotation_difference(arm.normalized())
            frac = 0.39 if s.name == "30b" else 0.25
            limit = 0.51 if s.name == "28d" else (0.72 if s.name == "19" else 0.6)
            angle = max(frac * rot.angle, rot.angle - limit)
            palm.delta_rotation_euler = Quaternion(rot.axis, angle).to_euler()
            palm.keyframe_insert("delta_rotation_euler", frame=f)
    s.frame_set(1)

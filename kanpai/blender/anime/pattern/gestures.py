"""Finger arcs and a continuous weighted skin for each three-bone finger."""

import numpy as np
from math import sin, cos, pi, exp
from mathutils import Quaternion
from forms import tube
from stagecraft import name, points

DELAY = {"Lead": 0, "Pony": 0.036, "Bob": -0.035, "Host": 0.049, "Junior": -0.016, "Senior": 0.073}


def skin(r, side, i, source):
    chain = [r.data.bones["Digit.%d.%d%s" % (i, j, side)] for j in (1, 2, 3)]
    # Use the baked rest joints in armature space. Leave the base submerged
    # in the palm and span both interphalangeal joints with a single surface.
    joints = np.array([b.head_local[:] for b in chain] + [chain[-1].tail_local[:]])
    t = np.array(
        [-0.24, -0.09, 0.15, 0.55, 0.83, 1, 1.18, 1.55, 1.86, 2.0, 2.18, 2.5, 2.85, 3.0, 3.21, 3.32]
    )
    j = np.floor(t).astype(int).clip(0, 2)
    path = joints[j] + (t - j)[:, None] * (joints[j + 1] - joints[j])
    radius = (0.01055 - 0.00049 * (i - 1)) * np.array(
        [
            0.63,
            0.96,
            1,
            0.972,
            0.936,
            0.976,
            0.899,
            0.857,
            0.782,
            0.806,
            0.768,
            0.74,
            0.697,
            0.618,
            0.438,
            0.1,
        ]
    )
    digit = tube("Flex " + side + str(i), r, path, radius, source.active_material, False, 10, 0)
    for idx, b in enumerate(chain):
        group = digit.vertex_groups.new(name=b.name)
        for n, value in enumerate(t):
            w = np.clip((value - idx + 0.27) / 0.54, 0, 1) if idx else 1
            if idx != 2:
                w *= np.clip((idx + 1 - value + 0.27) / 0.54, 0, 1)
            if w:
                group.add(list(range(n * 10, n * 10 + 10)), float(w), "REPLACE")
    deform = digit.modifiers.new("Three joints", "ARMATURE")
    deform.object = r
    deform.use_deform_preserve_volume = True
    sub = digit.modifiers.new("Finger pad", "SUBSURF")
    sub.levels = sub.render_levels = 1


def hands(s, r, who):
    phase = DELAY[who]
    typing = s.name == "19" and who in ("Junior", "Lead", "Senior")
    curves = {(c.data_path, c.array_index): c for c in r.animation_data.action.fcurves}

    def update(b, offset):
        path = b.path_from_id("rotation_quaternion")
        tracks = [curves[path, k] for k in range(4)]
        n = s.frame_end
        q = np.array([[c.evaluate(f) for c in tracks] for f in range(1, n + 1)])
        for j, orig in enumerate(q):
            t = j / (n - 1)
            x, y, z = offset(t)
            a = (
                Quaternion(orig.tolist())
                @ Quaternion((1, 0, 0), x)
                @ Quaternion((0, 1, 0), y)
                @ Quaternion((0, 0, 1), z)
            )
            a.normalize()
            if j and np.dot(a[:], q[j - 1]) < 0:
                a.negate()
            q[j] = a[:]
        for i, c in enumerate(tracks):
            assert len(c.keyframe_points) == n
            for key, value in zip(c.keyframe_points, q[:, i]):
                key.co.y = value
                key.interpolation = "LINEAR"
            c.update()

    children = list(r.children)
    for side, sign in [(".R", -1), (".L", 1)]:
        grip = "Digit.5.1" + side in r.pose.bones
        if not grip and not typing:

            def roll(t):
                swing = sin((12 * pi if s.name == "30b" else 8) * t + phase * 22)
                return -0.027 + 0.033 * swing, sign * (0.079 * swing + 0.033), 0.018 * cos(11 * t)

            update(r.pose.bones["Palm" + side], roll)
        for index in range(1, 6 if grip else 5):
            root = "Digit.%d.1%s" % (index, side)
            if grip:
                mesh = next(o for o in children if o.parent_bone == root)
                p = points(mesh.data).reshape(-1, 10, 3)
                mean = p.mean(1, keepdims=True)
                # Round the tips without changing the handle's centerline.
                factor = np.interp(
                    np.linspace(0, 1, len(p)),
                    [0, 0.25, 0.66, 0.9, 1],
                    [0.94, 0.94, 0.899, 0.91, 0.74],
                )
                p[:] = mean + (p - mean) * factor[:, None, None]
                mesh.data.vertices.foreach_set("co", p.ravel())

                def close(t):
                    d = t - phase - 0.011 * index
                    pressure = exp(-(((d - (0.37 if s.name == "11" else 0.46)) / 0.083) ** 2))
                    q = 0.031 * sin(10 * d) - 0.052 * pressure
                    return 0.37 * q, sign * q * (1 if index == 5 else -0.63), q * 0.31

                update(r.pose.bones[root], close)
            else:
                parts = [
                    o
                    for o in children
                    if o.parent_bone.startswith("Digit.%d." % index)
                    and o.parent_bone.endswith(side)
                ]
                skin(r, side, index, parts[0])
                for o in parts:
                    o.hide_render = True
                    o.hide_set(True)
                for j in range(3):

                    def curl(t):
                        delay = t - phase - 0.015 * index - 0.008 * j
                        if typing:
                            # Add lead-in just before a key strike. Keep the
                            # movement small over the keyboard.
                            return (
                                0.036
                                * max(0, sin(36 * delay + index * 2.4)) ** 4
                                * (1, 0.66, 0.44)[j],
                                0,
                                0,
                            )
                        beat = sin(delay * (12 * pi if s.name == "30b" else 12))
                        bend = (0.048 * index + 0.082 * beat) * (0.5, 0.86, 0.54)[j]
                        if s.name == "19":
                            bend = 0.082 * sin(delay * 25) * (1, 0.72, 0.48)[j]
                        return (
                            -bend,
                            0,
                            -sign * 0.018 * (index - 2.35) * (1 + 0.42 * beat) if j == 0 else 0,
                        )

                    update(r.pose.bones["Digit.%d.%d%s" % (index, j + 1, side)], curl)

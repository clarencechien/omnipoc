"""Joint-driven tailoring. Correctives are baked in bind space, before skinning."""

from math import sin, cos, pi
import bpy
import dynamics
import contact
import numpy as np
from mathutils import Vector
from model import obj, ball, key, ZERO
from craft import strip, surface, mesh, lathe, hoop
from cast import CAST, CREAM, RUST, PANTS, beer
from rig import SIDES, RX
from performance import rot, typing, answer, TAU


def limb(a, name, c, r, cuff=None):
    # Both leg segments are now a single garment mesh.
    pass


def keystroke(a, i, j, t, frame, length, radius, base):
    """Solve the fingertip against the 0.759 m key plane after posing the wrist."""
    p = a.motion[frame - 1]
    palm = p["Spine"] @ p["Hand" + SIDES[i]] @ rot(1.77, 0.068 * i, -i * 0.114)
    point = palm @ base
    axes = palm.to_3x3() @ rot(0, base.x * 3.6, 0).to_3x3()
    strength = min(1.0, typing(a, i, t)[j] * 1.28)
    h = 0.7595 + (0.017 + 0.002 * j) * (1 - strength)
    lengths = (length * 0.446, length * 0.321, 0.93 * length * 0.233 + radius * 0.725)
    low, high = -0.14, 0.625
    for iteration in range(13):
        angle = 0.5 * (low + high)
        z = point.z
        for L, k in zip(lengths, (0.59, 1.59, 2.27)):
            z += L * (axes[2][2] * cos(k * angle) - axes[2][1] * sin(k * angle))
        if z > h:
            low = angle
        else:
            high = angle
    return -angle


def grip(a, t):
    from performance import beat

    return 0.22 + 0.67 * beat(t, 0.04, 0.24, 0.68, 0.95) + 0.088 * sin(15 * t + a.index)


def hands(a, i, s, skin):
    if i in a.grip:
        # Counter-rotate the fingers around the handle, without tilting
        # the glass. Knuckles tighten progressively on the lift.
        wrist = a.mount["Hand" + SIDES[i]]
        beer(wrist)
        palm = obj("Grip roll", ZERO, wrist)
        ball(palm, (i * 0.024, 0.009, 0.002), (0.055, 0.059, 0.103), skin, "Palm")
        ball(palm, (i * 0.026, -0.005, 0.025), (0.043, 0.043, 0.049), skin, "Thenar")
        for j in range(5):
            z = 0.035 - 0.022 * j
            if j < 4:
                path = [
                    (0.027, 0.005, 0.015),
                    (0.021, -0.014, 0.013),
                    (0.008, -0.023, 0.012),
                    (-0.009, -0.021, 0.0115),
                    (-0.02, -0.011, 0.011),
                    (-0.021, 0.002, 0.01),
                    (-0.016, 0.012, 0.006),
                ]
                pts = [
                    (x * i, y, z + 0.002 * sin(0.8 * k + j), r * (1 - 0.045 * j))
                    for k, (x, y, r) in enumerate(path)
                ]
            else:
                pts = [
                    (0.029 * i, 0.013, 0.015, 0.019),
                    (0.023 * i, -0.009, 0.041, 0.017),
                    (0.002 * i, -0.025, 0.052, 0.014),
                    (-0.017 * i, -0.023, 0.045, 0.011),
                    (-0.024 * i, -0.018, 0.041, 0.005),
                ]
            digit = obj("Grip joint", ZERO, palm)
            strip(digit, skin, pts, name="Thumb" if j == 4 else "Grip", n=10, steps=4)
            for frame in range(1, s.frame_end + 1, 2):
                t = (frame - 1) / (s.frame_end - 1)
                drive = grip(a, t - 0.013 * j)
                key(
                    digit,
                    t,
                    "rotation_euler",
                    (
                        0.036 * sin(10 * t + j),
                        i * (0.055 if j == 4 else 0.023) * (1 - drive),
                        i * (0.21 if j == 4 else -0.119) * (1 - drive),
                    ),
                )
                key(
                    digit,
                    t,
                    "location",
                    (
                        0,
                        -(0.0039 if j == 4 else 0.0026) * (1 - drive),
                        0.0035 * (1 - drive) * (1.5 - j),
                    ),
                )
                if j == 0:
                    key(
                        palm,
                        t,
                        "rotation_euler",
                        (0, 0, 0.16 * i * (1 - drive) + 0.036 * sin(11 * t + a.index)),
                    )
        return
    wrist = a.mount["Hand" + SIDES[i]]
    palm = obj("Palm roll", ZERO, wrist)
    ball(palm, (0, 0, 0.016), (0.083, 0.052, 0.092), skin, "Palm")
    ball(palm, (-i * 0.026, 0.009, 0.024), (0.037, 0.032, 0.062), skin, "Thenar")
    desk = s.name == "19"
    greeting = desk and a.who in ("Bob", "Pony")
    down = s.name in ("30b", "28d") or a.who == "Host"
    free = s.name == "28d" and a.index in (0, 2, 4)
    # Local +Z points down the fingers, local +Y curls into the palm.
    for frame in range(1, s.frame_end + 1, 2):
        t = (frame - 1) / (s.frame_end - 1)
        wave = answer(a, t) if greeting and i == 1 else 0
        if free:
            angle = (-0.21, -i * 1.42, 0)
        elif down:
            angle = (
                (
                    2.85 + 0.23 * i * cos(12 * pi * t - 0.7)
                    if s.name == "30b"
                    else 2.56 + 0.16 * sin(7 * t + a.index)
                ),
                -0.31 * i + 0.11 * sin(11 * t + a.index),
                -i * 0.75,
            )
        else:
            angle = (
                1.77 - 0.81 * wave,
                0.068 * i + 0.29 * wave * sin(26 * t - 0.35),
                -i * 0.114 + 0.21 * wave,
            )
        key(palm, t, "rotation_euler", angle)
    strip(
        palm,
        skin,
        [
            (-i * 0.022, 0.012, 0.008, 0.014),
            (-i * 0.04, 0.018, 0.029, 0.013),
            (-i * 0.051, 0.033, 0.052, 0.011),
            (-i * 0.047, 0.037, 0.069, 0.007),
        ],
        name="Thumb",
    )
    for j in range(4):
        x = (j - 1.5) * 0.0185 * i
        p = obj("Knuckle", (x, 0, 0.049 - 0.003 * abs(j - 1.4)), palm)
        r = 0.0105 - 0.00055 * j
        length = [0.066, 0.074, 0.067, 0.053][j]
        phalanges = []
        for q, ratio in enumerate((0.446, 0.321, 0.233)):
            L = length * ratio
            phalanges.append(p)
            ball(p, (0, 0, 0.43 * L), (r * 2, r * 1.92, L + 1.45 * r), skin, "Digit")
            r *= 0.904
            if q < 2:
                p = obj("Finger joint", (0, 0, L), p)
        for f in range(1, s.frame_end + 1, 1 if desk else 3):
            t = (f - 1) / (s.frame_end - 1)
            if desk and not greeting:
                curl = keystroke(a, i, j, t, f, length, r / 0.904, phalanges[0].location)
            elif greeting and i == 1:
                curl = 0.32 - 0.24 * answer(a, t - 0.016 * j) + 0.09 * cos(27 * t - j * 0.87)
            elif down:
                curl = (
                    0.25
                    + 0.074 * j
                    + 0.08 * sin((12 * pi if s.name == "30b" else 7) * t - 0.32 * j)
                )
            else:
                curl = 0.154 + 0.047 * j + 0.068 * sin(11 * t - 0.58 * j + a.index)
            for k, b in enumerate(phalanges):
                key(
                    b,
                    t,
                    "rotation_euler",
                    (-curl * [0.59, 1, 0.68][k], x * 3.6 if not k else 0, 0),
                )


def cache(o, frames, positions):
    """Absolute shape keys keep cloth editable without a Python playback handler."""
    for k, (f, pts) in enumerate(zip(frames, positions)):
        block = o.shape_key_add(name=f"Fold {f:03}", from_mix=False)
        data = o.data.shape_keys
        data.use_relative = False
        block.interpolation = "KEY_LINEAR"
        block.data.foreach_set("co", np.ascontiguousarray(pts, dtype="f").ravel())
        data.eval_time = block.frame
        data.keyframe_insert("eval_time", frame=f)
    for curve in data.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def unit(v):
    return v / np.maximum(1.0e-8, np.linalg.norm(v, axis=-1, keepdims=True))


def sample_frames(s, step=3):
    return sorted(set(range(1, s.frame_end + 1, step)) | {s.frame_end})


def tube(a, side, s, leg=False):
    suf = SIDES[side]
    names = ["Spine", ("Knee" if leg else "Elbow") + suf, ("Foot" if leg else "Hand") + suf]
    shirt = CREAM if a.who == "Senior" else CAST[a.who][0]
    frames = sample_frames(s, 1)
    # One tube for both segments. A rounded corner keeps the crook soft.
    t = np.array(
        [
            -0.095,
            -0.07,
            -0.033,
            0,
            0.06,
            0.14,
            0.22,
            0.29,
            0.34,
            0.377,
            0.406,
            0.432,
            0.453,
            0.479,
            0.502,
            0.528,
            0.553,
            0.588,
            0.618,
            0.677,
            0.754,
            0.816,
            0.85,
            0.872,
            0.891,
            0.913,
            0.95,
            0.967,
            0.979,
            0.987,
        ]
    )
    w1 = np.clip(0.5 - t, 0, 1) * 2
    w2 = np.clip(t - 0.5, 0, 1) * 2
    w1 = np.minimum(w1, 1.0)
    weights = np.stack((w1, 1 - w1 - w2, w2), axis=1)
    # Align the armature controls' rest space with the poses used for blocking.
    inv = [a.rig.data.bones[n].matrix_local.inverted() for n in names]
    poses = [a.motion[f - 1] for f in frames]
    bones = []
    for p in poses:
        world = [p[n] if leg or k == 0 else p["Spine"] @ p[n] for k, n in enumerate(names)]
        bones.append([m @ RX @ r for m, r in zip(world, inv)])
    skin = np.einsum("rb,fbij->frij", weights, np.asarray(bones))
    if leg:
        start = np.array([p["Spine"] @ Vector((side * 0.102, 0, 0)) for p in poses])
    else:
        start = np.array([p["Socket" + suf] for p in poses])
    pivot = np.array([p[names[1]].translation for p in poses])
    end = np.array([p[names[2]].translation for p in poses])
    v0 = pivot - start
    v1 = end - pivot
    flex = (1 - (unit(v0) * unit(v1)).sum(axis=1))[:, None, None]
    amt = np.maximum(0, (t - 0.5) * 2)
    mask = abs(t - 0.5) < 0.132
    amt[mask] = (t[mask] - 0.368) ** 2 / 0.528
    centers = (
        start[:, None, :]
        + v0[:, None, :] * 2 * t[None, :, None]
        + (v1 - v0)[:, None, :] * amt[None, :, None]
    )
    tangents = unit(np.gradient(centers, axis=1))
    # Transport cross sections along the arm. Keep their phase stable through twists.
    init = np.tile([side, 0.0, 0.0], (len(frames), 1))
    axes = []
    for normal in tangents.transpose(1, 0, 2):
        init = unit(init - (init * normal).sum(axis=1, keepdims=True) * normal)
        axes.append(init)
    xaxis = np.stack(axes, axis=1)
    yaxis = np.cross(tangents, xaxis)
    n = 18
    u = (2 * pi * np.arange(n) / n)[None, None, :]
    z = t[None, :, None]
    radial = (
        xaxis[:, :, None, :] * np.cos(u)[..., None] + yaxis[:, :, None, :] * np.sin(u)[..., None]
    )
    inner = (radial * (unit(v1) - unit(v0))[:, None, None, :]).sum(axis=-1)
    fold = np.exp(-(((z - 0.5) / 0.135) ** 2))
    wrist = np.exp(-(((z - 0.88) / 0.065) ** 2))
    rise = unit(v0)[:, 2, None, None]
    velocity = np.gradient(pivot[:, 2])[:, None, None]
    # Compress the inner elbow and open the outside folds. The secondary wrinkle
    # crests lag the driving joint by one sample, like the loose fabric at the cuff.
    drive = rise * 0.57 + np.clip(velocity, -0.08, 0.08) * 4
    lag = np.concatenate([drive[:1], drive[:-1]])
    crease = np.sin(69 * z + 2.13 * np.cos(u) + lag * 2.2)
    grain = np.cos(3 * u + z * 3.2 + drive * 0.54) + 0.55 * np.sin(5 * u - lag - 6 * z)
    base = np.interp(
        t,
        [-0.095, -0.07, -0.033, 0, 0.17, 0.38, 0.49, 0.68, 0.83, 0.95, 0.967, 0.987],
        [0.16, 0.57, 0.9, 1, 1, 0.91, 0.78, 0.81, 0.76, 0.749, 0.66, 0.61],
    )
    r = 0.096 if leg else (0.084 if a.who in ("Lead", "Host", "Senior") else 0.08)
    radius = (
        r
        * base[None, :, None]
        * (
            1
            + 0.037 * grain
            + 0.041 * crease * wrist
            + (0.033 + 0.08 * flex) * fold * crease
            - 0.135 * inner * fold * flex
        )
    )
    radius *= 1 + 0.041 * np.cos(z * 124 + np.sin(u) * 1.92 + drive) * wrist
    pts = centers[:, :, None, :] + radius[..., None] * radial
    if not leg:
        # Blend the rounded shoulder into the jacket yoke.
        pts[..., 0] -= side * 0.033 * np.maximum(0, 1 - (t[None, :, None] + 0.095) / 0.245) ** 2
        body = np.array([p["Spine"] for p in poses])
        pts = np.einsum("fij,frnj->frni", body[:, :3, :3], pts) + body[:, None, None, :3, 3]
    free = np.clip(np.sin(pi * np.clip(t, 0, 1)) ** 0.68, 0, 1)
    pts = dynamics.drape(a, pts, free, s.name == "30b")
    pinned = np.broadcast_to(np.where((t < 0.04) | (t > 0.95), 1.0, 0.0)[:, None], pts.shape[1:3])
    pts = contact.cloth(a, pts, fixed=pinned)
    # Back-solve rest coordinates per ring, so the resulting mesh remains
    # driven by the regular editable hand, elbow and spine controls.
    bind = np.linalg.inv(skin)
    local = np.einsum("frij,frnj->frni", bind[:, :, :3, :3], pts) + bind[:, :, None, :3, 3]
    if not leg:
        # The 18 vertices at the armhole are exactly the same coordinates
        # as the coat perimeter. Place intermediate rings over the deltoid.
        collar = a.armholes[side]
        world = np.einsum("fij,fnj->fni", body[:, :3, :3], collar) + body[:, None, :3, 3]
        outer = pts[:, 5]
        ids = np.arange(18)
        match = min(
            [np.roll(ids[::sign], k) for k in range(18) for sign in (1, -1)],
            key=lambda m: np.mean((world[:, m] - outer) ** 2),
        )
        edge = world[:, match]
        radial = unit(edge - edge.mean(1, keepdims=True) + outer - outer.mean(1, keepdims=True))
        cap = unit(body[:, :3, 0] * side + body[:, :3, 2] * 0.66)
        for j in range(5):
            u = j / 5
            pts[:, j] = (
                edge * (1 - u) + outer * u + sin(pi * u) * (0.015 * radial + 0.016 * cap[:, None])
            )
        local = np.einsum("frij,frnj->frni", bind[:, :, :3, :3], pts) + bind[:, :, None, :3, 3]
    o = surface(a.rig, "Trouser" if leg else "Wool", local[0], PANTS if leg else shirt, caps=leg)
    if not leg:
        o["seam_indices"] = [int(v) for v in a.edge_ids[side][match]]
    every = 1
    samples = sample_frames(s, every)
    cache(o, samples, local[np.array(samples) - 1])
    for k, name in enumerate(names):
        group = o.vertex_groups.new(name=name)
        for j, w in enumerate(weights[:, k]):
            if w > 0:
                group.add(list(range(j * n, (j + 1) * n)), float(w), "REPLACE")
    mod = o.modifiers.new("Sleeve fit" if not leg else "Stride", "ARMATURE")
    mod.object = a.rig
    if not leg:
        # The narrow shirt beneath the suit extends to the wrist.
        from craft import disc

        q = a.mount["Cuff" + suf]
        length = a.lengths["Cuff" + suf]
        tone = CREAM if a.who == "Lead" else shirt
        disc(
            q,
            "Shirt cuff",
            tone,
            [
                (length * 0.904, 0.048),
                (length * 0.929, 0.054),
                (length * 0.992, 0.053),
                (length, 0.046),
            ],
        )
        hoop(q, (0, 0, length * 0.949), 0.053, 0.002, 0xB5A78C if tone == CREAM else tone)
        ball(q, (0.052, 0, length * 0.965), (0.009, 0.017, 0.017), 0xD8B274, "Stud")


def tailored(a, p, s):
    # Replace flat jacket cutouts with shaped revers, piping, a silk knot
    # and an inset pocket welt. Keep the folded pocket square.
    lead = a.who == "Lead"
    for o in list(p.children):
        if o.name.startswith("Fold"):
            if (
                min(v.co.x for v in o.data.vertices) > 0.08
                and max(v.co.z for v in o.data.vertices) < 0.38
            ):
                continue
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.name.startswith("Oval") and abs(o.location.z - 0.41) < 0.001:
            bpy.data.objects.remove(o, do_unlink=True)

    def panel(name, c, rows, depth):
        coords = []
        faces = []
        for j, (x, y, z, u, v, w) in enumerate(rows):
            for k in range(9):
                f = k / 8
                coords.append(
                    (x + (u - x) * f, y + (v - y) * f - depth * sin(pi * f), z + (w - z) * f)
                )
                if j and k:
                    i = len(coords) - 1
                    faces.append((i - 10, i - 1, i, i - 9))
        return mesh(p, name, coords, faces, c)

    winter = s.name == "30b"
    jacket = 0x37476B if lead else 0x82717A
    thread = 0x617396 if lead else 0xB5A090
    silk = 0x932C42 if lead else 0x165856
    panel(
        "Shirt collar",
        0xF7EEE3,
        [
            (-0.077, -0.112, 0.47, 0.077, -0.112, 0.47),
            (-0.074, -0.139, 0.413, 0.074, -0.139, 0.413),
            (-0.046, -0.152, 0.304, 0.046, -0.152, 0.304),
            (-0.002, -0.154, 0.206, 0.002, -0.154, 0.206),
        ],
        0.004,
    )
    for side in (-1, 1):
        i = side
        rev = [
            (0.083 * i, -0.085, 0.465, 0.124 * i, -0.082, 0.451),
            (0.066 * i, -0.15, 0.417, 0.16 * i, -0.117, 0.401),
            (0.061 * i, -0.159, 0.389, 0.118 * i, -0.143, 0.38),
            (0.054 * i, -0.161, 0.373, 0.146 * i, -0.133, 0.363),
            (0.025 * i, -0.164, 0.281, 0.086 * i, -0.155, 0.284),
            (0.001 * i, -0.169, 0.176, 0.004 * i, -0.167, 0.181),
        ]
        panel("Lapel", jacket, rev, 0.009)
        strip(p, thread, [(q[0], q[1] - 0.002, q[2]) for q in rev[1:]], 0.00165, "Seam")
        strip(p, thread, [(q[3], q[4] - 0.001, q[5]) for q in rev[3:]], 0.0014, "Seam")
        if not winter:
            panel(
                "Shirt collar",
                CREAM,
                [
                    (0.038 * i, -0.089, 0.502, 0.087 * i, -0.078, 0.489),
                    (0.027 * i, -0.161, 0.447, 0.098 * i, -0.149, 0.438),
                    (0.029 * i, -0.176, 0.428, 0.079 * i, -0.165, 0.407),
                    (0.046 * i, -0.174, 0.363, 0.047 * i, -0.175, 0.363),
                ],
                0.006,
            )
    panel(
        "Lapel",
        jacket,
        [(0.081, -0.157, 0.326, 0.153, -0.136, 0.328), (0.082, -0.16, 0.31, 0.152, -0.135, 0.313)],
        0.004,
    )
    strip(
        p,
        thread,
        [(0.081, -0.158, 0.327), (0.116, -0.15, 0.327), (0.154, -0.136, 0.328)],
        0.0016,
        "Seam",
    )
    lathe(
        p,
        "Silk",
        silk,
        [
            (0.382, 0.013, 0.011, -0.165),
            (0.397, 0.018, 0.017, -0.165),
            (0.436, 0.03, 0.024, -0.164),
            (0.45, 0.029, 0.016, -0.15),
        ],
    )
    panel(
        "Silk",
        silk,
        [
            (-0.013, -0.164, 0.391, 0.013, -0.164, 0.391),
            (-0.019, -0.164, 0.351, 0.019, -0.164, 0.351),
            (-0.03, -0.165, 0.259, 0.03, -0.165, 0.259),
            (-0.002, -0.166, 0.223, 0.002, -0.166, 0.223),
        ],
        0.009,
    )
    for j in range(5):
        z = 0.265 + 0.024 * j
        w = 0.028 - 0.0028 * j
        for dz, r in [(0, 0.0016), (0.005, 0.0008)]:
            strip(
                p,
                0xE1945D if lead else 0x93CAC2,
                [(-w, -0.165, z - 0.008 + dz), (0, -0.175, z + dz), (w, -0.165, z + 0.008 + dz)],
                r,
                "Seam",
            )


def coat(a, s):
    p = a.mount["Spine"]
    torso = next(o for o in p.children if o.name.startswith("Tailoring"))
    # Keep the neckline and front lapels fitted. Let the hem catch up after the torso.
    if a.who in ("Junior", "Lead", "Senior") and s.name != "30b":
        # Stand collar and lapel piping hug the neck as the head turns.
        lathe(
            p,
            "Shirt collar",
            CREAM,
            [
                (0.463, 0.107, 0.096, -0.006),
                (0.483, 0.093, 0.09, -0.006),
                (0.506, 0.081, 0.079, -0.003),
                (0.505, 0.071, 0.071, -0.002),
            ],
        )
        hoop(p, (0, -0.004, 0.507), 0.088, 0.0019, 0xD2B599).scale.y = 0.97
    if a.who in ("Lead", "Senior"):
        tailored(a, p, s)
    if a.who == "Lead":
        # Welt pockets and gold buttonholes sculpted into the double lapel.
        for z in (0.072, 0.146):
            strip(
                p,
                0x1D2136,
                [(-0.04, -0.137, z), (-0.018, -0.143, z), (0.003, -0.143, z)],
                0.0028,
                "Seam",
            )
        for i in (-1, 1):
            strip(
                p,
                0x414D70,
                [
                    (i * 0.103, -0.096, 0.457, 0.001),
                    (i * 0.154, -0.076, 0.442, 0.003),
                    (i * 0.188, -0.061, 0.416, 0.003),
                    (i * 0.203, -0.047, 0.39, 0.001),
                ],
                name="Seam",
            )
        for j in range(2):
            strip(
                p,
                0xB8935B,
                [
                    (0.093, -0.157, 0.319 + j * 0.004),
                    (0.12, -0.149, 0.319 + j * 0.004),
                    (0.145, -0.138, 0.319 + j * 0.004),
                ],
                0.001,
                "Stud",
            )
    base = np.array([v.co[:] for v in torso.data.vertices])
    x, y, z = base.T
    shoulder = np.exp(-(((z - 0.415) / 0.051) ** 2)) * (abs(x) / 0.22) ** 1.68
    x *= 1 + 0.017 * shoulder
    z += 0.002 * shoulder
    frames = sample_frames(s, 1)
    shapes = []
    for f in frames:
        t = (f - 1) / (s.frame_end - 1)
        q = a.motion[f - 1]["Spine"]
        prev = a.motion[max(f - 6, 0)]["Spine"]
        lean = q.to_euler().x
        turnlag = q.to_euler().z - prev.to_euler().z
        hem = np.clip((0.23 - z) / 0.3, 0, 1) ** 2
        folds = (
            0.043
            * np.cos(47 * z + 18 * x + lean * 5 + turnlag)
            * np.exp(-(((z - 0.114) / 0.12) ** 2))
        )
        breath = 0.011 * sin(TAU * t * 1.32 + 0.97 * a.index)
        pull = np.clip((z - 0.16) / 0.23, 0, 1) * np.clip((0.48 - z) / 0.09, 0, 1)
        raised = np.where(
            x > 0, a.motion[f - 1]["Socket.L"].z - 0.412, a.motion[f - 1]["Socket.R"].z - 0.412
        )
        shapes.append(
            np.stack(
                (
                    x * (1 + folds + breath) + y * hem * turnlag,
                    y * (1 + folds + breath) - x * hem * turnlag + 0.044 * hem * lean,
                    z + pull * raised * 0.58 + hem * 0.009 * np.sin(32 * x + 14 * t),
                ),
                axis=1,
            )
        )
    base = np.array(shapes).reshape(len(frames), -1, 28, 3)
    free = np.clip((0.395 - base[0, :, 0, 2]) / 0.42, 0, 1)
    cloth = dynamics.drape(a, base, free, s.name == "30b", True)
    samples = sample_frames(s, 1)
    cloth = contact.cloth(a, cloth, local=True)
    a.armholes = {}
    a.edge_ids = {}
    faces = [list(f.vertices) for f in torso.data.polygons]
    drop = set()
    for side, center in [(1, 0), (-1, 14)]:

        def index(j, k):
            return j * 28 + (center + k) % 28

        boundary = (
            [index(4, k) for k in range(-3, 3)]
            + [index(j, 3) for j in range(4, 7)]
            + [index(7, k) for k in range(3, -3, -1)]
            + [index(j, -3) for j in range(7, 4, -1)]
        )
        a.edge_ids[side] = np.asarray(boundary)
        a.armholes[side] = cloth.reshape(len(frames), -1, 3)[:, boundary]
        drop.update(index(j, k) for j in range(4, 7) for k in range(-3, 3))
    torso.data.clear_geometry()
    torso.data.from_pydata(
        base[0].reshape(-1, 3), [], [f for j, f in enumerate(faces) if j not in drop]
    )
    torso.data.polygons.foreach_set("use_smooth", [True] * len(torso.data.polygons))
    torso.data.update()
    cache(torso, samples, cloth[np.array(samples) - 1])


def scarf(a):
    p = a.mount["Spine"]
    lathe(
        p,
        "Cashmere",
        RUST,
        [
            (0.426, 0.17, 0.152),
            (0.449, 0.199, 0.171),
            (0.503, 0.191, 0.178),
            (0.561, 0.187, 0.175),
            (0.603, 0.127, 0.113),
        ],
    )
    for j in range(4):
        roll = hoop(
            p,
            (0, 0.005, 0.442 + 0.031 * j),
            0.184,
            0.022,
            [0x8B2334, 0xC42630, 0xAE2228, 0xDB362E][j],
            "Cashmere",
        )
        roll.scale.y = 0.949
        roll.rotation_euler = (0.061 * cos(j), -0.086 + 0.044 * j, 0.05)
        for v in roll.data.vertices:
            x, y, z = v.co
            v.co.z += 0.01 * sin(21 * x + 3 * y + j * 0.912) + 0.005 * cos(23 * y + 8 * x)
            v.co.x *= 1 + 0.033 * sin(19 * y + 2 * j)
        roll.data.update()
    ball(p, (0.088, 0.148, 0.517), (0.155, 0.146, 0.142), RUST, "Knot")
    s = bpy.context.scene
    frames = sample_frames(s, 2)
    cloth = dynamics.silk(a)
    fixed = np.zeros(cloth.shape[1:4])
    fixed[:, 0] = 1
    cloth = contact.cloth(a, cloth, local=True, fixed=fixed)
    for layer in range(2):
        shapes = cloth[np.array(frames) - 1, layer]
        for k in range(7):
            # Narrow warp threads extend from the free edge.
            row = shapes[:, -1, k]
            tangent = unit(row - shapes[:, -2, k])
            tip = row + tangent * (0.033 + 0.005 * cos(k * 5))
            ribbon = np.stack([row, tip], axis=1)[:, :, None, :] + np.array(
                [[[-0.003, 0, 0], [0.003, 0, 0]], [[-0.001, 0, 0], [0.001, 0, 0]]]
            )
            tassel = mesh(p, "Cashmere", ribbon[0].reshape(4, 3), [(0, 1, 3, 2)], RUST)
            cache(tassel, frames, ribbon)
        for start, end, color in [
            (0, 18, RUST),
            (18, 19, 0xF3AF4A),
            (19, 21, 0xA42231),
            (21, 22, 0xFFBF62),
            (22, 23, RUST),
        ]:
            rows = [q[start : end + 1] for q in shapes]
            faces = [(j, j + 1, j + 8, j + 7) for j in range(7 * (end - start)) if j % 7 != 6]
            o = mesh(p, "Cashmere", rows[0].reshape(-1, 3), faces, color)
            cache(o, frames, rows)


def fit(s, actors):
    for a in actors:
        coat(a, s)
        # Remove the old ball-joint proxies at the elbows.
        for side, suffix in SIDES.items():
            for o in list(a.mount["Elbow" + suffix].children):
                if o.type == "MESH":
                    bpy.data.objects.remove(o, do_unlink=True)
            tube(a, side, s)
            tube(a, side, s, leg=True)

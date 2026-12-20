"""Character-specific proportion controls, in armature space and garment coordinates."""

import numpy as np
from mathutils import Vector
from frame import sigmoid, gauss, hide, surf
from forms import material, mesh, grid

# Order: pelvis half-width, waist, chest, upper arm, trouser scale, stance.
PROFILES = {
    "Lead": (0.84, 0.89, 0.94, 0.83, 0.86, 0.097),
    "Junior": (0.86, 0.89, 0.93, 0.83, 0.85, 0.098),
    "Senior": (0.91, 1.055, 1.01, 0.94, 1.0, 0.119),
    "Pony": (0.94, 0.93, 0.94, 0.87, 0.84, 0.091),
    "Bob": (0.96, 0.94, 0.95, 0.895, 0.86, 0.094),
    "Host": (0.98, 0.997, 1.045, 1.05, 0.99, 0.117),
}


def position(s, rigs):
    """Narrow the stance on the standing shot. Move the bone anchors, including
    the ankle and its shoe, before the original stretch constraints solve."""
    if s.name != "28d":
        return
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for r in rigs:
            who = r.name[4:]
            stance = PROFILES[who][-1]
            bones = r.pose.bones

            def aim(b, q):
                m = b.matrix.copy()
                m.translation = Vector(q)
                b.location = r.convert_space(
                    pose_bone=b, matrix=m, from_space="POSE", to_space="LOCAL"
                ).translation
                b.keyframe_insert("location", frame=f)

            spine = bones["Spine"].matrix
            for side, sig in [(".R", -1), (".L", 1)]:
                hip, knee, foot = [bones[n + side] for n in ("Thigh", "Knee", "Foot")]
                h = spine.inverted() @ hip.head
                h.x = sig * stance * 0.76
                high = spine @ h
                base = foot.head.copy()
                base.x = sig * stance
                # Keep the lead's weight on the left leg, with a slightly
                # forward right foot. Leave both sole heights untouched.
                if who in ("Lead", "Junior", "Pony"):
                    base.y += sig * 0.026
                mid = knee.head.copy()
                mid.x = 0.49 * high.x + 0.51 * base.x + sig * 0.0015
                mid.y = (
                    0.48 * high.y + 0.52 * base.y + 0.47 * (mid.y - 0.5 * (hip.head.y + foot.head.y))
                )
                aim(hip, high)
                aim(knee, mid)
                aim(foot, base)
                # Allow a gap under the jacket sleeve instead of tucking
                # the elbow through the near ribcage in the group pose.
                elbow = bones["Elbow" + side]
                q = spine.inverted() @ elbow.head
                if "Digit.5.1" + side in bones:
                    q.x += sig * (0.019 if who in ("Lead", "Junior", "Bob") else 0.011)
                elif q.y > 0:
                    q.x += sig * (0.095 if who == "Lead" else 0.048)
                    q.y -= 0.056
                    q.z -= 0.032
                else:
                    q.x += sig * 0.013
                aim(elbow, spine @ q)
    s.frame_set(1)


def trunk(s, who, body, root):
    pelvis, waist, chest, *_ = PROFILES[who]
    factors = [pelvis, pelvis * 0.998, (pelvis + waist) * 0.5, waist, chest, chest, chest, 1, 1, 1]
    if s.name != "28d" or who in ("Bob", "Pony", "Host"):
        factors[:3] = [1, 1, 0.99]
    body[..., 0] *= np.array(factors)[None, :, None]
    # A slight shoulder slope follows the collar instead of a flat shelf.
    span = np.minimum(1, np.abs(body[..., 0]) / 0.18)
    body[:, :, :, 2] -= (
        0.023 * span**1.5 * np.array([0, 0, 0, 0, 0.14, 0.68, 1, 1, 0, 0])[None, :, None]
    )
    if s.name == "28d":
        for o in root.children:
            if o.name.startswith("Seat"):
                o.scale.x *= 0.87 if who not in ("Host", "Senior") else 0.96
                o.scale.y *= 0.89
        if who in ("Lead", "Junior", "Senior"):
            body[:, :3, :, 1] *= 0.89
            body[:, :2, :, 2] += 0.009
            body[:, 0, :, 2] += 0.008 * gauss(np.arange(28) - 21, 1.3)
    if who == "Senior":
        body[:, 2:5, :, 1] *= 1.09


def sleeve_scale(who, u):
    return PROFILES[who][3] * (0.95 + 0.055 * sigmoid((u - 7) / 10))


def trouser_radius(who, u):
    size = PROFILES[who][4]
    # Radius of the relaxed, pressed trouser silhouette along the original
    # nonuniform sampling of thigh, patella, calf and break over the shoe.
    return size * np.interp(
        u,
        [0, 1, 2, 3, 4, 6, 9, 10, 12, 14, 16, 18, 19, 21, 23, 25, 27, 28, 29],
        [
            0.041,
            0.073,
            0.088,
            0.093,
            0.092,
            0.088,
            0.078,
            0.074,
            0.073,
            0.072,
            0.072,
            0.071,
            0.070,
            0.068,
            0.064,
            0.061,
            0.062,
            0.063,
            0.061,
        ],
    )


def trousers(who, coat, lining, radial, center, source, u, bend):
    width = trouser_radius(who, u)
    # The cut follows the thigh closely above the knee. Below it, the
    # front crease hangs straight with one soft break at the ankle.
    crease = gauss(radial[..., 0], 0.21) * np.abs(radial[..., 1]) ** 3
    sharp = 0.0034 * crease * sigmoid((u - 4) / 4)
    offset = radial[..., 0]
    fold = 0.0045 * np.sin((u - 25) * 2.1 + offset * 2.5) * gauss(u - 26.6, 2.2)
    fold += 0.0032 * np.sin(u * 1.13 + offset * 3.2) * gauss(u - 15.3, 3.6) * (0.57 + 0.39 * bend)
    fold += 0.002 * gauss(u - 22, 2) * radial[..., 1]
    drift = ((coat - center[:, :, None]) * radial).sum(-1)
    residual = drift - drift.mean(2, keepdims=True)
    d = width + sharp + fold + 0.19 * residual
    # Let the inner seams meet under the fly and progressively separate
    # above the knees. Keep outside leg lines from flaring at the hip.
    mid = np.sign(center[:, :1, :1])
    inner = np.clip(-mid * radial[..., 0], 0, 1)
    d += inner * 0.019 * gauss(u - 3, 3.4)
    q = center[:, :, None] + radial * d[..., None]
    p = center[:, :, None] + radial * (d - 0.0048)[..., None]
    a = sigmoid((u - 0.35) / 1.8)[..., None]
    coat[:] = source * (1 - a) + a * q
    lining[:] = lining * (1 - a) + a * p


def collar(who, root, q, ivory, coat):
    if who not in ("Lead", "Junior", "Senior"):
        return
    # Raised stand, open only between the two collar points.
    a = np.linspace(0.19, 2 * np.pi - 0.19, 48)
    c, ss = np.cos(a)[None], np.sin(a)[None]
    t = np.array([0, 0.08, 0.45, 0.94, 1])[:, None]
    h = 0.466 + 0.049 * t - 0.017 * c + 0.009 * np.abs(ss)
    w = 0.085 - 0.019 * t + 0.002 * np.sin(np.pi * t)
    base = np.stack((w * ss, -(w + 0.003) * c - 0.002, h), -1)
    drift = q[:, 9].mean(1)
    drift[:, 2] -= drift[0, 2]
    drift[:, 1] -= 0.009
    shape = drift[:, None, None, :] + base[None]
    surf("Shirt stand " + who, root, shape, ivory, loop=False, thick=0.003)
    a = np.linspace(0.65, 2 * np.pi - 0.65, 48)
    c, ss = np.cos(a)[None], np.sin(a)[None]
    w = 0.103 - 0.024 * t
    h = 0.444 + 0.05 * t - 0.03 * c + 0.007 * np.abs(ss)
    lapel = np.stack([w * ss, -(w + 0.005) * c, h], -1)
    surf(
        "Back collar " + who, root, drift[:, None, None, :] + lapel[None], coat, loop=False, thick=0.005
    )


def shoes(s, who):
    if s.name not in ("28d", "30b") or (who in ("Pony", "Bob") and not s.get("sewn")):
        return
    leather = material(
        "Polished leather " + who,
        (0.081, 0.033, 0.017) if who != "Host" else (0.022, 0.019, 0.021),
        0.31,
    )
    welt = material("Leather welt", (0.037, 0.018, 0.012), 0.5)
    sole = material("Stacked sole", (0.018, 0.012, 0.011), 0.63)
    for digit, side in [(-1, ".R"), (1, ".L")]:
        parent = s.objects[who + ".Foot" + side]
        for child in parent.children_recursive:
            if child.type == "MESH":
                hide(child)
        # Last, sliced along the long axis. A flattened toe and a small heel
        # replace the disconnected lens-shaped underside of the old shoe.
        y = np.array([79, 74, 68, 49, 22, 0, -30, -53, -78, -101, -129, -157, -179, -192, -200, -202])
        width = np.array([4, 22, 35, 44, 48, 49, 48, 46, 50, 54, 55, 51, 43, 33, 17, 4])
        high = np.array([-21, 7, 17, 24, 32, 41, 38, 26, 8, -7, -19, -24, -28, -32, -38, -40])
        if who in ("Pony", "Bob"):
            width = width * (0.81 if who == "Bob" else 0.925)
            y = y * 0.885
            high = high - 0.19 * (high + 31)
        yaw = -digit * 0.09
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False)[None, :]

        def part(tag, w, low, top, swatch):
            x = w[:, None] * np.sin(a) + digit * 1.5
            z = (top[:, None] + low[:, None]) * 0.5 + 0.5 * (top - low)[:, None] * np.sign(
                np.cos(a)
            ) * np.abs(np.cos(a)) ** 0.65
            if s.get("human_capture") and s.name == "28d":
                # Flatten the supporting edge of the dress shoe.
                if tag != "Oxford upper":
                    sn, cs = np.sin(a), np.cos(a)
                    x = w[:, None] * np.sign(sn) * np.abs(sn) ** 0.44 + digit * 1.5
                    z = (
                        0.5 * (top + low)[:, None]
                        + 0.5 * (top - low)[:, None] * np.sign(cs) * np.abs(cs) ** 0.34
                    )
                else:
                    x *= 1.035
                    z -= 2
            yy = y[:, None] + 0 * x
            p = np.stack([x + yy * yaw, yy - x * yaw, z], -1) * 0.001
            faces = grid(len(y), 24, True, True)
            faces.extend([tuple(range(24)), tuple(range(p.size // 3 - 1, p.size // 3 - 25, -1))])
            mesh(tag, parent, p.reshape(-1, 3), faces, swatch, 1)

        roll = 7 * gauss(y + 202, 33)
        part("Oxford upper", width, roll - 73, high, leather)
        part("Piped welt", width + 2, roll - 75, roll - 64, welt)
        part("Outsole", width + 1, roll - 89 + 7 * gauss(y + 21, 30), roll - 72, sole)


def end_sleeve(coat, lining, radial, x, axis, who):
    """Concentric, planar cuff rings in the wrist plane. Project both
    layers to the same basis so the rim cannot shear across the shirt."""
    from palms import unit

    n = radial[:, -1].copy()
    n = unit(n - axis[:, None] * (n * axis[:, None]).sum(-1, keepdims=True))
    e = n[:, 0]
    v = unit(np.cross(e, axis))
    v *= np.sign((v * n[:, 4]).sum(-1))[:, None]
    theta = np.arange(18)[None, :, None] * np.pi / 9
    rings = e[:, None] * np.cos(theta) + v[:, None] * np.sin(theta)
    k = 0.94 if who == "Pony" else 1
    origin = x[:, -1, None]
    for j, u in enumerate([0.21, 0.45, 0.72, 0.95, 1, 1]):
        i = j - 6
        center = origin - axis[:, None] * [0.072, 0.054, 0.036, 0.022, 0.011, 0][j]
        radius = [0.046, 0.044, 0.041, 0.04, 0.04, 0.04][j] * k
        radial[:, i] = unit((1 - u) * radial[:, i] + u * rings)
        for layer, r in [(coat, radius), (lining, radius - 0.004)]:
            layer[:, i] = (1 - u) * layer[:, i] + u * (center + r * rings)


def elbow_curve(x, radial, a, b, end):
    """Center each station on the posed bones and round the elbow path.
    A tangent frame keeps the cuff and the upper arm from twisting into a tube."""
    from palms import unit

    t = np.array(
        [
            0.0,
            0.07,
            0.13,
            0.19,
            0.25,
            0.31,
            0.37,
            0.43,
            0.49,
            0.58,
            0.68,
            0.77,
            0.85,
            0.915,
            0.97,
            1.03,
            1.095,
            1.17,
            1.25,
            1.34,
            1.43,
            1.51,
            1.58,
            1.65,
            1.72,
            1.795,
            1.86,
            1.915,
            1.96,
            2.0,
        ]
    )[None, :, None]
    first = b - a
    second = end - b
    r = 0.422
    k = np.clip((t - 1 + r) / (2 * r), 0, 1)
    center = (
        a[:, None]
        + t * first[:, None]
        + (r * k**2 + np.maximum(0, t - 1 - r)) * (second - first)[:, None]
    )
    tangent = unit(first[:, None] * (1 - k) + second[:, None] * k)
    x[:] = x * 0.10 + center * 0.90
    # Preserve the ring indexing of the sewn sleeve head; only correct
    # the projected normal as we move away from the shoulder seam.
    # Propagate the initial seam with the shortest rotation between
    # adjacent tangents, instead of projecting every ring independently.
    v = tangent[:, 7]
    e = unit(radial[:, 7, 0] - v * np.sum(radial[:, 7, 0] * v, -1, keepdims=True))
    sign = np.sign((np.cross(v, e) * radial[:, 7, 4]).sum(-1, keepdims=True))
    phi = np.arange(18)[None, :, None] * np.pi / 9
    for j in range(8, 30):
        w = tangent[:, j]
        n = np.cross(v, w)
        e = unit(
            e + np.cross(n, e) + np.cross(n, np.cross(n, e)) / (1 + np.sum(v * w, -1, keepdims=True))
        )
        second = sign * np.cross(w, e)
        ring = e[:, None] * np.cos(phi) + second[:, None] * np.sin(phi)
        radial[:, j] = ring
        v = w

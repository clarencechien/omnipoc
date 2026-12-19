"""Three-view fitted scalp with continuous strand flow and free tapered ends."""

import numpy as np
from math import pi
from forms import mesh, grid, material, fibers, colors, pigment, spline
from stagecraft import name
from measure import MARKS, EDGE, board, outline


def smooth(t):
    u = np.clip(t, 0, 1)
    return u * u * (3 - 2 * u)


def hair(s, h, who):
    unit = 1 if who == "Lead" else 0.001
    rng = np.random.default_rng(398)
    bob = who == "Bob"
    chef = who == "Host"
    elder = who == "Senior"
    pony = who == "Pony"
    image = board(who)
    fr, sd, bk, eye, chin, face, eyes, nose, mouth, part, nape = MARKS[who]
    views = (fr, sd, bk)
    widths = [float(outline(image, q, eye, who, i)) for i, q in enumerate(views)]
    # Blend the measured proportions into the rig's local coordinate system.
    W = np.clip(185 * (0.82 + 0.18 * (widths[0] + widths[2]) / face), 191, 222)
    D = np.clip(W * widths[1] * 2 / (widths[0] + widths[2]), 198, 231)
    H = np.clip(235 + 0.30 * ((eye - fr[2]) * 330 / face - 240), 251, 296)
    if chef:
        W, D, H = 185, 200, 256
    if bob:
        W, D, H = 230, 223, 279
    if elder:
        W, D, H = 215, 228, 277
    if pony:
        W, D, H = 199, 208, 268
    tone = np.array(
        {
            "Lead": (0.041, 0.014, 0.007),
            "Junior": (0.105, 0.029, 0.01),
            "Bob": (0.044, 0.015, 0.009),
            "Pony": (0.127, 0.035, 0.011),
            "Senior": (0.263, 0.177, 0.137),
            "Host": (0.032, 0.014, 0.009),
        }[who]
    )
    m = material("Natural hair " + who, tone, 0.49)
    pigment(m)
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = 0.185
    bs.inputs["Sheen Weight"].default_value = 0.055
    for ob in h.children_recursive:
        if name(ob) in ("Loose wave", "Temple sweep", "Coiffure", "Hair"):
            ob.hide_render = True
            ob.hide_set(True)
    if pony:
        cascade(s)
    if pony and s.name == "28d":
        s.objects["Ponytail"].delta_rotation_euler.z = 0.5
    # Terminations follow the hairline in front, the ears in profile, and
    # taper towards the nape behind the ears.
    edge = np.array(EDGE[who])
    a0 = (part - fr[0]) / fr[1]

    def end(a):
        x = np.sin(a)
        front = np.cos(a)
        boundary = np.interp(fr[0] + fr[1] * x, edge[:, 0], edge[:, 1])
        z = (eye - boundary) * H / (eye - fr[2])
        if not chef:
            z = np.maximum(z, 96 - 89 * abs(x) ** 5)
        side = 14 if not bob else -192
        tz = smooth((0.62 - front) / 0.52)
        z = z * (1 - tz) + tz * side
        n = -np.clip((nape - eye) * 280 / face, 128, 170)
        z += (n - side) * smooth(-front / 0.73)
        if bob:
            z -= 59 * smooth(-front / 0.71)
        if pony:
            z += 40 * smooth(-front / 0.88)
        if elder:
            z += 25 * np.maximum(0, front)
        if not bob:
            z += np.maximum(0, front) ** 0.6 * (28 if not chef else 46)
        if bob:
            z += 28 * np.maximum(0, front)
        return z + 2 * np.sin(a * 17) + 1.2 * np.cos(a * 29)

    def locate(a, t, offset=0):
        a, t = np.broadcast_arrays(a, t)
        top = H - 33
        bottom = end(a)
        lat = np.arccos(np.clip((bottom - 33) / top, -0.998, 0.996)) * t
        u = np.sin(lat)
        z = 33 + top * np.cos(lat)
        wave = a * 15 + lat * 2.8 + 1.9 * np.sin(a * 3 + lat * 3)
        r = 1 + u * (
            0.015 * np.sin(wave) + 0.007 * np.sin(2 * wave + 0.5) + 0.011 * np.sin(5 * a - 3 * lat)
        )
        if bob:
            r += 0.173 * smooth((70 - z) / 163)
        if chef:
            r *= 0.993
        x = W * r * u * np.sin(a) + W * a0 * 0.57 * (1 - u) ** 2
        y = -D * r * u * np.cos(a) + 6 - 15 * u * np.cos(a) ** 2
        if bob:
            sides = smooth((80 - z) / 135)
            x += 51 * sides * np.sin(a)
            y += 37 * sides
        if not chef:
            z += u * (1 - t) * 22 * np.cos(2 * a + 1.4)
            y -= 7 * np.maximum(0, np.cos(a)) * u
        if chef:
            y += 19 * np.maximum(0, np.cos(a)) * u
            # The occiput protrudes behind the headband. Clear it with
            # the shell and the fibres together, tapering at the ears.
            y += 32 * smooth((-np.cos(a) - 0.44) / 0.5) * smooth((122 - z) / 87) * u
            x *= 0.947
        x += 10 * np.sin(3 * a + lat * 3) * np.sin(t * pi)
        if not bob and not chef:
            inset = smooth((t - 0.72) / 0.28) * np.maximum(0, np.cos(a))
            y += inset * 19
            x *= 1 - 0.05 * inset
        out = np.stack([x, y, z], -1)
        direction = np.stack([u * np.sin(a), -u * np.cos(a), np.cos(lat)], -1)
        return out + np.asarray(offset)[..., None] * direction

    # Use colour from all three views to modulate the albedo. Front,
    # side and rear projections overlap in head space, fixed to the mesh.
    def sample(p):
        x, y, z = np.moveaxis(p, -1, 0)
        total = np.zeros_like(p)
        mass = np.zeros_like(x)
        for i, ((cx, hw, top), axis, facing) in enumerate(
            zip(views, [x / W, -y / D, -x / W], [-y, abs(x), y])
        ):
            px = cx + hw * 0.938 * axis
            py = top + 4 + (1 - z / H) * (eye - top - 6)
            if i == 0:
                py = np.minimum(py, np.interp(px, edge[:, 0], edge[:, 1]) - 5)
            elif i == 1:
                py = np.minimum(py, eye - 14 + (cx - px) * 0.85)
            else:
                py = np.minimum(py, nape - 6)
            c = image[np.maximum(top + 4, py.astype(int)), px.astype(int)]
            v = c.mean(-1)
            good = (v < (0.58 if elder else 0.295)) & (c[..., 0] > 1.07 * c[..., 2])
            factor = np.maximum(0, facing / 190) ** 2 * good
            total += factor[..., None] * c
            mass += factor
        tint = (total + 0.3 * tone) / (mass + 0.3)[..., None]
        color = tone * 0.26 + 0.74 * np.minimum(tint, tone * 3.3)
        return np.clip(color, 0.002, 0.67)

    n, k = 96, 212
    a = np.linspace(-pi, pi, k, endpoint=False)[None, :]
    t = np.linspace(0.0004, 1, n)[:, None]
    p = locate(a, t)
    # Fold the very edge into the scalp, avoiding a cut sheet at the temple.
    p = np.concatenate([p, locate(a, 1.01, -10), locate(a, 1.015, -32), locate(a, 1.01, -61)])
    cap = mesh("Crown " + who, h, p * unit, grid(n + 3, k, reverse=True), m)
    tint = sample(p)
    tint[-4:] = tone * (0.91 if elder else 0.53)
    colors(cap.data, tint.reshape(-1, 3))
    # Each family has its own spacing, sheen and bundling. The filaments
    # follow the shell, crossing the silhouette on their final third.
    for j, light in enumerate((0.65, 1.27, 2.15)):
        count = 760 if not chef else 520
        a1 = rng.uniform(-pi, pi, (count, 1))
        v = np.linspace(0, 1, 25)[None, :]
        fall = rng.uniform(0.88, 1.033, (count, 1))
        f = rng.uniform(0.03, 0.39, (count, 1)) * (1 - v) + v * fall
        bend = np.tanh((a1 - a0) * 4) * np.maximum(0, np.cos(a1)) * 0.38
        curve = (
            a1 - (1 - v) ** 2 * bend + (0.06 + 0.075 * j) * np.sin(pi * v) * np.cos(a1 * 3 + v * 4)
        )
        curve += rng.normal(0, 0.014, (count, 1)) * np.sin(v * 6)
        lift = rng.uniform(-0.4, 3.8, (count, 1)) + rng.uniform(0, 6, (count, 1)) * v**3
        if chef:
            lift += smooth((0.74 - f) / 0.25) * rng.uniform(0, 11, (count, 1))
        path = locate(curve, f, lift)
        widths1 = rng.uniform(0.21, 0.68, (count, 1)) * (1 - v**3) + 0.018
        mat = material("Floss " + who, tone * light, 0.42)
        fibers("Hair filaments " + who, h, path * unit, widths1 * unit, mat)
    # A brush of nested arcs lays the fringe over the forehead. All hairs
    # in a lock share the root direction but separate gradually at the tips.
    if not chef:
        for group, shade in enumerate((0.59, 1.0, 1.58, 2.51)):
            N = 26
            count = 47 if group != 3 else 29
            v = np.linspace(0, 1, 25)[None, :]
            index = np.repeat(np.arange(N), count)[:, None]
            az = np.repeat(np.linspace(-1.74, 1.74, N), count)[:, None]
            root = 0.29 + np.sin(index * 4.63) * 0.164
            extent = 0.995 + 0.16 * np.cos(index * 2.6)
            if bob:
                extent = 0.949 + 0.097 * np.cos(index * 2.6)
            flow = np.tanh(3.4 * (az - a0))
            t0 = root + v * (extent - root)
            az = az + flow * 0.22
            shift = rng.normal(0, 0.057, (len(az), 1)) * (1 - v * 0.57)
            a = az - (1 - v) ** 1.35 * flow * 0.93 + 0.091 * np.sin(v * 7 + index * 4) + shift
            t0 = t0 + rng.normal(0, 0.025, (len(az), 1)) * v
            lift = (
                17 * np.sin(pi * v) ** 0.76
                + 6
                + np.sin(index * 3.7 + v * 3) * 6
                + rng.normal(0, 2, (len(az), 1))
            )
            # Feather the outline beyond the shell, do not curl back underneath it.
            path = locate(a, np.minimum(t0, 0.98), lift)
            free = np.maximum(0, t0 - 0.98) * 262
            path[:, :, 2] -= free
            path[:, :, 0] += flow * free * 0.44
            path[:, :, 1] -= free * 0.26
            rr = rng.uniform(0.39, 0.85, (len(az), 1)) * (1 - v**2.7) + 0.025
            fibers(
                "Fringe flow " + who,
                h,
                path * unit,
                rr * unit,
                material("Lustre " + who, tone * shade, 0.43),
            )
    if not chef:
        # Swept temple and lateral transition over the ear in profile.
        for sign in (-1, 1):
            N = 480
            t = np.linspace(0, 1, 24)[None, :]
            phase = rng.uniform(0, 2 * pi, (N, 1))
            u = rng.uniform(0, 1, (N, 1))
            a = sign * (0.36 + 1.81 * t + 0.23 * u + 0.07 * np.cos(phase + t * 5))
            f = 0.38 + 0.46 * u + 0.13 * t - 0.095 * np.sin(pi * t)
            p = locate(a, f, 2 + 11 * np.sin(t * pi) + rng.uniform(-2, 4, (N, 1)))
            fibers(
                "Side comb " + who,
                h,
                p * unit,
                unit * (0.42 + 0.36 * u) * (1 - t**3.3),
                material("Chestnut glint " + who, tone * 1.54, 0.45),
            )
        # Curved guide fans: individually sampled fibres, not solid ribbons.
        lines = {
            "Lead": [
                (
                    26,
                    [
                        (54, -102, 227),
                        (16, -161, 221),
                        (-60, -201, 158),
                        (-153, -148, 77),
                        (-204, -48, 65),
                    ],
                ),
                (
                    13,
                    [
                        (68, -93, 216),
                        (15, -163, 200),
                        (-38, -204, 145),
                        (-82, -204, 83),
                        (-119, -171, 59),
                    ],
                ),
            ],
            "Junior": [
                (
                    23,
                    [
                        (-24, -91, 241),
                        (5, -171, 214),
                        (38, -217, 130),
                        (34, -216, 79),
                        (75, -198, 45),
                    ],
                ),
                (
                    17,
                    [
                        (-12, -87, 253),
                        (-74, -157, 183),
                        (-123, -177, 101),
                        (-184, -98, 85),
                        (-210, -60, 103),
                    ],
                ),
            ],
            "Bob": [
                (
                    10,
                    [
                        (-28, -109, 238),
                        (-33, -181, 179),
                        (-17, -223, 105),
                        (12, -222, 63),
                        (42, -211, 49),
                    ],
                ),
                (
                    13,
                    [
                        (-25, -104, 237),
                        (-62, -176, 157),
                        (-102, -195, 92),
                        (-145, -169, 46),
                        (-182, -134, 17),
                    ],
                ),
            ],
            "Pony": [
                (
                    12,
                    [
                        (-34, -121, 228),
                        (11, -188, 197),
                        (57, -216, 127),
                        (71, -210, 66),
                        (116, -187, 42),
                    ],
                ),
                (
                    5,
                    [
                        (130, -147, 92),
                        (178, -128, 35),
                        (197, -110, -48),
                        (173, -132, -170),
                        (188, -136, -225),
                    ],
                ),
            ],
            "Senior": [
                (
                    18,
                    [
                        (69, -85, 243),
                        (23, -152, 230),
                        (-73, -207, 171),
                        (-169, -147, 138),
                        (-207, -83, 158),
                    ],
                )
            ],
        }
        for radius, knots in lines[who]:
            q = spline(knots, 31)
            v = np.linspace(0, 1, 31)[None, :]
            for factor in [0.73, 1.32, 2.24]:
                N = int(radius * 13)
                offset = rng.normal(0, radius * 0.51, (N, 1, 3))
                offset[..., 1] *= 0.55
                tip = rng.normal(0, 5, (N, 1, 3))
                path = (
                    q
                    + offset * (0.35 + 0.83 * np.sin(pi * v))[:, :, None]
                    + tip * v[:, :, None] ** 3
                )
                path[:, :, 0] += 3 * np.sin(8 * v + rng.uniform(0, 6.28, (N, 1)))
                fibers(
                    "Free fringe " + who,
                    h,
                    path * unit,
                    rng.uniform(0.38, 0.94, (N, 1)) * unit * (1 - v**3) + 0.015 * unit,
                    material("Wisps " + who, tone * factor, 0.45),
                )
    return dict(widths_px=widths, radii=[float(W), float(D), float(H)])


def cascade(s):
    """Individual wavy locks carried by the original animated tie bone."""
    tie = s.objects["Ponytail"]
    for o in tie.children:
        o.hide_render = True
        o.hide_set(True)
    rng = np.random.default_rng(683)
    mid = spline(
        [
            (0, -0.031, -0.014),
            (0, 0.062, 0.071),
            (0.01, 0.155, 0.034),
            (0.023, 0.19, -0.081),
            (-0.014, 0.207, -0.202),
            (-0.016, 0.229, -0.332),
            (0.053, 0.23, -0.417),
            (0.1, 0.188, -0.398),
        ],
        36,
    )
    t = np.linspace(0, 1, 36)[None, :]
    for shade, N in [(0.49, 1910), (1.06, 1300), (1.69, 760), (2.34, 277)]:
        a = rng.uniform(0, 2 * pi, (N, 1))
        u = np.round(a * 17 / (2 * pi)) * (2 * pi / 17)
        amp = rng.uniform(0.047, 0.098, (N, 1)) * np.sin(0.39 + 2.68 * t) ** 0.74
        length = rng.uniform(-0.049, 0.044, (N, 1))
        path = np.broadcast_to(mid, (N, len(mid), 3)).copy()
        path[:, :, 0] += (
            amp * np.cos(a + 4 * t) + 0.023 * np.sin(12 * t + u) + 0.047 * np.cos(u) * t**4
        )
        path[:, :, 1] += amp * np.sin(a + 4 * t) * 0.74 + 0.013 * np.cos(u + 11 * t)
        path[:, :, 2] += (
            0.041 * np.sin(a + 5 * t) * (1 - t) + length * t + 0.038 * np.sin(u * 3) * t**2
        )
        radius = rng.uniform(0.00052, 0.00127, (N, 1)) * (1 - t**3.7) + 0.00001
        fibers(
            "Copper wave",
            tie,
            path,
            radius,
            material("Copper streak", np.array([0.094, 0.024, 0.006]) * shade, 0.49),
        )

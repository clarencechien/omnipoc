"""Lift hand-traced parting lines into tapered, combed, three-dimensional sweeps."""

import numpy as np
from forms import spline, mesh, grid, colors, pigment, material, fibers, tube
from guides import ALIGN, SWEEPS
from stagecraft import name, assign
from math import pi

BASE = {
    "Lead": (0.044, 0.014, 0.007),
    "Junior": (0.118, 0.029, 0.009),
    "Bob": (0.037, 0.012, 0.009),
    "Pony": (0.134, 0.035, 0.012),
    "Senior": (0.29, 0.208, 0.166),
    "Host": (0.031, 0.013, 0.009),
}


def style(s, h, who):
    rng = np.random.default_rng(55)
    main = who == "Lead"
    unit = 1 if main else 0.001
    x0, y0, k, roll = ALIGN[who]
    tone = np.array(BASE[who]) * (0.71 if who in ("Junior", "Pony", "Bob") else 0.88)
    mat = material("Raked hair " + who, tone, 0.43)
    pigment(mat)
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = 0.17
    bs.inputs["Sheen Weight"].default_value = 0.085
    ground = material("Roots " + who, tone * 0.77, 0.5)
    for o in h.children_recursive:
        if name(o) in ("Loose wave", "Temple sweep"):
            o.hide_render = True
            o.hide_set(True)
        if name(o) in ("Coiffure", "Hair") and not o.hide_render:
            assign(o, ground)
    paths = []
    # The frontal toast exposes the hairline behind the headband. Keep
    # the peaks small against the bright practical lights in this shot.
    toast = s.name == "28d"
    if toast and who == "Pony":
        s.objects["Ponytail"].delta_rotation_euler.z = 0.47
    if who == "Host":
        for i in range(159 if toast else 47):
            x = rng.uniform(-153, 153)
            y = rng.uniform(-97 if toast else -96, 45)
            z = (239 if toast else 248) * max(0.21, 1 - (x / 202) ** 2 - (y / 204) ** 2) ** 0.41
            if toast and z < 171:
                continue
            delta = rng.uniform(14, 36)
            path = spline(
                [
                    (x - 13, y, max(165, z - 48) if toast else z - 48),
                    (x, y - 6, z - 13),
                    (x + delta * 0.57, y - 4, z + 6),
                    (x + delta, y + 7, z + rng.uniform(12, 31)),
                ],
                14,
            )
            tube(
                "Crew cut",
                h,
                path * unit,
                np.linspace(16 if toast else 21, 0.2, 14) * unit,
                ground,
                False,
                10,
                1,
            )

    for j, (width, *knots) in enumerate(SWEEPS[who]):
        uv = np.array(knots, float)
        dx = (uv[:, 0] - x0) * k
        dz = (y0 - uv[:, 1]) * k
        x = dx * np.cos(roll) + dz * np.sin(roll)
        z = dz * np.cos(roll) - dx * np.sin(roll)
        p = np.stack([x, -uv[:, 2], z], axis=1)
        # Tuck ends into the underlying groom at the part. The traced
        # silhouette is preserved as the ridge turns away from the forehead.
        if who == "Bob":
            x *= 0.86
            p[:, 0] = x
            p[:, 1] *= 0.9
            p[:, 2] -= 18 * np.clip(-p[:, 2] / 90, 0, 1)
        if who == "Junior":
            p[:, 0] *= 0.91
            p[:, 2] = p[:, 2] * 0.86 + 24
            p[:, 1] *= 0.876
        if who == "Pony":
            p[:, 0] *= 0.958
            p[:, 2] = p[:, 2] * 0.94 + 15
        if who == "Lead":
            p[:, 2] = p[:, 2] * 0.96 + 3
            p[:, 1] *= 0.891
            if j == 0:
                p[-1, 2] -= 33
        if who == "Host":
            p[:, 2] -= 9 if toast else 4
            if toast:
                width *= 0.51
        p[0, 1] += 15
        p[-1, 1] += 13
        width *= 1.03 if who in ("Lead", "Junior", "Senior") else 0.88
        n, m = 43, 36
        line = spline(p, n)
        for _ in range(10):
            line[1:-1] = 0.25 * line[:-2] + 0.5 * line[1:-1] + 0.25 * line[2:]
        tangent = np.gradient(line, axis=0)
        lateral = np.cross(tangent, [0, -1, 0])

        def norm(v):
            return v / np.maximum(1e-6, np.linalg.norm(v, axis=-1, keepdims=True))

        lateral = norm(lateral)
        normal = norm(np.cross(lateral, tangent))
        t = np.linspace(0, 1, n)
        profile = (np.sin(np.pi * (0.073 + 0.927 * t)) ** 0.78) * (1 - 0.21 * t)
        u = np.arange(m) * 2 * pi / m

        def at(angles):
            a = angles[None, :] + 0.23 * np.sin(4 * t[:, None] + j)
            r = width * profile[:, None] * (1 + 0.013 * np.cos(a * 9))
            return (
                line[:, None]
                + lateral[:, None] * (r * np.cos(a))[:, :, None]
                + normal[:, None] * (r * 0.47 * np.sin(a))[:, :, None]
            ) * unit

        pts = at(u)
        ob = mesh("Combed sweep " + who, h, pts, grid(n, m), mat, 1)
        bands = 0.78 + 0.34 * rng.random(m) + 0.12 * np.sin(u * 8.0) + 0.04 * np.cos(u * 17)
        shade = (0.68 + 0.42 * np.sin(pi * t) ** 0.7)[:, None] * bands[None, :]
        colors(ob.data, shade.reshape(-1, 1) * tone)
        if who in ("Lead", "Junior", "Senior") and width > 25:
            # Ease the raised forelock back into the crown in profile.
            back = pts.copy()
            back[:, :, 1] += unit * np.sin(pi * t[:, None]) ** 0.6 * 46
            back[:, :, 2] -= unit * np.sin(pi * t[:, None]) ** 0.6 * 13
            mesh("Scalp return " + who, h, back, grid(n, m), ground, 1)
        # Surface highlights sit along the exposed flank and taper before tips.
        for path in at(rng.uniform(0.12, 3.04, 79)).transpose(1, 0, 2):
            flutter = np.sin(pi * t) ** 0.62 * np.sin(6 * t + rng.uniform(0, 2 * pi))
            paths.append(path + normal * unit * (0.22 + flutter[:, None] * rng.uniform(0.1, 2.15)))
    tips = rng.uniform(0.16, 0.45, (len(paths), 1)) * np.sin(np.linspace(0, pi, n)) ** 0.63 + 0.01
    gloss = material("Fine streaks " + who, tone * (1.79 if who == "Senior" else 1.88), 0.39)
    fibers("Highlight filaments " + who, h, paths, tips * unit, gloss)

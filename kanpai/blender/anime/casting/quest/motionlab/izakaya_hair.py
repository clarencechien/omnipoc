"""Brush out the 28d groom. Deform lofts and hair curves in drawing space.

The short undercoat stays dark between bundles. Each tapered fibre keeps
its guide assignment, tapered radius and segment count for the CPU solve.
"""

import numpy as np

from character import CharacterHead
from shapes import smooth, unit, setv, gauss

# Mass to let out onto fibres, stroke width and amount of curl breakup.
COMB = {
    "Bob": (0.164, 1.48, 1.46),
    "Pony": (0.171, 1.47, 1.58),
    "Junior": (0.173, 1.47, 1.86),
    "Lead": (0.16, 1.47, 1.47),
    "Senior": (0.149, 1.38, 1.32),
    "Host": (0.14, 1.44, 1.08),
}


def powder(g, girl):
    """Break up the broad hard comb reflection without painting highlights."""
    shader = g.color.node_tree.nodes.get("Principled BSDF")
    setv(
        shader,
        Roughness=0.447 if girl else 0.439,
        Anisotropic=0.678,
        Specular_IOR_Level=0.158 if girl else 0.163,
        Sheen_Weight=0.014,
    )
    shader.inputs["Emission Strength"].default_value = 0.109 if girl else 0.048
    for n in g.color.node_tree.nodes:
        if n.type == "BUMP":
            n.inputs["Strength"].default_value *= 0.68
        if n.type == "VECT_MATH" and n.operation == "MULTIPLY":
            n.inputs[1].default_value = (88.1, 1.54, 0.0)
        if n.type == "MAP_RANGE" and n.inputs[4].default_value > 2.0:
            n.inputs[3].default_value = 0.22
            n.inputs[4].default_value = 2.05


def feather(g, who, girl):
    fine = g.tag.startswith(("Tendril", "Face framing", "Fringe ends", "Root feathering"))
    tail = g.tag == "High pony"
    lift, diam, breakup = COMB[who]
    powder(g, girl)
    if fine:
        lift *= 0.76
    # Do not re-seed the original groom. Subsections share its generator.
    rng = np.random.default_rng(51799 + sum((i + 1) * ord(c) for i, c in enumerate(who + g.tag)))
    groups = []
    for q, rgb, _ in g.shells:
        n, m = q.shape[:2]
        p = q.mean(1)
        rad = q - p[:, None]
        v = np.linspace(0, 1, n)
        u = np.arange(m) * 2 * np.pi / m
        free = smooth((v - 0.08) / 0.47)
        tips = smooth((v - 0.53) / 0.46)
        phase, shift = rng.uniform(-np.pi, np.pi, 2)
        tan = unit(np.gradient(p, axis=0))
        width = np.linalg.norm(rad, axis=-1)
        size = width.max()
        secondary = unit(rad[:, 0])
        normal = unit(rad[:, m // 4])
        amp = (0.26 + 0.74 * smooth((size - 1.2) / 11)) * breakup
        if fine:
            amp *= 0.66
        bend = amp * (0.34 * free + 0.64 * tips) * np.sin(v * 6.17 + phase)
        flutter = amp * (0.36 * free + 0.58 * tips) * np.sin(v * 4.98 + shift)
        outward = bend[:, None] * secondary + flutter[:, None] * normal
        # The raised midsection catches rim light. Compress the loft at
        # the end so individual hairs describe the last fifth of a curl.
        wave = 0.5 + 0.5 * np.cos(phase + v * 4.24)
        amount = lift * (0.91 + 0.22 * wave) * free
        shorten = (2.7 + 2.4 * np.sin(shift)) * tips * smooth((size - 0.9) / 9)
        span = 1 - amount - (0.137 + 0.098 * wave) * tips
        # A shallow groove is carried along the lock. Keep its direction
        # tied to the strand frame through twists in the long ponytail.
        ridge = np.cos(3 * u[None, :] + phase + 1.4 * v[:, None]) + 0.58 * np.sin(
            5 * u[None, :] + 0.6 * phase + 0.856 * v[:, None]
        )
        broad = span[:, None] * (1 + (0.038 * free + 0.079 * tips)[:, None] * ridge)
        # A broad lateral variation couples the whole cut. Avoid
        # uniformly pointed tufts or a straight row of hard edges.
        x, d, z = p.T
        side = smooth((abs(x) - 58) / 70)
        if who == "Junior":
            ends = side * gauss(z + 21, 68) * free
            outward[:, 2] += ends * (4.9 + 2.36 * np.sin(phase))
            outward[:, 0] -= np.sign(x) * ends * (4.73 + 1.46 * np.cos(phase))
        if who == "Bob" and g.tag in ("Cheek curls", "Coiffure", "Temple ends"):
            tuck = side * free * smooth((z - 3) / 111) * smooth((d + 96) / 84)
            outward[:, 1] += tuck * 5.42
            outward[:, 0] -= np.sign(x) * tuck * 4.75
        if who == "Pony" and not tail:
            sweep = free * gauss(z + 13, 42) * gauss(x - 77, 32) * smooth((d - 60) / 47)
            outward[:, 0] += sweep * 7.85
            outward[:, 2] -= sweep * 3.79
        if tail:
            outward[:, 0] += 4.47 * tips * np.sin(phase + v * 4.39)
        base = p + outward
        q[:] = (base - tan * shorten[:, None])[:, None] + rad * broad[..., None]
        tint = 0.936 + 0.087 * np.cos(phase) + 0.068 * ridge + 0.089 * free[:, None]
        rgb *= tint[..., None]
        groups.append((p, base, secondary, normal, amp, free, tips, amount))
    for rank, ((paths, radii), ids) in enumerate(zip(g.strands, g.lock_index)):
        for j, i in enumerate(ids):
            p, base, across, normal, amp, free, tips, amount = groups[i]
            airy = rng.random() > 0.89
            angle = rng.uniform(0, 6.2832)
            length = rng.uniform(0.55, 1.61)
            stroke = np.sin(free * 3.41 + angle)
            drift = amp * length * (0.13 * free + 0.46 * tips) * (0.65 if not airy else 1.69)
            offset = (np.cos(angle) * normal + np.sin(angle) * across) * drift[:, None]
            # Retain a partially embedded start, then fan out gradually.
            # Avoid detached ends and never change the scalp position.
            depth = 1 - amount * (0.35 if airy else 0.65 + 0.214 * stroke)
            paths[j] = base + (paths[j] - p) * depth[:, None] + offset
            ink = (0.86 + 0.19 * rng.random()) * (0.82 if rank == 2 else 1.0)
            radii[j] = np.maximum(
                0.0019, radii[j] * (1 + (diam * ink - 1) * free) * (1 - 0.38 * tips)
            )
    g.base *= np.array((0.96, 0.89, 0.83))
    g.warm *= np.array((0.93, 0.886, 0.866))
    g.light *= np.array((0.83, 0.76, 0.71))


def undercoat(g, who):
    if who == "Bob" and g.tag == "Cheek curls":
        # Sweep an inner row back from behind the cheek to the nape.
        # Keep the dark interior between the outer curls and the neck.
        for sign in [-1, 1]:
            for j in range(8):
                t = j / 7
                c = np.cos(4.7 * j + sign)
                row = [
                    (73, 72, -90, 6),
                    (97, 58, -43, 11.65),
                    (113 + 7 * t, 43 - 20 * t, -6, 16.45),
                    (125 + 14 * t, 40 - 23 * t, 26 + 7 * c, 16.2),
                    (128 + 13 * t, 32 - 31 * t, 54, 15),
                    (118 + 11 * t, 19 - 37 * t, 77 + 5 * c, 13),
                    (97 + 10 * t, 4 - 30 * t, 95 + 4 * c, 8.7),
                    (76 + 9 * c, 1 - 40 * t, 101 + 8 * c, 3.66),
                    (63 + 4 * c, -15 - 43 * t, 96 + 7 * c, 0.17),
                ]
                g.lock(
                    [(sign * x, d, z, w * (0.9 + 0.1 * c)) for x, d, z, w in row],
                    0.716,
                    [(sign * 0.7, 0.83, -0.12), (sign, 0.48, 0.11), (sign * 0.73, 0.154, 0.62)],
                    0.287 + 0.13 * t,
                    0.17 * c,
                    fine=0.91,
                    fuzz=0.67,
                )
    if who == "Junior" and g.tag == "Coiffure":
        # Shorter, shallow interleaved sections under the two wings.
        for s in (-1, 1):
            for j in range(9):
                t = j / 8
                a = np.sin(2.72 * j)
                row = [
                    (s * -18, 95, -127, 4.6),
                    (42, 112, -133, 9.7),
                    (76, 115, -101 - 22 * t, 14),
                    (90 + 13 * t, 101, -50 - 43 * t, 15),
                    (112, 90 - 15 * t, -23 - 52 * t + 4 * a, 14.7),
                    (129 + 7 * t, 71 - 16 * t, -14 - 53 * t + 6 * a, 10.1),
                    (146 + 3 * a, 49 - 22 * t, -24 - 52 * t + 6 * a, 5.86),
                    (146 + 7 * a, 26 - 9 * t, -53 - 46 * t, 0.128),
                ]
                g.lock(
                    [(s * x, d, z, w) for x, d, z, w in row],
                    0.63,
                    [(s * 0.27, 0.77, -0.66), (s * 0.5, 0.87, -0.146), (s * 0.9, 0.55, 0.41)],
                    0.36 + 0.134 * a,
                    fine=1.06,
                    fuzz=0.83,
                )


class LivelyHead(CharacterHead):
    def comb_locks(self, g):
        undercoat(g, self.who)
        super().comb_locks(g)
        feather(g, self.who, self.girl)

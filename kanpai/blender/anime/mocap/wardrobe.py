"""Cut the clothes on the deformed body. Distances in metres."""

import numpy as np
from frame import gauss, sigmoid, weave, surf
from forms import material
from palms import unit

# Hip, waist, chest, shoulder, waist depth, sleeve, trouser hem.
CUT = {
    "Lead": (0.915, 1.072, 1.015, 1.045, 0.96, 0.985, 1.105),
    "Junior": (0.945, 1.027, 0.981, 0.994, 0.936, 0.94, 1.035),
    "Senior": (0.978, 1.054, 1.04, 1.035, 1.105, 1.05, 1.09),
    "Bob": (0.99, 0.958, 1.02, 0.969, 0.978, 1.02, 1.01),
    "Pony": (0.975, 0.946, 0.963, 0.955, 0.955, 0.95, 1.04),
    "Host": (1.025, 1.064, 1.062, 1.075, 1.08, 1.08, 1.09),
}
DYES = {
    "Lead": (0.024, 0.022, 0.045),
    "Junior": (0.45, 0.255, 0.133),
    "Senior": (0.094, 0.024, 0.037),
    "Bob": (0.48, 0.133, 0.125),
    "Pony": (0.516, 0.153, 0.013),
    "Host": (0.019, 0.031, 0.057),
}


def cut(s, who, q, ct, st, lift):
    hip, waist, chest, shoulder, depth, _, _ = CUT[who]

    def rows(vals):
        return np.asarray(vals)[None, :, None]

    tailored = who in ("Lead", "Senior", "Junior")
    floor = hip if s.name in ("28d", "30b") else 1
    q[..., 0] *= rows(
        [floor, floor, (floor + waist) * 0.5, waist, chest, chest, shoulder, shoulder, 1, 1]
    )
    q[..., 1] *= rows([1, 1, (1 + depth) * 0.5, depth, 1, 1, 1, 1, 1, 1])
    # Level the shoulder yoke and ease the neckline into the deltoid.
    span = np.abs(ct)
    q[..., 2] += span**1.5 * rows([0, 0, 0, 0, 0.001, 0.006, 0.013, 0.008, 0.003, 0])
    q[..., 2] -= lift * 0.246 * rows([0, 0, 0, 0, 0.55, 0.93, 1, 1, 0.6, 0])
    if tailored:
        if s.name in ("28d", "30b"):
            q[..., 2] -= rows([0.027, 0.023, 0.011, 0, 0, 0, 0, 0, 0, 0]) * (1 - 0.23 * np.abs(st))
        # Soft diagonal tension from the fastening towards each armhole.
        line = np.arange(10)[None, :, None] - 2.98
        q[..., 1] += np.maximum(0, -st) ** 2 * (
            0.005 * gauss(line - 0.94 * span, 0.36) - 0.0027 * gauss(line + span, 0.54)
        )
    elif who == "Pony":
        q[..., 2] -= 0.012 * rows([1, 0.86, 0.25, 0, 0, 0, 0, 0, 0, 0])
    else:
        q[..., 1] += 0.006 * st * rows([0, 0.2, 1, 0.94, 0.5, 0.12, 0, 0, 0, 0])


def elbow(who, u, phi, inside, bend, delta):
    # Fan-shaped compression folds break on the inside of the arm, while
    # the outer sleeve stays smooth under tension. Offset the two ridges.
    a = u - 14.1 + 0.99 * np.cos(phi + 0.45) + 0.44 * bend
    ridges = (
        0.011 * gauss(a + 2.35, 0.89)
        - 0.005 * gauss(a + 0.94, 0.74)
        + 0.009 * gauss(a - 0.36, 0.77)
        + 0.006 * gauss(a - 3.1, 1.11)
    )
    delta += ridges * (0.28 + inside) * np.clip(0.23 + 0.73 * bend, 0, 1.4)
    delta += 0.0032 * np.cos(u * 1.67 + 1.7 * np.sin(phi)) * gauss(u - 24.5, 2.08)
    delta += 0.003 * gauss(u - 7, 2.4)


def crease(who, u, coat, lining, radial):
    # Pressed front and back edges. Increase the break at the instep.
    x, y = radial[..., 0], radial[..., 1]
    flat = gauss(x, 0.265) * np.abs(y) ** 3
    drape = (0.0048 * flat + 0.0025 * x * x) * sigmoid((u - 4) / 6)
    drape += 0.058 * (CUT[who][-1] - 1) * sigmoid((u - 17) / 7)
    drape += 0.005 * np.cos(2 * u + 2 * x) * gauss(u - 26.2, 2.2)
    for layer in (coat, lining):
        layer += radial * drape[..., None]
        layer[..., 2] -= 0.012 * sigmoid((u - 24) / 5) * np.maximum(-y, 0)


def cloth(who):
    dye = DYES[who]
    cardigan = who in ("Pony", "Bob")
    mat = weave("Brushed yarn " + who, dye, 0.20 if cardigan else 0.105, 135 if cardigan else 228)
    tree = mat.node_tree
    bs = tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.69 if cardigan else 0.51
    bs.inputs["Sheen Roughness"].default_value = 0.62
    # A pair of yarn scales. Generated coordinates stay with the surface.
    fleck = tree.nodes.new("ShaderNodeTexNoise")
    fleck.inputs["Scale"].default_value = 67 if cardigan else 113
    fleck.inputs["Detail"].default_value = 2
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*(np.array(dye) * 0.60), 1.0)
    mix.inputs[2].default_value = (*(np.array(dye) * 1.44), 1.0)
    tree.links.new(fleck.outputs["Fac"], mix.inputs[0])
    tree.links.new(mix.outputs[0], bs.inputs["Base Color"])
    return mat


def detail(p, who):
    # Narrow rolled front edge following the actual lapel and a
    # buttonhole. Different closures on knitwear and the host's apron.
    base = np.array(DYES[who])
    piping = weave("Selvedge " + who, base * 1.65, 0.12)
    if who in ("Lead", "Junior", "Senior"):
        for side in (-1, 1):
            edge = [(3.25, 0.20), (4.68, 1.055), (5.7, 1.34), (6.02, 1.47), (7.22, 1.58)]
            if who == "Junior":
                edge = [(3.25, 1.10), (4.68, 1.40), (5.7, 1.53), (6.02, 1.59), (7.22, 1.69)]
            p.panel(
                [(z, x * 0.82, x * 0.82 + 0.052) for z, x in edge], 0.028, piping, side, 0.001, steps=3
            )
        p.panel([(5.37, 2.08, 2.14), (5.48, 1.73, 1.8)], 0.034, piping, steps=3)
    elif who == "Pony":
        for side in (-1, 1):
            p.panel(
                [(1.15, 0.38, 0.43), (6.7, 0.41, 0.47), (8.25, 0.54, 0.61)],
                0.012,
                piping,
                side,
                0.001,
                steps=3,
            )
    elif who == "Host":
        p.panel([(1.6, -2.42, -2.27), (4.82, 0.42, 0.55), (8.39, 2.88, 3.03)], 0.039, piping, steps=3)
    elif who == "Bob":
        for side in (-1, 1):
            p.panel([(0.16, 1.78, 1.96), (1.25, 1.76, 1.95)], 0.018, piping, side, 0.002, steps=4)


def buttons(r, side, coat, axis):
    mat = material("Horn cuff fasteners", (0.045, 0.023, 0.019), 0.28)
    # Three low domed buttons on the outer forearm seam.
    sig = 1 if side == ".L" else -1
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    t = np.linspace(-1.47, 1.47, 5)[:, None]
    for idx in [25, 26, 27]:
        ring = coat[:, idx]
        mid = ring.mean(1)
        n = unit(np.array([sig, 0.3, 0.0])[None] - axis * (axis[:, 0:1] * sig + 0.3 * axis[:, 1:2]))
        v = unit(np.cross(n, axis))
        center = (
            mid + n * (0.0008 + np.max(((ring - mid[:, None]) * n[:, None]).sum(-1), axis=1))[:, None]
        )

        def vec(b, w):
            return b[:, None, None] * w[None, :, :, None]

        surf(
            "Sleeve button " + side,
            r,
            center[:, None, None]
            + vec(axis, 0.0064 * np.cos(t) * np.cos(a))
            + vec(v, 0.0064 * np.cos(t) * np.sin(a))
            + vec(n, 0.0027 * np.sin(t)),
            mat,
        )

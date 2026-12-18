"""Eyes, glasses, ears, and the oral cavity for the close-up."""

from math import pi
import numpy as np
from anatomy import Pose, front, gauss, lower_face
from forms import ball, colors, fibers, material, obj, patch, pigment, spline, tube


def eyeball(parent, s, white):
    root = obj("Eye aim", None, parent)
    root.location = (66 * s, -120, 0)
    eye = material("Honey iris", (0.3, 0.12, 0.03), 0.20)
    pigment(eye)
    n = 152
    a = np.linspace(0, pi, n)
    a = np.unique(np.r_[a, np.arcsin(np.array([11, 11.65, 12.1, 14, 18, 19, 19.9, 21.2]) / 43)])
    u, t = np.meshgrid(np.arange(n) * 2 * pi / n, a)
    r = 43 * np.sin(t)
    z = np.sin(u) * r
    cover = gauss((r / 20) ** 3) * (t < 1)
    xyz = np.stack([np.cos(u) * r, -43 * np.cos(t) - 0.23 * cover, z], axis=-1)
    ob = patch("Globe", root, xyz, eye, 0, True, True)
    rays = np.sin(u * 48 + r * 0.53 + np.cos(19 * u)) + 0.74 * np.sin(111 * u + r)
    band = gauss((r - 15.1) / 3.6)
    iris = (0.66 + 0.15 * rays + 0.50 * band - 0.023 * z)[..., None] * [0.192, 0.079, 0.024]
    iris *= np.clip((19.65 - r) / 2, 0.12, 1)[..., None]
    iris = np.where((r < 11.8)[..., None], [0.009, 0.003, 0.001], iris)
    col = np.where(((r < 20.2) & (t < 1))[..., None], iris, [0.8, 0.746, 0.663])
    col *= 1 - 0.31 * np.clip((z[:, :, None] - 4) / 11, 0, 1)
    colors(ob.data, col.reshape(-1, 3))
    # Two small reflected soft boxes, fixed relative to the head.
    for x, z, r in [(-6.1, 8.4, 2.63), (-0.3, 10.1, 1.07)]:
        ball(
            "Eye light",
            parent,
            (66 * s + x, -120 - np.sqrt(43**2 - x * x - z * z) - 0.8, z),
            (r, 0.48 * r, r),
            white,
            12,
        )
    return root


def oral(seam, p):
    top = seam[: len(seam) // 2 + 1]
    bot = seam[-np.arange(len(top))]
    x = np.linspace(0, pi, len(top))
    rings = []
    for w in [0, 0.12, 0.3, 0.5, 0.7, 0.88, 1]:
        ring = top * (1 - w) + bot * w
        ring[:, 1] += 58 * np.sin(w * pi) ** 0.47 * np.sin(x) ** 0.84
        rings.append(ring)
    return np.stack(rings)


def smile(parent, mats):
    ivory = material("Ivory", (0.865, 0.69, 0.467), 0.27, 0.16)
    for s in [-1, 1]:
        for k, (x, w, tip) in enumerate(
            [
                (9.4, 18.5, -130),
                (26.5, 15.5, -129),
                (41.6, 14.6, -130),
                (54, 13, -128),
                (64, 12, -126),
            ]
        ):
            ob = ball("Incisor", parent, (0, 0, 0), (w * 0.525, 4, 10.6), ivory, 24, 0.36)
            ob.location = (x * s, -158 + 0.006 * x * x, lower_face(tip + 2))
            ob.rotation_euler.z = s * np.arctan(0.0116 * x)
            ob.rotation_euler.y = 0.019 * (k - 1) * s
    return ball("Tongue", parent, (0, -128, lower_face(-167)), (40, 24, 10), mats["Tongue"], 42)


def eye_frame(h, s, mats):
    frame = mats["Tortoise"]
    u = np.arange(88) * 2 * pi / 88
    cs, sn = np.cos(u), np.sin(u)
    x = 72.3 + 60 * np.sign(cs) * abs(cs) ** 0.81 * (1 + 0.083 * sn)
    z = 2 + 49 * np.sign(sn) * abs(sn) ** 0.875 + 0.053 * (x - 72) + 1.6 * cs**2
    y = -192 + 0.0022 * x * x
    thick = 3.35 + 1.47 * sn + 2.6 * gauss((u - 0.64) / 0.35)
    tube("Acetate", h, np.stack([s * x, y, z], axis=-1), thick, frame, True, 12)
    path = spline(
        [
            (s * 123, -162, 29),
            (s * 138, -157, 28),
            (s * 152, -119, 20),
            (s * 165, -51, 4),
            (s * 169, 5, -6),
            (s * 164, 18, -36),
        ],
        45,
    )
    tube("Temple", h, path, spline([6, 6, 4.5, 3.8, 3.8, 2], 45), frame)
    for j in (0, 1):
        ball(
            "Hinge",
            h,
            (s * (130 + 5 * j), -163.8 + j * 2, 28),
            (2.15, 1.5, 1.55),
            mats["Gold"],
            16,
        )
    # Lens uses only weak glossy reflection. No optical magnification.
    lens = material("AR coating", (0.44, 0.37, 0.23))
    tree = lens.node_tree
    clear = tree.nodes.new("ShaderNodeBsdfTransparent")
    glossy = tree.nodes.new("ShaderNodeBsdfAnisotropic")
    glossy.inputs["Roughness"].default_value = 0.14
    combine = tree.nodes.new("ShaderNodeMixShader")
    combine.inputs[0].default_value = 0.0035
    tree.links.new(clear.outputs[0], combine.inputs[1])
    tree.links.new(glossy.outputs[0], combine.inputs[2])
    tree.links.new(combine.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])
    rings = []
    for q in np.linspace(0.001, 1, 9):
        xx = (x - 72) * q + 72
        rings.append(
            np.stack([s * xx, -192 + 0.0022 * xx**2 - 6 * (1 - q * q), 2 + (z - 2) * q], axis=-1)
        )
    ob = patch("Lens", h, rings, lens, 1)
    ob.visible_shadow = False


def ear(h, s, mats):
    root = obj("Auricle", None, h)
    root.location = (s * 167, -1, -62)
    root.rotation_euler.z = s * 0.68
    root.rotation_euler.y = -s * 0.23
    u = np.arange(56) * 2 * pi / 56
    v = []
    for r, y in [
        (0.01, 9),
        (0.32, 10),
        (0.48, 3),
        (0.57, -4),
        (0.69, 0),
        (0.83, -9),
        (0.94, -8),
        (1, 0),
        (0.94, 11),
        (0.71, 17),
        (0.01, 17),
    ]:
        x = 37 * s * np.cos(u) * r * (1 + 0.19 * np.sin(u))
        z = 61 * r * np.sin(u)
        v.append(np.stack([x, y + 3 * np.cos(2 * u), z], axis=1))
    patch("Pinna", root, v, mats["Ear"], 2, True, s > 0)
    tube(
        "Tragus",
        root,
        spline([(s * -15, 1, -24), (s * -6, -5, -17), (s * -13, -5, -6), (s * -21, -2, 4)], 19),
        spline([3, 7, 6, 1], 19),
        mats["Ear"],
    )
    ball("Concha", root, (s * -6, 6, -6), (10, 4, 14), mats["Shadow"])


def brow(h, s, mats):
    root = obj("Brow expression", None, h)
    rng = np.random.default_rng(731 + s)
    paths = []
    n = 690
    t = np.linspace(0, 1, 7)
    for k in range(n):
        a = rng.random()
        f = rng.normal(0, 3.35) * (1 - 0.55 * a)
        u = np.minimum(1.1, a + t * (0.13 + 0.14 * rng.random()))
        x = 22 + 90 * u
        z = (
            73
            - 22 * u**1.55
            + 7 * gauss((u - 0.61) / 0.27)
            + f
            - 6.6
            + np.sin(t * 2.17) * 10 * (1 - u * 0.65)
            + 4 * t
        )
        y = front(s * x, z, Pose()) - 2.8 - 4.3 * np.sin(t * pi) + rng.normal(0, 1.5)
        paths.append(np.stack([x * s, y, z], axis=1))
    fibers("Eyebrow", root, paths, 0.49 * (1 - t**2) + 0.06, mats["Brow"])
    return root


def lashes(edge):
    pts = edge[: len(edge) // 2 + 1].copy()
    pts[:, 1] -= 0.34
    return pts


def features(h, mats):
    glint = material("Softbox", (0.97, 0.93, 0.8))
    shader = glint.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (1, 0.92, 0.8, 1)
    shader.inputs["Emission Strength"].default_value = 1.6
    eyes = []
    brows = []
    for s in [-1, 1]:
        eyes.append(eyeball(h, s, glint))
        brows.append(brow(h, s, mats))
        eye_frame(h, s, mats)
        ear(h, s, mats)
        x = np.linspace(6, 31, 20)
        z = -102 + 4 * np.sin((x - 6) * pi / 25)
        y = front(s * x, z, Pose()) - 0.12
        tube(
            "Nostril",
            h,
            np.stack([s * x, y, lower_face(z)], axis=1),
            1.54 * np.sin(np.arange(20) * pi / 19) + 0.06,
            mats["Shadow"],
            False,
            8,
        )
    tube(
        "Keyhole",
        h,
        spline(
            [(-18, -191, 20), (-10, -196, 23), (0, -198, 25), (10, -196, 23), (18, -191, 20)], 32
        ),
        5.6,
        mats["Tortoise"],
    )
    return eyes, brows, smile(h, mats)

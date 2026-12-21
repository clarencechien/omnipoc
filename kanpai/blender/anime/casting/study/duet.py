"""Two different reactions to the same joke, in portrait lighting.

Times are in 25 Hz exposure numbers. The eyes catch the other performer's
glance before the head follows. Bob tries to suppress the laugh. Pony
laughs first, responds to Bob and then settles a little earlier.
"""

from pathlib import Path
import sys
import numpy as np

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from joints import point, mul, rigid, xr, yr, zr

N = 116
FPS = 25
PLAYERS = ("Bob", "Pony")


def curve(nodes, frame):
    """Nonuniform monotone Hermite with still first and last poses."""
    u, y = np.array(nodes, float).T
    h = np.diff(u)
    assert len(h) and h.min() > 0
    slopes = np.diff(y) / h
    deriv = np.zeros_like(y)
    right, left = slopes[1:], slopes[:-1]
    same = np.where(left * right > 0.0)[0]
    deriv[same + 1] = 2 * left[same] * right[same] / (left[same] + right[same])
    i = np.clip(np.searchsorted(u, frame) - 1, 0, len(h) - 1)
    r = np.clip((frame - u[i]) / h[i], 0.0, 1.0)
    return (
        y[i]
        + (y[i + 1] - y[i]) * r * r * (3.0 - 2 * r)
        + h[i] * r * (1.0 - r) * ((1.0 - r) * deriv[i] - r * deriv[i + 1])
    )


def performance(who):
    if who not in PLAYERS:
        raise ValueError(who)
    t = np.arange(1, N + 1, dtype=float)
    left = who == "Bob"
    direction = 1 if left else -1

    def take(*pts):
        return curve(pts, t)

    def pulse(center, length):
        return np.exp(-(((t - center) / length) ** 2))

    if left:
        glance = take(
            (1, 0),
            (16, 0.03),
            (19, 0.70),
            (27, 0.53),
            (38, 0.33),
            (47, 0.49),
            (50, 0.42),
            (78, 0.22),
            (89, 0.37),
            (94, 0.44),
            (98, -0.26),
            (112, -0.022),
            (116, 0),
        )
        look = take(
            (1, 0.02),
            (17, 0.01),
            (20, 0.18),
            (34, 0.034),
            (44, -0.092),
            (52, 0.11),
            (68, -0.09),
            (83, 0.19),
            (95, 0.012),
            (104, 0.11),
            (116, 0.02),
        )
        yaw = take(
            (1, 1),
            (18, 0.6),
            (23, 5.8),
            (34, 21),
            (45, 18.4),
            (53, 23.8),
            (64, 20.2),
            (77, 25),
            (90, 21.2),
            (96, 18),
            (106, 1.3),
            (111, -0.48),
            (116, 1),
        )
        lean = take(
            (1, 0),
            (18, 0.31),
            (33, -6.8),
            (48, -9.2),
            (57, -4.1),
            (65, -8.7),
            (76, -12.8),
            (88, -8.1),
            (99, -4.3),
            (109, 1.6),
            (116, 0),
        )
        pitch = take(
            (1, 0.6),
            (14, 0.9),
            (20, 2.7),
            (31, -2.7),
            (37, 0.3),
            (46, 5.7),
            (55, 2.5),
            (63, 4.3),
            (71, -7.8),
            (77, -9.6),
            (83, -1.5),
            (88, -5.7),
            (96, 3.9),
            (102, 1.7),
            (109, -0.34),
            (116, 0.6),
        )
        smile = take(
            (1, 0.43),
            (17, 0.29),
            (26, 0.55),
            (40, 0.79),
            (51, 0.58),
            (58, 0.91),
            (68, 0.965),
            (78, 0.91),
            (87, 0.96),
            (97, 0.802),
            (105, 0.623),
            (116, 0.43),
        )
        cheeks = take(
            (1, 0.13),
            (19, 0.044),
            (32, 0.31),
            (44, 0.594),
            (56, 0.413),
            (66, 0.889),
            (74, 1.0),
            (86, 0.95),
            (96, 0.704),
            (108, 0.26),
            (116, 0.13),
        )
        jaw = take(
            (1, 0),
            (19, 0.016),
            (29, 0),
            (44, 0),
            (49, 0.01),
            (57, 0.053),
            (62, 0.124),
            (70, 0.934),
            (75, 0.861),
            (79, 0.51),
            (85, 0.79),
            (91, 0.27),
            (98, 0),
            (116, 0),
        )
        blink = take(
            (1, 0),
            (21, 0),
            (23, 1),
            (24, 0.89),
            (28, 0),
            (63, 0),
            (67, 1),
            (76, 1),
            (80, 0.87),
            (83, 1),
            (87, 1),
            (92, 0.008),
            (103, 0.0),
            (105, 0.76),
            (109, 0),
            (116, 0),
        )
        brows = take(
            (1, 0.14),
            (14, 0.09),
            (21, 0.66),
            (34, 0.204),
            (42, -0.023),
            (54, 0.296),
            (64, 0.005),
            (72, 0.36),
            (83, 0.17),
            (92, 0.41),
            (101, 0.3),
            (116, 0.14),
        )
        asym = take(
            (1, -0.23),
            (19, -0.17),
            (31, -0.507),
            (42, -0.324),
            (55, -0.462),
            (68, -0.23),
            (80, 0.042),
            (90, -0.24),
            (100, -0.37),
            (116, -0.23),
        )
        press = 0.75 * pulse(43, 5) + 0.63 * pulse(101, 3.4)
        shrug = (
            0.74 * pulse(46, 6.7)
            + 0.86 * pulse(65, 5.9)
            + 0.91 * pulse(79.6, 4.1)
            + 0.43 * pulse(92, 4.8)
        )
        inhale = 0.61 * pulse(49, 7) + 0.82 * pulse(63, 4.1) + pulse(79, 3.15) + 0.43 * pulse(93, 4.27)
    else:
        glance = take(
            (1, 0),
            (6, -0.03),
            (9, 0.728),
            (16, 0.532),
            (27, 0.401),
            (31, 0.475),
            (42, 0.341),
            (67, 0.207),
            (74, 0.477),
            (90, 0.332),
            (93, -0.239),
            (105, -0.043),
            (116, 0),
        )
        look = take(
            (1, 0.01),
            (6, -0.05),
            (11, 0.11),
            (26, -0.04),
            (32, 0.086),
            (41, -0.163),
            (64, 0.06),
            (75, 0.128),
            (91, -0.061),
            (98, 0.071),
            (116, 0.01),
        )
        yaw = take(
            (1, 0.25),
            (9, 1.27),
            (19, 17.6),
            (26, 22.4),
            (33, 19),
            (45, 24.8),
            (57, 21.4),
            (71, 16.6),
            (80, 20.3),
            (90, 18.3),
            (102, -1.65),
            (110, 0.99),
            (116, 0.25),
        )
        lean = take(
            (1, 0),
            (10, 0.41),
            (22, -5.25),
            (32, -4.84),
            (40, -8.6),
            (49, -11.7),
            (59, -9.6),
            (70, -6.6),
            (79, -10.8),
            (90, -6.57),
            (102, 1.59),
            (116, 0),
        )
        pitch = take(
            (1, -0.43),
            (9, 1.28),
            (23, 2.43),
            (30, -0.75),
            (39, 4.7),
            (49, -8.6),
            (58, -12.2),
            (64, -3.2),
            (69, -7.5),
            (75, 1.5),
            (84, -5.02),
            (91, 0.95),
            (97, 3.15),
            (106, -1.66),
            (116, -0.43),
        )
        smile = take(
            (1, 0.505),
            (10, 0.453),
            (20, 0.76),
            (32, 0.683),
            (42, 0.918),
            (52, 0.99),
            (68, 0.911),
            (75, 0.75),
            (81, 0.937),
            (92, 0.796),
            (105, 0.692),
            (116, 0.505),
        )
        cheeks = take(
            (1, 0.21),
            (10, 0.126),
            (22, 0.513),
            (31, 0.27),
            (41, 0.614),
            (50, 0.993),
            (59, 1),
            (67, 0.916),
            (76, 0.457),
            (83, 0.721),
            (92, 0.373),
            (110, 0.238),
            (116, 0.21),
        )
        jaw = take(
            (1, 0),
            (12, 0.006),
            (24, 0),
            (31, 0.122),
            (38, 0.07),
            (45, 0.69),
            (52, 0.979),
            (60, 0.855),
            (64, 0.53),
            (69, 0.84),
            (76, 0.29),
            (81, 0.481),
            (85, 0.249),
            (94, 0.0),
            (116, 0),
        )
        blink = take(
            (1, 0),
            (13, 0.0),
            (15, 0.992),
            (16, 1),
            (20, 0.008),
            (43, 0),
            (48, 1),
            (59, 1),
            (63, 0.789),
            (65, 1),
            (68, 1),
            (73, 0.04),
            (80, 0),
            (94, 0),
            (97, 1),
            (101, 0),
            (116, 0),
        )
        brows = take(
            (1, 0.181),
            (11, 0.47),
            (25, -0.103),
            (31, 0.574),
            (43, 0.198),
            (52, 0.419),
            (64, 0.173),
            (69, 0.351),
            (77, 0.448),
            (89, 0.17),
            (101, 0.356),
            (116, 0.181),
        )
        asym = take(
            (1, 0.221),
            (9, 0.056),
            (24, 0.357),
            (34, 0.165),
            (47, 0.098),
            (56, 0.279),
            (65, -0.031),
            (76, 0.23),
            (89, 0.345),
            (103, 0.194),
            (116, 0.221),
        )
        press = 0.47 * pulse(21, 3.6) + 0.68 * pulse(98, 4.1)
        shrug = (
            0.28 * pulse(25, 4)
            + 0.95 * pulse(40, 7)
            + 0.51 * pulse(51, 6)
            + 0.85 * pulse(63, 3.8)
            + 0.67 * pulse(74, 3.6)
            + 0.28 * pulse(89, 5)
        )
        inhale = (
            0.38 * pulse(24, 4.7)
            + 0.91 * pulse(39, 5.4)
            + 0.93 * pulse(62, 3.1)
            + 0.64 * pulse(74, 3.26)
            + 0.19 * pulse(91, 4)
        )

    controls = {
        "smile": smile,
        "jaw": jaw,
        "cheek": cheeks,
        "blink": blink,
        "brows": brows,
        "asym": asym,
        "look_up": look,
        "look_x": direction * glance,
        "wide": 0.192 * jaw**1.32,
        "round": np.zeros(N),
        "press": press,
    }
    # The chest starts to rise on the breath in. A second lift at a much
    # smaller amplitude follows the opening of the jaw on the out-breath.
    breath = 0.53 * (1 - np.cos(2 * np.pi * (t - 1) / (N - 1)))
    delayed = curve(list(zip(t, yaw)), t - 3.45)
    tilt = direction * lean
    r = np.deg2rad
    chest = (
        zr(r(direction * 0.29 * delayed))
        @ yr(r(0.16 * tilt + 0.41 * direction * breath))
        @ xr(r(-1.11 * breath + 0.78 * inhale + 0.036 * pitch))
    )
    neck = (
        zr(r(direction * (0.31 * yaw + 0.37 * delayed)))
        @ yr(r(0.47 * tilt))
        @ xr(r(0.38 * pitch + 2.34 * inhale))
    )
    skull = zr(r(direction * yaw)) @ yr(r(tilt)) @ xr(r(pitch))
    absolute = {"Chest": chest, "Neck": neck, "Skull": skull}
    for s, tag in ((1, ".L"), (-1, ".R")):
        amount = (6.86 if s == -direction else 4.23) * shrug
        turn = yr(r(-s * amount)) @ xr(r(3.4 * inhale))
        absolute["Clavicle" + tag] = chest @ turn
        absolute["Arm" + tag] = chest @ yr(r(-s * amount * 0.286)) @ xr(r(2.03 * inhale))
    return controls, absolute


class Portrait:
    """Local rigid transforms in the same bind space as the scored shots."""

    F = output = N
    walk = False
    props = {}
    t = np.arange(N) / FPS

    def __init__(self, a):
        self.who = a.who
        self.index = PLAYERS.index(a.who)
        self.controls, absolute = performance(self.who)
        self.world = np.tile(np.eye(4), (N, 1, 1))
        self.parents = a.parents
        self.rest = {k: a.xyz(q) for k, q in a.joints.items()}
        self.D = {}
        self.R = {}
        for k, par in self.parents.items():
            start = self.rest[k][0]
            base = self.D[par] if par else self.world
            rot = absolute.get(k, base[:, :3, :3])
            self.R[k] = rot
            self.D[k] = rigid(rot, point(base, start) - mul(rot, start))

    def at(self, k, j=0):
        return point(self.D[k], self.rest[k][j])


def illuminate(s, a):
    from studio import key, point

    c = a.block
    origin = a.xyz(c.head)
    mm = c.zoom * c.unit
    key(s, origin, mm * 1000.0, reverse=a.who == "Pony")
    # Fix the camera throughout the take, allowing the eyes to cross the
    # frame. Leave more space on the left for the high ponytail.
    dx = -6 if a.who == "Bob" else -16
    point(s, *(origin + [dx * mm, 0, -42 * mm]), az=0, elev=0, scale=571 * mm)
    for ob in s.objects:
        if ob.type not in ("MESH", "CURVES", "CURVE", "SURFACE"):
            continue
        deform = any(mod.type in ("ARMATURE", "NODES", "HOOK") for mod in ob.modifiers)
        ob.cycles.use_deform_motion = deform or bool(getattr(ob.data, "shape_keys", None))
        ob.cycles.use_motion_blur = True
        ob.cycles.motion_steps = 1
    s.render.use_motion_blur = True
    s.render.motion_blur_position = "CENTER"
    s.render.motion_blur_shutter = 104.0 / 360.0

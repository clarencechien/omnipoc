"""Cast-specific proportions measured on the turn/refs turnaround drawings."""

from math import pi, sin, cos
import bpy
import numpy as np

# Half-cheek, jaw width multiplier, eye centre, mouth half span, ear offset, skin, lips, hair
DATA = {
    "Lead": (54.65, 1, 24.75, 24.7, 0, "ffc18c", "ef6856", "331b17"),
    "Junior": (56.6, 0.965, 24.9, 22.7, 1, "ffb984", "dd7358", "4e2414"),
    "Senior": (70.6, 1.49, 23.6, 27, 12, "edaa78", "ba694c", "937f79"),
    "Bob": (59.1, 1.04, 29.3, 20.8, 3.2, "ffbd92", "ef5759", "3a201b"),
    "Pony": (57.6, 0.972, 27.5, 21.9, 2.3, "ffb985", "f16b5e", "692916"),
    "Host": (64.8, 1.37, 23.6, 26, 7.6, "f6af76", "c7654a", "2c1a15"),
}


def prepare(P):
    who = P.who
    cheek, jaw, cx, P.width, P.ear_shift, P.skin_color, P.lip_color, hair = DATA[who]
    P.lip_bias = 0.0
    P.eyelids.CX = cx
    P.eyelids.cast = who
    for mat, shade in [(P.brow, "73574b" if who == "Senior" else hair), (P.skin, P.skin_color)]:
        solid(P, mat, shade)
    if who != "Lead":
        old = np.array(P.skull)
        r = old[:, 0]
        influence = P.smoothstep((r - 155) / 55)
        old[:, 1] *= cheek / 54.65 * (1 - influence) + jaw * influence
        if who == "Senior":
            old[:, 2] += 3.6 * P.bell(r - 188, 19)
            old[:, 1] += 7.7 * P.bell(r - 216, 11) + 4 * P.bell(r - 189, 16)
        if who in ("Bob", "Junior", "Pony"):
            old[:, 1] += 2.9 * P.bell(r - 217, 8)
        if who == "Host":
            old[:, 1] += 2.3 * P.bell(r - 213, 18)
        P.skull = old


def solid(P, mat, shade):
    mat.diffuse_color = (*P.color(shade), 1.0)
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = mat.diffuse_color


def relief(P, d, g):
    if P.who == "Senior":
        d += (
            -10.7 * g(0, 170, 9.4, 8.8)
            + 6.4 * g(10, 172, 8, 8)
            + 4.4 * g(0, 176, 13, 6)
            + 8.4 * g(40, 175, 19, 17)
            - 2.5 * g(28, 185, 5, 7)
            + 1.2 * g(31, 157, 13, 5)
            + 2.6 * g(0, 208, 19, 13)
        )
    if P.who == "Host":
        d += (
            -7.2 * g(0, 169, 9, 8)
            + 3.1 * g(9, 173, 6, 5)
            + 5.8 * g(38, 171, 21, 16)
            - 1.4 * g(27, 185, 5, 7)
            + 2.6 * g(0, 212, 17, 11)
        )
    if P.who in ("Bob", "Pony", "Junior"):
        d -= 6.35 * g(0, 169, 10, 9) + 2 * g(8.3, 174, 6, 6)
        d += 1.9 * g(31, 168, 15, 11)
    return d


def pigment(P):
    if P.who == "Lead":
        return
    base = P.color(DATA[P.who][-1])
    for i, m in enumerate(P.swatches + P.streaks):
        value = base * [0.65, 0.91, 1.07, 1.34, 0.81, 1.02, 1.35, 1.81, 0.56, 0.91, 0.43][i]
        m.diffuse_color = (*value, 1.0)
        m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = m.diffuse_color
    P.undercoat.inputs[0].default_value = (*(base * 0.56), 1.0)


def pack(P):
    name = P.who
    c = bpy.data.collections.new("Portrait " + name)
    P.scene.collection.children.link(c)
    for o in list(P.scene.collection.objects):
        P.scene.collection.objects.unlink(o)
        c.objects.link(o)
    P.controls["portrait"] = name
    P.face_collection = c


def finish(P):
    # Standalone head library with its own studio. Only the dedicated
    # collection is loaded into the music video stage.
    P.view(0)
    P.scene.cycles.samples = 8
    P.camera.ortho_scale = {
        "Lead": 2.67,
        "Junior": 2.88,
        "Senior": 2.56,
        "Host": 2.97,
        "Bob": 2.88,
        "Pony": 3.37,
    }[P.who]
    P.scene.render.film_transparent = False
    P.scene.render.filepath = "//proof/"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.object.select_all(action="DESELECT")
    P.controls.select_set(True)
    bpy.context.view_layer.objects.active = P.controls
    for a in bpy.context.screen.areas:
        if a.type == "VIEW_3D":
            a.spaces.active.region_3d.view_perspective = "CAMERA"
            a.spaces.active.overlay.show_overlays = False
            a.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str((P.out / (P.who + ".blend")).resolve()), compress=True)
    P.scene.render.film_transparent = True


def pose(P, angle):
    for name, v in zip(
        ["jaw", "round", "wide"],
        [0.89, 0, 0.22] if "a" in angle else [0.59, 0.93, 0] if "u" in angle else [0, 0, 0],
    ):
        P.controls[name] = v
    P.controls.update_tag()


def details(P, s):
    who = P.who
    arch = {
        "Junior": [(9, 115, 0.42), (13, 112, 4.4), (21, 111, 4.8), (32, 112, 3.6), (40, 117, 0.1)],
        "Senior": [(10, 116, 0.32), (14, 112, 3.9), (26, 111, 5.1), (37, 114, 4.3), (46, 122, 0.23)],
        "Bob": [(12, 117, 0.37), (18, 114, 2.5), (32, 112, 2.75), (40, 114, 1.86), (47, 118, 0.1)],
        "Pony": [(11, 117, 0.35), (18, 114, 3.17), (31, 113, 3.5), (38, 114, 2.4), (45, 118, 0.1)],
        "Host": [(9, 117, 0.3), (14, 113, 5.1), (26, 111, 5.9), (38, 112, 4.9), (46, 121, 0.24)],
    }[who]
    P.line("Brow arch", [(s * x, P.front(x, r) + 0.3, r, t) for x, r, t in arch], P.brow)
    for i in range(-3, 4):
        P.line(
            "Brow taper",
            [
                (
                    s * (x - 0.45 * i),
                    P.front(x - 0.45 * i, r + i * t * 0.26) + 0.37 + t * 0.91,
                    r + i * t * 0.26,
                    t * 0.052,
                )
                for x, r, t in arch
            ],
            P.brow,
        )
    if who == "Senior":
        P.line(
            "Smile fold",
            [
                (s * x, P.front(x, r) + 0.18, r, w)
                for x, r, w in [(26, 179, 0.04), (30, 184, 0.33), (31, 189, 0.15), (29, 192, 0.03)]
            ],
            P.crease,
            0.65,
        )
        P.line(
            "Windsor rim",
            [
                (s * (25.9 + 20.2 * cos(a)), 714.4 - 3.4 * cos(a), 145.5 + 20.12 * sin(a))
                for a in np.linspace(0, 2 * pi, 32, endpoint=False)
            ],
            P.brass,
            1.09,
            True,
        )
        P.line(
            "Temple",
            [
                (s * 46, 711, 142),
                (s * 55, 705, 141),
                (s * 70, 664, 140),
                (s * 71, 620, 142),
                (s * 68, 611, 149),
            ],
            P.brass,
            1.31,
        )
        P.oval("Hinge", (s * 49, 709, 141), (3, 1.82, 1.98), P.brass)
        if s == 1:
            P.line(
                "Saddle bridge",
                [(-6.55, 717, 140), (-3, 719, 138.5), (3, 719, 138.5), (6.55, 717, 140)],
                P.brass,
                1.41,
            )
    if who in ("Bob", "Pony"):
        x = s * (54.5 + P.ear_shift) - 1.75
        if who == "Bob":
            P.oval(
                "Pearl stud",
                (x, 639, 184),
                (4.35, 4.35, 4.35),
                P.material("Pearl", "fff4ef", 0.22, 0.45),
            )
        else:
            P.oval("Gold stud", (x, 639, 181), (2.5, 2.5, 2.5), P.brass)
            P.line("Filigree", [(x, 639, 181), (x, 639, 186), (x, 639, 190)], P.brass, 0.81)
            for i in range(5):
                a = i * 2 * pi / 5
                P.oval(
                    "Petal", (x + 2.47 * sin(a), 639, 190 + 2.47 * cos(a)), (1.82, 1.6, 1.96), P.brass
                )


def crown(P):
    # The temple notches leave room for the ears. Tuck the cut edge into
    # the head, shorter underneath the tied-up hair and the tenugui.
    senior = P.who == "Senior"
    crop = P.who in ("Host", "Pony")
    wscale = {"Senior": 1.09, "Host": 1.02, "Junior": 1, "Bob": 1, "Pony": 0.965}[P.who]
    a = np.linspace(-pi, pi, 120, endpoint=False)
    bottom = np.interp(
        abs(np.degrees(a)),
        [0, 22, 43, 58, 69, 81, 98, 110, 132, 158, 180],
        (
            [79, 81, 98, 120, 164, 142, 139, 167, 193, 196, 201]
            if crop
            else [79, 82, 96, 120, 161, 139, 137, 178, 202, 213, 218]
        ),
    )
    top = 31 if crop or senior else 25
    r = top + (bottom - top) * np.linspace(0, 1, 46)[:, None]
    w, f, b = P.profile(
        [
            (top, 0.6, 626, 624),
            (44, 43, 669, 581),
            (66, 66, 701, 553),
            (88, 75, 708, 544),
            (119, 76, 709, 541),
            (143, 68, 699, 549),
            (172, 57, 689, 564),
            (200, 42, 669, 588),
            (220, 28, 650, 615),
        ],
        r,
    )
    c = np.cos(a)
    grid = np.stack(
        [w * wscale * np.sin(a), 0.5 * (b + f + (f - b) * np.where(c > 0, abs(c) ** 0.77, c)), r], -1
    )
    edge = grid[-1] - [0, 625, 118]
    grid = np.concatenate((grid, [grid[-1] - edge * 0.035, grid[-1] - edge * 0.24]))
    o = P.panel("Hairline", grid, P.hair, smooth=1)
    o.modifiers.new("Undercut", "SOLIDIFY").thickness = 0.022


def sweep(P, paths, shade=0, depth=0.68, fibres=20):
    for i, path in enumerate(paths):
        P.lock(path, i + shade, depth, fibres)


def waves(P):
    # Short layered waves fanning out from the crown to the occiput.
    grey = P.who == "Senior"
    for i, a in enumerate(np.linspace(54, 306, 23) * pi / 180):

        def section(r, rad, tw, w):
            t = a + tw
            return (rad * sin(t) * (1.07 if grey else 1), 625 + rad * cos(t) * 1.1, r, w)

        end = np.interp(
            abs(a - pi) * 180 / pi, [0, 46, 70, 90, 109, 126], [216, 206, 183, 128, 134, 145]
        )
        end += 5 * sin(7 * a)
        for layer in range(2):
            z = end - 49 * layer
            root = 47 if layer else 94
            k = (-1 if a < pi else 1) * (0.24 if grey else 0.34)
            base = 1.01 if grey else 1.08
            path = [section(34 if layer else 64, 17 if layer else 49, -k * 0.8, 5)]
            for n, (u, w, tw) in enumerate(
                [
                    (0.0, 16, -0.37),
                    (0.34, 21, 0.47),
                    (0.7, 17, -0.21),
                    (0.89, 11, 0.21),
                    (1, 0.19, 0.74),
                ]
            ):
                r = root + (z - root) * u
                rad = np.interp(
                    r, [29, 47, 66, 87, 118, 143, 169, 200, 220], [11, 47, 66, 75, 77, 73, 65, 49, 32]
                )
                rad = (
                    rad * base + 5 * layer + 3.5 * cos(11 * a + 4 * u) + (7 if n == 4 and layer else 0)
                )
                path.append(section(r, rad, k * tw + 0.085 * cos(12 * a + 6 * u), w))
            P.lock(path, i + layer, 0.56, 12)


def junior(P):
    waves(P)
    sweep(
        P,
        [
            [
                (-18, 699, 60, 2),
                (-25, 675, 21, 20),
                (-8, 647, 16, 22),
                (24, 612, 24, 19),
                (43, 569, 60, 13),
                (50, 559, 88, 0.2),
            ],
            [
                (13, 704, 50, 8),
                (23, 685, 21, 22),
                (39, 654, 32, 19),
                (57, 634, 52, 16),
                (87, 591, 47, 0.14),
            ],
        ],
        1,
    )
    for s in (-1, 1):
        for i in range(4):
            z = [36, 52, 72, 95][i] + (6 if s < 0 else 0)
            sweep(
                P,
                [
                    [
                        (s * 14, 685, z + 6, 4),
                        (s * (43 + 5 * i), 689 - i * 3, z - 12, 17),
                        (s * (56 + 5 * i), 680 - i * 4, z + 16, 17),
                        (s * (76 + 5 * i), 659 - i * 6, z + 32 - i * 3, 13),
                        (s * (93 + sin(i * 2 + 1) * 7), 628, z + 17, 6),
                        (s * (91 + i * 3), 610, z - 3, 0.19),
                    ]
                ],
                i,
                0.59,
            )
    sweep(
        P,
        [
            [
                (-7, 677, 73, 3),
                (-16, 697, 27, 18),
                (15, 680, 8, 20),
                (44, 646, 30, 18),
                (67, 636, 22, 4),
                (71, 634, 14, 0.1),
            ],
            [
                (-13, 699, 81, 7),
                (-13, 719, 43, 19),
                (12, 715, 30, 23),
                (31, 710, 56, 22),
                (49, 705, 88, 19),
                (74, 692, 97, 10),
                (88, 674, 81, 0.15),
            ],
            [
                (-11, 705, 76, 5),
                (-35, 714, 42, 19),
                (-51, 711, 80, 20),
                (-61, 698, 111, 16),
                (-83, 669, 119, 7),
                (-90, 653, 106, 0.18),
            ],
            [
                (-23, 708, 67, 4),
                (-46, 706, 94, 10),
                (-53, 699, 129, 8),
                (-70, 684, 145, 6),
                (-79, 665, 143, 0.15),
            ],
            [
                (-11, 709, 75, 3),
                (8, 728, 44, 11),
                (23, 724, 64, 13),
                (10, 722, 96, 5),
                (9, 715, 113, 3),
                (14, 711, 130, 0.13),
            ],
            [
                (5, 718, 58, 3),
                (35, 722, 70, 14),
                (42, 716, 92, 11),
                (60, 703, 113, 10),
                (80, 685, 112, 7),
                (84, 675, 104, 0.14),
            ],
            [(24, 712, 95, 0.3), (42, 708, 123, 9), (66, 685, 136, 8), (81, 669, 131, 0.15)],
        ],
        2,
    )
    sweep(
        P,
        [
            [
                (-7, 707, 72, 2),
                (-34, 719, 26, 8),
                (-53, 712, 61, 7),
                (-79, 688, 87, 3),
                (-88, 679, 73, 0.13),
            ],
            [(-10, 690, 36, 1), (-21, 689, 7, 3), (7, 680, 9, 3), (45, 663, 28, 0.2)],
            [(19, 719, 59, 0.2), (23, 729, 84, 2), (10, 716, 106, 2), (16, 710, 121, 0.1)],
        ],
        3,
        0.78,
        12,
    )


def style(P):
    crown(P)
    {"Junior": junior, "Senior": senior, "Bob": bob, "Pony": pony, "Host": host}[P.who](P)


def senior(P):
    waves(P)
    # A low silver part above the left temple, with a lifted white ridge.
    for s in (-1, 1):
        for i in range(5):
            z = 55 + 15 * i
            sweep(
                P,
                [
                    [
                        (s * 29, 685, z - 9, 5),
                        (s * 56, 694, z - 15, 17),
                        (s * 75, 664, z - 5, 17),
                        (s * 84, 615, z + 2, 17),
                        (s * 69, 581, z + 29, 10),
                        (s * 52, 557, z + 35, 0.13),
                    ]
                ],
                i,
                0.54,
            )
    sweep(
        P,
        [
            [
                (27, 685, 87, 5),
                (21, 687, 43, 26),
                (0, 664, 22, 25),
                (-38, 645, 40, 28),
                (-72, 638, 65, 6),
                (-79, 630, 47, 0.17),
            ],
            [
                (18, 703, 80, 4),
                (7, 717, 44, 19),
                (-21, 709, 31, 23),
                (-45, 708, 47, 23),
                (-56, 688, 78, 18),
                (-72, 664, 76, 12),
                (-88, 656, 57, 0.1),
            ],
            [
                (6, 708, 79, 2),
                (-10, 721, 52, 15),
                (-32, 717, 61, 17),
                (-48, 709, 87, 15),
                (-70, 693, 91, 13),
                (-83, 677, 82, 5),
                (-86, 671, 69, 0.15),
            ],
            [
                (26, 697, 82, 3),
                (35, 701, 53, 15),
                (59, 687, 55, 18),
                (68, 661, 79, 17),
                (84, 626, 96, 0.17),
            ],
            [
                (-36, 701, 88, 1),
                (-51, 693, 112, 11),
                (-64, 671, 126, 11),
                (-66, 657, 152, 5),
                (-63, 654, 162, 0.18),
            ],
            [
                (38, 694, 89, 0.6),
                (51, 698, 108, 12),
                (65, 670, 121, 12),
                (64, 656, 153, 5),
                (62, 652, 159, 0.19),
            ],
        ],
        1,
        0.61,
    )
    for s in (-1, 1):
        sweep(
            P,
            [
                [
                    (s * 43, 692, 86, 1),
                    (s * 67, 691, 104, 12),
                    (s * 84, 653, 100, 15),
                    (s * 88, 606, 88, 13),
                    (s * 79, 578, 114, 0.18),
                ],
                [
                    (s * 52, 691, 105, 1),
                    (s * 67, 668, 125, 9),
                    (s * 86, 624, 121, 13),
                    (s * 84, 599, 123, 11),
                    (s * 69, 577, 150, 0.13),
                ],
                [
                    (s * 53, 680, 92, 1),
                    (s * 69, 670, 112, 7),
                    (s * 92, 633, 112, 5),
                    (s * 93, 614, 91, 0.2),
                ],
            ],
            2,
            0.62,
        )
    for i in range(3):
        sweep(
            P,
            [
                [
                    (-6 + 8 * i, 714, 71, 1),
                    (-23 + 9 * i, 718, 37, 5),
                    (-40, 715, 49 + 7 * i, 6),
                    (-52, 697, 82 + 6 * i, 6),
                    (-78, 680, 85 + 7 * i, 4),
                    (-89, 661, 67 + 5 * i, 0.09),
                ]
            ],
            3,
            0.67,
            12,
        )


def bob(P):
    # Graduated nape, a broad bell at the ears and a few turned-in ends.
    for i, a in enumerate(np.linspace(100, 260, 15) * pi / 180):
        s = 1 if a < pi else -1
        z = 230 + 6 * cos(3 * a) + 5 * sin(9 * a)
        k = 0.095 * sin(4 * a) + 0.055

        def section(r, rad, t, w):
            return (rad * sin(a + t) - 7 * max(0, 1 - r / 97), 625 + 1.1 * rad * cos(a + t), r, w)

        sweep(
            P,
            [
                [
                    section(35, 4, -s * 0.32, 3),
                    section(25, 33, -s * 0.26, 20),
                    section(54, 64, -s * 0.21, 23),
                    section(113, 79, k, 21),
                    section(154, 98, k * 0.65, 23),
                    section(196, 96, k * 0.41, 21),
                    section(z - 12, 72, -k, 17),
                    section(z, 48, -k + 0.08 * s, 10),
                    section(z - 9, 37, -k - 0.18 * s, 0.12),
                ]
            ],
            i,
            0.77,
            16,
        )
    sweep(
        P,
        [
            [
                (-8, 651, 36, 4),
                (5, 680, 24, 24),
                (40, 689, 42, 24),
                (60, 694, 91, 21),
                (74, 674, 136, 19),
                (99, 640, 157, 15),
                (99, 615, 199, 11),
                (69, 613, 214, 0.14),
            ],
            [
                (-8, 655, 37, 3),
                (-35, 675, 26, 24),
                (-50, 684, 71, 23),
                (-60, 680, 123, 20),
                (-98, 642, 147, 14),
                (-106, 614, 173, 12),
                (-89, 605, 206, 0.1),
            ],
            [
                (-7, 668, 32, 4),
                (-18, 697, 50, 18),
                (-28, 713, 86, 16),
                (-43, 698, 112, 11),
                (-75, 668, 141, 10),
                (-96, 638, 174, 6),
                (-93, 609, 199, 0.2),
            ],
            [
                (-6, 673, 30, 3),
                (13, 700, 43, 23),
                (33, 712, 83, 19),
                (48, 698, 114, 11),
                (70, 663, 141, 11),
                (96, 619, 166, 0.3),
            ],
            [
                (-8, 678, 31, 3),
                (-4, 709, 50, 14),
                (0, 721, 92, 11),
                (14, 714, 124, 7),
                (33, 703, 127, 0.15),
            ],
            [
                (-7, 684, 34, 4),
                (-14, 709, 62, 7),
                (-15, 716, 91, 4),
                (-8, 712, 115, 3),
                (1, 709, 129, 0.09),
            ],
            [
                (-7, 669, 36, 3),
                (10, 704, 53, 11),
                (20, 720, 89, 11),
                (31, 712, 110, 6),
                (48, 699, 122, 0.22),
            ],
        ],
        2,
    )
    for s in [-1, 1]:
        sweep(
            P,
            [
                [
                    (-10, 659, 35, 2),
                    (44 * s, 651, 23, 22),
                    (70 * s, 642, 74, 26),
                    (87 * s, 626, 108, 23),
                    (97 * s, 596, 152, 24),
                    (98 * s, 594, 191, 17),
                    (78 * s, 611, 209, 0.21),
                ],
                [
                    (3, 647, 49, 2),
                    (53 * s, 685, 48, 20),
                    (63 * s, 681, 104, 21),
                    (82 * s, 652, 134, 16),
                    (98 * s, 614, 153, 0.12),
                ],
            ],
            1,
            0.72,
        )
        sweep(
            P,
            [
                [
                    (52 * s, 688, 124, 1),
                    (81 * s, 654, 141, 10),
                    (97 * s, 629, 195, 13),
                    (72 * s, 620, 222, 9),
                    (48 * s, 624, 207, 0.14),
                ],
                [(46 * s, 677, 115, 1), (57 * s, 664, 138, 8), (51 * s, 656, 163, 0.03)],
                [
                    (21 * s, 690, 54, 1),
                    (55 * s, 691, 86, 3),
                    (75 * s, 675, 136, 3),
                    (108 * s, 645, 151, 2),
                    (106 * s, 621, 194, 0.06),
                ],
            ],
            2,
            0.56,
            12,
        )


def pony(P):
    # Part to tie. Use one flow for the crown and swept temple above each ear.
    for s in (-1, 1):
        for i in range(6):
            z = 66 + 10 * i
            sweep(
                P,
                [
                    [
                        (s * (6 + i * 8), 689 - i * 2, z, 3),
                        (s * (21 + i * 8), 679 - i * 3, z - 25, 18),
                        (s * (32 + i * 8), 635, z - 36 + 3 * i, 20),
                        (s * (34 + i * 8), 578, z - 28 + 4 * i, 16),
                        (s * 16, 549, 65 + 6 * i, 11),
                        (s * 6, 539, 82, 0.18),
                    ]
                ],
                i,
                0.52,
                16,
            )
        for i in range(4):
            sweep(
                P,
                [
                    [
                        (s * 40, 610, 193 - 6 * i, 0.5),
                        (s * (46 + i * 7), 580, 181 - i * 14, 14),
                        (s * (38 + i * 8), 554, 147 - 10 * i, 16),
                        (s * 21, 534, 107 - i * 5, 13),
                        (0, 541, 80, 0.27),
                    ]
                ],
                i,
            )
        sweep(
            P,
            [
                [
                    (s * 47, 680, 113, 2),
                    (s * 56, 666, 144, 5),
                    (s * 64, 656, 166, 3.7),
                    (s * 63, 661, 192, 2.8),
                    (s * 47, 677, 208, 1.75),
                    (s * 45, 669, 225, 0.13),
                ],
                [(s * 50, 672, 117, 1), (s * 66, 659, 129, 4), (s * 77, 629, 139, 0.13)],
                [
                    (s * 57, 664, 140, 0.1),
                    (s * 69, 660, 165, 1.2),
                    (s * 59, 673, 196, 0.3),
                    (s * 48, 673, 208, 0.12),
                ],
            ],
            1,
            0.74,
        )
    sweep(
        P,
        [
            [
                (-12, 675, 67, 6),
                (-38, 704, 45, 18),
                (-51, 696, 84, 17),
                (-60, 674, 120, 14),
                (-79, 629, 110, 10),
                (-74, 601, 90, 0.18),
            ],
            [
                (-15, 688, 79, 5),
                (-18, 702, 37, 20),
                (4, 676, 18, 20),
                (30, 644, 27, 18),
                (56, 614, 38, 12),
                (42, 565, 66, 0.4),
            ],
            [
                (-12, 700, 75, 3),
                (-12, 718, 43, 14),
                (18, 709, 42, 21),
                (43, 698, 65, 16),
                (62, 677, 104, 15),
                (77, 649, 116, 0.19),
            ],
            [
                (-14, 704, 74, 2),
                (-6, 719, 55, 12),
                (13, 716, 63, 13),
                (20, 719, 103, 9),
                (36, 704, 128, 4),
                (43, 701, 129, 0.08),
            ],
            [
                (-19, 704, 73, 3),
                (-42, 712, 79, 12),
                (-45, 698, 119, 11),
                (-68, 683, 146, 6),
                (-81, 656, 129, 0.12),
            ],
            [
                (11, 719, 66, 1),
                (38, 712, 72, 13),
                (52, 703, 114, 14),
                (80, 671, 132, 6),
                (78, 650, 161, 0.12),
            ],
        ],
        2,
    )
    sweep(
        P,
        [
            [
                (-17, 697, 55, 1),
                (-5, 675, 17, 17),
                (10, 626, 24, 17),
                (1, 578, 29, 13),
                (0, 545, 71, 0.4),
            ],
            [
                (6, 675, 59, 1),
                (14, 679, 30, 16),
                (32, 641, 23, 19),
                (38, 603, 35, 17),
                (12, 555, 68, 0.17),
            ],
        ],
        2,
    )
    P.oval("Elastic", (0, 535, 82), (24, 16, 23), P.brow)
    # Offset the hanging mass outboard, allowing an air gap at the nape.
    for i, a in enumerate(np.linspace(0, 2 * pi, 12, endpoint=False)):
        x = sin(a) * 41
        y = cos(a) * 39
        z = 281 + 28 * sin(3 * a) - 17 * cos(a)
        sweep(
            P,
            [
                [
                    (0, 539, 78, 6),
                    (x * 0.48, 518, 37 + 13 * cos(a), 18),
                    (x * 0.87 - 24, 471 + 11 * cos(a), 62, 26),
                    (x - 37, 492 + y, 108, 22),
                    (x - 72 + 17 * sin(4 * a), 485 + y + 16 * cos(2 * a), 148, 23),
                    (x - 46 - 18 * sin(4 * a), 495 + y - 18 * cos(2 * a), 193, 21),
                    (x - 83 + 16 * sin(4 * a), 493 + y + 9 * cos(2 * a), 230, 19),
                    (x - 65, 494 + y, z - 9, 15),
                    (x - 94, 498 + y, z + 7, 5),
                    (x - 107, 498 + y, z - 5, 0.13),
                ]
            ],
            i,
            0.73,
            18,
        )


def host(P):
    # Lay successive rings of stubble behind the upper edge of the towel.
    # Only the tips approach the band. A shorter inner row fills the crown.
    for layer, n in enumerate([23, 19, 16, 12, 8]):
        for i, a in enumerate(np.linspace(0, 2 * pi, n, endpoint=False) + layer * 0.41):
            c = cos(a)
            r = [73, 68, 58, 42, 22][layer]
            h = [84 - 29 * c, 66 - 20 * c, 48 - 12 * c, 35 - 4 * c, 30][layer]
            dz = P.rng.uniform(9, 21)
            tw = P.rng.uniform(-0.35, 0.15)
            scale = P.rng.uniform(0.75, 1.2)

            def p(radius, z, w, t=0):
                return (radius * sin(a + t) - layer, 625 + radius * cos(a + t) * 1.055, z, w * scale)

            path = [
                p(r - 13, h + 18, 0.6),
                p(r - 5, h + 8, 11),
                p(r + 1, h, 13, tw * 0.31),
                p(r + 5, h - dz * 0.57, 9, tw * 0.68),
                p(r + 11, max(8, h - dz), 0.08, tw),
            ]
            P.lock(path, i + layer, 0.76, 8)
    for i, a in enumerate(np.linspace(1.45, 4.83, 17)):
        c, s = cos(a), sin(a)
        path = [
            (60 * s, 625 + 60 * c, 112, 1),
            (70 * s, 625 + 75 * c, 125, 12),
            (63 * s, 625 + 70 * c, 150, 17),
            (55 * s, 625 + 65 * c, 180 - 39 * s * s, 9),
            (43 * s, 625 + 44 * c, 201 - 71 * s * s, 0.3),
        ]
        P.lock(path, i, 0.59, 9)
    cloth = P.material("Terry cotton", "fff8f3", 0.79, 0.12)
    nt = cloth.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 98
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.61
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    a = np.linspace(0, 2 * pi, 152, endpoint=False)
    for row in [-1, 1]:
        grids = []
        for t in np.linspace(0, 2 * pi, 24, endpoint=False):
            radius = 86 + 9 * cos(t) + 1.4 * np.cos(9 * a + t) - 13 * np.maximum(0, np.cos(a)) ** 2
            r = 102 - 30 * np.cos(a) + 5.1 * row + 7.1 * sin(t) + 1.9 * np.sin(5 * a + row * 0.6)
            grids.append(np.stack([radius * np.sin(a), 625 + (radius + 6) * np.cos(a), r], 1))
        # Close around both directions. A loft with open ends cuts a slit
        # through both hems at the centre of the forehead.
        points = np.transpose(grids, (1, 0, 2)).reshape(-1, 3)
        faces = []
        for j in range(len(a)):
            for i in range(24):
                q = j * 24 + i
                b = j * 24 + (i + 1) % 24
                faces.append((q, b, (b + 24) % len(points), (q + 24) % len(points)))
        P.mesh("Tenugui / rolled hem", points, faces, cloth, smooth=1)
    for sign, x in [(-1, 77), (1, 85)]:
        P.oval("Towel knot", (x, 666, 89), (9, 10, 14), cloth, sign * 0.54)
    for i, dz in enumerate([-1, 0.27, 1.1]):
        rows = []
        a = np.linspace(0, 2 * pi, 28, endpoint=False)
        for t in np.linspace(0, 1, 24):
            x = 81 + 43 * t - (10 if i == 0 else 0) * t**4
            depth = 659 + 8 * t - 7 * i + np.sin(a) * (4 + 4 * t) + np.cos(a * 3) * 2.74
            off = (7 + 8 * t) * np.cos(a) * (1 - t**16) ** 0.5
            rows.append(np.stack([x - off * dz * 0.69, depth, 89 + dz * (37 * t + 7 * t * t) + off], 1))
        P.panel("Towel fan", rows, cloth, caps=True, smooth=1)

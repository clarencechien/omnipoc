"""Re-light and dress both sides of the pub. The same window patterns and
lantern hardware are visible from the table and from the back of the room.
"""

import bpy
import os
from pathlib import Path
from math import pi, cos, sin
import numpy as np
from scenery import Parts, excise, paint, wood, luminous, material, col, mix, vec, zr, label
from shapes import setv

ROOT = Path(__file__).resolve().parent


def letters(s, words, mat, pos, size, angle=0.0, gap=0.93):
    font = Path(os.getenv("KANPAI_FONTS", "/usr/share/fonts/opentype/noto")) / "NotoSansCJK-Bold.ttc"
    if not font.exists():
        return
    k = "Typography | Noto"
    face = bpy.data.fonts.get(k)
    if not face:
        face = bpy.data.fonts.load(str(font))
        face.name = k
    text = bpy.data.curves.new("Sake | " + words, "FONT")
    text.font = face
    text.align_x = "CENTER"
    text.align_y = "CENTER"
    text.body = "\n".join(words)
    text.size = size
    text.resolution_u = 3
    text.space_line = gap
    text.materials.append(mat)
    obj = bpy.data.objects.new(words, text)
    obj.location = pos
    obj.rotation_euler = (pi / 2, 0, angle)
    s.collection.objects.link(obj)
    return obj


def lanterns(s):
    rib = material("Carbon bamboo", "471b19", 0.403, 0.262)
    wood = material("Urushi", "23111b", 0.229, 0.387, coat=0.19)
    seal = material("Brass eye", "d18432", 0.257, 0.358, metal=0.716)
    paper = luminous("Washi", "d93510", 4.732, True)
    red = material("Braid", "b01b21", 0.744, 0.142)
    p = Parts()
    designs = [
        (-3.62, 2.20, 2.21, 1.0),
        (-1.91, 2.16, 2.335, 0.95),
        (0.038, 2.231, 2.443, 1.03),
        (3.049, 2.13, 2.213, 1.08),
    ]
    if s.name == "11":
        designs.extend(
            [
                (-1.716, -2.226, 2.007, 0.855),
                (-0.202, -2.562, 2.067, 0.777),
                (1.556, -2.123, 2.12, 0.977),
            ]
        )
    for x, y, z, k in designs:
        p.local((x, y, z))
        # Closely spaced paper bellows dipping between the bamboo ribs.
        t = np.linspace(-1, 1, 137)[:, None]
        a = np.arange(72)[None] * 2 * pi / 72
        r = (0.213 * (1.0 - 0.638 * t**2) ** 0.511 + 0.00227 * np.cos(17 * pi * t)) * k
        z0 = 0.249 * k * t
        q = vec(r * np.cos(a), r * np.sin(a), z0)
        hot = np.exp(-((t * 1.573) ** 2)) * (0.864 + 0.121 * np.cos(3 * a + 1.44))
        tone = mix(col("831505"), col("ff2801"), hot)
        tone = mix(tone, col("ffca53"), 0.294 * hot**2.82)
        tone *= 1.0 + 0.217 * np.cos(17 * pi * t[..., None])
        p.panel(paper, q, color=tone)
        for i in range(17):
            a = (i - 8) / 8.5
            r = 0.213 * (1.0 - 0.638 * a * a) ** 0.511
            p.ring(rib, (0, 0, 0.249 * a * k), (r + 0.00218) * k, 0.00349 * k, 48, 6)
        for sign in [-1, 1]:
            rows = (
                np.array(
                    [
                        [0.231, 0.142],
                        [0.239, 0.145],
                        [0.245, 0.143],
                        [0.246, 0.132],
                        [0.264, 0.128],
                        [0.266, 0.129],
                        [0.268, 0.124],
                        [0.269, 0.101],
                        [0.263, 0.008],
                    ]
                )
                * k
            )
            rows[:, 0] *= sign
            p.lathe(wood, rows[::sign], n=56)
            p.ring(seal, [0, 0, sign * 0.249 * k], 0.134 * k, 0.00219 * k)
        p.rod(wood, [0, 0, 0.241 * k], [0, 0, 3.31 - z], 0.008, 12)
        p.rod(seal, [0, 0, -0.291 * k], [0, 0, -0.26 * k], 0.008, 9)
        p.oval(red, [0, 0, -0.302 * k], [0.013, 0.013, 0.021], 12, 9)
        p.lathe(red, [(-0.367 * k, 0.014), (-0.359 * k, 0.017), (-0.298 * k, 0.007)], n=18)
    p.bake("Paper lanterns")


def shelves(s, items):
    rng = np.random.default_rng(46831)
    p = Parts()
    gold = material("Gold leaf", "ffb853", 0.31, 0.486, metal=0.726)
    white = material("Kozo", "ead4ac", 0.719, 0.08)
    ink = material("Black ink", "2d1b1a", 0.708, 0.132)
    red = material("Vermilion", "bd2418", 0.682, 0.101)
    pigments = [
        white,
        material("Sakura", "dda288"),
        material("Mustard label", "d6a552"),
        material("Navy label", "273449"),
        material("Ochre label", "b66631"),
    ]
    drinks = [
        "七福",
        "山風",
        "春霞",
        "朝月",
        "山桜",
        "冬空",
        "青海",
        "雪花",
        "星野",
        "新酒",
        "灯",
        "梅酒",
        "光",
    ]
    mats = [
        material("Sake | " + str(j), color, 0.222, 0.353, coat=0.297)
        for j, color in enumerate(
            ["513322", "1f3b31", "0f232b", "2b1c18", "40301c", "38180e", "23343d"]
        )
    ]
    for i, bottle in enumerate(sorted(items, key=lambda a: a.name)):
        root = np.asarray(bottle.matrix_world.translation)
        body = next(x for x in bottle.children if label(x) == "Bottle")
        paint(body, mats[rng.integers(len(mats))])
        paper = next(x for x in bottle.children if label(x) == "Cylinder" and x.dimensions.x > 0.08)
        h = paper.dimensions.z
        center = np.asarray(paper.matrix_world.translation)
        x, y, z = center
        scale = body.dimensions.x / 2
        tone = pigments[rng.choice(len(pigments), p=[0.451, 0.162, 0.105, 0.169, 0.113])]
        text = white if tone == pigments[3] else ink
        paint(paper, tone)
        for o in bottle.children:
            if label(o) == "Panel":
                o.hide_render = True
        p.local(center)
        theta = rng.uniform(-0.294, 0.282)
        o = np.array([sin(theta), -cos(theta), 0]) * scale * 1.067
        letters(s, drinks[(7 * i + 2) % len(drinks)], text, center + o, 0.0584, theta, 1.06)
        for j in [-0.461, 0.427]:
            p.ring(gold, (0.0, 0.0, h * j), scale * 1.02, 0.00167, n=32)
        p.box(red, o + zr(theta) @ [-0.027, 0.004, -0.037], (0.011, 0.001, 0.014), zr(theta))
        p.ring(gold, (0.0, 0.0, root[2] + body.dimensions.z - 0.046 - z), 0.030, 0.00238, n=26)
    p.bake("Brewery marks")


def windows(p, finish, glow, rng, start, end, depth, z0, z1):
    width = end - start
    for j, x in enumerate(np.arange(start, end, 0.135)):
        base = rng.uniform(z0 - 0.085, z0 + 0.198)
        h = rng.uniform(0.551, z1 - z0 + 0.031)
        p.box(finish, [x, depth, base + h * 0.5], [0.133, 0.017, h])
        for x2 in [-0.045, -0.013, 0.023, 0.045]:
            lit = rng.uniform(0.2, 0.7)
            kind = rng.choice([0, 1, 1, 2, 3])
            for i, z in enumerate(np.arange(base + 0.065, min(base + h - 0.015, z1), 0.0417)):
                if rng.random() > lit:
                    continue
                color = col(
                    ["6db9ff", "80b7f5", "ffe18d", "ffa843"][
                        kind if rng.random() > 0.223 else rng.integers(4)
                    ]
                )
                gain = 2.0 ** rng.uniform(-1.245, 1.736)
                p.box(
                    glow,
                    [x + x2, depth + 0.0095, z],
                    [0.009 + 0.016 * rng.random(), 0.004, 0.016],
                    color=color * gain,
                )
        if j % 3 == 1:
            p.box(glow, [x, depth, base + h + 0.005], [0.006, 0.006, 0.016], color=col("e92927") * 2.0)
    return p


def rear(s):
    """Back window, banquette and golden light on the other side of the room."""
    rng = np.random.default_rng(773)
    z = Parts()
    rail = wood("Mukudori", "3b1616", "934622", (1.12, 32.0, 56.32))
    vertical = wood("Cedar screen", "462225", "a5542d", (64.0, 46.0, 1.74))
    seat = material("Upholstery", "632120", 0.579, 0.284, bump=(133, 0.29, 0.00026))
    brass = material("Gilt", "bc672e", 0.279, 0.313, metal=0.6)
    dark = material("Wenge", "2a1820", 0.267, 0.318)
    blue = luminous("Beyond | indigo", "14294e", 1.029)
    office = luminous("Buildings", "0e1c39", 0.73)
    light = luminous("Beyond | lights", "ffbc48", 6.391, True)
    wall = material("Plaster", "6b2622", 0.792, 0.16)
    z.box(wall, [0, -2.93, 1.63], [9.2, 0.11, 3.26])
    z.box(dark, [0, -2.806, 0.467], [9.12, 0.16, 0.927])
    z.box(rail, [0, -2.619, 0.94], [9.12, 0.367, 0.081])
    for a in range(-8, 9):
        z.box(seat, [0.392 * a, -2.539, 0.681], [0.388, 0.113, 0.459])
        z.box(seat, [0.392 * a, -2.313, 0.44], [0.388, 0.58, 0.093])
    for x in [-3.288, -1.753, -0.286, 1.673, 3.182]:
        z.box(dark, [x, -2.616, 1.62], [0.115, 0.271, 3.24])
        z.box(brass, [x, -2.475, 1.282], [0.128, 0.024, 0.023])
    z.bake("Banquette", edge=0.013)
    for x in np.arange(-4.18, 4.21, 0.117):
        if -1.732 < x < 1.635:
            continue
        z.box(vertical, [x, -2.721, 1.786], [0.045, 0.165, 1.616])
    for x in np.arange(-1.68, 1.64, 0.243):
        z.box(rail, [x, -2.566, 1.799], [0.022, 0.082, 1.78])
    for h in [1.122, 1.751, 1.803, 2.367]:
        z.box(rail, [0.0, -2.612, h], [8.52, 0.072, 0.036])
    z.box(blue, [-0.069, -2.842, 1.717], [3.323, 0.044, 1.696])
    windows(z, office, light, rng, -1.641, 1.609, -2.791, 0.937, 2.481)
    z.bake("Night streets", flat=True)
    # Interest between the actors, not directly on their eyes.
    light = luminous("Warm dots", "ffcd6c", 14.0, True)
    z.local()
    for x, y, h in [
        (rng.uniform(-3.6, 3.6), rng.uniform(-2.51, -2.358), rng.uniform(1.11, 2.42)) for i in range(67)
    ]:
        z.oval(
            light,
            (x, y, h),
            rng.uniform(0.004, 0.017),
            7,
            6,
            color=col("ffca74") * rng.uniform(0.9, 3.11),
        )
    z.bake("Lights outside")
    candle = material("Bronze", "714130", 0.34, 0.261, metal=0.461)
    lamp = luminous("Paper shade", "ffb54c", 5.86)
    for x in [-2.128, -0.131, 2.028]:
        z.local([x, -2.503, 0.962])
        z.lathe(candle, [(0, 0.096), (0.022, 0.101), (0.03, 0.09)])
        z.lathe(lamp, [(0.029, 0.077), (0.267, 0.077)])
        for j in [0.037, 0.121, 0.241, 0.263]:
            z.ring(candle, (0, 0, j), 0.077, 0.0034)
        for theta in np.arange(8) * pi / 4:
            z.rod(
                candle,
                [0.077 * cos(theta), 0.077 * sin(theta), 0.02],
                [0.077 * cos(theta), 0.077 * sin(theta), 0.279],
                0.003,
            )
        z.lathe(candle, [(0.266, 0.094), (0.282, 0.097), (0.287, 0.081)])
    z.bake("Sill lights")


def finish_room(s, objects):
    """Reflect the practicals in uneven cedar boards and the serving table."""
    for ob in objects:
        if ob.type == "MESH" and label(ob) == "Floor":
            ob.hide_render = True
            ob.hide_set(True)
    boards = Parts()
    rng = np.random.default_rng(35781)
    tones = [
        ("44191d", "914627"),
        ("3d1c21", "974828"),
        ("501e14", "9f552b"),
        ("4b1b1b", "894029"),
        ("40161a", "9f5031"),
    ]
    woodwork = [
        wood("Sugi | " + str(i), low, hi, (0.979, 54.21, 26.0), 0.244 + 0.016 * i)
        for i, (low, hi) in enumerate(tones)
    ]
    for o in woodwork:
        bs = o.node_tree.nodes.get("Principled BSDF")
        setv(bs, Specular_IOR_Level=0.296, Coat_Weight=0.264, Coat_Roughness=0.245)
    edge = material("Wax joint", "2e1311", 0.442, 0.139)
    boards.box(edge, (0.0, 0.0, -0.041), (9.2, 10.1, 0.051))
    for j in range(-31, 32):
        x = -5.2 - rng.uniform(0.0, 2.94)
        while x < 4.62:
            length = rng.uniform(1.746, 2.89)
            tone = woodwork[int(rng.integers(len(woodwork)))]
            boards.box(tone, (x + length * 0.5, j * 0.164, -0.017), (length - 0.00069, 0.16357, 0.034))
            x += length
    boards.bake("Tavern | cedar floor", edge=0.00074)
    service = wood("Lacquered chestnut", "67301d", "b3632f", (3.33, 94.7, 4.03), 0.267)
    bs = service.node_tree.nodes.get("Principled BSDF")
    setv(bs, Specular_IOR_Level=0.347, Coat_Weight=0.331, Coat_Roughness=0.254)
    bs.location = (182, 243)
    for ob in objects:
        if ob.type == "MESH" and (
            label(ob) in ("Seat", "Tabletop")
            or (label(ob) == "Panel" and abs(ob.location.z - 0.96) < 0.013 and ob.dimensions.x > 1.0)
        ):
            paint(ob, service)
    # Hidden warm strips light the timber and break up the outer silhouettes.
    from studio import lamp

    lamp(
        s,
        "Bar recess",
        (-2.45, 1.842, 2.087),
        (-2.312, 2.574, 1.09),
        69.0,
        (1.953, 0.057),
        (1.0, 0.471, 0.126),
    )
    lamp(
        s,
        "Counter light",
        (-2.021, 0.928, 1.794),
        (-2.417, 1.306, 0.906),
        19.0,
        (1.37, 0.126),
        (1.0, 0.432, 0.098),
    )
    lamp(
        s,
        "Back window",
        (1.4, 2.05, 2.89),
        (1.0, -0.022, 0.061),
        83.1,
        (1.2, 0.08),
        (0.367, 0.583, 1.0),
    )
    if s.name == "11":
        lamp(
            s,
            "Sill",
            (-0.194, -2.114, 1.31),
            (-0.176, -2.536, 0.727),
            14.2,
            (0.68, 0.219),
            (1.0, 0.361, 0.106),
        )
    else:
        lamp(
            s,
            "Tungsten",
            (2.51, 0.97, 1.69),
            (1.892, 0.839, 0.116),
            21.0,
            (0.134, 0.751),
            (1.0, 0.432, 0.182),
        )


def pub(s, company):
    old = company.old
    bottles = [o for o in old if label(o) == "Tokkuri"]
    shelves(s, bottles)
    finish_room(s, old)
    for ob in old:
        if label(ob) in (
            "Chochin",
            "Hashi",
            "Chopstick rest",
            "Aizome",
            "Karaage",
            "Izakaya small plates",
        ):
            continue
        if ob.type != "MESH":
            continue
        if (
            abs(ob.location.y - 1.831) < 0.021
            and min(abs(ob.location.x - u) for u in (-1.91, 0.038, 3.05)) < 0.301
        ):
            ob.hide_render = True
        if label(ob) == "Rod" and ob.dimensions.z > 0.53 and abs(ob.location.y - 2.2) < 0.016:
            ob.hide_render = True
    for m in tuple(bpy.data.materials):
        if not m.use_nodes:
            continue
        bs = m.node_tree.nodes.get("Principled BSDF")
        if bs is None:
            continue
        if m.name.startswith("Window |"):
            setv(bs, Emission_Strength=3.683)
        if m.name.startswith("Festoon |"):
            setv(bs, Emission_Strength=10.3)
        if m.name.startswith("Panel | 0x192b54"):
            setv(bs, Base_Color=(*col("0d1e43"), 1.0))
    if s.name == "11":
        seats = [o for o in old if label(o) == "Stool" and abs(o.location.x) < 1.0]
        for a in company.actors.values():
            if not a.take.seated:
                continue
            pos = a.take.world[0, :2, 3]
            seat = min(seats, key=lambda o: np.linalg.norm(np.asarray(o.location[:2]) - pos))
            seat.location[:2] = pos
            seats.remove(seat)
        rear(s)
    erase = [
        o
        for o in old
        if label(o)
        in ("Chochin", "Hashi", "Chopstick rest", "Aizome", "Karaage", "Izakaya small plates")
    ]
    company.old = old - set(erase) - {c for o in erase for c in o.children_recursive}
    excise(erase)
    lanterns(s)
    if s.name == "11":
        from snacks import service

        service(s, company)

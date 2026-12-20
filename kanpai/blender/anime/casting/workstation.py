"""Office props. The keycaps remain separate contact targets with their original animation."""

from pathlib import Path
from math import pi
import numpy as np
import bpy
import os, sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ModuleNotFoundError:
    # Blender from blender.org may use a private Python installation.
    # Only supply wheels built for that Python version.
    if not os.getenv("KANPAI_LIB"):
        raise ImportError("Provide Pillow for Blender in KANPAI_LIB")
    sys.path.append(os.environ["KANPAI_LIB"])
    from PIL import Image, ImageDraw, ImageFont
from scenery import Parts, material, col, geom, vec, paint, excise, luminous, label
from joints import xr


def rounded(bound, rad, n=8):
    # Start at the lower-right corner and go counter-clockwise.
    xx, yy = bound
    a = np.arange(4)[:, None] * pi / 2
    b = (a + np.linspace(-pi / 2, 0, n)[None]).ravel()
    ctr = (a[:, 0] - pi / 4).repeat(n)
    return (
        np.sqrt(2) * np.cos(ctr) * (xx - rad) + rad * np.cos(b),
        np.sqrt(2) * np.sin(ctr) * (yy - rad) + rad * np.sin(b),
    )


def slab(p, m, center, size, r, corner, rotation=None, n=6):
    x, y, h = np.asarray(size) * 0.5
    r = min(r, x, y)
    frac = np.linspace(0, pi / 2, 5)
    edge = np.c_[h - corner + corner * np.sin(frac), corner * (1 - np.cos(frac))]
    edge = np.vstack((edge[::-1] * [-1, 1], edge))

    def layer(z, d):
        a, b = rounded([x - d, y - d], max(0.00033, r - d), n)
        return vec(a, b, z)

    q = np.stack([layer(*a) for a in edge])
    if rotation is not None:
        q = q @ rotation.T
    p.panel(m, q + center)


def raster(name, image, glow, rough):
    # The artwork on the office display is rendered directly into a
    # Blender image datablock, without a dependency on a remote service.
    m = material(name, "d7e4ea", rough, 0.189, coat=0.103)
    tree = m.node_tree
    sh = tree.nodes.get("Principled BSDF")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.location = (-451, 264)
    i = bpy.data.images.new(name, *image.size, alpha=True)
    i.colorspace_settings.name = "sRGB"
    raw = np.asarray(image.convert("RGBA"))[::-1].astype("f") / 255.0
    i.pixels.foreach_set(raw.ravel())
    i.update()
    i.pack()
    tex.image = i
    tree.links.new(tex.outputs["Color"], sh.inputs["Base Color"])
    if glow > 0:
        sh.inputs["Emission Strength"].default_value = glow
        tree.links.new(tex.outputs["Color"], sh.inputs["Emission Color"])
    return m


def print_quad(name, mat, ob, pts, uv=(0.0, 0.0, 1.0, 1.0)):
    p = geom(name, pts, [[0, 1, 2, 3]], mat, parent=ob, recalc=False)
    x, y, z, w = uv
    t = p.data.uv_layers.new(name="Art")
    t.data.foreach_set("uv", np.array([x, y, z, y, z, w, x, w], "f"))
    return p


def firmware():
    from functools import lru_cache

    font_root = Path(os.getenv("KANPAI_FONTS", "/usr/share/fonts/opentype/noto"))

    @lru_cache(None)
    def face(size, bold=False):
        path = font_root / ("NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc")
        return ImageFont.truetype(str(path), size, index=0)

    # Kana and Roman legends on a small, ortholinear travel keyboard.
    pad = Image.new("RGB", (1280, 520), "#272e3d")
    ink = ImageDraw.Draw(pad)
    layout = (
        "fn  Ctrl  ⌥  英数  —  —  かな  ←  ↑  →".split(),
        "Z X C V B N M , . /".split(),
        list("ASDFGHJKL;"),
        list("QWERTYUIOP"),
        list("1234567890"),
    )
    kana = [
        "",
        "つさそひこみもねるめ",
        "ちとしはきくまのりれ",
        "たていすかんなにらせ",
        "ぬふあうえおやゆよわ",
    ]
    for i, keys in enumerate(layout):
        for j, char in enumerate(keys):
            x, y = 128 * j, 104 * (4 - i)
            ink.text(
                (x + 62, y + 51) if i == 0 else (x + 41, y + 39),
                char,
                font=face(27 if i == 0 else 36, True),
                anchor="mm",
                fill="#f3f8ff",
            )
            if i:
                ink.text((x + 87, y + 66), kana[i][j], font=face(24), anchor="mm", fill="#c6cdda")
            if i == 2 and j in (3, 6):
                ink.rounded_rectangle((x + 40, y + 81, x + 78, y + 85), 2, "#828999")
    # Internal team chat. The small lantern in the thread reappears in
    # the reverse angle, hovering above the real table.
    im = Image.new("RGB", (1590, 908), "#f0f4f4")
    d = ImageDraw.Draw(im)

    def text(x, y, value, size=26, ink="#233551", bold=False):
        d.text((x, y), value, fill=ink, font=face(size, bold), anchor="lm")

    def roundbox(x, y, w, h, color, r=20):
        d.rounded_rectangle((x, y, x + w, y + h), r, color)

    def avatar(x, y, lantern):
        if lantern:
            d.ellipse((x - 46, y - 46, x + 46, y + 46), fill="#223551")
            roundbox(x - 31, y - 33, 62, 64, "#fff5dd", 26)
            roundbox(x - 24, y - 13, 48, 27, "#232e4a", 12)
            for k in (-10, 10):
                roundbox(x + k - 3, y - 7, 6, 12, "#6dfcfa", 3)
            for k in (-35, 29):
                roundbox(x - 13, y + k, 26, 7, "#f6a956", 3)
        else:
            d.ellipse((x - 46, y - 46, x + 46, y + 46), fill="#f6b448")
            for k in [-19, 19]:
                d.rounded_rectangle((x + k - 16, y - 9, x + k + 16, y + 17), 9, None, "#142645", 6)
            d.line((x - 3, y - 2, x + 4, y - 2), fill="#142645", width=5)

    d.rectangle((0, 0, 363, 907), fill="#203752")
    d.rectangle((364, 0, 1589, 135), fill="#ffffff")
    roundbox(40, 43, 60, 60, "#ffb048", 18)
    text(52, 68, "K", 42, "#233551", True)
    text(119, 68, "KANPAI", 46, "white", True)
    for j, topic in enumerate(("チーム", "制作", "スケジュール", "雑談", "お知らせ")):
        y = 197 + 83 * j
        if j == 0:
            roundbox(20, y - 31, 324, 69, "#29516b", 13)
        text(48, y, "#  " + topic, 29, "#f2feff" if not j else "#c0d4da", j == 0)
    text(50, 718, "MEMBERS    6", 22, "#89aab4", True)
    for k, tint in enumerate(["#80cccc", "#ff9e73", "#efcf75", "#ffbead", "#7cadd2", "#eadeac"]):
        x = 48 + 46 * k
        d.ellipse((x, 776, x + 38, 814), fill=tint)
    text(426, 65, "#  チーム", 40, bold=True)
    text(1299, 68, "17:58", 29, "#667787", True)
    for k in range(3):
        d.ellipse((1469 + 22 * k, 67, 1478 + 22 * k, 76), fill="#526588")
    avatar(465, 269, True)
    text(546, 201, "ちょうちん AI", 25, "#507080", True)
    roundbox(543, 239, 648, 105, "#ffffff")
    text(581, 287, "今日もおつかれさまでした！", 42, bold=True)
    avatar(1486, 464, False)
    roundbox(769, 414, 607, 104, "#ffda8a")
    text(805, 463, "今夜はみんなで乾杯しよう", 41, bold=True)
    avatar(465, 638, True)
    roundbox(543, 588, 659, 107, "#c0ece5")
    text(580, 639, "私も参加していいですか？", 42, bold=True)
    roundbox(431, 763, 1090, 99, "#ffffff")
    text(471, 811, "もちろん！", 42, bold=True)
    d.line((697, 787, 697, 840), fill="#2092a4", width=4)
    d.ellipse((1423, 779, 1490, 846), fill="#268688")
    d.polygon([(1445, 798), (1472, 810), (1445, 826), (1452, 812)], fill="white")
    return raster("Kana | dye sublimation", pad, 0.174, 0.466), raster(
        "Team chat | evening", im, 1.226, 0.312
    )


def laptops(s):
    metal = material("Satin aluminium", "b4bdc7", 0.361, 0.32, metal=0.627)
    lip = material("Polished chamfer", "e1dfde", 0.22, 0.471, metal=0.839)
    rim = material("Key well", "374255", 0.397, 0.301, metal=0.337)
    key = material("PBT | midnight", "272e3d", 0.434, 0.157)
    black = material("Carbon", "121926", 0.197, 0.438)
    thumb = material("Trackpad", "9faab7", 0.48, 0.248, metal=0.47)
    led = luminous("Standby", "75e8b9", 3.79)
    legend, chat = firmware()
    for pc in [o for o in s.objects if label(o) == "Laptop"]:
        caps = [u for u in pc.children if label(u) == "Keycap"]
        assert len(caps) == 50
        excise(o for o in pc.children if label(o) != "Keycap")
        p = Parts()
        slab(p, black, [0, -0.011, 0.007], [0.344, 0.245, 0.008], 0.014, 0.0039)
        slab(p, metal, [0, -0.015, 0.019], [0.357, 0.258, 0.027], 0.013, 0.0056)
        slab(p, lip, [0, -0.015, 0.0306], [0.355, 0.257, 0.002], 0.012, 0.00096)
        slab(p, rim, [0, 0.004, 0.03222], [0.298, 0.162, 0.0046], 0.006, 0.0015)
        slab(p, rim, [0, -0.1065, 0.0324], [0.133, 0.057, 0.0011], 0.005, 0.0004)
        slab(p, thumb, [0, -0.1065, 0.0326], [0.131, 0.055, 0.00126], 0.0046, 0.00044)
        # Camera-visible hinge tube, power indicator and speaker holes.
        for sign in (-1, 1):
            p.rod(rim, [sign * 0.073, 0.100, 0.034], [sign * 0.147, 0.100, 0.034], 0.007, 24)
            p.rod(lip, [sign * 0.143, 0.100, 0.034], [sign * 0.148, 0.100, 0.034], 0.0071, 24)
            for j in range(28):
                for u in range(3):
                    p.oval(
                        rim,
                        [sign * (0.155 + u * 0.0044), -0.056 + j * 0.00487, 0.03246],
                        [0.00096, 0.0014, 0.00036],
                        6,
                        4,
                    )
        p.rod(led, [0.107, -0.14411, 0.019], [0.117, -0.14411, 0.019], 0.00097, 9)
        # Tilt the display about the physical pivot at its lower edge.
        tilt = xr(-0.193)
        c = np.array([0.0, 0.099, 0.036]) + tilt[:, 2] * 0.105
        slab(p, metal, c, [0.357, 0.218, 0.0114], 0.016, 0.00392, tilt @ xr(pi / 2))
        slab(
            p, black, c - tilt[:, 1] * 0.00566, [0.353, 0.214, 0.002], 0.012, 0.00078, tilt @ xr(pi / 2)
        )
        p.oval(rim, c + tilt @ [0.0, -0.0065, 0.1002], [0.0023, 0.0011, 0.0023], 12, 8, rot=tilt)
        p.oval(led, c + tilt @ [0.0071, -0.0068, 0.1], [0.00059, 0.00042, 0.00059], 8, 6, rot=tilt)
        p.bake("Workstation", parent=pc)
        front = c - tilt[:, 1] * 0.006808
        corners = np.array(
            [[x, 0, z] for x, z in ((-0.166, -0.094), (0.166, -0.094), (0.166, 0.094), (-0.166, 0.094))]
        )
        print_quad("Office chat", chat, pc, front + corners @ tilt.T)
        for cap in caps:
            row = round((cap.location.y + 0.06) / 0.032)
            col = round((cap.location.x + 0.131) / 0.029)
            # Retain original centre, support height and 50 independent
            # f-curves, but round each side wall. The legend sits flush.
            paint(cap, key)
            bevel = cap.modifiers.new("Moulded edge", "BEVEL")
            bevel.width = 0.107
            bevel.segments = 3
            points = [
                [-0.412, -0.413, 0.5004],
                [0.412, -0.413, 0.5004],
                [0.412, 0.413, 0.5004],
                [-0.412, 0.413, 0.5004],
            ]
            print_quad(
                "Legend", legend, cap, points, (col * 0.1, row * 0.2, (col + 1) * 0.1, (row + 1) * 0.2)
            )

"""Metre-scale primitives and reusable articulated blocking puppets. Z up, front -Y."""

import math
from math import sin, cos, pi, radians as rad
import bpy
import bmesh
from mathutils import Vector

INK = 0x202539
HAIR = 0x342F39
SKIN = 0xF4D3AC
NAVY = 0x344B71
IVORY = 0xFFF3D5
GOLD = 0xFFB83F
TEAL = 0x409698
RED = 0xE95442
OAK = 0x9A6142
WOOD = 0x674034
SLATE = 0x55627A
STEEL = 0xA8B8C4
PAPER = 0xF6F4EA
NIGHT = 0x314163
ICE = 0xC5E7F0
WHITE = 0xFFFFFF
ZERO = (0, 0, 0)
meshes = {}


def setup(name, frames, fps, width):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    meshes.clear()
    s = bpy.context.scene
    s.name = name
    s.render.engine = "BLENDER_WORKBENCH"
    s.render.fps = fps
    s.render.resolution_x = width
    s.render.resolution_y = width * 9 // 16
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 15
    s.frame_end = frames
    s.display.render_aa = "FXAA"
    sh = s.display.shading
    sh.light = "STUDIO"
    sh.studio_light = "paint.sl"
    sh.color_type = "MATERIAL"
    sh.show_specular_highlight = False
    sh.show_cavity = True
    sh.cavity_type = "SCREEN"
    sh.curvature_ridge_factor = 1.1
    sh.curvature_valley_factor = 1.4
    s.display.matcap_ssao_distance = 0.28
    s.display.matcap_ssao_samples = 8
    s.view_settings.view_transform = "Standard"
    s.world = bpy.data.worlds.new("Sky")
    s.world.color = (0.05, 0.085, 0.16)
    return s


def obj(name, at, parent=None, data=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.parent = parent
    if data is None:
        o.empty_display_size = 0.08
    return o


def shape(kind, at, dims, color, parent, name):
    key = (kind, color)
    if key not in meshes:
        m = bpy.data.meshes.new(f"{kind}-{color:06x}")
        bm = bmesh.new()
        if kind == "box":
            bmesh.ops.create_cube(bm, size=1)
        elif kind == "ball":
            bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.5)
            for f in bm.faces:
                f.smooth = True
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.5, radius2=0.5, depth=1)
            for f in bm.faces:
                f.smooth = len(f.verts) == 4
        bm.to_mesh(m)
        bm.free()
        mat = bpy.data.materials.get(hex(color)) or bpy.data.materials.new(hex(color))
        mat.diffuse_color = (*((((color >> i) & 255) / 255) ** 1.65 for i in (16, 8, 0)), 1)
        m.materials.append(mat)
        meshes[key] = m
    o = obj(name, at, parent, meshes[key])
    o.scale = dims
    return o


def box(p, at, dims, c, name="Panel"):
    return shape("box", at, dims, c, p, name)


def ball(p, at, dims, c, name="Oval"):
    return shape("ball", at, dims, c, p, name)


def cyl(p, at, r, h, c, name="Cylinder"):
    return shape("cyl", at, (2 * r, 2 * r, h), c, p, name)


def rotate(o, x=0, y=0, z=0):
    o.rotation_euler = tuple(map(rad, (x, y, z)))
    return o


def key(o, t, prop, v):
    setattr(o, prop, v)
    o.keyframe_insert(prop, frame=1 + round(t * (bpy.context.scene.frame_end - 1)))


def move(o, t, at):
    key(o, t, "location", at)


def turn(o, t, x=0, y=0, z=0):
    key(o, t, "rotation_euler", tuple(map(rad, (x, y, z))))


def size(o, t, f):
    key(o, t, "scale", (f,) * 3)


def link(o, a, b, r, t=None):
    v = Vector(b) - Vector(a)
    q = v.to_track_quat("Z", "Y")
    if o.rotation_mode == "QUATERNION" and o.rotation_quaternion.dot(q) < 0:
        q.negate()
    o.rotation_mode = "QUATERNION"
    o.location = (Vector(a) + Vector(b)) * 0.5
    o.rotation_quaternion = q
    o.scale = (2 * r, 2 * r, v.length)
    if t is not None:
        for prop in ("location", "rotation_quaternion", "scale"):
            key(o, t, prop, getattr(o, prop))
    return o


def rod(p, a, b, r, c, name="Rod"):
    return link(cyl(p, ZERO, r, 1, c, name), a, b, r)


def camera(at, target, lens=35, end=None):
    s = bpy.context.scene
    cam = obj("Camera", at, data=bpy.data.cameras.new(s.name))
    cam.data.lens = lens
    cam.data.clip_start = 0.015
    cam.data.passepartout_alpha = 1
    s.camera = cam
    for t, (pos, aim) in enumerate([(at, target), end] if end else [(at, target)]):
        move(cam, t, pos)
        rot = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        if t:
            rot.make_compatible(cam.rotation_euler)
        key(cam, t, "rotation_euler", rot)
    return cam


# Outfit, hair and identifying silhouette persist across locations.
CAST = {
    "Lead": (NAVY, HAIR),
    "Junior": (PAPER, 0x8C5230),
    "Bob": (0xDBC499, INK),
    "Senior": (SLATE, 0xCBD1D2),
    "Pony": (GOLD, WOOD),
    "Host": (0x394364, SLATE),
    "Flashback": (0x575163, INK),
    "Doctor": (WHITE, WOOD),
    "Home": (PAPER, HAIR),
}


class Actor:
    """Local hand targets drive two-segment arms. Props parented to a hand stay upright."""

    def __init__(self, who, x, y, yaw=0, seated=False):
        self.who = who
        self.root = p = rotate(obj(who, (x, y, 0)), z=yaw)
        shirt, hair = CAST[who]
        self.shirt = shirt
        hip = 0.55 if seated else 0.92
        self.body = b = obj("Torso", (0, 0, hip), p)
        ball(b, (0, 0, 0.225), (0.435, 0.305, 0.63), shirt, "Jacket")
        cyl(b, (0, 0, 0.51), 0.083, 0.16, SKIN)
        for i in [-1, 1]:
            rotate(box(b, (i * 0.062, -0.137, 0.382), (0.065, 0.025, 0.19), IVORY), y=i * 28)
            if seated:
                rod(p, (i * 0.105, 0, hip), (i * 0.125, -0.39, 0.51), 0.085, INK, "Thigh")
                rod(p, (i * 0.125, -0.39, 0.51), (i * 0.125, -0.395, 0.09), 0.064, INK, "Shin")
                ball(p, (i * 0.125, -0.44, 0.067), (0.155, 0.27, 0.134), HAIR, "Shoe")
        if not seated:
            self.walk(0)
        if who not in ("Pony", "Bob", "Home", "Host"):
            box(b, (0, -0.154, 0.29), (0.046, 0.025, 0.245), RED if who == "Lead" else TEAL, "Tie")
        self.head = h = obj("Head", (0, -0.016, 0.705), b)
        ball(h, ZERO, (0.413, 0.376, 0.446), SKIN, "Face")
        ball(h, (0, 0.026, 0.094), (0.454, 0.399, 0.31), hair, "Hair")
        ball(h, (0, 0.108, 0.01), (0.423, 0.244, 0.377), hair)
        if who == "Bob":
            ball(h, (0, 0.094, -0.055), (0.48, 0.31, 0.49), hair)
        if who == "Pony":
            ball(h, (0, 0.235, 0.07), (0.18, 0.18, 0.19), RED)
            rotate(ball(h, (0, 0.281, -0.047), (0.21, 0.205, 0.39), hair), x=18)
        if who == "Host":
            cyl(h, (0, 0, 0.102), 0.225, 0.063, PAPER, "Headband")
        if who == "Junior":
            for i in (-1, 0, 1):
                rotate(ball(h, (i * 0.09, -0.063, 0.191), (0.1, 0.16, 0.18), hair), y=34)
        self.eyes = []
        for i in (-1, 1):
            ball(h, (i * 0.207, 0, -0.028), (0.067, 0.057, 0.095), SKIN)
            if who == "Lead":
                ball(h, (i * 0.195, -0.057, 0.04), (0.045, 0.12, 0.144), STEEL)
            self.eyes.append(ball(h, (i * 0.082, -0.176, -0.02), (0.027, 0.02, 0.042), INK, "Eye"))
            rotate(box(h, (i * 0.084, -0.17, 0.043), (0.07, 0.015, 0.012), hair), y=i * 9)
            if who in ("Lead", "Senior", "Flashback", "Doctor", "Home"):
                for j in (-1, 1):
                    box(
                        h, (i * 0.084, -0.191, -0.019 + j * 0.052), (0.144, 0.012, 0.013), INK, "Glasses"
                    )
                    box(h, (i * 0.084 + j * 0.069, -0.191, -0.019), (0.012, 0.012, 0.11), INK)
                rod(h, (i * 0.15, -0.19, 0), (i * 0.205, 0, 0), 0.007, INK)
        if who in ("Lead", "Senior", "Flashback", "Doctor", "Home"):
            box(h, (0, -0.193, -0.012), (0.04, 0.013, 0.012), INK)
        ball(h, (0, -0.19, -0.055), (0.04, 0.041, 0.04), 0xE9AE87)
        for i in [-1, 1]:
            rod(h, (0, -0.161, -0.123), (i * 0.044, -0.164, -0.104), 0.006, WOOD)
        self.hands = {}
        self.arms = {}
        for i in (-1, 1):
            hand = obj("Right hand" if i < 0 else "Left hand", ZERO, b)
            self.hands[i] = hand
            ball(hand, ZERO, (0.107, 0.104, 0.136), SKIN, "Palm")
            ball(hand, (-i * 0.042, -0.015, 0.02), (0.055, 0.072, 0.077), SKIN, "Thumb")
            self.arms[i] = (
                cyl(b, ZERO, 0.06, 1, shirt, "Sleeve"),
                ball(b, ZERO, (0.13,) * 3, shirt, "Elbow"),
                cyl(b, ZERO, 0.05, 1, shirt, "Forearm"),
                ball(b, ZERO, (0.122,) * 3, shirt, "Shoulder"),
            )
            self.reach(i, None, (i * 0.232, -0.36, 0.268) if seated else (i * 0.248, -0.08, -0.13))
        for t, z in [(0, 0), (0.4, 4), (1, -3)]:
            turn(h, t, z=z)

    def reach(self, i, t, target):
        a = Vector((i * 0.192, 0, 0.412))
        h = Vector(target)
        v = h - a
        # Pole vector keeps elbows low and to the outside, including raised arms.
        pole = Vector((i * 0.45, 0.48, -1))
        bend = (pole - v.normalized() * pole.dot(v.normalized())).normalized()
        elbow = (a + h) * 0.5 + bend * math.sqrt(max(0.0001, 0.295**2 - v.length_squared / 4))
        top, joint, low, shoulder = self.arms[i]
        link(top, a, elbow, 0.066, t)
        link(low, elbow, h, 0.053, t)
        for o, pos in ((joint, elbow), (shoulder, a), (self.hands[i], h)):
            if t is None:
                o.location = pos
            else:
                move(o, t, pos)
        return self.hands[i]

    def gesture(self, i, keys):
        for t, pt in keys:
            self.reach(i, t, pt)
        return self.hands[i]

    def clap(self, start=0, cycles=7):
        for i in (-1, 1):
            self.gesture(
                i,
                [
                    (
                        start + (1 - start) * j / (2 * cycles),
                        (i * (0.054 if j % 2 else 0.19), -0.32, 0.42 + 0.04 * (j % 2)),
                    )
                    for j in range(2 * cycles + 1)
                ],
            )

    def wave(self, i, start=0, stop=1):
        self.gesture(
            i,
            [
                (
                    start + (stop - start) * j / 8,
                    (i * (0.389 + 0.092 * sin(j * pi / 2)), -0.205, 0.714 + 0.035 * cos(j * pi)),
                )
                for j in range(9)
            ],
        )

    def walk(self, steps, start=0, stop=1, swing=True):
        if steps == 0:
            self.legs = {}
        for i in (-1, 1):
            if not steps:
                self.legs[i] = (
                    cyl(self.root, ZERO, 0.08, 1, INK, "Thigh"),
                    cyl(self.root, ZERO, 0.065, 1, INK, "Shin"),
                    ball(self.root, ZERO, (0.158, 0.28, 0.134), HAIR, "Shoe"),
                )
            thigh, shin, shoe = self.legs[i]
            for j in range(steps * 4 + 1):
                t = start + (stop - start) * j / max(1, steps * 4)
                phase = j * pi / 4
                stride = i * 0.265 * sin(phase)
                lift = max(0, i * cos(phase)) * 0.14 if 0 < j < steps * 4 else 0
                ankle = Vector((i * 0.102, -stride, 0.09 + lift))
                hip = Vector((i * 0.102, 0, 0.92 - 0.04 * abs(sin(phase))))
                knee = (hip + ankle) * 0.5 + Vector((0, -0.067 - lift, 0))
                link(thigh, hip, knee, 0.081, t)
                link(shin, knee, ankle, 0.064, t)
                move(shoe, t, ankle + Vector((0, -0.046, -0.023)))
                move(self.body, t, (0, 0, hip.z))
                if swing and steps:
                    self.reach(i, t, (i * 0.255, -0.115 + stride, 0.055 + lift))


def stool(x, y, office=False, yaw=0):
    p = rotate(obj("Chair" if office else "Stool", (x, y, 0)), z=yaw)
    if office:
        cyl(p, (0, 0, 0.222), 0.037, 0.4, STEEL)
        for j in range(5):
            end = (0.25 * cos(j * pi * 0.4), 0.25 * sin(j * pi * 0.4), 0.055)
            rod(p, (0, 0, 0.085), end, 0.022, SLATE)
            ball(p, end, (0.105,) * 3, INK)
        box(p, (0, 0.223, 0.696), (0.442, 0.063, 0.463), NAVY, "Back")
        box(p, (0, 0, 0.413), (0.46, 0.432, 0.074), SLATE, "Seat")
    else:
        cyl(p, (0, 0, 0.425), 0.223, 0.05, OAK, "Seat")
        for i in (-1, 1):
            for j in (-1, 1):
                rod(p, (i * 0.146, j * 0.146, 0), (i * 0.119, j * 0.119, 0.404), 0.024, WOOD)
            rod(p, (i * 0.13, -0.128, 0.21), (i * 0.13, 0.128, 0.21), 0.016, WOOD)


def table(x, y, w, d, h=0.72, c=OAK):
    p = obj("Table", (x, y, 0))
    box(p, (0, 0, h - 0.03), (w, d, 0.06), c, "Tabletop")
    for i in (-1, 1):
        for j in (-1, 1):
            box(
                p,
                (i * (w / 2 - 0.085), j * (d / 2 - 0.085), (h - 0.06) / 2),
                (0.075, 0.075, h - 0.06),
                WOOD,
            )
    return p


def lantern(p, at, r=0.17, c=RED):
    q = obj("Chochin", at, p)
    ball(q, ZERO, (r * 2, r * 2, r * 2.75), c)
    for i in (-1, 1):
        cyl(q, (0, 0, i * 1.259 * r), 0.55 * r, 0.23 * r, INK)
        for k in (0.48, 0.76):
            cyl(q, (0, 0, i * k * r), r * math.sqrt(1 - (k / 1.38) ** 2), 0.038 * r, WOOD)
    return q


def mug(p, at, empty=False):
    q = obj("Mug", at, p)
    cyl(q, (0, 0, -0.084), 0.064, 0.016, STEEL)
    if empty:
        for j in range(8):
            cyl(q, (0.058 * cos(j * pi / 4), 0.058 * sin(j * pi / 4), 0), 0.005, 0.173, STEEL)
    else:
        cyl(q, (0, 0, -0.009), 0.059, 0.144, GOLD)
        cyl(q, (0, 0, 0.068), 0.061, 0.034, IVORY)
        for j in range(4):
            ball(q, (0.034 * sin(j * 1.57), 0.034 * cos(j * 1.57), 0.081), (0.055, 0.055, 0.032), IVORY)
    cyl(q, (0, 0, 0.087), 0.064, 0.008, PAPER)
    for i in (-1, 1):
        box(q, (0, 0.081, i * 0.048), (0.018, 0.071, 0.017), STEEL)
    box(q, (0, 0.112, 0), (0.018, 0.017, 0.11), STEEL)
    return q

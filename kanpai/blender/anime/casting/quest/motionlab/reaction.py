"""Six close inserts, cut from a single instrumental phrase in the dining room."""

import sys
import json
from pathlib import Path
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
Q = ROOT.parent
K = Q.parent
sys.path[:0] = list(map(str, (ROOT, Q, K, K / "study", Q / "lab")))
from mathutils import Vector
from audition import gesture
from refinement import RefinedHead
from xr_acting import CUTS, rising, window
from dining import welcome, react, park
from actor import Actor
from art import dress
from drape import costume
from face import Head
from joints import zr
from location import camera, load, release_cameras, point_camera
from performer import bake, check
from players import Troupe, Performance
from wisp import Hair
import field
import roots


def blocking(work, who):
    if who == "Lead":
        t = Performance(work, "03", who, "11", lambda u: 0.01 + 0.176 * u)
        react(t)
        for sign in (-1, 1):
            park(t, sign)
    else:
        t = welcome(work, "03", who)
    # Keep the neck connected to the existing moving chest.
    x = np.arange(1, t.F + 1) - CUTS[who][0]
    rise = rising(x, 1, 18)
    nod = window(x, 4, 10, 11, 18)
    laugh = window(x, 11, 20, 24, 35)
    if who == "Lead":
        t.head(-11 + 15 * rise, 1 - 7 * nod + 4 * laugh, -4 + 4 * rise, 0.1)
    elif who == "Bob":
        u = t.u
        turn = rising(u, 0.094, 0.355)
        t.head(
            11 - 19 * turn,
            1.5 + 1.2 * turn + 1.45 * np.sin(u * 17) - 3 * nod,
            (-4.8 + 3.3 * np.sin(u * 10)) * turn,
            0,
        )
    elif who == "Pony":
        t.head(8 - 5 * nod, 1 - 3.9 * nod + 3.6 * laugh, 2 + 4.1 * np.sin(t.u * 8), 0.04)
    elif who == "Host":
        t.head(5 + 6 * rise, 1.6 - 5 * nod + 5 * laugh, 1.6 - 3.8 * rise, 0.17)
        park(t, -1)
    return t


def framing(who, i):
    lo, hi = CUTS[who]
    u = float(np.clip((i - lo) / (hi - lo), 0, 1))
    if who == "Bob":
        shift = rising(u, 0, 0.61)
        return (
            (0.414 - 0.307 * shift, -2.44 + 0.05 * u, 1.291),
            (-0.704 - 0.053 * shift, -0.744, 1.138),
            77 + 3.1 * u,
        )
    if who == "Pony":
        return ((-0.048 - 0.1 * u, -2.43 + 0.093 * u, 1.348), (0.724, -0.736, 1.184), 79 + 2.8 * u)
    return {
        "Host": ((-1.363 + 0.097 * u, 0.58, 1.598), (-2.074, 2.083, 1.549), 62 + 1.9 * u),
        "Junior": ((-0.393 + 0.093 * u, -0.906, 1.397), (-0.699, 0.66, 1.231), 65 + 1.8 * u),
        "Senior": ((0.427 - 0.096 * u, -0.983, 1.366), (0.689, 0.692, 1.263), 68 + 2.1 * u),
        "Lead": ((0.099 - 0.196 * u, -1.004, 1.365), (-0.007, 0.771, 1.262), 73 + 3 * u),
    }[who]


def gaze(t):
    # Transform the listener's eyeline into the animated skull frame. A
    # glance leads the neck turn. The eyes settle before the smile peaks.
    n = t.who
    x = np.arange(1, t.F + 1) - CUTS[n][0]
    cams = np.array([framing(n, i)[0] for i in range(1, t.F + 1)])
    pos = t.world_at("Skull", 1)
    m = t.world[:, :3, :3] @ t.R["Skull"]
    side = {"Bob": 1, "Pony": -1, "Junior": 1, "Senior": -1, "Lead": -1, "Host": 1}[n]
    mark = side * (0.083 + 0.30 * (1 - rising(x, 1, 4)) - 0.21 * window(x, 26, 28, 31, 36))
    if n == "Bob":
        mark += 0.27 * (1 - rising(x, 6, 9))
    cams[:, 0] += mark
    cams[:, 2] += 0.018 - 0.129 * (1 - rising(x, 2, 5)) - 0.056 * window(x, 21, 23, 27, 29)
    if n in ("Bob", "Pony"):
        # Look at the guest, then briefly follow the rising hand and
        # settle back on the guest while the cheeks are still lifted.
        beat = 0 if n == "Bob" else -3
        follow = window(x, 29 + beat, 33 + beat, 36 + beat, 42 + beat)
        cams[:, 0] += side * (0.102 * follow - 0.065 * window(x, 8, 12, 15, 19))
        cams[:, 2] += 0.036 * window(x, 6, 11, 15, 18) - 0.11 * follow
    rays = np.einsum("fji,fj->fi", m, cams - pos)
    yaw = np.arctan2(rays[:, 0], -rays[:, 1])
    pitch = np.arctan2(rays[:, 2], np.linalg.norm(rays[:, :2], axis=1))
    # The stylized cornea has a much shorter sagittal radius than a sphere.
    return 0.71 * np.tanh(1.82 * yaw), 0.1 + 0.54 * np.tanh(2.73 * pitch)


def apply(t, curves):
    ch = {k: np.array(v) for k, v in curves[t.who].items()}
    if not all(a.shape == (t.F,) and np.isfinite(a).all() for a in ch.values()):
        raise ValueError("Incomplete acting curves")
    gx, gy = gaze(t)
    # Seat the lips during the listening hold. A tiny jaw value alone
    # otherwise exposes a broken line of teeth between two soft smiles.
    ch["jaw"] *= rising(ch["jaw"], 0.058, 0.153)
    if t.who in ("Bob", "Pony"):
        # The smile reaches the corners first. Let the pads under the lids
        # catch up and hold through the breath after the jaw closes.
        j = np.arange(t.F)
        phase = j + 1 - CUTS[t.who][0]
        bob = t.who == "Bob"
        direction = -1 if bob else 1
        ch["asym"] *= 0.77
        ch["asym"] += direction * 0.106 * window(phase, 3, 8, 12, 17)
        ch["smile"] *= 0.92 + 0.08 * rising(ch["jaw"], 0.06, 0.51)
        ch["jaw"] *= (0.96 if bob else 0.936) * rising(ch["jaw"], 0.035, 0.124)
        gx = 0.88 * gx
        gy = 0.80 * gy - 0.027
        for sign, side in ((-1, "l"), (1, "r")):
            delay = 1.25 + 0.54 * sign * direction
            k = "apple_" + side
            pad = np.interp(j - delay, j, ch[k])
            ch[k] = np.clip(0.38 * ch[k] + 0.74 * pad, 0, 1)
            k = "squeeze_" + side
            ch[k] = np.clip(0.88 * ch[k] + 0.12 * pad, 0, 1)
            ch["inner_" + side] *= 0.67
            ch["outer_" + side] *= 0.8
    ch.update(
        brows=0.038 + 0.14 * (ch["outer_l"] + ch["outer_r"]) - 0.064 * ch["cheek"],
        look_x=gx,
        look_up=gy,
        wide=0.04 * ch["smile"],
        round=np.zeros(t.F),
        press=1 - rising(ch["jaw"], 0, 0.055),
    )
    t.controls.update(ch)


def isolate_bar_lighting(scene, rig):
    boxes = [ob for ob, _, _ in rig.boxes]
    environment = bpy.data.collections.new("Background")
    for ob in scene.objects:
        if ob.type == "LIGHT":
            if ob not in boxes:
                ob.light_linking.receiver_collection = environment
        elif (
            ob.type in ("MESH", "CURVES", "CURVE", "SURFACE", "FONT")
            and not ob.hide_render
            and ob.name not in rig.receiver.objects
        ):
            environment.objects.link(ob)
    for ob in boxes:
        if ob.name.startswith("Shōji"):
            ob.data.energy *= 0.6
            ob.data.size = 1.2
        elif ob.name.startswith("Warm edge"):
            ob.data.energy *= 0.34
        elif ob.name.startswith("Soft silk"):
            ob.data.energy = 14
            ob.data.size = 0.9
        elif ob.name.startswith("Bounce"):
            ob.data.energy = 5


class Reaction:
    def __init__(self, work, name, preview=False, reference=False):
        self.shot = "03"
        self.name = name
        self.s = s = load("11")
        s.frame_end = 102
        release_cameras(s)
        self.old = set(s.objects)
        self.cam = camera(s, "Welcome | " + name)
        self.players = Troupe(s, work, preview)
        self.actors = self.players.actors
        t = blocking(work, name)
        a = Actor(name, detail=1, shot="03").setup(head_type=Head if reference else RefinedHead)
        bpy.context.view_layer.update()
        if name in ("Bob", "Pony"):
            study = work / "lab"
            gesture(t, study)
            field.apply(a, study / name / "field.npz")
            roots.attach(a, study / name)
            if reference:
                from audition import expression

                expression(t, study, True, True)
        if not reference:
            apply(t, json.loads((ROOT / "xr-curves.json").read_bytes())["actors"])
        t.audit()
        bake(a, t, props=False)
        if not preview:
            costume(s, a, work)
            self.players.hair.append(Hair(a, work))
        check(s, a, [1, 18, 25, 33, 48, 67, 91, 102])
        self.actors[name] = a
        self.new = set(s.objects) - self.old
        self.art = dress(s, self)
        for light in self.art.rims:
            yaw = {"Bob": 0.39, "Pony": -0.34}.get(name, light.yaw)
            for box, arm, energy in light.boxes:
                arm[:] = zr(yaw - light.yaw) @ arm * 0.98
                box.data.energy = energy * (0.63 if "Shōji" in box.name else 0.84)
            light.box(
                "Soft silk",
                zr(yaw - light.yaw) @ np.array([-0.085, -0.72, 0.172]),
                3.5,
                0.78,
                (1, 0.805, 0.574),
            )
        s.view_settings.exposure -= 0.19
        if name == "Host":
            for lamp in s.objects:
                if lamp.type == "LIGHT" and not lamp.data.name.startswith(
                    ("Warm edge", "Rake", "Shōji", "Soft silk")
                ):
                    lamp.data.energy *= 0.24
            # The bar lamps project a hard moving line across his mouth.
            # Let them illuminate the room, and use the broad portrait
            # lights on his face. Keep the shadows from the headband.
            isolate_bar_lighting(s, self.art.rims[0])
        s.cycles.diffuse_bounces = 2
        s.cycles.max_bounces = 5
        s.cycles.seed = 1976
        s["glow"] = 0.892
        if preview:
            s.render.use_simplify = True
            s.render.simplify_subdivision_render = 1

    def goto(self, i, u):
        self.players.pose(i)
        self.art.pose(i, i)
        pos, target, lens = framing(self.name, i)
        a = self.actors[self.name]
        focus = a.anchor.matrix_world @ Vector(a.head.xyz([0, 116, 0]))
        point_camera(self.cam, pos, target, lens, 5.6, focus)

    def close(self):
        self.players.close()

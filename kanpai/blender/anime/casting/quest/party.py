"""Return visits to the timber restaurant. Matched camera heights and eyelines."""

from stage import *
from location import load
from art import dress
from players import Troupe
from joints import T
from dining import head_pos, pour
import celebrate as cast

FAN_LENS = ((-0.267, -2.384, 1.578), (-0.043, 0.631, 1.289), 47.1, 5.516, (0, 0.69, 1.41))


def clear_reverse(s, visible=False):
    """A demountable wall behind the dining table, retained in glossy reflections."""
    for ob in s.objects:
        if ob.type == "MESH" and ob.name.startswith(
            ("Banquette |", "Night streets |", "Lights outside |", "Sill lights |")
        ):
            ob.visible_camera = visible


def uchiwa():
    root = blank("Bamboo and washi | house fan")
    p = Parts()
    stock = surface("Handlaid washi", "ffeed2", 0.732, amp=0.00027, strength=0.129)
    red = mat("Vermilion seal", "d72b1b", 0.457)
    blue = mat("Indigo paper rim", "272338", 0.378)
    bamboo = wood("Smoked bamboo", "903c13", "e5a04a", (38.0, 38.0, 0.87), 0.39)
    gold = mat("Fan | gilt pin", "ffba61", 0.281, metal=0.757)
    p.lathe(
        bamboo,
        [
            (-0.097, 0.009),
            (-0.095, 0.0125),
            (-0.087, 0.0127),
            (-0.073, 0.0116),
            (0.068, 0.0121),
            (0.123, 0.0082),
            (0.157, 0.004),
        ],
        n=18,
    )
    for z in [-0.084, -0.073, 0.071, 0.085]:
        p.ring(gold, [0, 0, z], 0.012 if z < 0 else 0.0116, 0.00138, 22)
    p.local((0, 0, 0.227), xr(pi / 2))
    p.lathe(stock, [(-0.003, 0.123), (-0.0022, 0.128), (0.0016, 0.129), (0.003, 0.126)], n=96)
    p.ring(blue, [0, 0, 0], 0.129, 0.00345, 86)
    for j in range(-12, 13):
        a = j * 0.106
        q = np.linspace(0, 1, 18)
        r = 0.254 * cos(a * 0.91)
        path = vec(np.sin(a) * q * r, -0.141 + q * r * np.cos(a), -0.0034 + 0.0033 * (1 - q) ** 7)
        p.cord(bamboo, path, 0.00107 + 0.00047 * (1 - q), 6)
    for s in (-1.0, 1.0):
        z = s * 0.005
        p.lathe(red, [(z - 0.0007, 0.065), (z + 0.0007, 0.065)], (0, 0.006, 0), n=67)
        p.ring(gold, [0, 0.006, z], 0.069, 0.00114, 67)
        for i in range(19):
            a = pi * (i - 9) * 0.091
            p.rod(
                gold,
                [sin(a) * 0.078, cos(a) * 0.078 + 0.006, z],
                [sin(a) * (0.102 + 0.011 * (i % 2)), cos(a) * (0.102 + 0.011 * (i % 2)) + 0.006, z],
                [0.0021, 0.00046],
            )
    p.bake("Paper ribs", root)
    label(
        "乾杯",
        mat("Unprinted lettering", "fff6d8", 0.62),
        (0, -0.006, 0.235),
        0.105,
        parent=root,
        serif=True,
    )
    return root


BIRTHDAY_MUGS = ((-0.436, 0.266, 3.0), (0.434, 0.256, 0.06))
LAST_SERVICE_FRAME = 61
# The collision rehearsal uses these same glass positions and handle turns.
LISTENER_MUGS = {
    "09": [(-0.421, 0.243, 3.0), (0.426, 0.227, 0.11), (-0.012, 0.332, 0.11)],
    "12": [(-0.452, 0.213, 3.11), (0.457, 0.241, -0.03)],
    "13": [(-0.47, 0.218, 3.094), (0.474, 0.255, 0.11)],
}
LISTENER_MUGS["28b"] = LISTENER_MUGS["12"]
LISTENER_MUGS["28c"] = LISTENER_MUGS["13"]


def service_lens(i, pos):
    """Pitch down enough to keep both forearms under the frame at the near plane."""
    v = ease((i - 1) / (LAST_SERVICE_FRAME - 1), 0.08, 0.94)
    y = cast.CAKE_POSITION[1] - 1.661 + 0.231 * v
    target = pos + [0.0, 0.0, 0.217]
    eye = np.array([-0.043, y, target[2] + 0.50 * (pos[1] - y)])
    near = float(np.linalg.norm(target - eye)) - 0.245
    return eye, target, 61.43 + 7.61 * v, near


def birthday_mats(bottom=0.721):
    """Seat the serving stand and beer glasses on thin round wood mats."""
    return place_mats("Birthday setting", BIRTHDAY_MUGS, bottom, cake=True)


def place_mats(name, mugs, bottom, *, cake=False):
    p = Parts()
    cork = wood("Toasted cork", "773d28", "cc925c", (61.0, 35.0, 14.0), 0.61)
    locations = [(*cast.CAKE_POSITION, 0.104)] if cake else []
    locations.extend((x, y, 0.728, 0.069) for x, y, _ in mugs)
    for x, y, height, r in locations:
        p.lathe(
            cork,
            [(bottom, r - 0.001), (bottom + 0.001, r), (height - 0.001, r), (height, r - 0.001)],
            (x, y, 0.0),
            n=84,
        )
    return p.bake(name)


def watch_view(cam, shot, u, *, cue=False):
    """Shared view for the performance and the finger silhouette check."""
    cam.data.clip_start = 0.043
    push = 0.0 if shot == "12" else u
    eye, aim, lens = 1.332, 1.19, 61.2
    if cue and shot == "28b" and u * 115 > 52.5:
        # Back from the dial insert. Keep the whole index and the
        # pointing hand above the two lines of lyrics through the hold.
        t = np.clip((u * 115 - 73.0) / 38.0, 0.0, 1.0)
        ease = t * t * (3.0 - 2.0 * t)
        eye = 1.20 + 0.066 * ease
        aim = 1.075 + 0.052 * ease
        lens = 50.5 + 4.8 * ease
    point_camera(
        cam,
        (-0.117 + 0.16 * push, -1.716, eye),
        (-0.021, 0.661, aim),
        lens + 3.16 * push,
        4.183,
        (0.0, 0.697, 1.264),
    )


class Party:
    def __init__(self, shot, work, preview=False):
        self.shot = shot
        self.birthday_service = shot in ("10", "26", "27")
        s = self.s = load("11")
        s.frame_end = LENGTH[shot]
        release_cameras(s)
        self.old = set(s.objects)
        self.cam = camera(s, "Long table " + shot)
        self.cam.data.clip_start = 0.045
        self.players = Troupe(s, work, preview)
        self.actors = self.players.actors
        self.drivers = []
        self.effects = []
        self.mugs = []
        group = ["Junior", "Senior"]
        if shot == "09":
            lead = cast.captain(work)
            self.drivers.append((uchiwa(), lead.fan))
            self.mugs = LISTENER_MUGS[shot]
        elif shot in ("12", "28b"):
            lead = cast.encore(work, shot)
            self.mugs = LISTENER_MUGS[shot]
        elif shot in ("13", "28c"):
            lead = cast.sip(work, shot)
            self.mugs = LISTENER_MUGS[shot]
        elif self.birthday_service:
            lead = cast.birthday(work, shot)
            if shot == "27":
                group += ["Bob", "Pony"]
            self.mugs = BIRTHDAY_MUGS
        else:
            raise ValueError(shot)
        drink = shot == "13"
        hero = self.players.add(
            lead, detail=1.0 if shot in ("12", "13", "28b", "28c") else 0.916, drinks=drink
        )
        if shot in ("12", "28b"):
            self.effects.append(wristwatch(self.drivers, lead, hero))
        if drink:
            drawdown(hero)
        for name in group:
            t = cast.neighbours(work, shot, name)
            self.players.add(t, detail=0.638)
        self.lead = lead
        self.new = set(s.objects) - self.old
        self.art = dress(s, self)
        if shot == "27":
            clear_reverse(s)
        self.head = {k: head_pos(a.take) for k, a in self.actors.items()}
        self.beers = [pour((x, y, 0.817), a) for x, y, a in self.mugs]
        if self.birthday_service:
            from confection import Cake

            self.mats = birthday_mats(getattr(lead, "pub_surface", 0.721))

            positions = None
            if shot == "10":
                server = cast.delivery(work)
                visible = set(s.objects)
                host = self.players.add(server, sleeve=True, drinks=False)
                self.serving = [o for o in set(s.objects) - visible if not o.hide_render]
                # In this insert the body is between the lens and the tray.
                # Retain the caster and reflected sleeves without exposing
                # their backs at the edge of the camera aperture.
                hands = {o for k, o in host.surfaces.items() if k.startswith(("Arm.", "Nail "))}
                for ob in self.serving:
                    if ob.type == "MESH" and ob not in hands:
                        ob.visible_camera = False
                positions = server.platter
            self.effects.append(Cake(s, shot, positions))
        s.render.image_settings.compression = 12
        s.cycles.diffuse_bounces = 2
        s.cycles.max_bounces = 5
        s.cycles.seed = 1976
        s["glow"] = 0.946
        if preview:
            s.render.use_simplify = True
            s.render.simplify_subdivision_render = 1

    def goto(self, i, u):
        self.players.pose(i)
        self.art.pose(i, i)
        for root, matrix in self.drivers:
            root.matrix_world = Matrix(matrix[i - 1].tolist())
        for event in self.effects:
            event(i, u)
        cam = self.cam
        shot = self.shot
        if shot == "09":
            point_camera(cam, *FAN_LENS)

        if shot == "10":
            # The close shot only builds the two serving arms. Keep the
            # cropped rig out of the reverse angle, including garment meshes.
            for part in self.serving:
                part.hide_render = i > LAST_SERVICE_FRAME
            if i <= LAST_SERVICE_FRAME:
                pos = self.effects[0].positions[i - 1]
                eye, target, lens, near = service_lens(i, pos)
                cam.data.clip_start = near
                point_camera(cam, eye, target, lens, 4.171, pos + [0.0, -0.031, 0.271])
            else:
                cam.data.clip_start = 1.271
                v = (i - 62) / 156.0
                point_camera(
                    cam,
                    (0.047 - 0.106 * v, -2.179 + 0.167 * v, 1.516 - 0.161 * v),
                    (0.0, 0.652, 1.091 + 0.021 * v),
                    47.39 + 2.867 * v,
                    5.619,
                    (0.0, 0.713, 1.24),
                )
        if shot == "26":
            v = ease(u, 0.179, 0.726)
            point_camera(
                cam,
                (-0.192 + 0.352 * v, -2.374 + 0.751 * v, 1.383 - 0.293 * v),
                (0.0, 0.633, 1.101 + 0.012 * v),
                51.2 + 5.4 * v,
                5.52,
                (0.0, 0.624, 1.201),
            )
        if shot == "27":
            # Keep the applause continuous over the reverse shot. On the
            # experience lyric, hold the birthday guest through his bow.
            reverse = 41 <= i <= 108
            clear_reverse(self.s, reverse)
            if reverse:
                v = (i - 41) / 67.0
                cam.data.clip_start = 0.974
                point_camera(
                    cam,
                    (0.034 - 0.096 * v, 1.332 - 0.12 * v, 1.391),
                    (0.003, -0.597, 1.126),
                    32.649 + 0.883 * v,
                    5.692,
                    (0.0, -0.671, 1.166),
                )
            elif 109 <= i <= 217:
                v = (i - 109) / 108.0
                cam.data.clip_start = 0.674
                point_camera(
                    cam,
                    (-0.208 + 0.381 * v, -1.495 + 0.291 * v, 1.349 - 0.137 * v),
                    (0.0, 0.622, 1.166),
                    52.57 + 2.97 * v,
                    4.38,
                    self.head["Lead"][i - 1],
                )
            else:
                cam.data.clip_start = 1.89
                point_camera(
                    cam,
                    (-0.37 + 0.69 * u, -3.416 - 0.221 * u, 1.753 + 0.251 * u),
                    (0.0, 0.073, 1.049),
                    36.4 - 1.3 * u,
                    6.63,
                    (0.0, 0.49, 1.1),
                )

        if shot in ("12", "28b"):
            if shot == "28b" and 28 <= i <= 53:
                m = self.lead.watch[i - 1]
                z = m[:3, 2]
                focus = m[:3, 3] + 0.0427 * z
                # Track the dial with a short arc so the highlight travels
                # across the crystal even during the held wrist pose.
                v = (i - 28) / 25
                aim = focus + (0.004 - 0.007 * v) * m[:3, 0]
                pos = focus + 0.377 * z + np.array([-0.071, -0.091, 0.0])
                pos += (0.027 - 0.081 * v) * m[:3, 0] + (0.008 + 0.009 * v) * m[:3, 1]
                point_camera(cam, pos, aim, 85.6 + 3.4 * v, 7.32, focus)
                # Keep the optical axis on the face of the watch while
                # rolling with the lower arm, clear of the wearer's hair.
                cam.data.clip_start = 0.144
                axis = unit(pos - aim)
                y = unit(np.cross(axis, m[:3, 0]))
                basis = np.stack((np.cross(y, axis), y, axis), -1)
                cam.rotation_quaternion = Matrix(basis.tolist()).to_quaternion()
            else:
                watch_view(cam, shot, u, cue=hasattr(self.lead, "dial_cue"))
        if shot in ("13", "28c"):
            if shot == "13" and i <= 140:
                v = (i - 1) / 139.0
                point_camera(
                    cam,
                    (0.162 - 0.081 * v, -1.994 + 0.291 * v, 1.316 + 0.043 * v),
                    (-0.021, 0.609, 1.172 + 0.062 * v),
                    63.3 + 6.81 * v,
                    4.345,
                    (0.0, 0.672, 1.205),
                )
            elif shot == "13":
                v = (i - 141) / 106.0
                point_camera(
                    cam,
                    (-0.174 - 0.308 * v, -1.111 + 0.527 * v, 1.351 + 0.022 * v),
                    (0.061 + 0.054 * v, 0.797, 1.224 + 0.034 * v),
                    66.2 - 2.37 * v,
                    4.39,
                    self.head["Lead"][i - 1],
                )
            else:
                # Let the two neighbours frame the window behind the lead.
                # Preserve a little space between his glasses and the city.
                v = ease(u, -0.082, 0.87)
                point_camera(
                    cam,
                    (-0.211 + 0.05 * v, -0.859 - 0.557 * v, 1.335 + 0.026 * v),
                    (-0.01 + 0.053 * v, 0.803, 1.247 - 0.009 * v),
                    68.0 - 8.75 * v,
                    3.74,
                    self.head["Lead"][i - 1],
                )

        if shot == "10":
            widen = getattr(self.actors["Senior"].take, "cake_lens", None)
            if widen is not None:
                cam.data.lens *= widen(i)

        if shot in LISTENER_MUGS:
            adjust = getattr(self.actors["Senior"].take, "listener_lens", None)
            if adjust is not None:
                cam.data.lens *= adjust(shot, i)

    def close(self):
        self.players.close()


def leather(drivers, t, arm, band, thread):
    """Follow the evaluated wrist, including the stitches on both rolled edges."""
    root = blank("Fitted wrist strap")
    drivers.append((root, t.watch))
    for m in arm.modifiers:
        if m.type == "SUBSURF":
            m.levels = m.render_levels
    # Open-ended shell. Never cap the passage occupied by the forearm.
    p = Parts()
    p.local((0, 0, 0), yr(pi / 2))
    p.lathe(
        band,
        [
            (-0.0106, 0.03),
            (-0.0106, 0.0326),
            (-0.0099, 0.0334),
            (0.0099, 0.0334),
            (0.0106, 0.0326),
            (0.0106, 0.03),
            (-0.0106, 0.03),
        ],
        n=80,
        cap=False,
    )
    for x in [0.0084, -0.0084]:
        for a in np.arange(0, tau, tau / 40):
            b = a + tau * 0.0158
            p.rod(
                thread,
                [0.0334 * cos(a), 0.0334 * sin(a), x],
                [0.0334 * cos(b), 0.0334 * sin(b), x],
                0.00032,
                5,
            )
    parts = []
    for ob in p.bake("Buckle strap", root):
        v = np.empty((len(ob.data.vertices), 3), "f")
        ob.data.vertices.foreach_get("co", v.ravel())
        r = np.linalg.norm(v[:, 1:], axis=1)
        theta = np.arctan2(v[:, 2], v[:, 1])
        parts.append((ob, v, r, theta))
    angles = np.linspace(0, tau, 80, endpoint=False)
    normals = [Vector((0, cos(a), sin(a))) for a in angles]
    cross_sections = [Vector((x, 0, 0)) for x in np.linspace(-0.01075, 0.01075, 9)]

    def fit(i, u):
        # Work in arm space so ray tests also work on a translated rig.
        g = bpy.context.evaluated_depsgraph_get()
        skin = arm.evaluated_get(g)
        m = skin.matrix_world.inverted() @ Matrix(t.watch[i - 1].tolist())
        starts = [m @ v for v in cross_sections]
        support = []
        for normal in normals:
            d = m.to_3x3() @ normal
            radius = 0.0
            for origin in starts:
                hit, pos, _, _ = skin.ray_cast(origin, d, distance=0.08)
                if not hit:
                    raise ValueError(("Watch centre outside wrist", t.shot, i))
                radius = max(radius, (pos - origin).length / d.length)
            support.append(radius)
        # Use the widest of the nine sections along each ray. The
        # strap bends around the arm and a raised saddle seats the case.
        inner = np.asarray(support) + 0.00065
        smooth_r = (np.roll(inner, 1) + 2 * inner + np.roll(inner, -1)) * 0.25
        inner = np.maximum(inner, smooth_r)
        for ob, rest, r, theta in parts:
            inside = np.interp(theta, angles, inner, period=tau)
            # Padded ends taper from the two spring bars into the strap.
            bridge = 0.0316 + 0.014 * (1 - np.sin(theta)) - 0.019 * (1 - np.sin(theta)) ** 2
            outer = np.maximum(inside + 0.0034, bridge)
            radius = inside + (r - 0.03) * (outer - inside) / 0.0034
            v = rest.copy()
            v[:, 1:] *= (radius / r)[:, None]
            setco(ob.data.vertices, v)
            ob.data.update()

    return fit


def wristwatch(drivers, t, actor):
    turn_cuff(actor, np.ones(t.F), distance=0.058)
    root = blank("23:51" if t.shot == "12" else "23:58")
    # The base is aligned to the ulna. Local +Z is the normal of the dial.
    band = surface("Calfskin | strap", "392421", 0.432, amp=0.000173, scale=48)
    steel = mat("Brushed case", "ece6cc", 0.231, 0.54, metal=0.831)
    dark = mat("Lapis dial", "16273e", 0.263, 0.44, metal=0.291, coat=0.514)
    edge = mat("Rose gold", "dda156", 0.191, 0.54, metal=0.734)
    light = lit("Enamel", "feefc8", 0.524)
    ruby = mat("Seconds", "ed4938", 0.213, 0.485, metal=0.514, emit=0.071)
    fit = leather(drivers, t, actor.surfaces["Arm.L"], band, edge)
    p = Parts()
    p.lathe(
        steel,
        [
            (0.031, 0.024),
            (0.033, 0.031),
            (0.038, 0.032),
            (0.044, 0.032),
            (0.046, 0.031),
            (0.046, 0.026),
        ],
        n=79,
    )
    p.ring(edge, (0.0, 0.0, 0.0456), 0.0294, 0.00136, 72)
    # The paired horns support the case on the band. Each spring bar
    # passes through a padded leather end, under the brushed shoulders.
    for sign in (-1.0, 1.0):
        y = sign * 0.0324
        p.rod(steel, (-0.015, y, 0.0213), (0.015, y, 0.0213), 0.0015, 12)
        for x in (-0.0146, 0.0146):
            p.rod(steel, (x, sign * 0.0254, 0.0384), (x, y, 0.0213), [0.003, 0.0022], 16)
            p.oval(edge, (x, y, 0.0213), (0.00243, 0.00236, 0.00236))
    p.lathe(dark, [(0.0451, 0.028), (0.0461, 0.0286)], n=78)
    p.ring(edge, (0.0, 0.0, 0.04617), 0.0193, 0.000114, 84)
    for i in range(60):
        a = i * tau / 60
        r = 0.0237 if i % 5 == 0 else 0.0257
        p.local((r * sin(a), r * cos(a), 0.0463), zr(-a))
        if i == 0:
            for x in (-0.00132, 0.00132):
                p.box(light, (x, 0.0, 0.0), (0.00158, 0.00641, 0.00046))
            continue
        p.box(
            light if i % 5 == 0 else edge,
            (0.0, 0.0, 0.0),
            (0.00217, 0.00641, 0.00046) if i % 5 == 0 else (0.00051, 0.00212, 0.00025),
        )
    p.local()
    p.rod(steel, [-0.031, 0.0, 0.039], [-0.035, 0.0, 0.039], 0.0051, 19)
    p.oval(edge, [-0.035, 0.0, 0.039], [0.00174, 0.00436, 0.00436])
    p.oval(edge, (0.0, 0.0, 0.0477), (0.00214, 0.00214, 0.00179))
    minute = 51 if t.shot == "12" else 58
    for deg_, r, thick, z in [
        ((11 + minute / 60.0) * 30.0, 0.01489, 0.00214, 0.04691),
        (minute * 6.0, 0.021, 0.0017, 0.04756),
    ]:
        a = radians(deg_)
        p.rod(light, [0, 0, z], [r * sin(a), r * cos(a), z], [thick, thick * 0.52])
    p.bake("Last train", root)
    tick = blank("Watch | sweep")
    p.rod(ruby, [0, -0.0064, 0.0485], [0, 0.025, 0.0485], 0.00067, 9)
    p.bake("Seconds", tick)
    from joints import rigid

    case = t.watch.copy()
    case[:, :3, 3] += 0.0058 * t.watch[:, :3, 2]
    case[:, :3, :3] *= 0.80
    drivers.append((root, case))
    drivers.append((tick, case @ rigid(zr(-tau * (24 + t.t) / 60), [0.0, 0.0, 0.0])))
    return fit


def drawdown(a):
    """A second, independently keyed shape layered over the liquid slosh."""
    from performer import keys

    t = a.take
    for ob in a.drinks[".R"].children_recursive:
        if ob.type != "MESH" or not ob.data.shape_keys:
            continue
        if not ob.name.startswith(("Head |", "Sunlit amber", "Foam | collar", "Carbonation")):
            continue
        points = np.empty((len(ob.data.vertices), 3), "f")
        ob.data.vertices.foreach_get("co", points.ravel())
        foam = ob.name.startswith(("Head | bubbles", "Head | pour", "Foam | collar"))
        weight = smooth((points[:, 2] + 0.07) / 0.119)
        empty = points.copy()
        empty[:, 2] -= 0.033 * weight
        if foam:
            empty[:, 2] -= 0.012 + 0.371 * (points[:, 2] - 0.086)
            empty[:, :2] = np.array([0.1202, 0.0]) + 0.934 * (empty[:, :2] - [0.1202, 0.0])
        key = ob.shape_key_add(name="A long sip", from_mix=False)
        key.data.foreach_set("co", empty.ravel())
        keys(ob.data.shape_keys, "value", t.swallow, "Cooling drink", key)
        if foam:
            flat = points.copy()
            flat[:, 2] -= 0.004 + np.maximum(0.0, points[:, 2] - 0.083) * 0.271
            key = ob.shape_key_add(name="Foam settles", from_mix=False)
            key.data.foreach_set("co", flat.ravel())
            keys(
                ob.data.shape_keys,
                "value",
                smooth((t.u - 0.06) / 0.187) * (1.0 - t.swallow),
                "Cooling drink",
                key,
            )


class Confetti:
    """Two showers of paper foil, between and behind the raised hands."""

    def __init__(self):
        rng = np.random.default_rng(441)
        self.items = []
        n = 87
        for j, color in enumerate(["ed5834", "fbba34", "ffef93", "fff1cd", "ff7232", "daa046"]):
            poly = np.array(
                [[-0.5, -0.42, 0.04], [-0.5, 0.42, -0.11], [0.5, 0.51, 0.07], [0.5, -0.42, 0.24]]
            )
            shapes = poly[None] * rng.uniform(
                [0.036, 0.019, 0.014], [0.085, 0.045, 0.027], (n, 1, 3)
            )
            finish = mat(
                "Paper | " + color, color, 0.244, 0.578, metal=0.533, coat=0.327, emit=0.433
            )
            mesh = geom(
                "Foil in the light",
                shapes,
                (np.arange(n * 4).reshape(n, 4)).tolist(),
                finish,
                recalc=False,
            )
            mesh.visible_shadow = False
            x, y, z = rng.uniform([-2.2, -0.176, 2.32], [2.21, 0.29, 3.3], (n, 3)).T
            y[:48] += 1.258
            v = rng.uniform(0.59, 1.001, n)
            az = rng.uniform(0.01, tau, n)
            tumble = rng.uniform(3.1, 6.31, n) * np.sign(x)
            t0 = rng.uniform(1.353, 2.773, n)
            t0[:33] += 3.76
            self.items.append((mesh, x, y, z, shapes, v, az, tumble, t0))

    def pose(self, i):
        t = (i - 1) / 25.0
        for obj, x, y, z, sc, vel, az, tumble, t0 in self.items:
            age = np.maximum(0.0, t - t0)
            d = age * vel
            point = vec(
                x + 0.291 * np.sin(d * 4.76 + az),
                y + 0.12 * np.sin(d * 4.6 + az),
                z - d + 0.071 * np.cos(d * 7.1 + az),
            )
            matrix = zr(az + age * tumble * 0.638) @ yr(az + age * tumble) @ xr(age * 3.57)
            factor = np.clip((point[:, 2] - 0.861) / 0.206, 0.0, 1.0)
            factor *= np.clip(7.27 * (t - t0), 0.0, 1.0)
            coords = (sc @ T(matrix)) * factor[:, None, None] + point[:, None, :]
            setco(obj.data.vertices, coords)
            obj.data.update()


class Chorus:
    def __init__(self, shot, w, preview=False):
        from finale import jump, reprise
        from location import label as set_name

        self.shot = shot
        s = self.s = load("11")
        s.frame_end = LENGTH[shot]
        release_cameras(s)
        self.old = set(s.objects)
        self.cam = camera(s, "A place at the table | " + shot)
        self.players = Troupe(s, w, preview)
        self.actors = self.players.actors
        action = jump if shot == "21" else reprise
        for actor in ["Lead", "Senior", "Junior", "Bob", "Pony", "Host"]:
            t = action(w, actor)
            self.players.add(
                t, detail=0.817 if actor == "Lead" else (0.47 if actor == "Host" else 0.578)
            )
        self.new = set(s.objects) - self.old
        self.art = dress(s, self)
        clear_reverse(s)
        if shot == "21":
            for ob in self.old:
                if set_name(ob) == "Stool" and abs(ob.location.x) < 1.151:
                    for o in [ob, *ob.children_recursive]:
                        o.hide_render = True
            # Raise the central pendant out of the hero's silhouette.
            # Hold its cable end against the ceiling while shortening it.
            for ob in s.objects:
                if not ob.name.startswith("Paper lanterns |"):
                    continue
                vs = ob.data.vertices
                co = np.empty((len(vs), 3), "f")
                vs.foreach_get("co", co.ravel())
                center = (np.abs(co[:, 0] - 0.038) < 0.61) & (co[:, 1] > 1.35) & (co[:, 2] < 3.2)
                co[center, 2] += 0.347
                setco(vs, co)
                ob.data.update()
            self.stream = Confetti()
        self.hero = self.actors["Lead"].take.world_at("Skull", 1)
        s.cycles.max_bounces = 5
        s.cycles.diffuse_bounces = 2
        s.cycles.seed = 50631
        s["glow"] = 1.013
        if preview:
            s.render.use_simplify = True
            s.render.simplify_subdivision_render = 1

    def goto(self, i, u):
        self.players.pose(i)
        self.art.pose(i, i)
        cam = self.cam
        hero = self.hero[i - 1]
        if self.shot == "21":
            self.stream.pose(i)
            from finale import jump_lens

            clip, *view = jump_lens(i, u, hero)
            cam.data.clip_start = clip
            point_camera(cam, *view)
        else:
            if i < 49:
                # Wide low angle between the near actors. Set the focus
                # on the five glass rims as the palms arrive.
                v = ease(i, 1.0, 46.0)
                cam.data.clip_start = 0.089
                point_camera(
                    cam,
                    (-0.119 + 0.171 * v, -1.032 + 0.146 * v, 1.183 - 0.099 * v),
                    (0.0, 0.02, 1.106 - 0.017 * v),
                    33.61 + 2.57 * v,
                    6.7,
                    (0.0, 0.063, 1.022),
                )
            else:
                v = (i - 49.0) / 68.0
                cam.data.clip_start = 1.813
                point_camera(
                    cam,
                    (0.164 - 0.326 * v, -3.539 - 0.091 * v, 2.478 - 0.116 * v),
                    (0.0, 0.163, 1.104),
                    40.39 + 1.67 * v,
                    7.51,
                    (0.0, 0.351, 1.201),
                )

    def close(self):
        self.players.close()

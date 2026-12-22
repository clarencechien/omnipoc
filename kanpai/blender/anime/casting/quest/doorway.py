"""Entry and farewell. The camera crosses the threshold with the lead."""

from stage import *
from alley import Alley
from players import Performance, Troupe, track, sweep, pulse, blink, deg, cross


def arrival(work):
    t = Performance(
        work,
        "02",
        "Lead",
        "30b",
        lambda u: 0.071 + 0.756 * u - 0.151 * sweep(u, 0.43, 0.922) + 0.025 * sweep(u, 0.839, 1),
    )
    u = t.u
    transfer = sweep(u, 0.78, 0.884)
    x = t.world[:, 0, 3].copy()
    x += 2.998 - x[-1]
    y = 0.105 - 0.413 * sweep(u, 0.18, 0.53) + 0.416 * sweep(u, 0.54, 0.89)
    t.world[:, 0, 3] = x
    t.world[:, 1, 3] = y
    t.world[:, 2, 3] = 0.015 + 0.188 * transfer
    t.world[:, :3, :3] = zr(
        deg(90.0 - 8.0 * pulse(u, 0, 0.19, 0.29, 0.49) + 12.0 * pulse(u, 0.53, 0.68, 0.79, 0.933))
    )
    reach = sweep(u, 0.515, 0.747)
    duck = sweep(u, 0.764, 0.924)
    t.sway(7 * reach + 2.1 * np.sin(14 * u), 14 * duck - 3.66 * reach, -3 * reach)
    t.head(
        -21 * pulse(u, 0.037, 0.241, 0.385, 0.603) + 9 * reach,
        3.0 + 6.3 * pulse(u, 0.18, 0.27, 0.47, 0.619) - 13 * duck,
        2.4 * np.sin(u * 8.57) + 2 * reach,
        0.21,
    )
    relax = sweep(u, 0.26, 0.452)
    t.acting(
        smile=0.14 + 0.5 * relax + 0.04 * np.sin(u * 14),
        jaw=0.032 + 0.082 * relax + 0.034 * np.sin(u * 25) ** 2,
        blink=blink(u, 0.142, 0.541, 0.88, width=0.024),
        look_x=-0.42 * pulse(u, 0, 0.124, 0.411, 0.49) + 0.27 * reach,
        look_up=0.343 * pulse(u, 0.08, 0.18, 0.635, 0.692) - 0.12 * duck,
        brows=0.082 + 0.26 * pulse(u, 0.07, 0.15, 0.32, 0.43),
        cheek=0.176 + 0.239 * relax,
        round=0.082,
        asym=0.118,
    )
    crest = sweep(u, 0.748, 0.881)
    release = sweep(u, 0.91, 1.052)
    target = vec(
        -0.249 + 0.019 * crest,
        -0.34 + 0.181 * crest - 0.145 * release,
        1.582 + 0.064 * crest - 0.04 * duck - 0.269 * release,
    )
    pole = vec(-0.799, 0.27 - 0.17 * reach, -0.38 - 0.39 * reach)
    t.solve_arm(
        -1,
        target,
        roll=28 * reach,
        amount=reach,
        arc=0.169,
        open_hand=True,
        twirl=18 * reach,
        direction=vec(-0.063, -0.74 + 0.49 * crest - 0.38 * release, 0.93),
        shoulder=yr(0.22 * reach) @ zr(0.18 * reach),
        pole=pole,
    )
    return t


class Arrival(Alley):
    def __init__(self, shot, work, preview):
        super().__init__(shot)
        self.players = Troupe(self.s, work, preview)
        self.lead = t = arrival(work)
        self.players.add(t)
        self.head = t.world_at("Skull", 1)
        self.tip = t.world_at("Finger.3.3.R", 1)
        from joints import lowpass

        self.rail = lowpass(self.head, 48)
        self.flank = lamp(
            self.s,
            "Last daylight",
            (-1.45, -1.976, 2.287),
            (0.18, 0.11, 1.434),
            53,
            1.66,
            (0.85, 0.911, 1),
        )
        lamp(
            self.s,
            "Restaurant key",
            (2.25, -1.492, 2.05),
            (0.184, 0, 1.458),
            68,
            (1.22, 1.42),
            (1, 0.663, 0.371),
        )
        lamp(
            self.s,
            "Rim",
            (0.228, 1.773, 2.61),
            (-0.214, 0.05, 1.4),
            118,
            (2.01, 0.476),
            (1, 0.456, 0.187),
        )

    def goto(self, i, u):
        super().goto(i, u)
        self.players.pose(i)
        h = self.head[i - 1]
        for o, sign in self.sliders:
            o.delta_location.y = -sign * 0.882 * ease(u, 0.512, 0.862)
        for j, o in enumerate(self.entrance):
            gain = (0.18, 0.91, 1.0, 1.06, 0.23)[j]
            lift = ease(u, 0.716 + 0.022 * abs(j - 2), 0.903 + 0.011 * abs(j - 2))
            o.rotation_euler.x += gain * (1.046 * lift - 0.085 * sin(u * 28) * lift)
            o.rotation_euler.y = (2 - j) * 0.055 * lift
        if i <= 65:
            a = (i - 1) / 64.0
            c = self.rail[i - 1] + lerp((1.369, -1.297, -0.271), (0.736, -1.304, 0.026), a)
            p = self.rail[i - 1] + lerp((0.197, 0.01, -0.109), (0.144, -0.008, -0.005), a)
            point_camera(self.cam, c, p, 48 + 3 * a, 2.91, h + np.array([0.082, -0.081, 0.004]))
        elif i <= 111:
            a = (i - 66) / 45.0
            c = lerp((-0.874, -1.711, 1.328), (0.364, -1.471, 1.486), a)
            p = lerp((1.939, 0.073, 1.628), (2.239, -0.073, 1.714), a)
            point_camera(
                self.cam,
                c,
                p,
                32 + 5 * a,
                3.64,
                lerp((2.366, 0.04, 1.958), h, ease(a, 0.11, 0.719)),
            )
        else:
            a = (i - 112) / 34.0
            c = lerp((0.731, -1.336, 1.569), (1.662, -0.379, 1.635), a)
            p = lerp((2.233, -0.088, 1.82), (3.742, 0.107, 1.664), ease(a))
            point_camera(
                self.cam,
                c,
                p,
                43.0 - 6 * a,
                3.71,
                lerp((2.28, -0.122, 1.88), h, ease(a, 0.39, 0.96)),
            )

    def close(self):
        self.players.close()


class Farewell(Alley):
    def __init__(self, shot, work, preview=False):
        from gait import homeward

        super().__init__(shot)
        self.players = Troupe(self.s, work, preview)
        for name in ["Junior", "Pony", "Lead", "Senior", "Bob"]:
            t = homeward(work, name)
            self.players.add(t, detail=0.734 if name == "Lead" else 0.549, winter=name == "Lead")
        lamp(
            self.s,
            "Street lamp",
            (-1.436, -2.614, 2.791),
            (0.381, 0.374, 1.32),
            184.0,
            2.42,
            (1.0, 0.698, 0.48),
        )
        lamp(
            self.s,
            "Sky",
            (-1.37, 3.31, 3.54),
            (0.134, 0.227, 0.734),
            113.0,
            1.921,
            (0.556, 0.661, 1.0),
        )
        lamp(
            self.s,
            "Light from the bar",
            (2.17, 0.141, 2.294),
            (0.173, 0.221, 1.21),
            151.0,
            (1.444, 1.025),
            (1.0, 0.48, 0.21),
        )
        if preview:
            self.s.render.use_simplify = True
            self.s.render.simplify_subdivision_render = 1

    def goto(self, i, u):
        super().goto(i, u)
        self.players.pose(i)
        for o, sign in self.sliders:
            o.delta_location.y = -0.782 * sign * (1.0 - ease(u, 0.13, 0.642))
        c = lerp((-2.082, -2.858, 1.232), (-2.16, -1.604, 1.061), u)
        f = lerp((1.012, 0.087, 0.96), (-0.462, 2.579, 0.914), u)
        point_camera(self.cam, c, f, 29.61 - 0.473 * u, 6.041, f + [0.0, 0.0, 0.386])
        # Keep the nearest flurry out of the lens during the tracking move.
        self.cam.data.clip_start = 0.735

    def close(self):
        self.players.close()

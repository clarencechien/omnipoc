"""Relax each free hand while the other one greets the arriving guest."""

import numpy as np
from joints import bell, smooth, vec, lowpass
from bones import side

CAST = {"Bob": 1, "Pony": -1, "Junior": 1}

# Slipping support from the ring to the little finger during a turn.
# These are fitting keys in mm over the animated skirt and trousers,
# obtained by probing the deformed material from the underside of the hand.
SETTLE = {
    "Bob": [
        [1, 15.78],
        [5, 15.16],
        [9, 14.52],
        [13, 14.05],
        [17, 14.2],
        [21, 13.36],
        [24, 12.1],
        [25, 11.52],
        [29, 10.67],
        [30, 10.28],
        [32, 9.95],
        [33, 9.33],
        [35, 8.74],
        [37, 7.99],
        [41, 5.75],
        [44, 3.63],
        [45, 2.32],
        [49, 0.48],
        [53, 1.26],
        [57, 4.43],
        [61, 6.65],
        [62, 7.43],
        [65, 8.45],
        [66, 9.54],
        [69, 10.21],
        [73, 11.2],
        [77, 11.65],
        [81, 13.28],
        [85, 14.86],
        [88, 15.81],
        [89, 16.43],
        [93, 17.2],
        [94, 17.6],
        [97, 17.79],
        [101, 17.93],
        [102, 17.88],
    ],
    "Pony": [
        [1, 0],
        [5, 0],
        [9, -0.01],
        [13, 0.02],
        [17, -0.05],
        [21, 0.05],
        [24, -0.05],
        [25, 1.08],
        [29, 1.59],
        [30, -3.23],
        [32, -4.77],
        [33, -0.78],
        [35, 4],
        [37, 8.18],
        [41, 9.43],
        [44, 6.63],
        [45, 6.1],
        [49, 5.87],
        [53, 5.32],
        [57, 4.97],
        [61, 5.13],
        [62, 5.23],
        [65, 5.35],
        [66, 5.56],
        [69, 5.8],
        [73, 5.98],
        [77, 6.81],
        [81, 8.05],
        [85, 10.6],
        [88, 12.04],
        [89, 12.94],
        [93, 14.84],
        [94, 16.02],
        [97, 16.97],
        [101, 18.49],
        [102, 18.68],
    ],
}


def lift(who, tick):
    marks = SETTLE[who]
    return lowpass(np.interp(tick, *np.transpose(marks)), 9) * 0.001


def act(t):
    if t.shot != "03" or t.who not in CAST:
        return
    s = CAST[t.who]
    tag = side(s)
    f = np.arange(t.F) + 1

    def fade(a, b):
        return smooth((f - a) / (b - a))

    if t.props or not t.seated or hasattr(t, "greeting"):
        raise ValueError("Expected a seated guest with two free hands before the wave")
    w = t.at("Wrist" + tag)
    # First to wave. Let her left hand settle onto the moving skirt.
    if t.who == "Bob":
        first = bell(f - 25.0, 11.0)
        answer = bell(f - 50.0, 9.0)
        base = t.at("Thigh" + tag)
        dest = base + vec(
            0.083 - 0.011 * first, -0.188 - 0.009 * answer, 0.105 + 0.009 * first + 0.003 * answer
        )
        aim_at = vec(-0.39 + 0.065 * first, -1.0, -0.182 - 0.062 * first)
        roll = 75.0 - 13 * first + 5 * answer
        bend = 1.0 + 3.0 * first - 1.3 * answer
        pole = [s * 0.38, 0.56, -0.74]
    elif t.who == "Pony":
        # Finish the conversation palm up, then turn onto the thigh.
        dropping = fade(8, 42)
        tilt = fade(7, 46)
        rest = bell(f - 56, 11)
        base = t.at("Thigh" + tag)
        dest = base + vec(
            -0.058 - 0.015 * dropping,
            -0.147 - 0.022 * dropping + 0.009 * rest,
            0.122 - 0.024 * dropping + 0.009 * rest,
        )
        aim_at = vec(0.339 - 0.136 * dropping, -1.0, -0.047 - 0.165 * dropping - 0.037 * rest)
        roll = s * (-42.0 + 97 * tilt - 5 * rest)
        bend = -2.7 + 4.5 * dropping - 1.7 * rest
        pole = [s * 0.39, 0.51, -0.82]
    else:
        # When the camera dollies to the drink, invite the arriving
        # friend with this hand. The right wrist still follows the wave.
        offer = fade(32, 76)
        recoil = fade(78, 103)
        breath = bell(f - 34, 14)
        dest = w + vec(
            -0.026 * offer + 0.017 * recoil,
            -0.049 * offer + 0.034 * recoil,
            0.025 * breath + 0.049 * offer - 0.057 * recoil,
        )
        roll = -40 - 18.0 * offer + 27 * recoil
        aim_at = vec(-0.27 - 0.28 * offer, -1.0, -0.231 + 0.363 * offer - 0.221 * recoil)
        bend = 1.3 - 5 * offer + 2.4 * recoil
        pole = [0.64, 0.34, -0.71]
    if t.who in SETTLE:
        dest[:, 2] += lift(t.who, f)
    fixed = side(-s)
    opposite = {name: t.R[name].copy() for name in t.R if name.endswith(fixed)}
    t.greeting = (REVISION, tag)
    t.welcome_mugs = MUGS
    t.solve_arm(s, dest, direction=aim_at, roll=roll, bend=bend, pole=pole, open_hand=True)
    if any(not np.array_equal(t.R[n], v) for n, v in opposite.items()):
        raise ValueError((t.who, "The wave changed during the free-arm solve"))


# In the wide shot only the raised hand should open into the wave.
# The supporting fingers adduct and bend on three different joint arcs.
REST = "finger pads | resting turn v1"


def settle_fingers(t):
    if t.shot != "03" or t.who not in SETTLE or not hasattr(t, "greeting"):
        return
    import sweep_gesture as pose
    from joints import around, unit, dot, aim, length

    tag = t.greeting[1]
    bob = t.who == "Bob"
    s = 1 if bob else -1
    f = np.arange(1, t.F + 1, dtype=float)
    row, inward, toward = pose.coordinates(t, tag)
    wrist = t.at("Wrist" + tag).copy()
    tips = pose.tips(t, tag)
    for d, chain in enumerate(pose.side_keys(tag)):
        # The little finger takes the weight first. Follow the turn
        # with the longer fingers, then loosen the index to answer.
        q = f - (3 - d) * (1.58 if bob else 2.14)
        settling = 0.73 + 0.24 * smooth((q - 5) / 21) if bob else 0.32 + 0.67 * smooth((q - 6) / 25)
        ease = bell(q - (45 if bob else 62), 11)
        flex = np.array(
            ([10.9, 28.0, 36.0], [11.0, 30.0, 41.0], [10.2, 28.0, 39.0], [9.7, 28.0, 40.0])[d]
        )
        if not bob:
            flex += np.array(
                ([2.0, 4.0, 8.0], [0.0, 3.0, 6.0], [1.0, 3.0, 4.0], [0.8, 2.0, 5.0])[d]
            )
        for j, key in enumerate(chain):
            v = unit(t.at(key, 1) - t.at(key))
            a = np.arctan2(dot(v, inward), dot(v, toward))
            z = np.arcsin(dot(v, row).clip(-1.0, 1.0))
            loosen = (3 - d) * ease * (0.84, 1.41, 1.89)[j]
            shift = (1.6, 3.0, 4.3)[j] * np.sin(
                (q - 0.48 * j) * (0.126 if bob else 0.114) + d * 0.48
            )
            curl = np.deg2rad(flex[j] + shift - loosen)
            fan = np.deg2rad((10.2, 7.6, 5.9, 3.8)[d] + (1.2 - 0.45 * d) * ease)
            angle = a + settling * 0.86 * (curl - a)
            spread = z + settling * 0.91 * (fan - z)
            line = toward * np.cos(angle)[:, None] + inward * np.sin(angle)[:, None]
            ray = row * np.sin(spread)[:, None] + line * np.cos(spread)[:, None]
            t.place(key, aim(v, ray) @ t.R[key])
    for j, weight in enumerate((0.48, 0.89, 1.0)):
        key = f"Finger.1.{j+1}" + tag
        follow = bell(f - (53 if bob else 46) - j, 19)
        t.place(key, around(inward, -s * np.deg2rad((3 + 6 * follow) * weight)) @ t.R[key])
    drift = 1000 * length(t.at("Wrist" + tag) - wrist).max()
    change = 1000 * (pose.tips(t, tag) - tips)
    t.rest_fingers = dict(
        revision=REST,
        wrist_mm=round(float(drift), 5),
        tip_mm=round(float(length(change).max()), 4),
        step_mm=round(float(length(np.diff(change, axis=0)).max()), 4),
    )


REVISION = "greeting | turn on stool v3"
FACING = {"arm": "Junior.L", "rows": 81, "fraction": 0.44, "limit_mm": 4}


def reach_liner(a):
    """Limit the inner solve by the actual underside of the jacket sleeve.

    The arm can clear both cut panels and still pull the lining through
    the thickened shell. Keep skin, lining and the inside of the shell
    in this order as the left palm turns over.
    """
    from blocks import panels
    import sweep_lining as layer

    skin = a.surfaces["Arm.L"]
    (sleeve,) = (p for p in panels(a) if p.name == "Set sleeve.L")
    shell = sleeve.ob
    (under,) = (o for o in a.rig.children if o.name == "Lining | " + shell.name)
    if len(under.data.vertices) != len(shell.data.vertices) or sleeve.q.shape[0] != FACING["rows"]:
        raise ValueError("Check the easing rows in the reaching sleeve")
    layer.elbow(a, skin)
    layer.ease_liner(
        a,
        skin,
        shell,
        under,
        fraction=FACING["fraction"],
        limit=0.001 * FACING["limit_mm"],
        rows=sleeve.q.shape[0],
    )
    a.offer_lining = dict(FACING)


# Keep the reserved drink and the two nearest the lens. Leave the space
# through which the right arm rises behind the short-haired guest.
MUGS = (
    (0, 0.32, 0.1),
    (-0.570, 0.450, 2.08),
    (0.713, 0.269, -0.4),
    (-0.484, -0.263, 0.176),
    (0.558, -0.344, 2.36),
)


def profile():
    return {
        "blocking": REVISION,
        "seats": dict(CAST),
        "fingers": REST,
        "lining": dict(FACING),
        "mugs": [list(row) for row in MUGS],
    }


def require_settings(k, configs):
    if k == "03" and (not configs or any(r.get("greeting") != profile() for r in configs)):
        raise ValueError("Use the new left arms, right palm and all five glasses")


def check_stage(stage):
    if stage.shot != "03" or tuple(stage.welcome_mugs) != MUGS or len(stage.beers) != 5:
        raise ValueError("Unexpected drink placement")
    if getattr(stage.actors["Junior"], "offer_lining", None) != FACING:
        raise ValueError("Check the left sleeve as the hand opens")
    for who, s in CAST.items():
        t = stage.actors[who].take
        if getattr(t, "greeting", None) != (REVISION, side(s)):
            raise ValueError(("Check free arm and sleeve", who))
    import sweep_lining

    for name in SETTLE:
        a = stage.actors[name]
        if getattr(a, "elbow_backing", None) != sweep_lining.REVISION:
            raise ValueError((name, "Check the inner elbows"))
        check_fingers(name, getattr(a.take, "rest_fingers", {}))
    return profile()


def check_fingers(name, memo):
    if (
        name not in SETTLE
        or memo.get("revision") != REST
        or memo.get("wrist_mm") != 0
        or not 5 < memo.get("tip_mm", 0) < 50
        or not 0 < memo.get("step_mm", 0) < 4
    ):
        raise ValueError((name, "Check the cascade of finger joints", memo))

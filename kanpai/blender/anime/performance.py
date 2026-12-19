"""Acting tracks in shot time. Coordinates are in metres, angles in radians."""

from math import cos, sin, pi, exp
from mathutils import Vector, Matrix, Euler
from rig import SIDES

V = Vector
TAU = 2 * pi


def ease(t, a, b):
    x = max(0, min(1, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def beat(t, a, b, c, d):
    return ease(t, a, b) * (1 - ease(t, c, d))


def bell(t, center, width):
    return exp(-(((t - center) / width) ** 2))


def rot(x=0, y=0, z=0):
    return Euler((x, y, z)).to_matrix().to_4x4()


def pose(xyz, *angles):
    return Matrix.Translation(xyz) @ rot(*angles)


def rhythm(a, t):
    # A sharp inhalation, then successively softer exhalations.
    u = t - (0.02, 0.06, -0.035, 0.01, -0.02, 0.045)[a.index]
    return bell(u, 0.493, 0.041) + 0.72 * bell(u, 0.588, 0.034) + 0.44 * bell(u, 0.666, 0.045)


def answer(a, t):
    return beat(t, 0.12, 0.32, 0.56, 0.74) if a.who == "Bob" else beat(t, 0.294, 0.48, 0.705, 0.91)


def phrase(a, s, t):
    """Smile amplitude, jaw, gaze X/Y, eyebrow lift and lid aperture."""
    j = a.index
    w = a.who
    if s.name == "28d":
        delay = (0.037, -0.068, 0.014, 0.066, -0.025, 0.095)[j]
        u = t - delay
        smile = 0.22 + 0.77 * beat(u, 0.128, 0.41, 0.801, 1.09)
        laugh = rhythm(a, t)
        jaw = 0.055 + 0.55 * beat(u, 0.2, 0.39, 0.76, 0.94) + 0.32 * laugh
        # Look to a neighbour, find the lens, relax after the flash.
        look = [0.21, 0.22, -0.24, 0.19, -0.22, -0.21][j] * (
            1 - ease(u, 0.138, 0.174)
        ) + 0.1 * sin(3.9 * j) * ease(t, 0.915, 0.955)
        gaze_y = -0.09 + 0.14 * ease(u, 0.11, 0.163)
        lift = bell(u, 0.218, 0.11) + 0.4 * laugh
        shut = beat(u, 0.37, 0.41, 0.61 + 0.025 * j, 0.662 + 0.025 * j)
        if w in ("Lead", "Senior"):
            shut = beat(u, 0.45, 0.49, 0.637, 0.7)
        shut = max(shut, beat(t, 0.84, 0.867, 0.875, 0.92))
        blink = 0.07 + 0.017 * j
    elif s.name == "11":
        u = t - [0.07, 0, -0.045, 0.03, 0.056, -0.022][j]
        smile = 0.21 + 0.76 * beat(u, 0.081, 0.322, 0.689, 1.06)
        jaw = 0.047 + 0.55 * beat(u, 0.083, 0.301, 0.666, 0.923) + 0.43 * rhythm(a, t)
        look = [0.18, -0.25, 0.26, -0.24, 0.18, -0.2][j] * (1 - ease(u, 0.127, 0.16))
        look += 0.23 * sin(2.46 * j) * ease(u, 0.717, 0.756)
        gaze_y = 0.07 - 0.205 * beat(u, 0.16, 0.23, 0.531, 0.63)
        lift = 0.85 * bell(u, 0.231, 0.105) + 0.46 * rhythm(a, t)
        shut = beat(u, 0.35, 0.403, 0.538 + 0.012 * j, 0.589 + 0.012 * j)
        blink = 0.825 - 0.031 * j if w != "Senior" else 0.127
    elif s.name == "19":
        response = answer(a, t)
        typist = w not in ("Pony", "Bob")
        if typist:
            response = beat(
                t, 0.25 + 0.049 * j, 0.345 + 0.049 * j, 0.457 + 0.05 * j, 0.578 + 0.05 * j
            )
        smile = 0.007 + (0.55 if typist else 0.94) * response
        jaw = (0.245 if typist else 0.48) * response * (0.74 + 0.26 * cos(13 * pi * t + 1.43 * j))
        glance = (
            beat(t, 0.18 + 0.049 * j, 0.226 + 0.049 * j, 0.468 + 0.05 * j, 0.51 + 0.05 * j)
            if typist
            else response
        )
        look = (0.25 if j < 2 else -0.25) * glance + 0.051 * sin(2 * pi * t * 2 + j)
        gaze_y = -0.167 + 0.266 * glance
        lift = glance
        shut = 0.86 * bell(t, 0.487 if j == 0 else 0.661, 0.052) if not typist else 0
        blink = [0.804, 0.189, 0.785, 0.212, 0.324][j]
    else:
        smile = 0.012 + 0.49 * beat(t, 0.465, 0.649, 0.749, 0.98)
        jaw = 0
        look = 0.025 + 0.18 * beat(t, 0.19, 0.25, 0.542, 0.596)
        gaze_y = 0.205 * beat(t, 0.24, 0.389, 0.539, 0.637) - 0.07
        lift = 0.30 * bell(t, 0.48, 0.112)
        shut = 0.11 * bell(t, 0.708, 0.046)
        blink = 0.561
    if s.name in ("11", "28d"):
        smile *= 1 - (0.031 + 0.045 * (j % 3)) * sin(12 * t + 1.71 * j) ** 2
        jaw *= (1.0, 0.85, 0.94, 0.74, 0.87, 1.0)[j]
        if s.name == "28d" and w in ("Pony", "Junior"):
            shut *= 1 - 0.95 * beat(t, 0.476 + 0.02 * j, 0.557 + 0.02 * j, 0.718, 0.79)
    closed = max(shut, beat(t, blink - 0.022, blink, blink + 0.008, blink + 0.04))
    return smile, min(1, jaw), look, gaze_y, lift, (1 - closed) * (1 - 0.17 * smile)


def arms(p, side, target, hint, height=0):
    suf = SIDES[side]
    # Scapulohumeral rhythm. Reach moves the shoulder blade around the rib
    # cage. The clavicle elevates and shortens its lateral projection.
    palm = target.translation
    reach = ease(-palm.y, 0.14, 0.66)
    raise_arm = ease(palm.z, 0.28, 0.76)
    retract = ease(palm.y, -0.04, 0.24)
    s = V(
        (
            side * (0.187 - 0.011 * reach - 0.012 * raise_arm),
            0.024 * retract - 0.047 * reach,
            0.397 + 0.58 * height + 0.030 * raise_arm + 0.011 * reach,
        )
    )
    p["ClavicleTip" + suf] = Matrix.Translation(s)
    d = target.translation - s
    pole = V(hint)
    across = (pole - pole.project(d)).normalized()
    length = max(0.02, d.length)
    upper = 0.305
    lower = 0.282
    along = (length * length + upper * upper - lower * lower) / (2 * length)
    bend = max(0.00036, upper**2 - along**2) ** 0.5
    elbow = s + min(along / length, 0.62) * d + bend * across
    p["Hand" + suf] = target
    p["Elbow" + suf] = Matrix.Translation(elbow)
    p["Socket" + suf] = s


def group(a, p, t):
    j = a.index
    delay = (0.052, -0.058, 0, 0.048, -0.026, 0.085)[j]
    u = t - delay
    take = beat(u, 0.012, 0.108, 0.117, 0.238)
    reach = ease(u, 0.097, 0.39)
    up = (
        reach
        + 0.085 * bell(u, 0.397, 0.048)
        - 0.048 * bell(u, 0.487, 0.059)
        - 0.135 * ease(t, 0.897, 1.038)
    )
    laugh = rhythm(a, t)
    lean = [0.139, 0.079, 0.062, -0.067, -0.071, -0.153][j]
    h = 0.916 + 0.018 * reach - 0.022 * take + 0.016 * laugh - 0.009 * ease(t, 0.897, 1.0)
    turn = [0.123, 0.20, -0.16, 0.16, -0.15, -0.146][j] * (1 - ease(u, 0.16, 0.35))
    p["Spine"] = body = pose(
        (
            0.036 * sin(4 * t + j) + 0.012 * lean * reach,
            -0.033 * reach,
            h + [-0.018, 0.019, 0.004, 0.01, -0.031, 0.021][j],
        ),
        0.029 + 0.106 * reach - 0.064 * laugh,
        lean * (0.59 + 0.31 * reach) + 0.018 * sin(9 * u + j),
        0.59 * turn + 0.055 * sin(4 * u + 2 * j),
    )
    p["Head"] = pose(
        (0, -0.016, 0.703),
        0.04 - 0.108 * reach - 0.11 * laugh + 0.10 * take,
        0.51 * lean + 0.074 * sin(8 * u + j),
        turn,
    )
    side = -1 if j < 3 else 1
    # Staggered arcs. Place the mugs in clear spaces between faces.
    gap = [-0.419, -0.26, -0.139, 0.137, 0.266, 0.414][j]
    x = (j - 2.5) * 0.488 + 0.065
    y = [0.338, 0.363, 0.375, 0.319, 0.342, 0.356][j]
    yaw = [11, 6, 4, -4, -7, -10][j] * pi / 180
    root = pose((x, y, 0), 0, 0, yaw)
    by = y - 0.39 - 0.226 * reach + 0.048 * take + 0.016 * laugh
    bx = 0.066 + gap * (by + 3.44) * 0.923 + side * (0.048 * sin(pi * reach) - 0.048 * (1 - reach))
    bz = 1.138 + [0.315, 0.415, 0.438, 0.335, 0.399, 0.357][j] * up - 0.047 * take + 0.013 * laugh
    spin = rot(0, 0, side * (0.653 - 0.144 * reach + 0.059 * sin(9 * t + j)))
    mug = Matrix.Translation((bx, by, bz)) @ spin @ Matrix.Translation((0, 0.118, 0))
    target = (root @ body).inverted() @ mug
    arms(p, side, target, (side * 0.32, 0.15, -1), 0.043 * reach)
    if j in (0, 2, 4):
        hand = (-side * 0.377, 0.221, 0.317 + 0.067 * reach + 0.023 * laugh)
        arms(p, -side, pose(hand, 0.1, side * 0.41, 0), (-side * 0.21, 1, -0.64))
    else:
        arms(
            p,
            -side,
            pose(
                (
                    -side * (0.176 + 0.025 * sin(8 * u + j)),
                    -0.183 - 0.053 * reach - 0.025 * laugh,
                    0.103 + 0.054 * take + 0.042 * reach + 0.014 * laugh,
                ),
                -0.25 - 0.16 * reach,
                side * 0.28,
                side * (0.6 + 0.29 * reach),
            ),
            (-side * 0.6, 0.77, -0.27),
        )


def toast(a, p, t):
    j = a.index
    who = a.who
    u = t - [0.06, 0, -0.045, 0.03, 0.056, -0.022][j]
    start = [0.14, 0.121, 0.076, 0.157, 0.092, 0.109][j]
    # A short hold at 0.49 ensures a single point of contact for all five rims.
    gather = ease(t, start, 0.445 + 0.007 * j)
    away = ease(t, 0.525 + 0.013 * j, 0.863 + 0.017 * j)
    k = gather - 0.90 * away
    prep = bell(t, start, 0.056)
    laugh = rhythm(a, t)
    nod = bell(u, 0.24, 0.064) - 0.65 * laugh
    pitch = 0.31 * k - 0.049 * prep + 0.025 * nod
    roll = {"Pony": -0.139, "Bob": 0.137, "Junior": 0.077, "Senior": -0.086}.get(who, 0)
    glance = [0.13, -0.22, 0.31, -0.25, 0.16, -0.19][j] * (
        1 - ease(u, 0.142, 0.305) - 1.46 * ease(u, 0.651, 0.853)
    )
    if who == "Host":
        p["Spine"] = pose((0, 0, 0.922 + 0.015 * laugh), 0.099 * bell(u, 0.41, 0.15), 0, 0.16)
        p["Head"] = pose((0, -0.016, 0.705), 0.203 - 0.14 * laugh, 0.063 * sin(7 * t), 0.19)
        for side in SIDES:
            arms(
                p,
                side,
                pose((side * 0.202, -0.401, 0.138 + 0.036 * laugh), 0, 0, 0),
                (side * 0.4, 0.1, -1),
            )
        return
    p["Spine"] = body = pose(
        (0, -0.06 * k, 0.55 + 0.014 * prep + 0.012 * laugh), pitch, roll, 0.37 * glance
    )
    p["Head"] = pose(
        (0, -0.016, 0.705),
        0.108 - 0.29 * k - 0.124 * laugh + 0.044 * nod,
        -0.47 * roll + 0.054 * sin(j + 9 * t),
        glance,
    )
    for side in SIDES:
        if side not in a.grip:
            target = pose((side * 0.22, -0.315, 0.824 + 0.027 * k), 0, 0, 0.14 * side)
        else:
            pos = a.root.location
            angle = (
                (72 if pos.y > 0 else 144) * (1 if pos.x > 0 else -1) * pi / 180 if pos.x else 0
            )
            hit = V((0.109 * sin(angle), 0.109 * cos(angle), 0.99))
            point = a.root.matrix_world.inverted() @ hit
            # Each resting centre stays on the outward side of both neighbour
            # contact planes. Independent timing cannot cut across another rim.
            xy = {
                "Lead": (-0.078, 0.324),
                "Junior": (-0.394, 0.378),
                "Senior": (0.404, 0.366),
                "Bob": (-0.31, -0.429),
                "Pony": (0.322, -0.411),
            }[who]
            idle = a.root.matrix_world.inverted() @ V((*xy, 0.844))
            center = idle.lerp(point, k)
            center.z += (
                0.102 * sin(pi * gather) + 0.12 * sin(pi * away) - 0.014 * prep + 0.026 * away
            )
            center.x += side * 0.018 * (1 - k) * sin(9 * t + j)
            target = (
                Matrix.Translation(center)
                @ rot(0, 0, side * (0.41 - 0.394 * k))
                @ Matrix.Translation((0, 0.118, 0))
            )
        arms(
            p,
            side,
            body.inverted() @ target,
            (side * 0.58, 0.17, -1),
            0.048 * k if side in a.grip else 0,
        )


def typing(a, side, t):
    # Separate four-finger sequences with a pause to acknowledge the wave.
    s = t * 4.68
    j = a.index
    pause = beat(t, 0.26 + 0.049 * j, 0.31 + 0.049 * j, 0.465 + 0.05 * j, 0.56 + 0.05 * j)
    pattern = (0, 1, 0, 2, 1, 3, 0, 1, 2, 0, 1, 0)
    phase = s * (4.35 + 0.22 * j) + 0.127 * sin(9 * s) + 0.52 * side + 0.31 * j
    return [
        (1 - pause)
        * sum(
            bell(phase, k, 0.255)
            for k in range(int(phase) - 1, int(phase) + 2)
            if pattern[(k + 4 * side + j) % len(pattern)] == d
        )
        for d in range(4)
    ]


def work(a, p, t):
    j = a.index
    visitor = a.who in ("Bob", "Pony")
    u = t - 0.049 * j
    react = answer(a, t) if visitor else beat(u, 0.22, 0.341, 0.482, 0.606)
    face = 1 if j < 2 else -1
    p["Spine"] = body = pose(
        (0.012 * sin(5 * t + j), -0.008, 0.55 + 0.009 * react),
        0.108 - 0.128 * react,
        -0.045 * face * react,
        -0.093 * face * react,
    )
    p["Head"] = pose(
        (0, -0.016, 0.701),
        0.19 - 0.301 * react + 0.024 * sin(15 * t + j),
        0.094 * face * react,
        face * (-0.127 + 0.334 * react),
    )
    if a.who == "Lead":
        p["Head"] @= rot(
            0.135 * bell(t, 0.611, 0.052) - 0.064 * bell(t, 0.691, 0.049),
            -0.046 * react,
            0.035 * react,
        )
    for side in SIDES:
        if visitor and side == 1:
            swing = sin((t - (0.105 if j == 0 else 0.314)) * TAU * 5.4)
            x = 0.154 + (0.147 + 0.062 * swing) * react
            hand = pose(
                (x, -0.4 + 0.163 * react, 0.286 + (0.409 + 0.026 * cos(26 * t)) * react),
                -1.09 * react,
                0.35 * swing * react,
                -0.29 * face * react,
            )
            arms(p, side, hand, (0.56, 0.3, -1), 0.036 * react)
        else:
            strength = max(typing(a, side, t)) if not visitor else 0
            hand = pose(
                (
                    side * (0.069 + 0.012 * sin(21 * t + j + side)),
                    -0.446 + 0.017 * sin(18 * t + j + side),
                    0.815 - 0.005 * strength + 0.01 * react,
                ),
                0,
                0.04 * side,
                -0.094 * side,
            )
            arms(p, side, body.inverted() @ hand, (side * 0.72, 0.35, -1))


def walk(a, p, t):
    q = 12 * pi * t
    look = beat(t, 0.177, 0.393, 0.559, 0.819)
    body = p["Spine"]
    body.translation = V((0.034 * sin(q), 0, 0.899 - 0.021 * cos(2 * q - 0.38) + 0.005 * look))
    body = Matrix.Translation(body.translation) @ rot(
        0.092 - 0.062 * look, -0.045 * sin(q + 0.21), 0.121 * cos(q - 0.23) + 0.211 * look
    )
    p["Spine"] = body
    p["Head"] = pose(
        (0, -0.02, 0.702),
        0.092 - 0.273 * look + 0.017 * cos(2 * q),
        0.04 * sin(q),
        0.58 * look - 0.068 * cos(q),
    )
    for side, suf in SIDES.items():
        swing = side * cos(q - 0.213)
        target = pose(
            (
                side * (0.256 + 0.017 * swing),
                -0.089 + 0.223 * swing,
                -0.125 + 0.071 * swing * swing - 0.021 * swing,
            ),
            0.29 * swing,
            0.068 * side,
            0.74 * side,
        )
        arms(p, side, target, (side * 0.22, 1, -0.25))
        ankle = p["Foot" + suf].translation
        hip = body @ V((side * 0.102, 0, 0))
        axis = ankle - hip
        pole = V((side * 0.06, -1, 0))
        knee = (hip + ankle) * 0.5 + (pole - pole.project(axis)).normalized() * max(
            0.00036, 0.433**2 - 0.25 * axis.length_squared
        ) ** 0.5
        p["Knee" + suf] = Matrix.Translation(knee)


def animate(original):
    def sample(a, s):
        f = s.frame_current
        p = original(a, s)
        t = (f - 1) / (s.frame_end - 1)
        {"11": toast, "19": work, "28d": group, "30b": walk}[s.name](a, p, t)
        if s.name in ("11", "19"):
            # In the torso basis the elbow can dip below the tabletop when a
            # character leans in. Resolve that contact in the seat's coordinates.
            spine = p["Spine"]
            for suffix in SIDES.values():
                elbow = p["Elbow" + suffix]
                point = spine @ elbow.translation
                floor = 1.105 if a.who == "Host" else (0.824 if s.name == "11" else 0.815)
                delta = floor - point.z
                point.z += 0.5 * (delta + (delta**2 + 0.00016) ** 0.5)
                elbow.translation = spine.inverted() @ point
        # Neck pivot under the skull. Transfer tilt to translation so the
        # chin follows an arc, and offset the recoveries of neck and trunk.
        h = p["Head"]
        pivot = V((0, -0.009, 0.117))
        h.translation += h.to_3x3() @ pivot - pivot
        h.translation.z -= 0.018
        h.translation.y -= 0.005
        if s.name == "28d":
            for side, suf in SIDES.items():
                foot = p["Foot" + suf]
                step = side * (0.028 + 0.037 * sin(2.2 * a.index))
                foot.translation = V((side * (0.128 - 0.009 * cos(a.index)), step, 0.09))
                foot @= rot(0, 0, side * 0.158)
                hip = p["Spine"] @ V((0.102 * side, 0, 0))
                limb = foot.translation - hip
                pole = V((0.15 * side, -1, 0))
                p["Knee" + suf].translation = (
                    hip
                    + 0.507 * limb
                    + (pole - pole.project(limb)).normalized()
                    * max(0.001, 0.433**2 - limb.length_squared * 0.25) ** 0.5
                )
        if f == 1:
            a.motion = []
        a.motion.append(p)
        return p

    return sample

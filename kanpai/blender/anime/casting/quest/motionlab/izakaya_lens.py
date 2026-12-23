"""28d camera path. Frame ticks are one-based. Keep the 25 fps music edit."""

import numpy as np

ALL = ("Bob", "Junior", "Lead", "Senior", "Pony", "Host")
CUTS = (
    ("arrive", 1, 39, ALL),
    ("answer", 40, 60, ALL[:2]),
    ("call", 61, 80, ALL[4:]),
    ("reply", 81, 106, ALL[2:4]),
    ("release", 107, 146, ALL),
)


def mark(frame):
    tick = int(np.floor(frame + 0.5))
    return next(c for c in CUTS if c[1] <= tick <= c[2])


def path(frame):
    from joints import smooth

    shot, start, end, cast = mark(frame)
    phase = (frame - start) / (end - start)
    u = 0.53 * phase + 0.47 * smooth(phase)
    if shot == "arrive":
        eye = (0.214 - 0.186 * u, -4.509 + 0.304 * u, 1.258 + 0.11 * u)
        at = (0.092 - 0.039 * u, 0.206, 0.967 + 0.071 * u)
        lens = 35.8 + 0.14 * u
        stop = 4.17
    elif shot == "answer":
        # The outside camera sees the knuckles. Across the aisle the
        # wrist projects directly on the cuff and gives a false kink.
        eye = (-2.353 - 0.152 * u, -2.106 + 0.094 * u, 1.331 + 0.086 * u)
        at = (-1.118 + 0.048 * u, 0.145, 1.267 + 0.106 * u)
        lens = 52.62 + 2.34 * u
        stop = 7.12
    elif shot == "call":
        eye = (2.682 + 0.138 * u, -2.044 - 0.052 * u, 1.399 + 0.03 * u)
        at = (1.276 - 0.014 * u, 0.153, 1.33 + 0.029 * u)
        lens = 55.86 + 1.94 * u
        stop = 7.4
    elif shot == "reply":
        eye = (0.074 + 0.048 * u, -1.532 + 0.085 * u, 1.26 + 0.041 * u)
        at = (0.071 + 0.019 * u, 0.149, 1.34 + 0.007 * u)
        lens = 30.55 + 0.14 * u
        stop = 4.78
    else:
        eye = (0.012 - 0.132 * u, -4.385 - 0.143 * u, 1.636 + 0.107 * u)
        at = (0.101 + 0.028 * u, 0.175, 1.074 - 0.081 * u)
        lens = 36.54 - 0.51 * u
        stop = 4.04
    return np.array(eye), np.array(at), float(lens), stop


def project(frame, points):
    """NDC from upper left. Horizontal sensor width 36 mm."""
    from joints import unit

    eye, at, mm, _ = path(frame)
    axis = unit(at - eye)
    right = unit(np.cross(axis, [0, 0, 1]))
    down = np.cross(axis, right)
    rays = points - eye
    z = rays @ axis
    xy = rays @ np.stack([right, down], axis=1)
    return 0.5 + xy / np.maximum(z[..., None], 0.001) * np.array([1, 16 / 9]) * (mm / 36)


def features(t):
    """Proxies for checking the composition before generating six full rigs."""
    from handpose import post_size, STEIN_RADIUS
    from sizing import CHART
    from joints import point

    (tag,) = t.props
    s = 1 if tag == ".R" else -1
    r, h, d = post_size(t.who)
    q = CHART[t.who]
    tip = max(89, h + 21.2)
    cup = (
        np.array(
            [
                [s * (STEIN_RADIUS + d), 0, 0],
                [s * (STEIN_RADIUS + d), 0, tip + 16],
                [s * (STEIN_RADIUS + d), 0, -tip],
                [0.0, 0.0, 0.0],
            ]
        )
        * 0.001
    )
    centers = point((t.world @ t.props[tag])[:, None, :, :], cup)
    skull = point(t.world, t.at("Skull", 1))
    rot = t.world[:, :3, :3] @ t.R["Skull"]
    sc = q.zoom * q.unit
    eye = skull - rot[:, :, 1] * sc * 111
    mouth = eye - rot[:, :, 2] * sc * 57
    end = skull + rot[:, :, 2] * sc * (164 if t.who in ("Lead", "Junior", "Bob", "Pony") else 132)
    wr = point(t.world, t.at("Wrist" + tag))
    el = point(t.world, t.at("Forearm" + tag))
    return dict(
        eye=eye,
        crown=end,
        mouth=mouth,
        cup=centers[:, 0],
        top=centers[:, 1],
        base=centers[:, 2],
        handle=centers[:, 3],
        wrist=wr,
        elbow=el,
    )


def project_features(marks, frame):
    return {k: project(frame, p[frame - 1]) for k, p in marks.items()}


def expose(scene, cam, actors, j, frame):
    from location import point_camera

    shot, _, _, cast = mark(j)
    eye, at, focal, stop = path(j)
    u = np.clip(frame - 1, 0, 145)
    i = min(int(u), 144)

    def target(name, key):
        q = actors[name].marks[key]
        return (i + 1 - u) * q[i] + (u - i) * q[i + 1]

    if len(cast) == 6:
        focus = [0.09, 0.011, 1.414]
    else:
        # Split depth between the eyes and the much nearer glass.
        focus = np.mean([0.769 * target(n, "eye") + 0.231 * target(n, "cup") for n in cast], 0)
    point_camera(cam, eye, at, focal, stop, focus)
    return shot

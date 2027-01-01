"""Place five fingers on the two faces of the request and the office pass."""

import numpy as np
from joints import mul, T, point, zr, smooth, length

REVISION = "stock and clip v1"
# Last frame on which we change any visible surface. The lamp retains
# its new grip through the last frame of the handoff.
LAST = {"07": 109, "17": 46}
HOLD = {"07": (1, 55), "17": (10, 33)}
VISIBLE = {"07": 109, "17": 41}
PAD = 0.00093


def transfer(card, pin):
    """Clear the top edge before closing the brass pincers on the paper."""
    n = np.arange(1, len(card) + 1)
    paper = card.copy()
    paper[:, :3, 3] += mul(paper[:, :3, :3], slide(n))
    entry = smooth((n - 21.0) / 20.0)
    rise = 0.052 * smooth((n - 16.0) / 15.0) * (1.0 - smooth((n - 41.0) / 8.0))
    end = point(paper, np.array([0.121, 0.0, 0.041]))
    grip = pin.copy()
    grip[:, :3, 3] += (end - pin[:, :3, 3]) * entry[:, None] + paper[:, :3, 2] * rise[:, None]
    return paper, grip


def file_pass(badge):
    """Let the clip descend past the thumb as the hand lets go."""
    tick = np.arange(1, len(badge) + 1)
    result = badge.copy()
    amount = 0.027 * smooth((tick - 34.0) / 7.0)
    result[:, :3, 3] -= result[:, :3, 2] * amount[:, None]
    return result


def slide(n):
    """Pull the task away edge-first, preserving the lantern's outer pinch."""
    pull = smooth((n - 55) / 12.0) * (1.0 - smooth((n - 68) / 15.0))
    return pull[:, None] * [0.033, 0.036, 0.009]


def chain(d):
    return [f"Finger.{d}.{j}.R" for j in (1, 2, 3)]


def turn(t, names, basis, deg):
    rot = basis @ zr(np.deg2rad(deg)) @ T(basis)
    for key in names:
        t.place(key, rot @ t.R[key])


def settle(t, d, frame, depth, weight):
    # Shorten the curl in the plane of the sheet. Hold the knuckle in
    # the palm. Transport the joint and nail frames with the new digit.
    names = chain(d)
    a = point(frame, t.at(names[0]))
    b = point(frame, t.at(names[-1], 1))
    x, y, _ = (b - a).T
    chord = np.hypot(x, y)
    wanted = np.arcsin(np.clip((depth * 0.001 - a[:, 1]) / chord, -0.96, 0.96))
    home = np.arctan2(y, x)
    theta = np.minimum(wanted - home, 0.0)
    turn(t, names, T(frame[:, :3, :3]), np.degrees(theta) * weight)


def adjust(t):
    n = np.arange(t.F) + 1
    key = t.shot
    if key == "07":
        frame = np.linalg.inv(t.card) @ t.world
        basis = T(frame[:, :3, :3])
        pressure = 1.0 - smooth((n - 55.0) / 8.0)
        turn(
            t,
            chain(1),
            basis,
            (7.25 + 1.41 * smooth((n - 55.0) / 4.0)) * (1.0 - smooth((n - 60.0) / 8.0)),
        )
        for name, theta in zip(chain(2), (14.51, 1.0, -1.0)):
            turn(t, [name], basis, theta * pressure)
        for d, y in zip((3, 4, 5), (-1.79, -4.2, 4.4)):
            settle(t, d, frame, y, 1.0 - smooth((n - 69) / 10.0))
    if key == "17":
        frame = np.linalg.inv(t.badge) @ t.world
        basis = T(frame[:, :3, :3])
        grip = smooth((n + 1) / 8.0) * (1.0 - smooth((n - 35.0) / 7.0))
        turn(
            t,
            chain(1),
            basis,
            (
                4.70
                - 0.22 * smooth((n - 10.0) / 7.0)
                + 0.48 * smooth((n - 16.0) / 7.0)
                - 0.37 * smooth((n - 25.0) / 9.0)
            )
            * grip,
        )
        turn(
            t,
            chain(2),
            basis,
            (5.35 - 3.14 * smooth((n - 12.0) / 15.0) + 0.50 * smooth((n - 30.0) / 5.0)) * grip,
        )
        weight = 1.0 - smooth((n - 39.0) / 8.0)
        for d, y in zip((3, 4, 5), (-8.3, -10.7, -19.1)):
            settle(t, d, frame, y, weight)


def fit(t):
    if t.shot not in LAST or t.who != "Lead":
        return
    if hasattr(t, "stationery"):
        return t.stationery
    prop = t.card if t.shot == "07" else t.badge
    original = prop.copy()
    wrist = t.at("Wrist.R").copy()

    def tips():
        return np.stack([t.at(chain(d)[-1], 1) for d in range(1, 6)], axis=1)

    initial = tips()
    adjust(t)
    if t.shot == "07":
        t.transfer = transfer
        t.claw_allowance = PAD
    else:
        # Gait correction still moves t.badge with the pelvis. Resolve the
        # final card in the new world pose when the scene is assembled.
        t.pass_path = file_pass
    error = length(wrist - t.at("Wrist.R")).max()
    shift = length(initial - tips()) * 1000.0
    if (
        error > 1.0e-7
        or not np.array_equal(prop, original)
        or not np.isfinite(shift).all()
        or np.any(shift[LAST[t.shot] :] > 0.001)
    ):
        raise ValueError("Check wrist, prop and release")
    t.stationery = dict(
        revision=REVISION,
        wrist_mm=round(error * 1e3, 5),
        mount_unchanged=True,
        pad_travel_mm=np.round(shift.max(axis=0), 4).tolist(),
        hold=list(HOLD[t.shot]),
        last=LAST[t.shot],
    )
    return t.stationery


REACTION = (30, 45)


PREVIOUS_LENS = [0.922, -1.196, 1.522, -0.003, 65.8]
REACTION_LENS = [1.242, -1.196, 1.217, -0.034, 56.1]


COLLAR_TUCK_MM = 3.5


def tuck(u, t):
    """Move the white tab inboard under the notch, not the neckline."""
    return (
        COLLAR_TUCK_MM * 0.001 * np.exp(-(((u - 0.334) / 0.061) ** 2)) * smooth((t - 0.31) / 0.50)
    )


def fold_collar(a):
    """Follow the shirt point and its rolled edge together in rest space."""
    if a.take.shot != "17" or a.who != "Lead" or hasattr(a, "badge_collar"):
        raise ValueError("Fit the badge close-up collar once")

    def read(m):
        return np.array([v.co for v in m.data.vertices])

    def fold(m, delta):
        m.data.vertices.foreach_set("co", (read(m) + delta).astype("f").ravel())
        m.data.update()

    rods = [m for m in a.rig.children if m.name.startswith("Double fold")]
    for tag, sign in ((".R", -1), (".L", 1)):
        (coat,) = [o for o in a.rig.children if o.name.startswith("Turn down collar" + tag)]
        vertices = read(coat).reshape(23, 75, 3)
        (pole,) = [o for o in rods if np.sign(read(o)[:, 0].mean()) == sign]
        points = read(pole).reshape(75, -1, 3)
        err = np.linalg.norm(points.mean(1) - vertices[-1], axis=1).max()
        if err > 0.001:
            raise ValueError(("Collar edge lost its seam", err, pole.name))
        u = np.linspace(0, 1, 75)[None, :]
        t = np.linspace(0, 1, 23)[:, None]
        delta = tuck(u, t)[..., None] * np.array([-sign, 0.0, 0.0])
        fold(coat, delta.reshape(-1, 3))
        fold(pole, np.repeat(delta[-1], points.shape[1], axis=0))
    a.badge_collar = COLLAR_TUCK_MM


def closeup(cam, face, i, lens=REACTION_LENS):
    from stage import point_camera

    if i < REACTION[0] or i > REACTION[1]:
        raise ValueError("Use the badge or sleeve camera")
    x, y, z, k, f = lens
    v = (i - REACTION[0]) / (REACTION[1] - REACTION[0])
    point_camera(
        cam,
        (x - 0.055 * v, y + 0.05 * v, z + 0.016 * v),
        face + [0.017, -0.062, k],
        f + 1.7 * v,
        6.24,
        face + [0.004, -0.108, -0.056],
    )


def install(stage):
    """Hold the badge at its real height and cut to the decision before the roll."""
    t = stage.lead
    if t.shot != "17" or t.stationery["revision"] != REVISION or hasattr(stage, "badge_tick"):
        raise ValueError("Check the pass and call once")

    base = stage.goto
    look = t.world_at("Skull", 1)
    stage.badge_tick = None

    def pose(i, u):
        base(i, u)
        # Keep the ID rigid throughout the move. The change from the
        # badge to an empty hand happens during this facial reaction.
        if i <= VISIBLE["17"] and abs(stage.badge.scale.z - 1.0) > 1e-5:
            raise ValueError("Badge foreshortening must come from the lens")
        if REACTION[0] <= i <= REACTION[1]:
            closeup(stage.cam, look[i - 1], i)
        stage.badge_tick = i

    stage.goto = pose


def config(t):
    if not hasattr(t, "stationery") or t.stationery["revision"] != REVISION:
        raise ValueError("Unverified paper fitting")
    return profile(t.shot)


def profile(shot):
    if shot not in LAST:
        raise ValueError("Unknown stationery")
    return (
        dict(revision=REVISION, gripper_mm=round(PAD * 1000.0, 3))
        if shot == "07"
        else dict(
            revision=REVISION,
            reaction=list(REACTION),
            rigid=True,
            camera=REACTION_LENS.copy(),
            collar_tuck_mm=COLLAR_TUCK_MM,
        )
    )


def require_settings(shot, settings):
    if shot not in LAST:
        return
    if not settings:
        raise ValueError("Confirm the entire take")
    expected = profile(shot)
    if any(c.get("stationery") != expected for c in settings):
        raise ValueError((shot, "Use the new sheet and grip throughout"))

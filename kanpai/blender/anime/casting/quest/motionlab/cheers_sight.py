"""Binocular focus for the three toasts. All angles on the new rig are radians.

Work in head space. An iris orbits inside a sheared, compressed sclera.
Undo the actual deformation before solving the two angles, independently
for the two eyes. Never send a world angle straight to a driver.
"""

import numpy as np

import cheers_eyeline as base
from cheers_blocking import CUTS, PAIRS, world
from joints import lowpass, point, smooth, unit, xr, zr

# From the sculpt, measured again against the live rig by ExchangeHead.
# Half-spacing, forward depth, height (metres), flattening and temple shear.
ORBITS = {
    "Bob": (0.04439757, 0.08311573, 0.00378803, 0.559, 0.416),
    "Senior": (0.05522197, 0.13746180, -0.00014400, 0.671, 0.382),
    "Junior": (0.03900090, 0.08110310, 0.00900920, 0.671, 0.382),
    "Lead": (0.04134250, 0.09465520, 0.00170650, 0.671, 0.382),
    "Pony": (0.04249950, 0.08088680, 0.00731710, 0.559, 0.416),
    "Host": (0.04945370, 0.11644390, -0.00077150, 0.671, 0.382),
}

# Start of invitation, start of recovery, eye lead, late response and
# bounds for the absolute head turn. The last limit keeps the far cheek in shot.
ACTING = {
    "Junior": (-8, 92, -1.2, 112, 62),
    "Lead": (3, 93, 0.4, 107, 77),
    "Bob": (12, 98, -0.8, 116, 95),
    "Senior": (9, 97, 1.3, 111, 51),
    "Pony": (-9, 129, 0.2, 160, 57),
    "Host": (15, 130, -1.7, 160, 88),
}


# Frame after the cup cue when the head starts to recover, when the
# nod is over, and how long the eyes linger on the glass. Bob and
# Senior share a laugh and re-open their eyes before the camera cuts.
RETURN = {
    "Bob": (1.0, 15.0, 0.0),
    "Senior": (1.0, 16.0, 0.0),
    "Pony": (1.0, 16.0, 1.4),
}


def shot(name):
    return next((first, last) for _, first, last, pair in CUTS if len(pair) == 2 and name in pair)


def radians(v):
    return np.deg2rad(v)


def angles(v):
    x, y, z = np.moveaxis(v, -1, 0)
    return np.stack((np.arctan2(x, -y), np.arctan2(z, np.hypot(x, y))), -1)


def direction(q):
    h, v = np.moveaxis(q, -1, 0)
    return np.stack((np.sin(h) * np.cos(v), -np.cos(h) * np.cos(v), np.sin(v)), -1)


def local(v, basis):
    return np.einsum("fji,fj->fi", basis, v)


def to_world(v, basis):
    return np.einsum("fij,fj->fi", basis, v)


def deform(v, who, s, inverse=False):
    if s not in (-1, 1):
        raise ValueError("Unknown eye")
    _, _, _, scale, tilt = ORBITS[who]
    x, y, z = np.moveaxis(v, -1, 0)
    y = (y - s * tilt * x) / scale if inverse else scale * y + s * tilt * x
    return np.stack((x, y, z), -1)


def socket(t):
    w = world(t.who)
    r = w[:3, :3] @ t.R["Skull"]
    anchor = point(w, t.at("Skull", 1))
    c, d, z, _, _ = ORBITS[t.who]
    eyes = {s: anchor + r @ np.array((s * c, -d, z)) for s in (-1, 1)}
    return dict(basis=r, eye=(eyes[-1] + eyes[1]) * 0.5, origins=eyes, top=base.targets(t)["top"])


def phases(name, f):
    start, end, offset, late, _ = ACTING[name]
    p = base.ATTENTION[name][0]
    engage = smooth((f - start) / 19) * smooth((end + 14 - f) / 18)
    echo = smooth((f - late) / 20) * smooth((155 - f) / 19)
    listen = engage + 0.8 * (1 - engage) * echo
    release, finish, hold = RETURN.get(name, (4.0, 23.0, 0.0))
    watch = smooth((f - p + 15 - offset) / 7) * smooth((p + 12 + offset + hold - f) / 10)
    lean = smooth((f - p + 23 - offset) / 18) * smooth(
        (p + finish + offset - f) / (finish - release)
    )
    return listen, watch, lean


def glass(own, other):
    return 0.27 * own["top"] + 0.73 * other["top"]


def limited(values, degree):
    v = lowpass(values, 7)
    for q in (v, v[::-1]):
        for j in range(1, len(q)):
            q[j] = np.clip(q[j], q[j - 1] - radians(degree), q[j - 1] + radians(degree))
    return lowpass(v, 4)


def respond(t, a, b):
    name = t.who
    old = angles(-a["basis"][:, :, 1])
    goal = angles(b["eye"] - a["eye"])
    f = np.arange(1, t.F + 1, dtype=float)
    look, _, bow = phases(name, f - 1.75)
    _, _, drop = phases(name, f)
    amount = look * (1 - 0.73 * bow - 0.27 * drop)
    delta = goal - old
    # The actor keeps some of the recorded motion. The eye finishes the
    # turn. Blend in absolute angles to bound the speed, even at a nod.
    yaw = old[:, 0] + delta[:, 0] * 0.78
    cap = radians(ACTING[name][-1])
    yaw = np.clip(yaw, -cap, cap)
    yaw = limited(old[:, 0] + amount * (yaw - old[:, 0]), 3.68) - old[:, 0]
    pitch = -np.clip(delta[:, 1] * 0.63, -radians(10), radians(10)) * amount
    pitch = limited(-old[:, 1] + pitch, 2.84) + old[:, 1]
    for k, portion in (("Neck", 0.41), ("Skull", 1.0)):
        t.place(k, zr(yaw * portion) @ t.R[k] @ xr(pitch * portion))
    t.check()
    return np.stack([yaw, pitch], 1)


def onscreen(name, controls, f):
    first, last = shot(name)
    open_eyes = np.maximum(controls["close_l"], controls["close_r"]) < 0.32
    return open_eyes & (f >= first) & (f <= last)


def solve(own, point_in_room, name, side):
    v = local(point_in_room - own["origins"][side], own["basis"])
    return angles(deform(v, name, side, True))


def ray(own, controls, name, side):
    return unit(to_world(deform(direction(controls), name, side), own["basis"]))


def miss(ray_to_target, desired):
    return np.rad2deg(
        np.arccos(np.clip(np.sum(unit(desired) * unit(ray_to_target), axis=1), -1, 1))
    )


def steps(r):
    turn = r[1:] @ np.swapaxes(r[:-1], 1, 2)
    return np.rad2deg(np.arccos(np.clip((np.trace(turn, axis1=1, axis2=2) - 1) * 0.5, -1, 1)))


def original(c, s):
    return np.stack((c["look_x"] * 0.35 - s * 0.043, c["look_up"] * 0.255 - 0.013), axis=1)


def window(name, f):
    # Timing is shared by the two people. Take a reciprocal look before
    # the toast and a reaction afterwards. Discard shut eyes when scoring.
    p = base.ATTENTION[name][0]
    return ((f >= p - 26) & (f <= p - 17)) | ((f >= p + 23) & (f <= p + 31))


def refocus(t, own, other, first, old_other, tilt):
    f = np.arange(1, t.F + 1)
    name = t.who
    c = t.controls
    focus, watch, _ = phases(name, f + 1.0)
    # Carry an actual target from partner to rim. Preserve distance so
    # the two pupils converge more at the cup than across the table.
    dst = other["eye"] + (glass(own, other) - other["eye"]) * watch[:, None]
    q = local(dst - own["eye"], own["basis"])
    target = angles(q)
    cap = radians(np.array([26.5, 15.5]))
    bounded = np.clip(target, -cap, cap)
    point_in_room = own["eye"] + to_world(
        direction(bounded) * np.linalg.norm(q, axis=1)[:, None], own["basis"]
    )
    old = []
    new = []
    prior_rim = []
    errors = []
    max_step = []
    convergence = []
    cue = base.ATTENTION[name][0]
    sample = (f >= cue - 6) & (f <= cue + 1)
    opened = np.maximum(c["close_l"], c["close_r"]) < 0.32
    watched = window(name, f) & opened
    for side, k in ((-1, "r"), (1, "l")):
        a = original(c, side)
        b = solve(own, point_in_room, name, side)
        r = a + focus[:, None] * (b - a)
        limit = radians([18.8 if name != "Senior" else 16.5, 12.1 if name != "Senior" else 9.55])
        r = lowpass(np.clip(r, -limit, limit), 4)
        c["aim_h_" + k], c["aim_v_" + k] = r.T.copy()
        current = ray(own, r, name, side)
        compare = ray(first, a, name, side)
        old.extend(miss(compare, old_other["eye"] - first["origins"][side])[watched])
        new.extend(miss(current, other["eye"] - own["origins"][side])[watched])
        prior_rim.extend(miss(compare, glass(first, old_other) - first["origins"][side])[sample])
        errors.extend(miss(current, glass(own, other) - own["origins"][side])[sample])
        max_step.append(float(np.linalg.norm(np.rad2deg(np.diff(r, axis=0)), axis=1).max()))
        convergence.append(r)
    mean = (convergence[0] + convergence[1]) * 0.5
    c["look_x"] = mean[:, 0] / 0.35
    c["look_up"] = (mean[:, 1] + 0.013) / 0.255
    if not old or not np.isfinite(mean).all():
        raise ValueError("No open exchange for " + name)
    if name == "Junior":
        # A quick lift of the inner brow keeps the grin soft when he
        # tips his chin down toward the rim. Let the two sides react
        # a frame apart, under the existing asymmetric cheek motion.
        pulse = 0.46 * c["cheek"] + 0.128 * c["smile"]
        c["brows"] += 0.224 * pulse
        for side, weight in (("l", pulse), ("r", np.r_[pulse[0], pulse[:-1]])):
            c["inner_" + side] += 0.87 * weight
            c["outer_" + side] -= 0.335 * weight
    if name == "Senior":
        # Soften the frown that the descending head used to put on
        # the tall arch above his spectacles. Keep the side offset.
        lift = 0.30 + 0.19 * c["smile"] + 0.07 * watch
        c["brows"] += 0.163 * lift
        for side in ("l", "r"):
            c["inner_" + side] += 0.753 * lift
            c["outer_" + side] -= 0.278 * lift
    # Keep the old controller's estimate under its own key. Surface tests
    # evaluate these new rotations independently against the rendered iris.
    summary = t.table_gaze
    summary.update(
        max_head_step_deg=round(float(steps(t.R["Skull"]).max()), 4),
        max_step_deg=round(max(max_step), 4),
        focus=dict(
            count=int(watched.sum()),
            frames=f[watched].tolist(),
            initial_deg=round(float(np.mean(old)), 4),
            final_deg=round(float(np.mean(new)), 4),
            initial_rim_deg=round(float(np.mean(prior_rim)), 4),
            rim_deg=round(float(np.mean(errors)), 4),
            added_deg=np.max(np.abs(np.rad2deg(tilt)), axis=0).round(3).tolist(),
        ),
    )
    return summary


def exchange(players):
    links = [(x, y) for a, b in PAIRS for x, y in ((a, b), (b, a))]
    start = {n: socket(t) for n, t in players.items()}
    offset = {n: respond(players[n], start[n], start[p]) for n, p in links}
    end = {n: socket(t) for n, t in players.items()}
    for n, p in links:
        refocus(players[n], end[n], end[p], start[n], start[p], offset[n])
    return players


def company(work, take):
    return exchange(base.company(work, take))

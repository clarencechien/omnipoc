"""Arm, yoke and set-in sleeve corrections driven by the actual posed humerus.

The arm is cut from the same fitted skin as the wrist. The outer panel and
interlining run through the existing two-sheet solver at every time step.
"""

from contextlib import contextmanager
from unittest.mock import patch
import numpy as np
from joints import T, mul, vec, dot, length, unit, smooth, aim, lowpass, angle, around
from bones import side

# Required to reconstruct the initial jump for before/after validation.
first_fitting = False


# Left and right chest contribution, then end and width of the
# transition in upper-arm lengths. Applause and a sideways greeting
# have different humeral rotation even at the same elevation.
YOKE = {
    ("09", "Junior"): (0.595, 0.595, 0.64, 0.56),
    ("10", "Junior"): (0.47, 0.53, 0.72, 0.47),
    ("10", "Host"): (0.15, 0.15, 0.72, 0.47),
    ("11", "Junior"): (0.12, 0.0, 0.42, 0.28),
    ("20", "Junior"): (0.0, 0.2, 0.59, 0.43),
    ("26", "Lead"): (0.0, 0.34, 0.72, 0.47),
    ("26", "Junior"): (0.465, 0.45, 0.72, 0.47),
    ("26", "Senior"): (0.16, 0.10, 0.72, 0.47),
    ("27", "Bob"): (0.0, 0.09, 0.64, 0.56),
    ("27", "Lead"): (0.105, 0.39, 0.72, 0.47),
    ("27", "Junior"): (0.555, 0.59, 0.64, 0.56),
    ("28a", "Junior"): (0.12, 0.0, 0.42, 0.28),
    ("29a", "Junior"): (0.535, 0.542, 0.64, 0.56),
}


# On the broad jacket the most proximal skin loop used to end 26.23%
# down the arm, across the first sampled section. Keep the extra ring from
# the original figure, using the same weights farther down the sleeve.
BROAD_CUT = frozenset(
    ("03", "09", "10", "11", "12", "13", "15", "19", "20", "21", "26", "27", "28a", "28b", "28c")
)


def arm_selection(who, shot, fraction, weight):
    shell = weight > 0.52
    # The same inner arm loop is missing on the cook's short jacket.
    # Keep it on both sides of the counter, above the exposed forearm.
    if (who == "Senior" and shot in BROAD_CUT) or (
        who == "Host" and shot in ("03", "05", "08", "10", "11", "21", "28a", "29a")
    ):
        shell |= (fraction < 0.35) & (weight > 0.40)
    return shell


def fit_arm(a, q, visible, hand, groups):
    c = a.block
    sx = np.sign(q[:, 0])
    v = q[:, 2]
    s, e, w = c.shoulder, c.elbow, c.wrist
    # The cuff fit in Actor is preserved, including each grip, nails and
    # wrist weights. Retain the original CC0 arm's non-circular cross section.
    t = np.interp(v, [s[2], e[2], w[2]], [0, 1, 2])
    fill = arm_selection(a.who, a.shot, t, hand) & (v > s[2] - 0.018 * (e[2] - s[2]))
    pos = vec(
        np.interp(t, [0, 1, 2], [s[0], e[0], w[0]]) * sx,
        np.interp(t, [0, 1, 2], [s[1], e[1], w[1]]),
        v,
    )
    rad = q - pos
    b, h, m, r = c.arm
    size = np.interp(
        t,
        [0, 0.18, 0.46, 0.74, 1.0, 1.28, 1.55, 1.77, 2.0],
        [0.43 * b, 0.86 * b, b, 0.4 * b + 0.6 * h, h, 0.95 * m, 0.89 * m, 0.78 * m + 0.22 * r, r],
    )
    radius = length(rad)
    compressed = np.minimum(1.052 * size, 0.73 * size + 0.27 * radius)
    blend = fill * smooth(((1.93 if a.suit else 1.08 if not a.host else 0.54) - t) / 0.29)
    q += (unit(rad) * (compressed - radius)[:, None]) * blend[:, None]
    # Keep the deltoid high in its socket. Weights from a hanging arm
    # would drag the inner border down against the lifting sleeve.
    import sweep_axis

    part = sweep_axis.pattern(a)
    if part:
        a.axis_skin = part.yoke()
    for sign in (-1, 1):
        carried = (fill & (sx == sign)) * smooth((0.52 - t) / 0.26)
        for k in groups:
            groups[k] = groups[k] * (1.0 - carried)
        upper = "Arm" + side(sign)
        groups[upper] += carried
        # The yoke moves with the thorax while the hand crosses
        # the chest. Carry the proximal flesh with it, easing out above
        # the elbow. Keep the original cross section and all hand weights.
        if part or (a.shot, a.who) in YOKE:
            left, right, end, width = a.axis_skin if part else YOKE[a.shot, a.who]
            gain = left if sign == 1 else right
            load = gain * smooth((end - t) / width) * groups[upper] * (sx == sign)
            groups[upper] -= load
            groups["Chest"] += load
    return visible | fill


def back(a, q, weights):
    c = a.block
    x, y, z = (a.xyz(q) / (c.unit * c.shoulder[0])).reshape(-1, 3).T
    h = z - a.xyz(c.shoulder)[2] / (c.unit * c.shoulder[0])
    express = smooth((abs(x) - 0.48) / 0.43) * smooth((h + 1.37) / 0.78)
    inside = smooth((0.16 - h) / 0.57)
    blade = express * (0.016 + 0.58 * inside + 0.143 * smooth((y + 0.28) / 0.72))
    # Reserve some body weight under the armpit for the medial pivot.
    # The front pocket must follow the breast and keep its straight lip.
    central = (
        smooth((1.04 - abs(x)) / 0.215) * smooth((-0.032 - y) / 0.244) * smooth((0.11 - h) / 0.38)
    )
    blade *= 1.0 - 0.965 * central
    # Lock the same material field on the shell, socket, insertion piping
    # and upper back. Points near the neck stay clear of the blade.
    for s in (-1, 1):
        k = "Clavicle" + side(s)
        f = blade * (x * s > 0)
        restore = 0.863 * central * weights[k]
        weights["Chest"] += restore
        weights[k] -= restore
        lift = f * (weights[k] + weights["Chest"])
        weights[k] = weights[k] * (1.0 - f)
        weights["Chest"] = weights["Chest"] * (1.0 - f)
        weights["Scapula" + side(s)] = lift
    return weights


def band(a, s, q, old):
    """Slower changeover into the upper arm, especially on the gusset."""
    r, m = q.shape[:2]
    u = np.linspace(0.0, 1.0, r)[:, None]
    v = np.sin(np.linspace(-np.pi, np.pi, m, endpoint=False))[None, :]
    inner = 0.5 * (1 - v)
    a0 = (0.281 if a.suit else 0.351) - 0.045 * inner
    ease = smooth((u - 0.002) / a0).ravel()
    mix = smooth((a0 + 0.065 - u) / 0.096).ravel()
    wall, arm = a.torso(q), a.sleeve(q, s)
    result = {}
    for k in old.keys() | arm.keys() | wall.keys():
        result[k] = mix * ((1 - ease) * wall.get(k, 0.0) + ease * arm.get(k, 0.0)) + (
            1.0 - mix
        ) * old.get(k, 0.0)
    return result


def frame(t, tag):
    sh, el, wr = [t.at(k + tag) for k in ("Arm", "Forearm", "Wrist")]
    axis = unit(el - sh)
    return sh, el, wr, axis, length(el - sh)


def fair(p, raw, hinge):
    frac = p.rows / (len(p.q) - 1)
    I = np.eye(len(frac))
    D = np.diff(I, axis=0) / (np.diff(frac) * 25)[:, None]
    H = np.diff(D, axis=0)
    muscle = 3.4 * smooth((hinge + 0.21 - frac) / 0.137) * smooth((frac - hinge + 0.205) / 0.14)
    weight = muscle + 4.6 * smooth((hinge * 0.73 - frac) / 0.18)
    weight[[0, -1]] = 0
    A = np.linalg.inv(I + weight[:, None] * (H.T @ H))
    return (A @ raw.reshape(len(raw), len(frac), -1)).reshape(raw.shape)


def crown(t, p, raw):
    """Construct the sleeve over a rotated deltoid instead of bending a flat cap.

    A ring partway down the biceps provides the loaded cloth direction.
    Transport the armhole grain into its plane. Preserve the two sewn
    boundaries exactly and blend back before the forearm twist.
    """
    a = p.associated
    tag = p.name[-2:]
    side_sign = 1 if tag == ".L" else -1
    sh, e, w, axis, span = frame(t, tag)
    control = t.shoulders[tag]
    h = span.mean()
    phi = p.cols * (2 * np.pi / p.q.shape[1]) - np.pi
    basis = np.array([np.ones_like(phi), np.cos(phi), np.sin(phi)])
    coeff = np.linalg.pinv(basis).T
    mean = coeff[0] @ p.grid
    rest = unit(t.bone("Arm" + tag))
    u = ((mean - mean[0]) @ rest) / h
    u = np.maximum.accumulate(u)
    anchor = np.argmin(abs(u - 0.65))
    original = fair(p, raw, np.interp(1.0, u, p.rows / (len(p.q) - 1)))
    blend = smooth((control.angle - 19.0) / 47.0)
    import sweep_axis

    part = sweep_axis.pattern(t)
    if part:
        # Keep following the humerus even when it swings forward at a low
        # elevation. Preserve the original seam and forearm transition.
        gain = part.side(tag).cap
        t.axis_cap = {**getattr(t, "axis_cap", {}), tag: gain}
        blend = gain + (1.0 - gain) * blend
    elbow = smooth((np.degrees(angle(e - sh, w - e)) - 27.0) / 68.0)
    # A little compression is intentional at the inside elbow. Smooth
    # the large pinches without ironing away the smaller bias folds.
    ease = (0.21 + 0.51 * elbow)[:, None, None, None]
    posed = raw + (original - raw) * ease
    rim = raw[:, 0]
    crown = mul(t.R["Chest"], [side_sign, 0.0, 0.0])
    front = mul(t.R["Chest"], [0, -1.0, 0.0])
    transit = aim(crown, axis)
    normal = mul(transit, front)
    seam = unit(np.einsum("c,fci->fi", coeff[1], posed[:, anchor]))
    seam = unit(seam - dot(seam, axis)[:, None] * axis)
    turn = np.arctan2(dot(axis, np.cross(normal, seam)), dot(seam, normal))
    turn = np.unwrap(turn)
    turn -= 2 * np.pi * np.round(np.median(turn) / (2 * np.pi))
    end = 0.78
    # Material distance from the armscye. Use separate spans so a
    # three-quarter cuff and a suit do not share an elbow station.
    v = np.clip(u / end, 0, 1)[None, :, None]
    t0 = smooth(v)
    across = mul(
        around(axis[:, None, :], turn[:, None] * (0.19 + 0.81 * t0[..., 0])), normal[:, None, :]
    )
    up = side_sign * np.cross(across, axis[:, None, :])
    normal3 = (
        across[:, :, None, :] * np.cos(phi)[None, None, :, None]
        + up[:, :, None, :] * np.sin(phi)[None, None, :, None]
    )
    radius = {
        "Lead": 0.056,
        "Junior": 0.052,
        "Senior": 0.080,
        "Bob": 0.0445,
        "Pony": 0.0435,
        "Host": 0.081,
    }[a.who]
    r = radius * (1 + 0.045 * np.sin(v * np.pi) - 0.024 * v)
    v4 = v[..., None]
    delta = normal3 * r[..., None]
    center = sh[:, None, None, :] + axis[:, None, None, :] * (
        (span * end)[:, None, None, None] * v4
    )
    # Connect the seam tangentially. At high reach remove the U-shaped
    # fold over the crown, with the surplus eased along the underarm.
    d0 = rim[:, None] - sh[:, None, None, :] - delta[:, :1]
    direction = unit(crown * 0.57 + axis * 0.59)
    weight = np.sin(phi)[None, None, :]
    out = 0.625 + 0.375 * weight
    arch = 4 * v * (1 - v) ** 2
    sweep = delta + center + d0 * (1.0 - v4) ** 2
    lift = unit(up[:, :1, :] + 0.08 * direction[:, None, :])
    sweep += lift[:, :, None, :] * (arch * out * (0.33 * radius))[..., None]
    target = sweep - posed
    fade = smooth((0.845 - u) / 0.38)
    correction = (target * fade[None, :, None, None]) * blend[:, None, None, None]
    fitted = posed + correction
    # Relax the sharp residual of the original cap at sparse-grid
    # transitions. Keep wrist and ring supports pinned.
    I = np.eye(len(u))
    bend = np.diff(I, 2, axis=0)
    cost = 1.67 * smooth((0.98 - u) / 0.45)
    cost[[0, -1]] = 0
    op = np.linalg.inv(I + cost[:, None] * (bend.T @ bend))
    fitted = (op @ fitted.reshape(t.F, len(u), -1)).reshape(fitted.shape)
    # Two shallow oblique folds trail from the underarm. Their scale is
    # set in metres and the grain runs in opposite directions on each side.
    j = u[None, :, None]
    v = np.sin(phi)[None, None, :]
    bias = np.cos(phi)[None, None, :]
    lag = (control.load - control.drive)[:, None, None]
    line = j - 0.246 - 0.24 * (v + 0.43) - 0.084 * bias - 0.19 * lag
    tension = np.exp(-(((line - 0.015) / 0.072) ** 2)) - 0.74 * np.exp(
        -(((line + 0.081) / 0.072) ** 2)
    )
    tension += 0.42 * np.exp(-(((line - 0.153) / 0.078) ** 2))
    influence = smooth((0.71 - v) / 0.76) * smooth((v + 1.08) / 0.44)
    envelope = smooth(j / 0.17) * smooth((0.887 - j) / 0.33)
    shift = tension * envelope * influence * control.load[:, None, None] * radius * 0.077
    fitted += normal3 * shift[..., None]
    fitted[:, [0, -1]] = raw[:, [0, -1]]
    fitted[:, :, -1] = fitted[:, :, 0]
    return fitted


def finish(a, panels, outer, inner):
    from deform import skin

    for p in panels:
        if not p.sleeve:
            continue
        raw = skin(a.take, p.grid, p.groups)
        fitted = crown(a.take, p, raw)
        # Only damp common-mode point chatter. Keep slip and thickness.
        off = outer[:, p.assign] - (fitted - raw)
        shift = lowpass(off, 2) - off
        shift *= np.minimum(1.0, 0.00165 / np.maximum(length(shift), 1e-9))[..., None]
        shift[:, [0, -1]] = 0
        outer[:, p.assign] += shift
        inner[:, p.assign] += shift


def soften_elbow(arm, w, passes, name, tag):
    """Ease the inner bend on the dressed pose, before final subdivision."""
    group = arm.vertex_groups.new(name=name + " | elbow" + tag)
    for i in np.flatnonzero(w > 0):
        group.add([int(i)], float(w[i]), "REPLACE")
    limit = next(i for i, m in enumerate(arm.modifiers) if m.type == "SUBSURF")
    if not any(m.type == "ARMATURE" for m in list(arm.modifiers)[:limit]):
        raise ValueError("Fit the bent elbow on the deformed skin")
    m = arm.modifiers.new(name + " | ease elbow", "CORRECTIVE_SMOOTH")
    m.use_only_smooth = True
    m.factor = 0.81
    m.iterations = passes
    m.vertex_group = group.name
    arm.modifiers.move(len(arm.modifiers) - 1, limit)
    return m.iterations


def flexion(a):
    """Let the biceps and forearm compress each other in deep elbow flexion.

    At full flexion the inner wall has room for two fabric layers on each
    limb. Redistribute flesh away from that fold, retaining the olecranon
    and the broad side of the arm. Leave the wrist and grip alone.
    """
    from performer import keys

    t = a.take
    for s in (-1, 1):
        tag = side(s)
        arm = "Arm" + tag
        fore = "Forearm" + tag
        sh, e, w, axis, span = frame(t, tag)
        low = unit(w - e)
        bend = np.degrees(angle(axis, low))
        if bend.max() < 78:
            continue
        obj = a.surfaces[arm]
        base = np.empty((len(obj.data.vertices), 3), "f")
        obj.data.vertices.foreach_get("co", base.ravel())
        center = t.rest[arm][1]
        ray1 = -unit(t.bone(arm))
        ray2 = unit(t.bone(fore))
        height = (base - center) @ ray2
        eff = np.clip((height + 0.025) / 0.05, 0, 1)
        f = np.argmax(bend)
        up = axis[f]
        down = low[f]
        across1 = T(t.R[arm][f]) @ unit(down - up * (down @ up))
        across2 = T(t.R[fore][f]) @ unit(-up + down * (down @ up))
        if not obj.data.shape_keys:
            obj.shape_key_add(name="Basis", from_mix=False)
        for start, end in [(76, 104), (104, 121), (121, 134), (134, 153)]:
            if bend.max() <= start:
                continue
            # Clearance from the bisector of the inside angle. A gentle
            # lateral falloff keeps the two masses from meeting edge-on.
            disp = np.zeros_like(base)
            for axis, normal, limb in ((ray1, across1, 1.0 - eff), (ray2, across2, eff)):
                d = (base - center) @ axis
                h = (base - center) @ normal
                gap = (0.025 if a.suit else 0.011) * (1.35 if a.senior or a.host else 1.0)
                limit = np.maximum(d, 0.011) * np.tan(np.radians((180 - end - 3) * 0.5)) - gap
                payload = smooth((0.198 - d) / 0.048) * smooth((d + 0.006) / 0.037)
                target = np.maximum(0.001 if a.suit else 0.009, limit)
                diff = np.maximum(0, h - target)
                disp -= (limb * payload * diff)[:, None] * normal
            key = obj.shape_key_add(name=f"Elbow load {end}", from_mix=False)
            key.data.foreach_set("co", (base + disp).astype("f").ravel())
            keys(
                obj.data.shape_keys,
                "value",
                smooth((bend - start) / (end - start)),
                "Elbow load",
                key,
            )
            key.relative_key = obj.data.shape_keys.key_blocks[-2]

    if first_fitting:
        return
    # A contact on a bent upper arm need not move the wrist, cuff or
    # breast panel. Add *basis-relative* keys after the elbow correctives.
    if (t.shot, t.who) == ("21", "Senior"):
        load = 0.85 + 0.15 * t.shoulders[".L"].load
        local_fold(a, "Raise | front of shoulder", lambda q, axis: shoulder_pad(q), load)
        a.raised_pad = True
    if (t.shot, t.who) == ("21", "Bob"):
        ticks = np.arange(1, t.F + 1)
        local_fold(a, "Landing | lantern sleeve", triceps_pad, landing_load(ticks))
        local_fold(a, "Rise | gathered sleeve", gathered_pad, gathered_load(ticks))
        a.lantern_load = True
    if (t.shot, t.who) == ("27", "Junior"):
        load = applause_load(np.arange(1, t.F + 1))
        local_fold(a, "Applause | upper arm fold", lambda q, axis: applause_pad(q), load)
        a.applause_pad = (np.flatnonzero(load > 0) + 1).tolist()


def local_fold(a, label, displacement, load):
    from performer import keys

    arm = a.surfaces["Arm.L"]
    if not arm.data.shape_keys:
        arm.shape_key_add(name="Basis", from_mix=False)
    key = arm.shape_key_add(name=label, from_mix=False)
    key.relative_key = arm.data.shape_keys.reference_key
    p, tip = a.take.rest["Arm.L"][:2]
    base = np.array([v.co[:] for v in arm.data.vertices])
    q = base + displacement(base - p, tip - p)
    key.data.foreach_set("co", q.astype("f").ravel())
    keys(arm.data.shape_keys, "value", load, "Sleeve pressure", key)


def gathered_load(tick):
    """The highest bounce catches the cloth on both sides of the arm."""
    return smooth((tick - 40) / 10.0) * smooth((68 - tick) / 10.0)


def gathered_pad(local, axis):
    inside = fold_normal(local, axis, np.array([0.0028, -0.0065, -0.1368]))
    outside = fold_normal(local, axis, np.array([0.05438, -0.00616, -0.12392]))
    return -0.006 * (inside + outside)


def applause_pad(local):
    """Ease the inner upper arm under the sleeve as the palms meet."""
    delta = (local - [-0.027, 0.0, -0.056]) / [0.022, 0.026, 0.033]
    weight = np.exp(-np.sum(delta**2, axis=1))
    weight *= smooth((local[:, 2] + 0.155) / 0.035)
    return 0.0065 * weight[:, None] * np.array([0.984, 0.0, 0.178])


def applause_load(tick):
    """Junior's three tightest applause phrases on the birthday edit clock."""
    return (
        smooth((tick - 94) / 6.0) * smooth((108 - tick) / 6.0)
        + smooth((tick - 209) / 6.0) * smooth((223 - tick) / 6.0)
        + smooth((tick - 252) / 7.0)
    )


def landing_load(tick):
    """Ease pressure in before the short contact on the way down."""
    return smooth((tick - 154) / 12.0) * smooth((190 - tick) / 12.0)


def triceps_pad(local, axis):
    """Compress under the gathered fold, orthogonal to the humerus.

    The contact centre is the centroid of the two sets of intersecting
    triangles, transferred back to Bob's left arm in the rest pose.
    """
    return -0.00275 * fold_normal(local, axis, np.array([0.05438, -0.00616, -0.12392]))


def fold_normal(local, axis, center):
    axis = unit(axis)
    outward = unit(center - axis * (axis @ center))
    d = local - center
    h = d @ axis
    v = d - h[:, None] * axis
    falloff = np.exp(-np.sum((v / 0.025) ** 2, axis=1) - (h / 0.035) ** 2)
    falloff *= smooth((0.065 - abs(h)) / 0.020)
    return falloff[:, None] * outward


def shoulder_pad(local):
    """Small anterior compression in shoulder rest space. Units are metres."""
    offset = (local - [-0.015, -0.040, -0.028]) / [0.029, 0.021, 0.035]
    pad = np.exp(-np.sum(offset**2, axis=1))
    pad *= smooth((local[:, 2] + 0.134) / 0.04)
    return pad[:, None] * 0.006 * np.array([0.33, 0.94, 0.0])


def deltoid_slide(q, height, axis, root, distance, compression=0.10):
    """Roll the proximal muscle along the humerus without shortening the arm.

    Leave the ring inside the socket attached. At the start of the
    turn the skin sits in its rest position. Only the raised arm needs
    the roll, which dies out well above the elbow.
    """
    travel = smooth((height + 0.012) / 0.025) * smooth((0.45 - height) / 0.36)
    axis = unit(axis)
    radius = q - root
    radius -= ((radius @ axis)[:, None]) * axis
    return (distance * axis - compression * radius) * travel[:, None]


def tuck(a, amount=0.036):
    """Take in the shirt at both armholes, preserving placket and cuffs."""
    from sweep_inset import SEATED_REST
    from sweep_collar import SIDE
    from sweep_shirt import left_yoke, right_tuck, under_yoke

    clink = a.take.shot in ("11", "28a")
    forward = clink or a.take.shot in SEATED_REST
    doctor = (a.take.shot, a.who) == ("15", "Senior")
    # The right lapel has to clear the same forward reach on all three
    # applause takes. Keep a control for the first birthday fitting.
    clapping = a.take.shot in ("10", "26", "27") and not getattr(a.take, "before_cake_tuck", False)
    panels = []

    junior = a.who == "Junior" and (clink or a.take.shot in SIDE)
    if junior:
        under_yoke(a)
    if (
        not junior
        and not doctor
        and (a.who != "Senior" or (not forward and a.take.shot not in ("10", "26", "27")))
    ):
        return
    t = a.take
    for ob in a.rig.children:
        if ob.type != "MESH" or not ob.name.startswith(("Shirt front.", "Lining | Shirt front.")):
            continue
        if junior and not ob.name.removeprefix("Lining | ").startswith("Shirt front.L"):
            continue
        base = np.empty((len(ob.data.vertices), 3), "f")
        ob.data.vertices.foreach_get("co", base.ravel())
        x, y, z = (base - t.rest["Chest"][0]).T
        mask = (
            smooth((np.abs(x) - 0.114) / 0.083)
            * smooth((0.179 - np.abs(y)) / 0.118)
            * smooth((z - 0.026) / 0.071)
            * smooth((0.272 - z) / 0.048)
        )
        if not ob.data.shape_keys:
            ob.shape_key_add(name="Basis", from_mix=False)
        key = ob.data.shape_keys.key_blocks.get("Tuck") or ob.shape_key_add(
            name="Tuck", from_mix=False
        )
        if junior:
            chest = t.rest["Chest"][0]
            base = left_yoke(base, chest) if clink else left_yoke(base, chest, resting=True)
        elif doctor:
            from sweep_shirt import lab_yoke

            base = lab_yoke(base, t.rest["Chest"][0])
            panels.append(ob.name)
        elif forward or (
            clapping and ob.name.removeprefix("Lining | ").startswith("Shirt front.R")
        ):
            base = right_tuck(base, t.rest["Chest"][0], clink=clink)
            if clapping:
                a.tucked_for_clap = True
                a.clap_layers = getattr(a, "clap_layers", 0) + 1
        else:
            base[:, 0] -= np.sign(x) * amount * mask
        key.data.foreach_set("co", base.ravel())
        key.value = 1.0
        ob.data.update()
    if doctor:
        from sweep_shirt import LAB_REVISION

        if len(panels) != 4:
            raise ValueError("Check both layers of both shirt fronts")
        a.doctor_yoke = LAB_REVISION


def inner_roll(q, height, start, end):
    """Ease the medial upper arm under the right sleeve at the till.

    Root and forearm are fixed. The chest-facing pad moves towards the
    humerus and down along the arm. The small backwards roll only applies
    to its front surface. Dimensions are in metres in the rest rig.
    """
    radial = q - start - height[:, None] * (end - start)
    medial = smooth((radial[:, 0] + 0.022) / 0.036)
    front = smooth((0.003 - radial[:, 1]) / 0.031)
    span = smooth((height - 0.015) / 0.133) * smooth((0.66 - height) / 0.19)
    return (span * medial)[:, None] * np.column_stack(
        (np.full_like(front, -0.0105), 0.002 * front, np.full_like(front, -0.003))
    )


def outer_roll(q, height, start, end):
    """At full adduction the pressure is on the outside of the right arm."""
    radial = q - start - height[:, None] * (end - start)
    lateral = smooth((0.014 - radial[:, 0]) / 0.038)
    span = smooth((height - 0.015) / 0.12) * smooth((0.56 - height) / 0.19)
    return (span * lateral)[:, None] * np.array([0.002, 0.0, 0.0])


def arm_pressure(active, chest_axis):
    """Blend the two pads with the cross-body reach, measured in chest space."""
    across = smooth((chest_axis[:, 0] - 0.067) / 0.123)
    return active * (1.0 - across), active * across


def forearm_pad(base, elbow, wrist, approach=0.142, depth=0.012, *, palm_down=False):
    """Flatten the diagonal pad pressed against the left sleeve in the low pose.

    Restrict load to the proximal forearm, perpendicular to its long axis.
    Keep the elbow, ulna and wrist still, even at maximum compression.
    """
    axis = wrist - elbow
    p = base - elbow
    fraction = (p @ axis) / (axis @ axis)
    radial = p - fraction[:, None] * axis
    # The loaded surface turns over when the fingertips touch the wood.
    # These directions are measured in the bind pose, before pronation.
    direction = unit([-0.74, 1.0, 0.0] if palm_down else [1.0, -1.0, 0.0])
    direction = unit(direction - unit(axis) * np.dot(unit(axis), direction))
    if palm_down:
        patch = (
            smooth((radial @ direction - 0.009) / 0.031)
            * smooth((fraction - 0.035) / 0.14)
            * smooth((0.596 - fraction) / 0.167)
        )
    else:
        patch = (
            smooth((radial @ direction - 0.004) / 0.034)
            * smooth((fraction - approach) / 0.16)
            * smooth((0.55 - fraction) / 0.161)
        )
    return -depth * patch[:, None] * direction


def rest_pressure(t):
    """Release the proximal forearm as the parked elbow leaves the table."""
    from sweep_motion import APPLAUSE

    start, *_ = APPLAUSE[t.shot, t.who]
    advance, span = (11, 10.0) if t.shot == "26" else (16, 14.0)
    return 1.0 - smooth((np.arange(t.F) + 1 - (start - advance)) / span)


def contact_load(t):
    from sweep_waiting import envelope

    amount = rest_pressure(t)
    seated = (
        amount * envelope(t.who, np.arange(1, t.F + 1)) if t.shot == "26" else np.zeros_like(amount)
    )
    return amount - seated, seated


def low_pose(a):
    """Release pressure before the arms come up for the first clap."""
    if a.take.shot not in ("10", "26") or a.who != "Senior":
        return
    from performer import keys

    t = a.take
    skin = a.surfaces["Arm.L"]
    base = np.empty((len(skin.data.vertices), 3), "f")
    skin.data.vertices.foreach_get("co", base.ravel())
    # The forearm stays down for the whole wish. Spread the same load
    # towards the elbow while preserving the anchors at either joint.
    delta = forearm_pad(
        base,
        t.rest["Forearm.L"][0],
        t.rest["Wrist.L"][0],
        approach=0.084 if t.shot == "26" else 0.142,
        depth=0.013 if t.shot == "26" else 0.012,
    )
    if not skin.data.shape_keys:
        skin.shape_key_add(name="Basis", from_mix=False)
    key = skin.shape_key_add(name="Forearm | low pose", from_mix=False)
    key.data.foreach_set("co", (base + delta).astype("f").ravel())
    # Transfer the load between the two sides instead of reducing the
    # width of the whole arm. Both keys release before the first clap.
    amount, seated = contact_load(t)
    keys(skin.data.shape_keys, "value", amount, "Forearm", key)
    if seated.any():
        rest = forearm_pad(
            base, t.rest["Forearm.L"][0], t.rest["Wrist.L"][0], depth=0.0068, palm_down=True
        )
        outer = skin.shape_key_add(name="Forearm | supported palm", from_mix=False)
        outer.data.foreach_set("co", (base + rest).astype("f").ravel())
        keys(skin.data.shape_keys, "value", seated, "Forearm", outer)


def cuff_pressure(points, arc, start, end):
    """Ease the flexing tissue under the turned cuff, away from the hand."""
    axis = unit(end - start)
    rel = points - start
    radial = rel - (rel @ axis)[:, None] * axis
    band = smooth((arc - 0.72) / 0.13) * smooth((1.121 - arc) / 0.163)
    return -0.0018 * unit(radial) * band[:, None]


def loaded_cuffs(shot, who):
    if who != "Pony":
        return ()
    if shot == "21":
        return (".R", ".L")
    return (".L",) if shot in ("17", "28a") else ()


def loaded_shoulder(points, pivot):
    """Yield locally at the front of the senior diner's raised right arm.

    Rest coordinates in mm from the upper arm joint. The shift falls away
    before the first measured biceps section. It never moves the cuff.
    """
    mm = (points - pivot) * 1000
    d = (mm - [15.0, -37.0, -22.0]) / [29.0, 24.0, 30.0]
    gain = np.exp(-np.sum(d * d, axis=1)) * smooth((mm[:, 2] + 52.0) / 16.0)
    return gain[:, None] * np.array([-0.003, 0.008, -0.0055])


def sleeve_return(points, pivot):
    """Yield to the opposite fold halfway down the upper arm, up to 4 mm."""
    mm = (points - pivot) * 1000
    q = (mm - [1.0, 39.0, -104.0]) / [40.0, 32.0, 31.0]
    fade = smooth((-mm[:, 2] - 57.0) / 20.0) * smooth((mm[:, 2] + 173.0) / 24.0)
    weight = fade * np.exp(-np.sum(q * q, axis=1))
    return weight[:, None] * np.array([0.0, -0.004, 0.0])


def cup_pressure(a):
    from performer import keys

    t = a.take
    if t.who != "Senior" or t.shot not in ("11", "28a") or ".R" not in t.props:
        return
    arm = a.surfaces["Arm.R"]
    base = np.empty((len(arm.data.vertices), 3), "f")
    arm.data.vertices.foreach_get("co", base.ravel())
    if not arm.data.shape_keys:
        arm.shape_key_add(name="Basis", from_mix=False)
    pivot = t.rest["Arm.R"][0]
    offset = loaded_shoulder(base, pivot) + sleeve_return(base, pivot)
    # Release the deformation as he lowers the glass, in arm space.
    weight = smooth((t.shoulders[".R"].angle - 53.0) / 19.0)
    key = arm.shape_key_add(name="Deltoid | jacket fold", from_mix=False)
    key.data.foreach_set("co", (base + offset).astype("f").ravel())
    keys(arm.data.shape_keys, "value", weight, "Deltoid", key)


def shoulder_return(base, start, end):
    """Keep the short inward fold off the upper arm after the second high five.

    The side facing the armhole gives way while the outside keeps its
    original radial direction. Release the displacement above the elbow.
    """
    axis = unit(end - start)
    rel = base - start
    h = rel @ axis
    radial = rel - h[:, None] * axis
    fade = smooth((0.110 - h) / 0.075) * smooth((h + 0.033) / 0.021)
    return fade[:, None] * (np.array([0.008, -0.005, -0.016]) - 0.18 * radial)


def return_load(phase):
    return smooth((phase - 0.605) / 0.078)


def reach_fold(a):
    """Fit the skin in a pitched cuff without moving the hand or elbow."""
    cuffs = loaded_cuffs(a.take.shot, a.who)
    if cuffs:
        for tag in cuffs:
            reach_side(a, tag, cuff=True)
        return
    till = (a.take.shot, a.who) == ("29a", "Junior")
    if till or (a.who in ("Bob", "Pony") and a.take.shot == "20"):
        reach_side(a, ".R" if till else ".L", till=till)


def reach_side(a, tag, *, till=False, cuff=False):
    from performer import keys

    t = a.take
    bone = "Arm" + tag
    skin = a.surfaces[bone]
    start, end = t.rest[bone]
    base = np.empty((len(skin.data.vertices), 3), "f")
    skin.data.vertices.foreach_get("co", base.ravel())
    h = a.art(base)[:, 2]
    c = a.block
    arc = (h - c.shoulder[2]) / (c.elbow[2] - c.shoulder[2])
    if not skin.data.shape_keys:
        skin.shape_key_add(name="Basis", from_mix=False)

    def fit(label, delta, amount):
        key = skin.shape_key_add(name="Deltoid | " + label, from_mix=False)
        key.data.foreach_set("co", (base + delta).astype("f").ravel())
        keys(skin.data.shape_keys, "value", amount, "Deltoid", key)

    if cuff:
        elbow = t.at("Forearm" + tag)
        bend = np.degrees(angle(elbow - t.at(bone), t.at("Wrist" + tag) - elbow))
        fit("cuff load", cuff_pressure(base, arc, start, end), smooth((bend - 40.0) / 27.0))
    elif till:
        from sweep_motion import APPLAUSE

        start_tick, peak, *_ = APPLAUSE[t.shot, t.who]
        amount = smooth((np.arange(t.F) + 1 - start_tick) / (peak - start_tick))
        _, _, _, axis, _ = frame(t, ".R")
        inner, outer = arm_pressure(amount, mul(T(t.R["Chest"]), axis))
        fit("inner roll", inner_roll(base, arc, start, end), inner)
        fit("outer roll", outer_roll(base, arc, start, end), outer)
    else:
        # On the ponytail character the tiny exposed patch was at 5%
        # of the humerus, closer to the socket than any of our sections.
        travel, compression = (0.024, 0.11) if a.who == "Pony" else (0.018, 0.10)
        delta = deltoid_slide(base, arc, end - start, start, travel, compression)
        amount = smooth((t.u - 0.512) / 0.115)
        fit("forward reach", delta, amount)
        if a.who == "Pony" and t.shot == "20" and tag == ".L":
            fit("shoulder return", shoulder_return(base, start, end), return_load(t.u))


def turn_seam(base, center, piping):
    """Taper the last few millimetres of the turned seam, keeping both edges."""
    x, y, z = (base - center).T
    weight = np.exp(-((x * x + z * z) / 0.012**2 + (y / 0.039) ** 2))
    result = base.copy()
    result[:, 2] -= weight * (0.00210 + 0.00095 * piping)
    return result


def sleeve_head(a):
    """Ease the crown across both sides of the yoke seam.

    Apply the same displacement field to cloth, lining, seam allowance
    and topstitch in rest space. The low arm must retain its drape.
    """
    from performer import keys

    t = a.take
    if not a.suit or (first_fitting and t.shot == "21"):
        return
    for s in (-1, 1):
        tag = side(s)
        _, _, _, axis, _ = frame(t, tag)
        elevation = np.degrees(angle(mul(T(t.R["Chest"]), axis), [0.0, 0.0, -1.0]))
        amount = smooth((elevation - 39.0) / 77.0)
        if amount.max() < 0.03:
            continue
        name, path, theta, _ = a.inset[s]
        center = a.xyz(path[np.argmin(abs(theta - np.pi * 0.5))])
        shoulder = a.block.shoulder[0] * a.block.unit
        height = {"Lead": 0.093, "Junior": 0.086, "Senior": 0.068}[a.who]
        for ob in a.rig.children:
            if ob.type != "MESH" or ob.hide_render:
                continue
            label = ob.name.removeprefix("Lining | ")
            if not label.startswith((name, "Set sleeve" + tag, "Sleeve insertion" + tag)):
                continue
            base = np.empty((len(ob.data.vertices), 3), "f")
            ob.data.vertices.foreach_get("co", base.ravel())
            p = (base - center) / shoulder
            rad = np.sum((p / [0.306, 0.391, 0.307]) ** 2, axis=1)
            peak = np.exp(-rad)
            delta = peak[:, None] * np.array([0.004 * s, 0.0, height]) * shoulder
            if not ob.data.shape_keys:
                ob.shape_key_add(name="Basis", from_mix=False)
            key = ob.shape_key_add(name="Set in | " + tag, from_mix=False)
            key.data.foreach_set("co", (base + delta).astype("f").ravel())
            keys(ob.data.shape_keys, "value", amount, "Tailoring", key)
            relief = t.shoulders[tag].cup_relief
            if relief.max() > 0:
                seam = turn_seam(base, center, label.startswith("Sleeve insertion"))
                key = ob.shape_key_add(name="Seam return | " + tag, from_mix=False)
                key.data.foreach_set("co", seam.astype("f").ravel())
                key.value = 1.0


def carry(a):
    """Load ten pads against the serving plate without moving the nails.

    The tray design is symmetric. The thumb presses the lip, the index is
    under its bevel, and three fingertips support the flat base. Directions
    and pad compression in mm refer to the posed porcelain surface.
    """
    if not hasattr(a.take, "service"):
        return
    from performer import keys

    t = a.take
    held = 1.0 - smooth((t.u - 0.202) / 0.036)
    for s in (-1, 1):
        tag = side(s)
        obj = a.surfaces["Arm" + tag]
        if not obj.data.shape_keys:
            obj.shape_key_add(name="Basis", from_mix=False)
        points = np.empty((len(obj.data.vertices), 3), "f")
        obj.data.vertices.foreach_get("co", points.ravel())
        disp = np.zeros_like(points)
        for d, mm in enumerate([0.424, 0.833, 1.02, 0.799, 0.542], 1):
            k = f"Finger.{d}.3" + tag
            n = unit(
                [s * 0.47, 0.16, -0.50]
                if d == 1
                else [s * 0.83, 0.02, 0.69] if d == 2 else [s * 0.018, 0.0, 1.0]
            )
            normal = (t.world[0, :3, :3] @ t.R[k][0]).T @ n
            idx = obj.vertex_groups[k].index
            weight = np.fromiter(
                (
                    max((v.weight for v in vert.groups if v.group == idx), default=0)
                    for vert in obj.data.vertices
                ),
                float,
            )
            # The broad side of the distal phalanx supports the plate.
            # Feather out towards the cuticle and the flexion crease.
            center = t.rest[k][0]
            pad = smooth(((points - center) @ normal + 0.004) / 0.008)
            disp += ((mm * 0.001) * pad * smooth(weight / 0.56))[:, None] * normal
        key = obj.shape_key_add(name="Tray | finger pads", from_mix=False)
        key.data.foreach_set("co", (points + disp).astype("f").ravel())
        keys(obj.data.shape_keys, "value", held, "Tray", key)


# Gap and search band, in metres, for the finished sleeve surface.
SEAM_CLEARANCE = {
    ("09", "Junior", ".L"): (0.0075, 0.026),
    ("09", "Junior", ".R"): (0.005, 0.023),
    ("26", "Junior", ".L"): (0.005, 0.022),
    # The left wrist wears the watch. The inside elbow folds farther
    # into its lining as the guest brings the hands together in 195.
    ("26", "Senior", ".L"): (0.010, 0.036),
    ("26", "Senior", ".R"): (0.0085, 0.032),
    ("27", "Junior", ".L"): (0.011, 0.030),
    ("29a", "Junior", ".R"): (0.012, 0.032),
    ("21", "Senior", ".R"): (0.0095, 0.023),
    ("20", "Junior", ".R"): (0.006, 0.024),
    ("20", "Pony", ".R"): (0.0038, 0.018),
    ("19", "Pony", ".R"): (0.0038, 0.018),
    ("03", "Pony", ".L"): (0.0038, 0.018),
    ("11", "Pony", ".L"): (0.0038, 0.018),
    ("17", "Pony", ".L"): (0.0038, 0.018),
    ("11", "Junior", ".L"): (0.0095, 0.030),
    ("28a", "Junior", ".L"): (0.0105, 0.030),
}


# When the seam already has enough ease in the cut, keep the existing
# armhole. Project these two layers after smoothing and subdivision only.
FINISHED_FIT = {
    ("03", "Junior"): {".L": (0.0075, 0.027)},
    ("03", "Senior"): {".L": (0.006, 0.026)},
    ("16", "Lead"): {".R": (0.005, 0.024)},
    ("17", "Lead"): {".R": (0.0052, 0.022)},
    ("18", "Junior"): {".R": (0.006, 0.026), ".L": (0.006, 0.026)},
    ("19", "Junior"): {".R": (0.006, 0.026)},
    ("20", "Bob"): {".L": (0.0065, 0.024)},
    ("20", "Pony"): {".L": (0.01175, 0.027)},
    ("21", "Senior"): {".R": (0.0095, 0.023)},
    ("21", "Bob"): {".L": (0.008, 0.031)},
    ("21", "Pony"): {".L": (0.005, 0.024), ".R": (0.004, 0.020)},
    ("27", "Bob"): {".R": (0.006, 0.027), ".L": (0.004, 0.020)},
    ("28c", "Lead"): {".L": (0.005, 0.023)},
    ("29a", "Bob"): {".L": (0.004, 0.020)},
    ("29a", "Pony"): {".L": (0.004, 0.020)},
    ("29a", "Host"): {".R": (0.004, 0.020)},
}

LINING_CLEARANCE = {
    ("11", "Junior", ".L"): 0.0055,
    ("28a", "Junior", ".L"): 0.0055,
    ("21", "Bob", ".L"): 0.0052,
    ("26", "Senior", ".L"): 0.0065,
    ("26", "Senior", ".R"): 0.0055,
    ("27", "Junior", ".L"): 0.0052,
    ("27", "Bob", ".R"): 0.0050,
    ("29a", "Junior", ".R"): 0.0062,
}


def clink_lining(shot, who, side):
    return 0.0073 if shot in ("11", "28a") and who == "Junior" and side == ".L" else None


def ease_inset(a):
    from sweep_inset import fit

    final = FINISHED_FIT.get((a.take.shot, a.who))
    return final.copy() if final is not None else fit(a)


def contact_recheck(ob, arm, gap, *, refine=False):
    """Reproject a tight reverse fold after smoothing the sleeve.

    A point projected off the inside biceps can be pushed into a second
    triangle on the armpit. A short second search avoids jumping across
    the fold. Subdivide the remaining chords only on the reaching side.
    Work before the solid seam so its thickness is retained.
    """
    from contact import clear_surface

    for split in ([False, True] if refine else [False]):
        after = max(i for i, m in enumerate(ob.modifiers) if m.name.startswith("Contact | ")) + 1
        if split:
            sub = ob.modifiers.new("Armpit | chord midpoints", "SUBSURF")
            sub.subdivision_type = "SIMPLE"
            sub.levels = sub.render_levels = 1
            ob.modifiers.move(len(ob.modifiers) - 1, after)
            after += 1
        old = {m.as_pointer() for m in ob.modifiers}
        clear_surface(ob, arm, gap, 0.014)
        new = next(i for i, m in enumerate(ob.modifiers) if m.as_pointer() not in old)
        ob.modifiers.move(new, after)


def relax(a):
    # The airborne performance has a more open elbow. Its seam was fitted
    # over the two shells and relaxed after contact, before subdivision.
    cheer = a.take.shot == "21" and first_fitting
    allowances = {}
    if not cheer:
        flexion(a)
        import sweep_axis

        # This clap puts the same fold just below the elbow as at the cake.
        if a.take.shot in ("09", "27") and sweep_axis.pattern(a) and a.who == "Junior":
            from sweep_platter import fold_mask

            arm = a.surfaces["Arm.R"]
            rest = np.asarray([u.co[:] for u in arm.data.vertices]) - a.take.rest["Arm.R"][1]
            a.invite_fold = soften_elbow(arm, fold_mask(rest, "Junior", ".R"), 4, "Invite", ".R")
        low_pose(a)
        reach_fold(a)
        cup_pressure(a)
        tuck(a)
        carry(a)
        sleeve_head(a)
        allowances = ease_inset(a) or {}
    from blocks import panels

    # Replace the coarse loose thread with the shaped seam on the shell.
    for ob in a.rig.children:
        if ob.name.startswith("Sleeve seam."):
            ob.hide_render = True
    for p in panels(a):
        if not p.sleeve:
            continue
        n, m = p.q.shape[:2]
        band = smooth(np.linspace(0, 1, n) / 0.085) * smooth((0.88 - np.linspace(0, 1, n)) / 0.31)
        # Low-pass only the long ridges running across the deltoid.
        for ob in a.rig.children:
            if ob != p.ob and ob.name != "Lining | " + p.ob.name:
                continue
            if a.who == "Junior" and a.take.shot in ("11", "28a") and p.name == "Set sleeve.L":
                from sweep_shirt import turn_edge

                turn_edge(ob, (n, m))
            import sweep_axis

            if ob == p.ob and sweep_axis.pattern(a):
                # After projecting the two layers the inside of the lining
                # may show through at the armhole. Extend only the outside
                # cloth along its own tangent under the yoke.
                from sweep_shirt import turn_edge

                turn_edge(ob, (n, m), inside=True)
                a.turned_root = getattr(a, "turned_root", set()) | {p.name[-2:]}
            area = ob.vertex_groups.new(name="Set-in | tension")
            for i, v in enumerate(band):
                if v > 0:
                    area.add(list(range(i * m, i * m + m)), float(v), "REPLACE")

            mod = ob.modifiers.new("Ease the crown", "CORRECTIVE_SMOOTH")
            mod.use_only_smooth = True
            mod.iterations = 14 if a.suit else 11
            mod.factor = 0.76
            mod.vertex_group = area.name
            index = next(
                (
                    i
                    for i, q in enumerate(ob.modifiers)
                    if (not cheer and q.name.startswith("Contact | "))
                    or q.type in ("SUBSURF", "SOLIDIFY")
                ),
                len(ob.modifiers) - 1,
            )
            ob.modifiers.move(len(ob.modifiers) - 1, index)
        limits = SEAM_CLEARANCE.get((a.take.shot, a.who, p.name[-2:]), allowances.get(p.name[-2:]))
        if not cheer and limits:
            # At tight reverse folds the limit surface can cut into the
            # arm even when the control mesh is clear. Check the shell a
            # second time *after* smoothing and before adding thickness.
            from contact import clear_surface

            ob = p.ob
            arm = a.surfaces["Arm" + p.name[-2:]]
            if p.name[-2:] in allowances:
                # The original secondary lining has no subdivision step. A
                # triangle between two clear corners may still cross the
                # muscle. Project the subdivided lining independently.
                under = next(item for item in a.rig.children if item.name == "Lining | " + ob.name)
                sub = under.modifiers.new("Lining | limit surface", "SUBSURF")
                # The last open pose in 09 runs a deep diagonal across
                # the sparse lining. Subdivide before projecting it.
                # The invitation at the start also opens the left elbow.
                # Its inner fold crosses the upper arm in the middle of
                # the reach, while the outer sleeve still clears the skin.
                offered = a.take.shot == "03" and hasattr(a.take, "greeting")
                bent_lining = (
                    (a.take.shot == "09" or offered) and a.who == "Junior" and p.name.endswith(".L")
                )
                # At the top of the toast, the pink sleeve bends over a
                # short patch of the triceps. At one level the vertices
                # clear the arm but a chord between them crosses it.
                toast = (a.take.shot, a.who, p.name[-2:]) == ("21", "Bob", ".L")
                if toast:
                    outer = next(m for m in ob.modifiers if m.type == "SUBSURF")
                    outer.levels = outer.render_levels = 2
                # The raised left arm crosses the upper lining on the
                # return. Give the inner arc enough vertices to follow
                # the contact without pushing it out to the coat.
                clink = clink_lining(a.take.shot, a.who, p.name[-2:])
                sub.levels = sub.render_levels = 2 if bent_lining or toast or clink else 1
                base = 0.0046 if a.who == "Junior" and p.name.endswith(".L") else 0.0038
                padding = clink or LINING_CLEARANCE.get((a.take.shot, a.who, p.name[-2:]), base)
                if bent_lining:
                    padding = 0.0055
                    if not offered:
                        limits = (0.0074, 0.029)
                width = 0.032 if padding > 0.004 else 0.029
                if (a.take.shot, a.who) == ("26", "Senior"):
                    width = limits[1]
                clear_surface(under, arm, padding, width)
                under.modifiers.move(len(under.modifiers) - 2, len(under.modifiers) - 1)
            if (a.take.shot, a.who, p.name[-2:]) == ("29a", "Pony", ".L"):
                # A long chord at 33% of the upper arm crosses the lining
                # on the return from applause. Keep the gathered shape and
                # give the second contact pass midpoints to project.
                edge = next(i for i, m in enumerate(ob.modifiers) if m.type == "SOLIDIFY")
                refine = ob.modifiers.new("Set sleeve | inner clearance", "SUBSURF")
                refine.subdivision_type = "SIMPLE"
                refine.levels = refine.render_levels = 1
                ob.modifiers.move(len(ob.modifiers) - 1, edge)
            clear_surface(ob, arm, *limits)
            after = next((i for i, m in enumerate(ob.modifiers) if m.type == "SUBSURF"), None)
            if after is not None:
                if not ob.modifiers[after - 1].name.startswith("Contact | "):
                    raise ValueError("Expected a final contact before subdivision")
                ob.modifiers.move(after - 1, after)
            till = (a.take.shot, a.who) == ("29a", "Junior")
            waiting = (a.take.shot, a.who, p.name[-2:]) == ("26", "Junior", ".L")
            if (
                a.take.shot in ("09", "10", "27")
                and a.who == "Junior"
                and p.name == "Set sleeve.L"
                and sweep_axis.pattern(a)
            ):
                # A short second projection at the stretched inside fold.
                contact_recheck(under, arm, 0.0031, refine=a.take.shot == "27")
                a.invite_liner = True
            if (
                a.take.shot == "20"
                and a.who == "Junior"
                and p.name == "Set sleeve.R"
                and hasattr(a, "cheer_folds")
            ):
                # Check the short chord over the lifted inner elbow after
                # its self-contact corrective, not only the control vertices.
                contact_recheck(ob, arm, 0.0051, refine=True)
                a.cheer_shell = True
            if till or waiting:
                reach = waiting or (till and p.name.endswith(".R"))
                contact_recheck(ob, arm, 0.0053, refine=reach)
                contact_recheck(under, arm, 0.0029, refine=reach)


@contextmanager
def pattern():
    import actor, armscye
    import sweep_motion as motion
    import tailor

    import sweep_barrel

    old_face = tailor.facing
    old_button = tailor.medallion

    def button(a, label, center, *args, **kwargs):
        return old_button(a, label, sweep_barrel.move_button(a, label, center), *args, **kwargs)

    def facing(a, name, q, *args, **kwargs):
        if name.startswith(("Barrel cuff", "Shirt sleeve lining")):
            # Fit the shirt barrel at the wrist. Keep the facing, cuff
            # seam, inside return, and their weights in the same cut.
            if name.startswith("Barrel cuff"):
                f = 1.0 if a.senior and name.endswith(".L") else 0.91 if a.senior else 0.856
                center = q.mean(axis=1, keepdims=True)
                q[..., :2] = center[..., :2] + (q[..., :2] - center[..., :2]) * f
                if a.who == "Lead" and a.shot in ("07", "17") and name == "Barrel cuff.R":
                    from sweep_wrist import shape

                    shape(a, name, q)
        if name.startswith(("Set sleeve", "Barrel cuff")):
            sweep_barrel.tailor_panel(a, name, q)
        return old_face(a, name, q, *args, **kwargs)

    old_bones = actor.bones
    old_torso = actor.Actor.torso
    old_prepare = armscye.prepare

    def bones(who, add):
        old_bones(who, add)
        for s in (-1, 1):
            add(*motion.helper(who, s))

    def torso(a, q, allow_shoulder=True):
        weights = old_torso(a, q, allow_shoulder)
        return back(a, q, weights) if allow_shoulder else weights

    def prepare(a, s, q):
        design, w = old_prepare(a, s, q)
        return design, band(a, s, design, w)

    with patch.object(tailor, "medallion", button), patch.object(
        tailor, "facing", facing
    ), patch.object(actor, "bones", bones), patch.object(
        actor.Actor, "fit_arm", fit_arm, create=True
    ), patch.object(
        actor.Actor, "torso", torso
    ), patch.object(
        armscye, "prepare", prepare
    ):
        yield

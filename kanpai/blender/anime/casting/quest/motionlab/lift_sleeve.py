"""28d | Redistribute the sleeve head on the moving shoulder blade."""

from contextlib import contextmanager
from unittest.mock import patch
import numpy as np
from joints import smooth, unit, dot
from lift_motion import STYLE, side


def yoke(who, vectors, groups):
    """Blend the side-back and gusset on the same field as the set-in seam.

    The vectors are in metres from the shoulder of the loaded arm.
    """
    from sizing import CHART

    s = STYLE[who][0]
    c = CHART[who]
    depth = c.shoulder[0] * c.unit
    x, y, z = (vectors.reshape(-1, 3) / depth).T
    local = smooth((0.52 + s * x) / 0.49) * smooth((z + 1.04) / 0.59)
    under = smooth((0.17 - z) / 0.51)
    back = smooth((y + 0.12) / 0.51)
    amount = local * (0.045 + 0.51 * under + 0.175 * back)
    tag = side(s)
    result = dict(groups)
    support = 0.0
    for key in ("Chest", "Clavicle" + tag):
        support = support + groups[key] * amount
        result[key] = groups[key] * (1 - amount)
    result["Scapula" + tag] = support
    return result


def sleeve_weights(who, shape, groups):
    """Attach the short inside warp gradually and spread the outer cap.

    The first ring is sewn to the front/back blocks and remains registered
    with the piping. Preserve distal twist, the elbow, cuff and its darts.
    """
    n, m = shape
    tag = side(STYLE[who][0])
    key = "Scapula" + tag
    u = np.linspace(0, 1, n)[:, None]
    v = np.sin(np.arange(m) * 2 * np.pi / m - np.pi)[None]
    top = smooth((v + 0.62) / 1.44)
    span = (0.30 if who == "Host" else 0.255) + 0.025 * (1 - top)
    tip = smooth(u / span)
    blade = 0.73 * np.sin(np.pi * np.minimum(1, u / span)) ** 2
    active = 1 - smooth((u - 0.29) / 0.10)
    out = {}
    for bone, values in groups.items():
        w = np.asarray(values).reshape(n, m)
        wall = (1 - blade) * w[:1] + blade * float(bone == key)
        spread = wall * (1 - tip) + float(bone == "Arm" + tag) * tip
        result = w * (1 - active) + spread * active
        result[0] = w[0]
        out[bone] = result.ravel()
    return out


# Height of the paper yoke, crown ease, uptake at the gusset, lateral
# intake, crease depth in mm and last material station under the cap.
CUT = {
    "Lead": (2.5, 8.6, 13.2, 4.2, 1.90, 0.48),
    "Junior": (10.8, 10.0, 15.0, 3.9, 1.74, 0.51),
    "Senior": (-6.0, 5.6, 10.6, 4.6, 2.17, 0.46),
    "Host": (3.7, 6.3, 9.2, 4.2, 2.41, 0.57),
    "Bob": (10.9, 2.6, 4.2, 1.4, 2.23, 0.44),
    "Pony": (4.2, 3.5, 1.1, 0.8, 1.42, 0.45),
}


def draft(a, q):
    """Grade the outside of the shoulder only, before notching the yoke."""
    s = STYLE[a.who][0]
    x, y, z = np.moveaxis(a.xyz(q) - a.xyz(a.block.shoulder * [s, 1, 1]), -1, 0)
    radius = a.scale * a.block.shoulder[0]
    outside = smooth((s * x / radius + 0.49) / 0.31)
    crown = smooth((z / radius + 0.11) / 0.31) * (1 - smooth((abs(y) / radius - 0.1) / 0.54))
    q[..., 2] -= CUT[a.who][0] * 0.001 / a.scale * outside * crown
    # Lift the bottom notch on the wrap and fitted knit. Feather back
    # into the side seam so that the join still fits both panels.
    if a.who in ("Pony", "Host"):
        height = 7.8 if a.who == "Pony" else 8.7
        lower = smooth((-z / radius - 0.005) / 0.33) * smooth((z / radius + 0.93) / 0.52)
        match = 1 - smooth((abs(y / radius + 0.12) - 0.09) / 0.54)
        q[..., 2] -= height * 0.001 / a.scale * outside * lower * match


def relief(t, q, rows, columns, *, folds=False):
    """Deltoid and underarm ease in a moving frame, independent of the camera.

    Fit the section centre with a constant and first harmonic even on an
    uneven sample grid. Keep the opening and the original cuff fixed.
    """
    (tag,) = t.props
    s = STYLE[t.who][0]
    _, head, tuck, intake, crease, end = CUT[t.who]
    take = t.lift_control
    shoulder = t.at("Arm" + tag)
    arm = unit(t.at("Forearm" + tag) - shoulder)
    side = -s * unit(np.cross(arm, t.R["Chest"][:, :, 2]))
    up = -s * unit(np.cross(side, arm))
    # Arm is never vertical in the active range of this controller.
    high = smooth((take.elevation - 28) / 60)[:, None, None]
    y = np.asarray(rows)[None, :, None]
    u = np.clip(y / end, 0, 1)
    phi = np.asarray(columns) * 2 * np.pi - np.pi
    signal = np.column_stack((np.ones(len(phi)), np.cos(phi), np.sin(phi)))
    mean = np.einsum("c,frci->fri", np.linalg.pinv(signal)[0], q)
    radial = q - mean[:, :, None, :]
    vertical = dot(radial, up[:, None, None, :])
    lateral = dot(radial, side[:, None, None, :])
    radius = np.maximum(0.011, np.hypot(vertical, lateral))
    h = vertical / radius
    l = lateral / radius
    top = smooth((h - 0.02) / 0.86)
    underside = smooth((-h + 0.18) / 1.04)
    direction = up[:, None, None, :]
    across = side[:, None, None, :]
    if not folds:
        support = 8.58 * u * (1 - u) ** 2.6
        taper = 16 * u**2 * (1 - u) ** 2
        along = head * top * support + tuck * underside * taper
        delta = along[..., None] * direction - (intake * l * taper)[..., None] * across
    else:
        # Two oblique tension lines radiate from the armpit. The less
        # constrained back of the sleeve follows the change of load later.
        lag = (take.load - take.sweep)[:, None, None]
        line = u - 0.27 - 0.29 * (h + 0.43) - 0.078 * l - 0.23 * lag
        tension = np.exp(-(((line - 0.067) / 0.078) ** 2)) - 0.87 * np.exp(
            -(((line + 0.041) / 0.079) ** 2)
        )
        tension += 0.49 * np.exp(-(((line + 0.17) / 0.077) ** 2))
        sideband = smooth((0.42 - h) / 0.63) * smooth((h + 1) / 0.26)
        edge = smooth(u / 0.19) * smooth((1 - u) / 0.48)
        delta = (tension * sideband * edge * crease)[..., None] * (
            h[..., None] * direction + l[..., None] * across
        )
    return delta * (0.001 * high[..., None])


@contextmanager
def tailor():
    import actor
    import tailor as suitroom
    import armscye
    import izakaya_cloth as cloth
    import izakaya_layers as layers

    old_torso, old_prepare = actor.Actor.torso, armscye.prepare
    old_fit, old_ease = cloth.fit_sleeve, layers.ease
    cut = armscye.openings
    face = suitroom.facing

    def undercoat(a, name, q, *args, **kwargs):
        sign = STYLE[a.who][0]
        if a.suit and name == "Shirt front" + side(sign):
            depth = a.scale * a.block.shoulder[0]
            sh = a.xyz(a.block.shoulder * [sign, 1.0, 1.0])
            # Preserve the placket and neck. Grade the poplin under the
            # moving yoke before its lining is fitted and substepped.
            x, _, z = np.moveaxis((a.xyz(q) - sh) / depth, -1, 0)
            reach = (
                smooth((sign * x + 0.83) / 0.35) if a.senior else smooth((sign * x + 0.936) / 0.25)
            )
            upper = smooth((z + 0.26) / 0.48)
            yoke_mm = {"Lead": 8.6, "Senior": 12.0, "Junior": 8.5}[a.who]
            q[..., 2] += yoke_mm * 0.001 * upper * reach / a.scale
            if a.senior:
                # The full upper arm presses the poplin inward before the
                # glass leaves the chest. Taper into the original waist.
                outside = smooth((sign * x + 0.31) / 0.22)
                axilla = smooth((-z - 0.15) / 0.27) * smooth((z + 1.22) / 0.42)
                q[..., 0] -= sign * 0.0126 * outside * axilla / a.scale
        return face(a, name, q, *args, **kwargs)

    def openings(a, name, q, loop):
        draft(a, q)
        return cut(a, name, q, loop)

    def torso(a, q, allow_shoulder=True):
        w = old_torso(a, q, allow_shoulder)
        if not allow_shoulder:
            return w
        s = STYLE[a.who][0]
        centre = a.xyz(a.block.shoulder * [s, 1, 1])
        return yoke(a.who, a.xyz(q) - centre, w)

    def prepare(a, s, q):
        design, w = old_prepare(a, s, q)
        if s == STYLE[a.who][0]:
            w = sleeve_weights(a.who, design.shape[:2], w)
        return design, w

    def fit(t, p, raw):
        fitted = old_fit(t, p, raw)
        if p.name.endswith(next(iter(t.props))):
            n, m = p.q.shape[:2]
            fitted += relief(t, fitted, p.rows / (n - 1), p.cols / m)
        return fitted

    def ease(a, p, outer):
        from cheers_cloth import projected_grid

        delta = old_ease(a, p, outer)
        t = a.take
        if p.name.endswith(next(iter(t.props))):
            w = next(item[3] for item in a.seams if item[0] == p.name)
            grid = projected_grid(t, p, outer, w)
            grid += delta.reshape(grid.shape)
            n, m = p.q.shape[:2]
            rows = np.linspace(0, 1, n)
            cols = np.arange(m) / m
            add = relief(t, grid, rows, cols, folds=True)
            delta += add.reshape(delta.shape).astype(delta.dtype)
        return delta

    with patch.object(suitroom, "facing", undercoat), patch.object(
        armscye, "openings", openings
    ), patch.object(actor.Actor, "torso", torso), patch.object(
        armscye, "prepare", prepare
    ), patch.object(
        cloth, "fit_sleeve", fit
    ), patch.object(
        layers, "ease", ease
    ):
        yield

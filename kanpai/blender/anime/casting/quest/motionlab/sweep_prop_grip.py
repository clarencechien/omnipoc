"""Calibrate hands in the prop frame before solving shoulder and elbow motion.

Every angle is an absolute increment over the recorded bone, not a delta
from its parent. Keep the wrist and segment lengths fixed. Seat the flask in
the palm once, then preserve the entire grip during the shoulder solve.
"""

import numpy as np
from joints import T, length, mul, point, zr

# Joint corrections in degrees in the plane of the paper or around the stem.
# Each digit has a separate chain. Raising the heel of the hand to pull one
# fingertip closer also lifts the other four away from their target.
POSES = {
    ("15", "Senior"): (".L", {1: (0.89, 1.84, 2.12), 2: (-2.15, -3.99, -4.85)}),
    ("25", "Lead"): (".R", {}),
}
REVISION = {"15": "paper pinch v1", "25": "flask neck and opposing pad v2"}
SEAT_MM = np.array([0.75, 3.75, 0.0])


def seat_flask(t, tag):
    # The generic stein handle left a gap against the thumb. Move the
    # porcelain into the grip by a fixed amount in the flask's own frame.
    lip = np.array([0.0, 0.0, 0.062])
    post = t.props[tag].copy()
    if not np.allclose(t.world @ post, t.pot, atol=1.0e-6, rtol=0.0) or not np.allclose(
        point(t.pot, lip), t.lip, atol=1.0e-6, rtol=0.0
    ):
        raise ValueError("Check the authored spout before seating the flask")
    previous = t.lip.copy()
    post[:, :3, 3] += mul(post[:, :3, :3], SEAT_MM * 0.001)
    t.props[tag] = post
    t.pot = t.world @ post
    t.lip = point(t.pot, lip)
    shift = length(t.lip - previous) * 1000.0
    if not np.allclose(shift, np.linalg.norm(SEAT_MM), atol=0.001, rtol=0.0):
        raise ValueError("Check spout against the ceramic rim")
    return round(float(np.max(shift)), 4)


def wrap_middle(t, tag, held):
    """Reach the side of the tokkuri with the pad of the middle finger.

    First flex the middle joint without pushing the knuckle into the
    neck. In the plane normal to the vessel, the distal pad then sweeps
    a circle around the last joint. Intersect it with the contact ring
    on the neck. Choose the first contact, not the far side of the post.
    """
    inverse = np.linalg.inv(t.props[tag])
    middle = ["Finger.3." + str(i) + tag for i in (1, 2, 3)]
    before = t.at(middle[-1], 1)
    for key, turn in zip(middle[:2], (-4.3, 10.2), strict=True):
        t.place(key, held @ zr(np.radians(turn)) @ T(held) @ t.R[key])
    k = middle[-1]
    c = point(inverse, t.joint(k)) * 1000
    last = mul(T(held) @ t.R[k], t.bone(k)) * 1000
    unit = last / length(last)[:, None]
    mark = last - 6.2 * unit + 3.65 * mul(zr(np.pi / 2), unit)
    # Calibrated in millimetres on Lead's posed distal pad. The
    # porcelain tapers slightly; recheck the true mesh after the solve.
    a, b = mark[:, :2], -c[:, :2]
    r, d = length(a), length(b)
    cosine = (r * r + d * d - 12.84**2) / (2 * r * d)
    if np.any(np.abs(cosine) > 1):
        raise ValueError("Middle pad cannot reach the neck")
    aim = np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], np.sum(a * b, axis=1))
    turn = aim - np.arccos(cosine)
    t.place(k, held @ zr(turn) @ T(held) @ t.R[k])
    mm = length(t.at(k, 1) - before) * 1000
    joints = [t.at(k) for k in middle] + [t.at(middle[-1], 1)]
    a, b, c = np.diff(np.asarray(joints), axis=0)
    from joints import angle

    def bounds(x):
        return np.round([x.min(), x.max()], 4).tolist()

    result = dict(
        distal_turn_deg=bounds(np.degrees(turn)),
        pip_deg=bounds(np.degrees(angle(a, b))),
        dip_deg=bounds(np.degrees(angle(b, c))),
        tip_shift_mm=bounds(mm),
        step_deg=round(float(np.degrees(np.abs(np.diff(turn))).max()), 4),
    )
    check_wrap(result)
    return result


def check_wrap(result):
    for name, low, high in (
        ("distal_turn_deg", 0.0, 22.0),
        ("pip_deg", 65.0, 78.0),
        ("dip_deg", 68.0, 84.0),
        ("tip_shift_mm", 0.0, 16.0),
    ):
        a, b = result[name]
        if not low < a <= b <= high:
            raise ValueError(("Check middle finger against the flask", name))
    if not 0 < result["step_deg"] < 0.5:
        raise ValueError("Check middle finger continuity")


def rotation(t, tag):
    if t.shot == "15":
        return T(t.world[:, :3, :3]) @ t.report[:, :3, :3]
    return t.props[tag][:, :3, :3]


def fit(t):
    key = t.shot, t.who
    if key not in POSES:
        return
    if hasattr(t, "prop_fitting"):
        return t.prop_fitting
    tag, angles = POSES[key]
    if key == ("15", "Senior"):
        from sweep_clinic import explain

        explain(t)
    lip = seat_flask(t, tag) if t.shot == "25" else None
    held = rotation(t, tag)
    wrist = t.at("Wrist" + tag).copy()
    wrap = wrap_middle(t, tag, held) if t.shot == "25" else None
    moves = {}
    for digit, chain in angles.items():
        if len(chain) != 3 or max(map(abs, chain)) > 10:
            raise ValueError("Check prop grip increments")
        pad = f"Finger.{digit}.3" + tag
        before = t.at(pad, 1).copy()
        for j, turn in enumerate(chain, 1):
            name = f"Finger.{digit}.{j}" + tag
            pose = held @ zr(np.radians(turn)) @ T(held)
            t.place(name, pose @ t.R[name])
        change = 1000 * (t.at(pad, 1) - before)
        moves[str(digit)] = round(float(length(change).max()), 4)
    drift = float(length(t.at("Wrist" + tag) - wrist).max() * 1000)
    if drift > 1e-4 or not all(0 < d <= 8 for d in moves.values()):
        raise ValueError("Check regrip and wrist anchor")
    t.prop_fitting = dict(side=tag, ticks=t.F, pad_shift_mm=moves, wrist_shift_mm=round(drift, 6))
    if lip is not None:
        t.prop_fitting["spout_shift_mm"] = lip
        t.prop_fitting["middle"] = wrap
    return t.prop_fitting


# Tested in the tap's local frame. The host grips the stem at Z=118 mm.
# Keep the pivot, liquid and hand animation. Move both collars beyond the
# clenched fingers, turn the wood between them and seat the pin inside it.
TAP_REVISION = "turned ebony v1"
WOOD = np.array(
    [[61, 44, 12.0], [69, 57, 14.88], [136, 116, 14.78], [167, 173, 13.62], [175, 190, 22.0]]
)
BRASS = "Valve | Brass ferrule"
EBONY = "Valve | Handle | ebony"
CERAMIC = "Valve | Porcelain finial"
CHROME = "Valve | Beer tap | chrome"


def turn_stem(name, vertices):
    q = np.array(vertices, dtype=float, copy=True) * 1000
    if q.ndim != 2 or q.shape[1] != 3 or not np.isfinite(q).all():
        raise ValueError("Invalid valve surface")
    z = q[:, 2].copy()
    if name == CERAMIC:
        q[:, 2] += 24.0
    elif name == BRASS:
        # The lower ferrule sits under the little finger. The upper ring
        # seats against the porcelain rather than hovering above the wood.
        r = np.linalg.norm(q[:, :2], axis=1)
        q[:, :2] *= ((r - np.where(z < 118.0, 3.8, 2.0)) / r)[:, None]
        q[:, 2] += np.where(z < 118.0, -16.0, 27.0)
    elif name == EBONY:
        before, after, r = WOOD.T
        if set(z.round(3)) != set(before):
            raise ValueError("Recheck the five rings of the wooden pull")
        radius = np.linalg.norm(q[:, :2], axis=1)
        if np.min(radius) <= 0:
            raise ValueError("Nonpositive stem radius")
        q[:, :2] *= (np.interp(z, before, r) / radius)[:, None]
        q[:, 2] = np.interp(z, before, after)
    elif name == CHROME:
        q[z > 84.0, :2] *= 12.5 / 16.0
    else:
        raise ValueError("Unexpected pull material")
    return q / 1000


def fit_lever(stage):
    from izakaya_palm import read
    from shapes import setco

    before = {}
    for ob in stage.lever.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        old = before[ob.name] = read(ob.data)
        setco(ob.data.vertices, turn_stem(ob.name, old))
        ob.data.update()
    if set(before) != {CERAMIC, BRASS, EBONY, CHROME}:
        raise ValueError("Check the tap fittings")
    stage.original_valve = before
    stage.valve_revision = TAP_REVISION


def settings(shot):
    result = {}
    if shot == "05":
        result["tap"] = TAP_REVISION
    if shot == "08":
        from sweep_towel import REVISION as folded

        result["towel"] = folded
    if any(k == shot for k, _ in POSES):
        result["prop_grip"] = REVISION[shot]
    return result


def require_settings(shot, profile):
    target = settings(shot)
    if any(profile.get(k) != v for k, v in target.items()):
        raise ValueError((shot, "Check object and grip versions"))

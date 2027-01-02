"""Fit the three birthday performances across both camera angles.

Keep the authored clap and the wrist targets at impact. The first 61 frames use a
camera above the platter. A vertical hand reads edge-on from there.
"""

from contextlib import contextmanager
from unittest.mock import patch
import numpy as np
from joints import around, bell, smooth, length
from sweep_gesture import coordinates, tips, side_keys

TAGS = {"Junior": ".L", "Senior": ".R"}
END = {"Junior": 32, "Senior": 47}
ROLL = {"Junior": 62.0, "Senior": 58.0}


def turns(who, f):
    last = END[who]
    head = 22 if who == "Junior" else 33
    settle = smooth((last - f) / (last - head))
    return settle * (ROLL[who] - 5.0 * bell(f - head, 6.0)), settle


def lift(t):
    if t.shot != "10" or t.who not in TAGS:
        return
    if t.props or not hasattr(t, "clap_gap"):
        raise ValueError("Expected two free clapping hands")
    tag = TAGS[t.who]
    s = 1 if tag == ".L" else -1
    f = np.arange(1, t.F + 1, dtype=float)
    deg, q = turns(t.who, f)
    row, inside, _ = coordinates(t, tag)
    source = tips(t, tag)
    first = int(np.flatnonzero(t.clap_gap < 0.014)[0]) + 1
    wrist = t.at("Wrist" + tag)
    end = t.at("Wrist" + tag, 1)
    elbow = t.at("Forearm" + tag)
    low = wrist - elbow
    roll = s * np.radians(deg)
    # Keep the arm's collider endpoints. The hand turns on its own
    # long axis. The radius and twist helper share the pronation.
    hand = around(end - wrist, roll)
    for bone, portion in (("Forearm", 0.19), ("Twist", 0.71)):
        key = bone + tag
        t.place(key, around(low, roll * portion) @ t.R[key])
    key = "Wrist" + tag
    t.place(key, hand @ t.R[key])
    for j, part in enumerate((0.53, 0.9, 1.0), 1):
        key = f"Finger.1.{j}" + tag
        t.place(key, hand @ around(inside, s * np.radians(3.6 * q * part)) @ t.R[key])
    # Spread about the palm normal. Distal rotations are absolute on
    # this rig, so the curl angles include the preceding knuckles.
    for d, chain in enumerate(side_keys(tag)):
        fan = around(inside, s * np.radians((3.7, -0.9, -4.6, -10.8)[d] * q))
        soften = q * (1.0 - 0.28 * bell(f - (16 + 1.2 * d), 6.5))
        for j, key in enumerate(chain):
            curl = (5.0, 14.0, 24.0)[j] * (0.67 + 0.202 * d) * soften
            t.place(key, hand @ fan @ around(row, -s * np.radians(curl)) @ t.R[key])
    delta = 1000 * length(tips(t, tag) - source)
    drift = max(
        float(length(t.at("Wrist" + tag) - wrist).max()),
        float(length(t.at("Wrist" + tag, 1) - end).max()),
    )
    if drift > 1.0e-6 or delta[END[t.who] - 1 :].max() > 0.001:
        raise ValueError((t.who, "Changed the wrist target or the first clap"))
    if first < END[t.who]:
        raise ValueError("The palm must return before the clap")
    t.platter_start = source
    t.platter_proof = dict(
        hand=tag,
        return_tick=END[t.who],
        first=first,
        wrist_mm=round(drift * 1000, 6),
        after_mm=round(float(delta[END[t.who] - 1 :].max()), 6),
        travel_mm=round(float(delta.max()), 4),
        step_mm=round(float(1000 * length(np.diff(tips(t, tag) - source, axis=0)).max()), 4),
    )
    return tag


PEOPLE = ("Junior", "Senior", "Lead")
HANDS = (".R", ".L")
LAST = 61
COUNT = 218
FSTOP = 6.6
REVISION = "birthday hands and cuffs v3"
# Direction of the inner crease in each bind pose, vertical centre,
# half-width, transition length and passes before subdivision.
FOLDS = {
    ("Junior", ".R"): ((0.934, -0.361, 0.0), 0.003, 0.071, 0.053, 4),
    ("Senior", ".R"): ((0.593, -0.805, 0.0), 0.003, 0.084, 0.084 * 0.71, 5),
    ("Senior", ".L"): ((-0.91, -0.41, 0.0), 0.006, 0.088, 0.061, 6),
}


def folds_for(who):
    return {s: FOLDS[who, s][-1] for s in HANDS if (who, s) in FOLDS}


def fold_mask(rest, who, tag):
    """Support the inside of a particular elbow in its bind pose."""
    normal, offset, width, slope, _ = FOLDS[who, tag]
    edge, span = (0.011, 0.033) if tag == ".R" else (0.013, 0.034)
    return smooth((width - np.abs(rest[:, 2] + offset)) / slope) * smooth(
        (rest @ normal + edge) / span
    )


def ease_elbow(a):
    if a.shot != "10" or a.who not in PEOPLE:
        return
    a.platter_folds = {}
    for tag, passes in folds_for(a.who).items():
        arm = a.surfaces["Arm" + tag]
        base = np.asarray([u.co[:] for u in arm.data.vertices])
        w = fold_mask(base - a.take.rest["Arm" + tag][1], a.who, tag)
        group = arm.vertex_groups.new(name="Clap | elbow" + tag)
        for i in np.flatnonzero(w > 0):
            group.add([int(i)], float(w[i]), "REPLACE")
        limit = next(i for i, m in enumerate(arm.modifiers) if m.type == "SUBSURF")
        if not any(m.type == "ARMATURE" for m in list(arm.modifiers)[:limit]):
            raise ValueError("Fit the bent elbow on the deformed skin")
        m = arm.modifiers.new("Clap | ease elbow", "CORRECTIVE_SMOOTH")
        m.use_only_smooth = True
        m.factor = 0.81
        m.iterations = passes
        m.vertex_group = group.name
        arm.modifiers.move(len(arm.modifiers) - 1, limit)
        a.platter_folds[tag] = m.iterations


def reply_curve(f):
    """The index answers first. The ring and little fingers follow the turn."""
    f = np.asarray(f, dtype=float)
    drive = smooth((f - 70) / 15) * smooth((158 - f) / 13)
    s = f[:, None] - np.array([0.0, 0.95, 2.15, 3.3])
    return drive[:, None] * (
        np.array([-0.9, 1.1, 7.3, 13.6])
        + bell(s - 83, 7.2) * np.array([6.1, 9.0, 13.0, 18.0])
        - bell(s - 92, 6.9) * np.array([2.0, 2.0, 4.8, 4.9])
        + bell(s - 105, 9.0) * np.array([2.8, 5.0, 8.0, 13.0])
        - bell(s - 118, 8.0) * np.array([1.3, 2.0, 3.3, 6.0])
        + bell(s - 136, 8.2) * np.array([5.4, 8.5, 14.8, 20.0])
        + bell(s - 152, 7.0) * np.array([1.0, 3.4, 4.0, 4.9])
    )


def wave(t):
    """Soften the birthday wave. Preserve the solved sleeve and arm arc."""
    if t.who != "Lead" or t.shot != "10":
        return
    from sweep_gesture import angles

    tag = ".R"
    if tag in t.props:
        raise ValueError("Need an empty palm")
    original = tips(t, tag)
    wrist = t.at("Wrist.R").copy()
    row, inside, _ = coordinates(t, tag)
    before = angles(t, tag)
    f = np.arange(1, t.F + 1, dtype=float)
    drive = smooth((f - 70) / 15) * smooth((158 - f) / 13)
    open_thumb = drive * (9.25 + 4.75 * bell(f - 97, 9) + 3.35 * bell(f - 123, 12))
    for j, w in enumerate([0.75, 0.92, 1.0], 1):
        k = f"Finger.1.{j}.R"
        t.place(k, around(inside, -np.radians(open_thumb * w)) @ t.R[k])
    for d, chain in enumerate(side_keys(tag)):
        fan = drive * (1.3, 0.25, -0.85, -2.2)[d]
        for j, k in enumerate(chain):
            amount = reply_curve(f - 0.42 * j)[:, d] * [0.35, 0.83, 1.0][j]
            t.place(k, around(inside, -np.radians(fan)) @ around(row, np.radians(amount)) @ t.R[k])
    final = tips(t, tag)
    after = angles(t, tag)
    drift = 1000 * length(t.at("Wrist.R") - wrist).max()
    moved = 1000 * length(final - original)
    outside = (f <= 70) | (f >= 159)
    if drift > 0.001 or moved[outside].max() > 0.001:
        raise ValueError("Recheck the wrist and handover at the table")

    def spread(data):
        q = data[85:137]
        return round(float(np.median(q[:, -1] - q[:, 0])), 3)

    t.platter_wave = dict(
        wrist_mm=round(float(drift), 6),
        outside_mm=round(float(moved[outside].max()), 6),
        travel_mm=np.round(moved.max(axis=0), 3).tolist(),
        step_mm=round(float(1000 * length(np.diff(final - original, axis=0)).max()), 3),
        little_index_deg=[spread(q) for q in (before, after)],
    )


def follow(t, parent, turn=None):
    """Update descendants in parent order. Rotations on this rig are absolute."""
    linked = {parent}
    for key, bone in t.parents.items():
        if bone in linked:
            t.place(key, t.R[key] if turn is None else turn @ t.R[key])
            linked.add(key)


def leave_table(t):
    """Carry the watched elbow over the rear corner on a horizontal arc."""
    from joints import T, mul, unit, aim, angle
    from sweep_table import PUB_TABLE

    if t.who != "Senior" or t.shot != "10" or t.F != COUNT:
        raise ValueError("Check the watched elbow")
    key = "Arm.L"
    prior = tips(t, ".L")
    f = np.arange(1, t.F + 1, dtype=float)
    first = t.at("Forearm.L") - t.at(key)
    old = t.world_at("Forearm.L")
    # A straight blend between the two upper-arm directions makes the
    # elbow dip below the corner. Interpolate the azimuth and drop instead.
    orientation = t.world[:, :3, :3]
    old_dir = mul(orientation, first)
    yaw = np.arctan2(old_dir[:, 1], old_dir[:, 0])
    spin = 0.012 - 1.84 * smooth((f - 21) / 23)
    drop = -0.165 + 0.058 * smooth((f - 20) / 12)
    weight = smooth((f - 16) / 8) * smooth((49 - f) / 5)
    roll = yaw + (spin - yaw) * weight
    height = old_dir[:, 2] + (drop - old_dir[:, 2]) * weight
    radius = np.sqrt(np.maximum(0, length(first) ** 2 - height**2))
    target = np.stack([radius * np.cos(roll), radius * np.sin(roll), height], axis=1)
    t.place(key, aim(first, mul(T(orientation), target)) @ t.R[key])
    follow(t, key)
    # Open the elbow slightly when parked. Transport the entire lower
    # chain so the hand does not hinge at the watch or chase the sleeve.
    high = t.at("Forearm.L") - t.at(key)
    low = t.at("Wrist.L") - t.at("Forearm.L")
    above = np.degrees(angle(high, low)) - 115
    release = 0.5 * (above + np.sqrt(above**2 + 3.2**2)) * smooth((49 - f) / 8)
    follow(t, key, around(unit(np.cross(low, high)), np.radians(release)))
    now = t.world_at("Forearm.L")
    distance = length(prior - tips(t, ".L")) * 1000
    if np.max(distance[48:]) > 0.001 or np.max(abs(length(high) - length(first))) > 1e-6:
        raise ValueError("The left elbow did not return before the first clap")
    t.platter_arc = dict(
        return_tick=49,
        after_mm=round(float(np.max(distance[48:])), 6),
        opening_deg=round(float(np.max(release)), 3),
        elbow_41_mm=[round(float((p[40, 2] - PUB_TABLE.top) * 1000), 3) for p in (old, now)],
        travel_mm=round(float(np.max(length(now - old)) * 1000), 3),
        step_mm=round(float(np.max(length(np.diff(now, axis=0))[:48]) * 1000), 3),
    )


@contextmanager
def dressing():
    """Keep the shot-26 patterns on both sides of the cut, including the watch."""
    import sweep_barrel as cut
    import sweep_stage as stage
    from sweep_pair_cuffs import panel

    body = stage.prepare
    tailor = cut.tailor_panel
    flex = stage.sleeve.flexion

    def pose(t, work, *args, **kwargs):
        body(t, work, *args, **kwargs)
        wave(t)
        side = lift(t)
        if side:
            t.platter_palm = side
        if t.shot == "10" and t.who == "Senior":
            leave_table(t)
        return t

    def sleeve(a, name, q):
        if a.shot == "10" and a.who in PEOPLE:
            return panel(a, name, q, stock="26")
        return tailor(a, name, q)

    def bend(a):
        flex(a)
        ease_elbow(a)

    with patch.object(stage, "prepare", pose), patch.object(
        stage.sleeve, "flexion", bend
    ), patch.object(cut, "tailor_panel", sleeve):
        yield


def profile():
    return dict(
        action=REVISION,
        through=COUNT,
        service_through=LAST,
        return_ticks=dict(END),
        roll=dict(ROLL),
        cut="26",
        wearers=list(PEOPLE),
        elbows={k: folds_for(k) for k in PEOPLE},
        fstop=FSTOP,
    )


def require_actor(a, who):
    if (
        getattr(a, "platter_folds", None) != folds_for(who)
        or getattr(a, "fitted_cuffs", None) != set(HANDS)
        or set(getattr(a, "sleeve_deltas", {})) != set(HANDS)
        or (who in TAGS and getattr(a.take, "platter_palm", None) != TAGS[who])
    ):
        raise ValueError((who, "Check both shirt cuffs, jacket, elbows and hands"))
    if who == "Lead" and not getattr(a.take, "platter_wave", None):
        raise ValueError("Check follow-through on the wave")
    if who == "Senior":
        import sweep_watchseat

        sweep_watchseat.confirm(a)
        if not getattr(a.take, "platter_arc", None):
            raise ValueError("Check the watched hand as it leaves the table")


def confirm(actors):
    for who in PEOPLE:
        require_actor(actors[who], who)
    return profile()


def lens(cam, i):
    if not 1 <= i <= COUNT:
        raise ValueError("Check the cake clock")
    stop = cam.data.dof
    if i > LAST:
        if abs(stop.aperture_fstop - 5.619) > 0.001:
            raise ValueError("Check the reverse")
        return
    if abs(stop.aperture_fstop - 4.171) > 0.001 or not stop.use_dof:
        raise ValueError("Check the service lens and the focus pull")
    stop.aperture_fstop = FSTOP


def check_frame(record):
    if record["config"].get("platter") != profile() or not 1 <= record["index"] <= COUNT:
        raise ValueError((record["index"], "Check both sides of the cake cut"))
    return record["index"]


def ticks(rows):
    selected = [check_frame(r) for r in rows]
    if selected != list(range(1, COUNT + 1)):
        raise ValueError("Inspect the entire birthday shot")
    return selected


def check_take(take):
    if (
        take.get("platter_ticks") != list(range(1, COUNT + 1))
        or not take["settings"]
        or any(r.get("platter") != profile() for r in take["settings"])
    ):
        raise ValueError("Check the hands and both cuffs through the entire take")

"""Bilateral clavicle and scapula motion for the Quest retakes (metres, 25 Hz).

The actions are authored with their original handles and targets. Solve in
the rib cage, preserving hand orientation and finger keys on the prop.
"""

from types import SimpleNamespace
import numpy as np
from bones import side
from joints import T, angle, around, aim, length, lowpass, mul, partial, smooth, unit, vec, dot
from sizing import CHART

# Maximum extra acromion rise, protraction, anticipation, rotation and
# abduction on the airborne cheer. Both sides can be loaded at once.
STYLE = {
    "Lead": (45.0, 14.0, 1.60, 28.0, 34.0),
    "Junior": (43.0, 14.0, 1.15, 29.0, 29.0),
    "Senior": (49.0, 13.0, 2.06, 22.0, 28.0),
    "Host": (39.0, 14.0, 1.82, 21.0, 18.0),
    "Bob": (32.0, 12.0, 1.19, 25.0, 22.0),
    "Pony": (35.0, 13.0, 1.34, 26.0, 21.0),
}


def helper(who, s):
    c = CHART[who]
    tip = c.shoulder * [s, 1, 1]
    # Lower medial pivot on the back of the rib cage. A lifted blade
    # pulls the gusset up instead of rotating it out around the socket.
    origin = tip + c.shoulder[0] * np.array([-0.66 * s, -0.22, 0.565])
    return "Scapula" + side(s), origin, tip, "Chest"


def cup_relief(t, tag, collar_height):
    """The long reach already includes clavicle elevation in the source."""
    if t.who == "Lead" and t.shot in ("11", "28a") and tag in t.props:
        return smooth((collar_height + 0.050) / 0.040)
    if t.who == "Junior" and t.shot in ("11", "28a") and tag == ".L" and tag in t.props:
        # His left shoulder starts lower. Let him initiate the reach and
        # settle into the cup only as the clavicle comes above horizontal.
        return 0.87 * smooth((collar_height + 0.020) / 0.040)
    return np.zeros_like(collar_height)


def activity(t, s):
    tag = side(s)
    chest = t.R["Chest"]
    upper = mul(T(chest), t.at("Forearm" + tag) - t.at("Arm" + tag))
    rise, reach, lead, turn, open_deg = STYLE[t.who]
    up = np.degrees(angle(upper, [0, 0, -1]))
    contact = lowpass(smooth((up - 20.0) / 102.0), 4)
    f = np.arange(t.F)
    early, late = (np.interp(f + offset, f, contact) for offset in (lead, -1.15 * lead))
    speed = lowpass(np.gradient(contact), 4)
    drive = late + smooth(0.5 + 19 * speed) * (early - late)
    load = 0.46 * contact + 0.54 * drive
    forward = np.clip(-unit(upper)[:, 1], -0.22, 1.0)
    delta = vec(0.0, -reach * (0.42 + 0.81 * forward) * load, rise * load) * 0.001
    # Avoid double elevation on poses with a raised clavicle already.
    pre = mul(T(chest), t.at("Arm" + tag) - t.at("Clavicle" + tag))
    delta[:, 2] *= 1.0 - 0.29 * smooth((pre[:, 2] + 0.022) / 0.062)
    # Preserve anticipation and protraction. During the overlap with the
    # existing shrug, let the shoulder settle under the weight of the mug.
    relief = cup_relief(t, tag, pre[:, 2])
    delta[:, 2] -= relief * (delta[:, 2] + 0.0075)
    if hasattr(t, "service"):
        # Most shoulder travel here comes from leaning the torso over
        # the tray. Keep room between the two loaded elbows and the wood.
        delta *= 0.11
    return SimpleNamespace(
        side=s,
        angle=up,
        cup_relief=relief,
        drive=drive,
        load=load,
        velocity=speed,
        offset=delta,
        roll=np.deg2rad(turn) * (0.61 * load + 0.39 * contact),
        fan=np.deg2rad(open_deg) * smooth((up - 73) / 52),
    )


def hinge(p, w, a, b, bend):
    """The original wrist is a constraint. A soft reach limit would move it."""
    axis = unit(w - p)
    d = length(w - p)
    if np.any(d <= abs(a - b)) or np.any(d > a + b + 1.0e-8):
        raise ValueError("Impossible closed chain")
    along = (d * d + a * a - b * b) / (2 * d)
    away = unit(bend - dot(bend, axis)[:, None] * axis)
    return p + along[:, None] * axis + np.sqrt(np.maximum(0.0, a * a - along**2))[:, None] * away


def bounds(pivot, shoulder, offset, w, a, b):
    """Continuously taper collar travel near full extension."""
    collar = shoulder - pivot
    margin = np.minimum(a + b - length(w - shoulder), length(w - shoulder) - abs(a - b))
    scale = np.minimum(1.0, 0.94 * margin / np.maximum(1.0e-10, length(offset)))
    inward = length(pivot + length(collar)[:, None] * unit(collar + offset) - w) < a + b - 0.005
    scale = np.where(
        inward & (length(w - shoulder) > abs(a - b) + length(offset) + 0.005), 1.0, scale
    )
    return aim(collar, collar + np.maximum(0, scale)[:, None] * offset)


def reach(t, c, sh, e, w, tip):
    """Ease the separate toasts into the space in front of each guest.

    There is no common clink target in 21. Each hand, all phalanges and
    the handle move together as one rigid frame. The two foreground
    gestures read almost end-on in the original camera.
    """
    s = c.side
    tag = side(s)
    a, b = t.L("Arm" + tag), length(w - e)
    chest = t.R["Chest"]
    # Elbow travels in the scapular plane. Forearm carries the weight
    # towards the lens, with a different opening for each guest.
    lead, fore, power = {
        "Bob": ((0.698, -0.554, 0.406), (0.213, -0.788, 0.583), 0.942),
        "Pony": ((0.749, -0.565, 0.346), (0.224, -0.788, 0.573), 0.921),
        "Lead": ((0.901, -0.237, 0.365), (0.224, -0.75, 0.622), 0.915),
        "Junior": ((0.906, -0.208, 0.408), (0.407, -0.68, 0.594), 0.947),
        "Senior": ((0.93, -0.22, 0.34), (0.222, -0.793, 0.56), 0.889),
    }[t.who]
    carry = lowpass(smooth((c.angle - 48.0) / 71.0), 7)
    high = lowpass(c.angle, 5)
    h = np.clip((high - 117) / 49, -0.58, 0.53)
    delay = np.interp(np.arange(t.F) - 1.61, np.arange(t.F), carry)
    v = power * carry
    u = power * (0.27 * carry + 0.73 * delay)
    bend = unit(np.array(lead) * [s, 1, 1])
    roll = np.sin(t.phase * 1.18)
    elbow = mul(chest, unit(bend + vec(s * 0.042 * roll, -0.028 * roll, 0.184 * h)))
    low = mul(
        chest, unit(np.array(fore) * [s, 1, 1] + vec(-s * 0.05 * roll, 0.054 * roll, 0.139 * h))
    )
    new_e = sh + a * unit((1.0 - v)[:, None] * unit(e - sh) + v[:, None] * elbow)
    new_w = new_e + b[:, None] * unit((1.0 - u)[:, None] * unit(w - e) + u[:, None] * low)
    error = angle(tip, new_w - new_e)
    # The mug pivots at the wrist with the knuckles. Bound the correction
    # so the foam line cannot suddenly tip when the elbow unloads.
    fraction = np.clip(1.0 - np.deg2rad(28.5) / np.maximum(error, 1.0e-6), 0.0, 1.0)
    turn = partial(
        aim(tip, new_w - new_e), np.minimum(fraction, np.deg2rad(11.0) / np.maximum(error, 1.0e-6))
    )
    glass = t.props[tag].copy()
    glass[:, :3, :3] = turn @ glass[:, :3, :3]
    glass[:, :3, 3] = new_w + mul(turn, glass[:, :3, 3] - w)
    t.props[tag] = glass
    return new_e, new_w, turn


def wrist_pole(axis, shoulder, elbow, wrist, tip, b, preferred, passes=19):
    """Find the nearest feasible pole on the circle about the wrist ray.

    Roll the elbow towards the palm axis only when a new collar position
    would crank the hand. Near straight arms and pole reversals fade out.
    """
    v = unit(elbow - shoulder - dot(elbow - shoulder, axis)[:, None] * axis)
    along = dot(wrist - elbow, axis) / b
    palm = unit(tip)
    match = dot(palm, axis)
    cross = -palm + match[:, None] * axis
    axis_gain = length(cross) * np.sqrt(np.maximum(0.0, 1.0 - along**2))
    angle_to = np.arctan2(dot(axis, np.cross(v, cross)), dot(v, cross))
    bound = (np.cos(preferred) - match * along) / np.maximum(1.0e-8, axis_gain)
    free = np.arccos(np.clip(bound, -1.0, 1.0))
    factor = smooth((np.pi - abs(angle_to)) / 0.29) * smooth(axis_gain / 0.04)
    need = np.maximum(0.0, abs(angle_to) - free)
    turn = np.sign(angle_to) * np.minimum(need, 0.26) * factor
    return mul(around(axis, lowpass(turn, passes)), v)


def strike_elbow(t, sign, shoulder, elbow, wrist):
    """Open the striking side without changing the two-person contact.

    Both people finish the earlier board gesture before the shoulder opens.
    Swivel about the wrist ray to leave each bone length, the landing and
    the hand orientation intact. Ease part way back on the recoil.
    """
    if t.shot != "20" or t.who == "Lead" or t.sign != sign:
        return elbow
    swing = {"Senior": 66.0, "Junior": 18.0, "Pony": 15.0, "Bob": 56.0}[t.who]
    active = smooth((np.arange(t.F) + 1 - 73) / 15.0)
    outward = np.deg2rad(sign * swing) * active * (0.68 + 0.32 * t.hit)
    return shoulder + mul(around(wrist - shoulder, outward), elbow - shoulder)


def move(t, s):
    tag = side(s)
    clav, upper, fore, twist, wrist = [
        n + tag for n in ("Clavicle", "Arm", "Forearm", "Twist", "Wrist")
    ]
    c = activity(t, s)
    chest = t.R["Chest"]
    pivot, old, el, w = [t.at(n) for n in (clav, upper, fore, wrist)]
    a, b = t.L(upper), length(el - w)
    collar = bounds(pivot, old, mul(chest, c.offset), w, a, b)
    t.place(clav, collar @ t.R[clav])
    sh = t.joint(upper)
    axis = unit(w - sh)
    original = mul(aim(w - old, axis), el - old)
    # A pole behind the rib cage can make the elbow point at the viewer
    # when the camera turns around. Carry the mass to the outside instead.
    if t.shot == "21" and tag in t.props:
        tangent = mul(chest, vec(s * 0.92, -0.28, -0.88))
        v = unit(original - dot(original, axis)[:, None] * axis)
        target = unit(tangent - dot(tangent, axis)[:, None] * axis)
        radians = np.arctan2(dot(axis, np.cross(v, target)), dot(v, target))
        fan = np.clip(radians, -c.fan, c.fan)
        pole = mul(around(axis, lowpass(fan, 6)), original)
    else:
        pole = original
    tip = mul(t.R[wrist], t.bone(wrist))
    orig_error = angle(w - el, tip)
    # Limit the additional wrist bend smoothly across an action. No snapping
    # between solutions at the approach or release of a prop.
    e = hinge(sh, w, a, b, pole)
    over = angle(w - e, tip) - np.maximum(orig_error, np.deg2rad(29.0))
    if t.shot != "21":
        desired = np.clip(orig_error - 0.022, np.deg2rad(25.0), np.deg2rad(32.0))
        # A slow gesture near the angular limit otherwise picks up an
        # acceleration spike when the nearest feasible pole changes.
        # Smooth the pole, never the end target. Preserve the short
        # contacts in the solved high fives.
        speed = np.max(np.degrees(angle(tip[1:], tip[:-1])))
        passes = 4 if t.shot == "20" else int(np.interp(speed, [2.1, 9.0], [37, 19]))
        pole = wrist_pole(axis, sh, e, w, tip, b, desired, passes)
        e = hinge(sh, w, a, b, pole)
        # Some gestures have no feasible pole at full collar excursion.
        # Ease the clavicle down over neighbouring ticks without moving
        # fingers off the handle, train strap, or fingertip target.
        excess = angle(w - e, tip) - np.maximum(orig_error + 0.013, np.deg2rad(34.0))
        if excess.max() > 0.001:
            gain = 1.0 - smooth((excess + 0.015) / 0.08)
            for _ in range(4):
                gain = np.minimum(gain, lowpass(gain, 2))
            t.place(clav, partial(T(collar), 1.0 - gain) @ t.R[clav])
            reachable = t.joint(upper)
            pole = mul(aim(axis, w - reachable), pole)
            sh = reachable
            e = hinge(sh, w, a, b, pole)
    elif np.max(over) > np.deg2rad(1):
        gain = lowpass(1.0 - smooth((over - np.deg2rad(1.0)) / np.deg2rad(12.0)), 3)
        e = hinge(sh, w, a, b, original + gain[:, None] * (pole - original))
    e = strike_elbow(t, s, sh, e, w)
    flow = t.shot == "21" and tag in t.props
    dest = w
    unfold = False
    if t.shot == "21" and t.who == "Senior" and tag == ".R":
        import sweep_sleeve

        unfold = not sweep_sleeve.first_fitting
        if tag in t.props:
            raise ValueError("Do not ease a hand holding the beer")
    if flow:
        e, dest, turn = reach(t, c, sh, e, w, tip)
        tip = mul(turn, tip)
    elif unfold:
        from sweep_gesture import landing_angle

        # Only the free hand can move. Increase the shoulder-to-wrist
        # chord along the existing line and re-solve the two real bones
        # with the original elbow pole. Match the palm to the forearm.
        flexion = np.degrees(angle(e - sh, w - e))
        target = np.radians(landing_angle(flexion))
        span = np.sqrt(a * a + b * b + 2 * a * b * np.cos(target))
        dest = sh + axis * span[:, None]
        e = hinge(sh, dest, a, b, pole)
        turn = aim(w - el, dest - e)
        tip = mul(turn, tip)
    from sweep_spacing import pass_by

    passing = pass_by(t, tag, sh, e, w)
    if passing is not None:
        e, dest, turn = passing
        tip = mul(turn, tip)
    t.place(upper, aim(el - old, e - sh) @ t.R[upper])
    motion = aim(w - el, dest - e)
    for key in (fore, twist):
        t.place(key, motion @ t.R[key])
    if flow or unfold or passing is not None:
        for key in t.parents:
            if key.endswith(tag) and key.startswith(("Wrist", "Finger")):
                t.place(key, turn @ t.R[key])
    c.error = length(t.joint(wrist) - dest)
    if c.error.max() > 1.0e-7:
        raise ValueError((t.shot, t.who, tag, "wrist drift", c.error.max()))
    plane = unit([0.904 * s, -0.426, 0.0])
    spin = around(mul(chest, np.cross([0, 0, -1], plane)), c.roll)
    tilt = around(chest[:, :, 0], -np.deg2rad(4.75) * lowpass(c.drive, 6))
    c.rotation = tilt @ spin @ chest
    c.displacement = sh - old
    c.hinge = e - el
    c.wrist_deg = np.degrees(angle(dest - e, tip))
    c.original_deg = np.degrees(orig_error)
    return c


def chest_radius(p):
    """Effective distance to the centreline in the chest's elliptical section."""
    z = np.clip(p[..., 2], -0.02, 0.20)
    return np.hypot(0.96 * p[..., 0], (1 + 1.38 * z) * p[..., 1])


def outside_elbow(shoulder, wrist, direction, a, b, side_sign, size):
    """Solve the elbow pole on the circle between shoulder and wrist.

    Screen feasible poles against an elliptical jacket envelope. Weight
    the elbow and the forearm separately so the sleeve does not tunnel
    through the waistcoat as the hands meet. Distances are in metres.
    """
    axis = unit(wrist - shoulder)
    d = length(wrist - shoulder)
    if np.any((d <= abs(a - b)) | (d >= a + b)):
        raise ValueError(("elbow reach", side_sign, d.min(), d.max(), a + b))
    u = unit(direction)
    along = (d * d + a * a - b * b) / (2 * d)
    center = shoulder + axis * along[:, None]
    radius = np.sqrt(a * a - along * along)
    ref = unit([side_sign * 0.66, -0.20, -1.0])
    low = unit(ref - dot(axis, ref)[:, None] * axis)
    out = np.cross(axis, low) * side_sign
    # Stay on one side of the pole singularity, smooth in angle space.
    theta = np.deg2rad(np.arange(-124, 125, 2))[None, :, None]
    elbows = center[:, None] + radius[:, None, None] * (
        np.cos(theta) * low[:, None] + np.sin(theta) * out[:, None]
    )
    bend = np.degrees(angle(wrist[:, None] - elbows, u[:, None]))

    def crowding(p, thickness):
        dist = chest_radius(p)
        return np.maximum(0, size + thickness - dist) * 1e3

    upper = crowding((elbows + shoulder[:, None]) * 0.5, 0.043)
    fore = crowding((elbows + wrist[:, None]) * 0.5, 0.073)
    hinge = crowding(elbows, 0.08)
    loss = (
        bend**2
        + 13 * np.maximum(0, bend - 31) ** 2
        + 8 * hinge**2
        + 10 * fore**2
        + 2 * upper**2
        + 0.21 * np.degrees(theta[..., 0]) ** 2
    )
    choice = theta[0, np.argmin(loss, axis=1), 0]
    preferred = lowpass(choice, 4)
    return low * np.cos(preferred)[:, None] + out * np.sin(preferred)[:, None]


# Frames are inclusive take ticks. The first two marks delimit the ease-in.
# The next four values are the new wrist-pair centre and the torso envelope
# in millimetres, in the local chest frame. The measured neutral wrist-pair
# positions vary with staging (standing, seated or facing across the cake).
APPLAUSE = {
    ("09", "Junior"): (43, 57, -32, -307, 260, 139),
    ("10", "Junior"): (31, 46, -32, -307, 260, 139),
    ("10", "Senior"): (39, 55, 40, -391, 283, 241),
    ("26", "Junior"): (183, 199, -32, -307, 260, 139),
    ("26", "Senior"): (193, 207, 40, -391, 295, 223),
    # The Lead holds his palms together for a wish in 26. A held prayer
    # has no active striking hand. Keep its original reach and timing.
    ("27", "Lead"): (100, 119, 0, -309, 268, 133),
    ("27", "Junior"): (0, 1, -48, -324, 272, 139),
    ("27", "Senior"): (0, 1, 56, -391, 295, 223),
    ("27", "Bob"): (0, 1, 16, -305, 198, 117),
    ("27", "Pony"): (0, 1, -6, -301, 216, 115),
    ("29a", "Junior"): (66, 81, -11, -302, 302, 139),
    ("29a", "Bob"): (73, 88, -21, -292, 215, 117),
    ("29a", "Pony"): (80, 95, 38, -265, 248, 115),
}
BENCH = {
    "Junior": (-51, -240, 238),
    "Senior": (46, -211, 234),
    "Lead": (0, -250, 247),
    "Bob": (29, -257, 144),
    "Pony": (-18, -250, 182),
}
TILL = {"Junior": (0, -261, 282), "Bob": (-6, -257, 182), "Pony": (59, -245, 233)}


def clap_path(shot, who, mid, width):
    start, peak, x, y, z, radius = APPLAUSE[shot, who]
    ticks = np.arange(len(mid)) + 1
    go = smooth((ticks - start) / (peak - start))
    if (shot, who) == ("27", "Lead"):
        go *= smooth((266 - ticks) / 25)
    anchor = TILL if shot == "29a" else BENCH
    base = np.asarray(anchor[who]) / 1000
    sway = {"Senior": (0.34, 0.56, 0.54), "Junior": (0.47, 0.68, 0.81)}
    target = np.array([x, y, z]) / 1000 + (mid - base) * sway.get(who, (0.56, 0.66, 0.77))
    if who == "Senior":
        # Keep the opening hands clear of the smile.
        away = lowpass(smooth((width - 0.087) / 0.154), 2)
        target += away[:, None] * [-0.006, 0.0, -0.039]
    return go, (target - mid) * go[:, None], radius * 0.001


def first_clap_trim(t):
    """Pair the palms on Bob's first soft clap at the cash desk.

    The first approach runs across two exposures. The rest of the phrase
    is already calibrated. Shift the complete hands as rigid bodies on
    the source lateral axis and let the existing elbow solve follow them.
    """
    if (t.shot, t.who) != ("29a", "Bob"):
        return None
    tick = np.arange(1, t.F + 1)
    amount = 0.0035 * smooth((tick - 84) / 4) * smooth((93 - tick) / 4)
    return np.stack([amount, np.zeros_like(amount), np.zeros_like(amount)], axis=1)


def applause(t):
    """Reset elbow clearance, preserving the individual hand shapes."""
    if (t.shot, t.who) not in APPLAUSE:
        return
    if not hasattr(t, "clap_gap"):
        raise ValueError("Missing applause controller")
    heavy = t.who == "Senior"
    chest = t.R["Chest"]
    center = t.at("Chest")
    a, b = t.at("Wrist.R"), t.at("Wrist.L")
    mid = mul(T(chest), 0.5 * (a + b) - center)
    go, offset, radius = clap_path(t.shot, t.who, mid, length(a - b))
    travel = mul(chest, offset)
    trim = first_clap_trim(t)
    if trim is not None:
        t.clap_trim = 2 * length(trim)
    for s in (-1, 1):
        tag = side(s)
        clav, upper, fore, twist, wrist = [
            n + tag for n in ("Clavicle", "Arm", "Forearm", "Twist", "Wrist")
        ]
        pivot, p, e, w = [t.at(n) for n in (clav, upper, fore, wrist)]
        dest = w + travel
        if trim is not None:
            dest -= s * trim
        tip = mul(t.R[wrist], t.bone(wrist))
        shoulder = mul(chest, go[:, None] * ([0, -0.046, 0.015] if heavy else [0, -0.012, 0.008]))
        forward = aim(p - pivot, p - pivot + shoulder)
        t.place(clav, forward @ t.R[clav])
        q = t.joint(upper)
        axis = unit(dest - q)
        original = mul(aim(w - p, axis), e - p)
        original = unit(original - axis * dot(original, axis)[:, None])
        a = t.L(upper)
        b = length(w - e)
        outward = outside_elbow(
            mul(T(chest), q - center),
            mul(T(chest), dest - center),
            mul(T(chest), tip),
            a,
            b,
            s,
            radius,
        )
        pole = original + (mul(chest, outward) - original) * go[:, None]
        el = hinge(q, dest, a, b, pole)
        t.place(upper, aim(e - p, el - q) @ t.R[upper])
        motion = aim(w - e, dest - el)
        for key in (fore, twist):
            t.place(key, motion @ t.R[key])
        for key in t.parents:
            if key.endswith(tag) and key.startswith(("Wrist", "Finger")):
                t.place(key, t.R[key])
        c = t.shoulders[tag]
        c.angle = np.degrees(angle(mul(T(chest), el - q), [0.0, 0.0, -1.0]))
        c.rotation = partial(forward, 0.71) @ c.rotation
        c.displacement += q - p
        c.hinge += el - e
        c.wrist_deg = np.degrees(angle(dest - el, tip))
        c.error = length(t.joint(wrist) - dest)
        if c.error.max() > 1.0e-7:
            raise ValueError((t.who, tag, "clap target", c.error.max()))


def release(t):
    """Give the unladen hand its own phrasing at the apex and on the rebound."""
    if t.shot != "21" or t.who == "Host":
        return
    from handpose import Hand

    (grip,) = t.props
    s = 1 if grip == ".R" else -1
    tag = side(s)
    wrist = "Wrist" + tag
    phase = t.phase
    free = Hand(t.who, s, t.origin, t.F).perform(gesture=True).rotations()
    loaded = t.shoulders[grip]
    strength, rest, roll = {
        "Bob": (0.91, 0.53, 13.0),
        "Pony": (0.83, 0.48, -9.0),
        "Lead": (0.68, 0.27, 9.0),
        "Junior": (0.59, 0.36, -7.0),
        "Senior": (0.72, 0.31, 10.0),
    }[t.who]
    energy = lowpass(np.clip(loaded.load + 3 * loaded.velocity, 0, 1), 4)
    opened = rest + (strength - rest) * energy + 0.063 * np.sin(phase * 1.41)
    low = t.at(wrist) - t.at("Forearm" + tag)
    palm = t.R[wrist]
    extended = mul(palm, t.bone(wrist))
    carry = partial(aim(extended, low), 0.42 + 0.25 * energy)
    lift = around(low, s * np.deg2rad(roll) * opened)
    t.place(wrist, lift @ carry @ palm)
    for name in free:
        if name == wrist:
            continue
        d, j = map(int, name.split(".")[1:3])
        v = np.interp(np.arange(t.F) + 0.31 * (3 - d) - 0.29 * j, np.arange(t.F), opened)
        a = T(palm) @ t.R[name]
        b = T(free[wrist]) @ free[name]
        blend = np.clip(v + (0.07 if d == 1 else 0.024 * (3 - d)), 0.0, 1.0)
        t.place(name, t.R[wrist] @ partial(b @ T(a), blend) @ a)


def palm_pad(t):
    """Bring the subdivided striking surfaces into contact at the high five.

    Preserve palm orientation and finger articulation. The hinge follows
    the small offset on approach and release to retain both bone lengths.
    """
    if t.shot != "20" or t.who == "Lead":
        return
    travel = {"Bob": 0.43, "Junior": 0.43, "Pony": 0.767, "Senior": 0.767}[t.who]
    s = t.sign
    side_name = side(s)
    top, lower, twist, wrist = [n + side_name for n in ("Arm", "Forearm", "Twist", "Wrist")]
    sh, el, wr = [t.at(k) for k in (top, lower, wrist)]
    press = 0.001 * s * travel * smooth((t.hit - 0.66) / 0.34)
    correction = vec(press, 0, 0)
    if hasattr(t, "mark_shift"):
        # The free hand follows the turn. By the time the fingers meet,
        # its world-space destination is back on the original shared plane.
        correction -= t.mark_shift * smooth(t.hit / 0.73)[:, None]
    hand = wr + mul(T(t.world[:, :3, :3]), correction)
    new = hinge(sh, hand, t.L(top), length(wr - el), el - sh)
    t.place(top, aim(el - sh, new - sh) @ t.R[top])
    turn = aim(wr - el, hand - new)
    for key in (lower, twist):
        t.place(key, turn @ t.R[key])
    for key in t.parents:
        if key.endswith(side_name) and key.startswith(("Wrist", "Finger")):
            t.place(key, t.R[key])


def pump(t):
    """Lead peels the last notices, turns, pumps then relaxes his fists.

    Preserve the board contacts. Lead with the right elbow, then follow
    with the other forearm. The two pairs of high fives beside him keep
    their separate hand targets.
    """
    if t.shot != "20" or t.who != "Lead":
        return
    from handpose import Hand
    from players import pulse, sweep

    f = np.arange(1, t.F + 1)
    chest = t.R["Chest"]
    for s in (-1, 1):
        tag = side(s)
        top, low, twist, wrist = [key + tag for key in ("Arm", "Forearm", "Twist", "Wrist")]
        root, elbow, hand = [t.at(k) for k in (top, low, wrist)]
        up, fore = elbow - root, hand - elbow
        # Each arm clears the side of his head. The knuckles trail by
        # about two ticks on the leading side and settle separately.
        delay = 1.92 if s > 0 else -0.48
        n = f - delay
        wind = pulse(n, 67, 83, 88, 97)
        beat = pulse(n, 82, 97, 101, 118)
        wrist_beat = pulse(n, 84, 99, 102, 121)
        strength = sweep(n, 62, 84)
        prep = 0.64 if s > 0 else 0.42
        a = mul(
            chest,
            unit(
                vec(
                    s * (0.48 + 0.27 * beat + 0.086 * wind),
                    -0.13 - 0.36 * beat - 0.17 * wind,
                    -0.91 + (0.98 if s > 0 else 1.19) * beat + 0.12 * wind,
                )
            ),
        )
        b = mul(
            chest,
            unit(
                vec(
                    s * (-0.31 + 0.197 * wrist_beat),
                    -0.816 + 0.47 * wrist_beat + 0.15 * wind,
                    prep + (0.94 - prep) * wrist_beat + 0.25 * wind,
                )
            ),
        )
        gain = (0.83 + 0.12 * beat) * strength
        el = unit(unit(up) * (1.0 - gain)[:, None] + gain[:, None] * a)
        wr = unit(unit(fore) * (1.0 - gain)[:, None] + gain[:, None] * b)
        twist_in = around(wr, np.deg2rad(-s * (13.0 + 8.0 * beat) * strength))
        arm = aim(up, el)
        lower = aim(fore, wr)
        base = t.R[wrist].copy()
        rel = T(base)
        head = mul(base, t.bone(wrist))
        pose = partial(aim(mul(lower, head), wr), (0.18 + 0.63 * beat) * strength) @ lower
        t.place(top, arm @ t.R[top])
        t.place(low, partial(twist_in, 0.32) @ lower @ t.R[low])
        t.place(twist, partial(twist_in, 0.88) @ lower @ t.R[twist])
        t.place(wrist, twist_in @ pose @ base)
        relaxed = Hand(t.who, s, "welcome", t.F).perform(gesture=True).rotations()
        # Thumb releases a little ahead of the fingers. Taper the old
        # clasp away as he turns, then close back into the accent.
        for key in relaxed:
            if key == wrist:
                continue
            digit, joint = map(int, key.split(".")[1:3])
            x = n - (0.63 * (digit - 2) + 0.14 * (joint - 1))
            open_ = 0.79 * pulse(x, 9, 16, 19, 28) + 0.79 * pulse(x, 36, 44, 46, 57)
            open_ += 0.55 * pulse(x, 59, 72, 79, 94) + 0.64 * sweep(x, 104, 124)
            open_ = lowpass(open_, 7)
            old = rel @ t.R[key]
            extended = T(relaxed[wrist]) @ relaxed[key]
            t.place(key, t.R[wrist] @ partial(extended @ T(old), open_) @ old)


def perform(t):
    # The bathroom action also calls the anchor of its loose hair "base".
    base = t.base
    try:
        t.base = np.broadcast_to(np.eye(3), (t.F, 3, 3))
        return animate(t)
    finally:
        t.base = base


def animate(t):
    if hasattr(t, "shoulders"):
        raise ValueError("Duplicate shoulder pass")
    if (t.shot, t.who) == ("17", "Lead"):
        from sweep_roll import hold

        hold(t)
    if (t.shot, t.who) == ("07", "Lead"):
        from sweep_roll import index_pad

        index_pad(t)
    palm_pad(t)
    pump(t)
    if t.shot == "26":
        import sweep_waiting

        sweep_waiting.perform(t)
    t.shoulders = {side(s): move(t, s) for s in (-1, 1)}
    applause(t)
    release(t)
    if t.shot == "03":
        from sweep_greeting import settle_fingers

        settle_fingers(t)
    if (t.shot, t.who) == ("15", "Lead"):
        import sweep_clinic

        sweep_clinic.respond(t)
    if t.shot == "19":
        import sweep_wave

        sweep_wave.adjust(t)
    if t.shot == "21":
        import sweep_sleeve, sweep_gesture

        if not sweep_sleeve.first_fitting:
            sweep_gesture.play(t)
    for s in (-1, 1):
        key, p, q, parent = helper(t.who, s)
        c = CHART[t.who]
        t.parents[key] = parent
        t.rest[key] = (np.array([p, q]) - c.ground) * c.unit * [1, -1, -1]
        t.place(key, t.shoulders[side(s)].rotation)
    return t

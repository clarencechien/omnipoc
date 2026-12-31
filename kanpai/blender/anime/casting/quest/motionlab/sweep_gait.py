"""Fit transfers to measured shoes and the actual travel of each shot."""

from pathlib import Path
import numpy as np
from joints import T, aim, unit, length, point, mul, vec, xr, lowpass, smooth, dot, zr
from players import pulse, sweep
from plant import anchor_xy
from sweep_balance import fair_curve, settle_knees

SIDES = (".L", ".R")
WALK = {"02", "06", "17", "18", "22", "30b"}


def shoe(t, tag):
    bone = "Foot" + tag
    return point(t.world, t.at(bone)), t.world[:, :3, :3] @ t.R[bone]


def support_heights(t, ankle, R, points):
    """Height under each sole, including the studs on the station platform."""
    k = t.shot
    low = R[:, 2] @ points.T
    if k == "22":
        y = ankle[:, 1, None] + R[:, 1] @ points.T
        z = np.full_like(y, -0.0025)
        for at, width, height in (
            (-0.247, 0.176, 0.0106),
            (0.077, 0.0105, 0.0057),
            (0.181, 0.0365, 0.004),
        ):
            z[abs(y - at) <= width] = height
        return z - low
    if k == "02":
        x = ankle[:, 0, None] + R[:, 0] @ points.T
        z = np.full_like(x, 0.0035)
        z[abs(abs(x) - 2.017) < 0.078] = 0.019
        z[abs(abs(x) - 2.23) < 0.115] = 0.1055
        z[x >= 2.69] = 0.209
        return z - low
    return -low


def floor(t, ankle, R, points):
    return support_heights(t, ankle, R, points).max(1)


def pivots(t, ankle, R, points):
    """The active vertex maximizes (local floor - relative sole height).

    A platform stud or curb can carry weight before the very lowest
    vertex is even above that piece of ground.
    """
    return points[np.argmax(support_heights(t, ankle, R, points), axis=1)]


def align_set(t, ankle, R, points, contact):
    """Keep the true contact stationary on a non-flat floor.

    Walk the foot forward during each planted span. Choose the touching
    sole point again at every tick so a heel can roll onto the toe. Use
    the first footprint as the datum and blend corrections in flight.
    """
    pos = ankle.copy()
    tangents = R[1:] - R[:-1]
    for start, end in contact_spans(contact):
        for i in range(start + 1, end):
            a = pos[i - 1 : i]
            r = R[i - 1 : i]
            pivot = pivots(t, a, r, points)[0]
            pos[i, :2] = pos[i - 1, :2] - (tangents[i - 1] @ pivot)[:2]
    offset = pos[:, :2] - ankle[:, :2]
    for start, end in contact_spans(~contact):
        if start == 0 or end == len(ankle):
            continue
        phase = smooth(np.linspace(0.0, 1.0, end - start + 2)[1:-1, None])
        pos[start:end, :2] += offset[start - 1] + phase * (offset[end] - offset[start - 1])
    return pos


def translate(t, delta):
    """Preserve a planted hand relative to all carried objects."""
    t.world = t.world.copy()
    t.world[:, :3, 3] += delta
    if t.shot == "17" and hasattr(t, "dial"):
        t.dial = t.dial + delta
    for name in ("stack", "case", "badge"):
        if hasattr(t, name):
            getattr(t, name)[:, :3, 3] += delta


def landing(t, ankles, mats):
    """Constrain the leg endpoints without replacing shin roll or chest acting."""
    ceiling = np.full(t.F, np.inf)
    for tag in SIDES:
        hip = point(t.world, t.at("Thigh" + tag))
        span = t.L("Thigh" + tag) + t.L("Shin" + tag)
        planar = length((ankles[tag] - hip)[:, :2])
        if np.max(planar) >= span:
            raise ValueError("Foot cannot reach this stride")
        limit = ankles[tag][:, 2] - hip[:, 2] + np.sqrt((span * 0.9994) ** 2 - planar**2)
        ceiling = np.minimum(ceiling, limit)
    dip = np.minimum(ceiling, 0.0)
    for _ in range(10):
        dip = np.minimum(lowpass(dip, 2), ceiling)
    translate(t, vec(0, 0, dip))
    for tag in SIDES:
        a, b, k = ["Thigh" + tag, "Shin" + tag, "Foot" + tag]
        old, middle, foot = [t.at(n) for n in (a, b, k)]
        goal = t.tolocal(ankles[tag])
        d = length(goal - old)
        ray = unit(goal - old)
        along = (d * d + t.L(a) ** 2 - t.L(b) ** 2) / (2 * d)
        high = np.sqrt(np.maximum(0.0, t.L(a) ** 2 - along**2))
        plane = unit(foot - old)
        normal = (middle - old) - dot(middle - old, plane)[:, None] * plane
        # Carry the bend plane into the new leg. Avoid twisting the shins.
        adjusted = unit(mul(aim(plane, ray), normal))
        knee = old + along[:, None] * ray + high[:, None] * adjusted
        t.place(a, aim(middle - old, knee - old) @ t.R[a])
        t.place(b, aim(foot - middle, goal - knee) @ t.R[b])
        t.place(k, T(t.world[:, :3, :3]) @ mats[tag])
        if "Toe" + tag in t.parents:
            t.place("Toe" + tag, t.R[k])
        if length(shoe(t, tag)[0] - ankles[tag]).max() > 1.0e-6:
            raise ValueError("Lost ankle")
    return dip


def jump(t, soles):
    """Separate a ballistic jump from a heel raise under a lifted glass."""
    if t.who == "Host":
        return
    f = np.arange(t.F)
    near = t.who in ("Bob", "Pony")
    sign = -1 if t.who == "Bob" else 1
    if near:
        # Allow a hand width between the calves and the near edge. The
        # new mark is fixed to the floor over the whole cheer.
        translate(
            t,
            [
                (0.017 if t.who == "Bob" else 0.039) * sign,
                -0.112 if t.who == "Bob" else -0.079,
                0.0,
            ],
        )
    previous = {tag: shoe(t, tag) for tag in SIDES}
    if near:
        m = f - (3 if t.who == "Pony" else 0)
        brace = pulse(m, 13, 29, 35, 48) + 0.46 * pulse(m, 59, 74, 77, 92)
        reach = pulse(m, 34, 47, 56, 74) + 0.58 * pulse(m, 131, 151, 163, 187)
        weight = 0.55 * brace - reach + 0.30 * np.sin(t.phase * 0.64)
        translate(
            t,
            mul(
                t.world[:, :3, :3],
                vec(sign * 0.024 * weight, -0.012 * reach, -0.034 * brace + 0.011 * reach),
            ),
        )
    else:
        import finale

        _, air, load, _ = finale.parabola(t, t.who)
        # Keep asymmetry of the captured airborne feet, absorb the landing
        # through the hips as pressure passes from toe to heel.
        translate(
            t,
            mul(
                t.world[:, :3, :3],
                vec((0.012 if t.who == "Lead" else -0.009) * load, -0.013 * load, -0.007 * load),
            ),
        )
    ankles = {}
    mats = {}
    stance = {}
    for tag, (ank, R) in previous.items():
        p = soles[t.who + tag]
        if near:
            trailing = tag == (".L" if sign < 0 else ".R")
            R = R[[0]] @ xr(np.deg2rad((9.2 if trailing else 1.4) * reach))
            fraction = np.ones(t.F)
        else:
            fraction = 1.0 - smooth(air / 0.28)
        # The loaded toe remains stationary when the heel rises.
        contact = fraction > 1.0 - 1e-6
        anchor = anchor_xy(ank[:, :2], R, p, contact)
        v = ank.copy()
        v[:, :2] += (anchor - v[:, :2]) * fraction[:, None]
        threshold = floor(t, v, R, p) + 0.00036
        v[:, 2] = threshold + (1.0 - fraction) * np.maximum(0, ank[:, 2] - threshold)
        # The first slow-motion launch sample can be less than 0.5 mm
        # above the floor while the source already calls it airborne.
        # Roll about the same measured vertex for that last contact.
        ground = (v[:, 2] - threshold) < 0.00164
        for i in np.flatnonzero(ground & ~contact):
            j = i - 1 if i and contact[i - 1] else i + 1
            if j >= t.F or not contact[j]:
                raise ValueError("No neighbouring launch support")
            pivot = p[np.argmin(p @ R[min(i, j), 2])]
            v[i, :2] = v[j, :2] + ((R[j] - R[i]) @ pivot)[:2]
        contact = ground
        ankles[tag] = v
        mats[tag] = R
        stance[tag] = contact
    shift = landing(t, ankles, mats)
    t.footwork = report(t, soles, stance, shift)


def report(t, soles, stance, shift):
    result = {}
    for tag in SIDES:
        a, R = shoe(t, tag)
        p = soles[t.who + tag]
        mask = stance[tag]
        stay = mask[:-1] & mask[1:]
        gap = a[:, 2] - floor(t, a, R, p)
        piv = pivots(t, a, R, p)[:-1]
        drift = length((np.diff(a, axis=0) + mul(np.diff(R, axis=0), piv))[:, :2])
        result[tag] = dict(
            minimum_mm=round(1000 * gap.min(), 4),
            planted=int(mask.sum()),
            airborne_mm=round(1000 * gap.max(), 3),
            slip_mm=round(1000 * drift[stay].max(initial=0), 4),
        )
    return dict(
        foot=result,
        shared=int((stance[".L"] & stance[".R"]).sum()),
        lowering_mm=round(-1000 * shift.min(), 3),
    )


def perform(t, work):
    k = t.shot
    if t.who == "Host" or k not in WALK | {"20", "21"}:
        return
    if k in ("02", "06", "17", "22", "30b") and t.who != "Lead":
        return
    if k == "18" and t.who != "Junior":
        return
    with np.load(Path(work) / "soles.npz") as src:
        soles = {t.who + tag: src[t.who + tag] for tag in SIDES}
    if k == "21":
        jump(t, soles)
    elif k == "20":
        pivot(t, soles)
    else:
        walk(t, soles, work)
        if k == "30b":
            t.powder_steps = powder_steps(t, soles)


def step_marks(work):
    """Use the same validated contact clock as the river and snow walks.

    Only support timing transfers. The feet, floor, speed, shoes and
    duration are specific to each set. Read the exported MIT example.
    """
    import csv

    filename = Path(work) / "gait" / "walk.csv"
    if not filename.is_file():
        filename = Path(work) / "gait-motion" / "example" / "walk.csv"
    with filename.open() as f:
        rows = list(csv.DictReader(f))
    if [int(r["frame0"]) for r in rows] != list(range(32)):
        raise ValueError("Expected the checked gait-motion 32-sample walk")
    height = 0.01 * np.array(
        [[float(r[d + "_lowest_cm"]) for r in rows] for d in ("left", "right")]
    )
    if not np.isfinite(height).all() or np.max(height) > 0.1:
        raise ValueError("Invalid walk height")
    return height.T


def contact_spans(mask):
    return np.flatnonzero(np.diff(np.r_[0, mask, 0])).reshape(-1, 2)


def powder_steps(t, soles):
    """Locate the print under the support point, not the rolling ankle.

    Each event carries monotone heel and forefoot pressure curves. The shoe
    leaves a permanent impression, even after its heel lifts off the path.
    Times below are the original 150 Blender samples. The camera reads them
    at the same subframes as the body, for 145 output exposures.
    """
    events = []
    for tag in SIDES:
        v, R = shoe(t, tag)
        p = soles[t.who + tag]
        bottom = v[:, None, 2] + R[:, 2] @ p.T
        support = bottom.min(axis=1) < 0.002
        contact = pivots(t, v, R, p)
        theta = np.arctan2(-R[:, 1, 1], -R[:, 0, 1])
        flat = zr(theta + np.pi / 2)
        # Keep the weighted point fixed when flattening the shoe into snow.
        origin = v[:, :2] + mul(R - flat, contact)[:, :2]
        height = np.stack([bottom[:, mask].min(1) for mask in (p[:, 1] > 0, p[:, 1] < -0.132)], 1)
        for start, end in contact_spans(support):
            xy = np.median(origin[start:end], axis=0)
            drift = length(origin[start:end] - xy)
            if drift.max() > 0.001:
                raise ValueError(("Footprint moves under load", tag, start, drift.max()))
            pressure = []
            if start:
                first = max(0, start - 3)
                level = height[first : min(end, start + 4)]
                # Mean depth of fresh powder, and the compacted sole plane.
                press = np.maximum.accumulate(
                    np.clip((0.0231 - level) / (0.0231 - 0.00119), 0, 1), 0
                )
                if np.any(press[0] > 0) or not np.allclose(press[-1], 1.0):
                    raise ValueError(("Incomplete snow contact", tag, start, press.tolist()))
                pressure = [(first + j + 1, float(h), float(b)) for j, (h, b) in enumerate(press)]
            events.append(
                (int(start) + 1, tag, float(xy[0]), float(xy[1]), float(theta[start]), pressure)
            )
    return sorted(events)


def early_landings(stance, output):
    """Return zero-based strike keys sampled within a quarter tick early."""
    count = len(stance)
    for start, end in contact_spans(stance):
        if start < 5 or stance[start - 5 : start].any():
            continue
        lag = ((int(start) * output) % count) / output
        if 0.0 < lag <= 0.25:
            yield start


def bridge_support(t, old, gait):
    """One transfer frame on a walk. Never pin an airborne running pose."""
    masks = old < 0.003
    if t.shot == "17":
        masks[1, :69] = True
    active = masks.copy()
    starts = np.column_stack(np.nonzero(np.diff(masks.astype(int), axis=1) == 1))
    if t.shot != "22":
        for foot, prev in starts:
            i = prev + 1
            other = 1 - foot
            if not np.all(gait[foot * 16] < 0.003):
                continue
            if not masks[other, prev] or masks[other, i]:
                continue
            if i < 3 or i + 3 >= t.F or old[other, i] > 0.015:
                continue
            active[other, i] = True
    return active


def smooth_path(a, R, points, contact):
    """Take the weight at a moving sole vertex. Ease out over the swing."""
    xy = anchor_xy(a[:, :2], R, points, contact)
    # Keep the articulated swing and remove the residual change of speed
    # at the edges of a long support interval under a turning character.
    delta = xy - a[:, :2]
    for start, stop in contact_spans(~contact):
        if not start or stop == len(a):
            continue
        phase = np.linspace(0, 1, stop - start + 2)[1:-1, None]
        delta[start:stop] = delta[start - 1] + smooth(phase) * (delta[stop] - delta[start - 1])
    return a[:, :2] + delta


def protect(clear, contact):
    """Give the leading toe clearance before a step instead of snapping
    vertically when it reaches the first high sample of the floor."""
    result = clear.copy()
    for _ in range(7):
        result = np.where(contact, clear, np.maximum(result, lowpass(result, 3)))
    return result


def absorb(t, stance, targets):
    """Reuse 30a's weight transfer, without driving a run or stair with it."""
    from joints import partial
    from tempfile import TemporaryDirectory
    import os, subprocess

    if t.shot == "22":
        return
    bounds = {"02": (0, 76), "17": (74, t.F)}
    a, b = bounds.get(t.shot, (0, t.F))
    data = dict(
        world=t.world[a:b],
        rotation=t.R["Pelvis"][a:b],
        support=np.stack([stance[tag][a:b] for tag in SIDES]),
    )
    for key in ("Pelvis", "Thigh.L", "Thigh.R", "Shin.L", "Shin.R"):
        data["rest_" + key] = t.rest[key]
    data["head_Pelvis"] = t.at("Pelvis")[a:b]
    for tag in SIDES:
        data["head_Foot" + tag] = t.tolocal(targets[tag])[a:b]
    script = Path(__file__).with_name("sweep_load.py")
    with TemporaryDirectory(prefix="transfer-") as base:
        inputs, outputs = Path(base) / "in.npz", Path(base) / "out.npz"
        np.savez(inputs, **data)
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            [
                str(script.parent),
                str(script.parents[1]),
                str(script.parents[2]),
                str(script.parents[2] / "study"),
                env.get("PYTHONPATH", ""),
            ]
        )
        env["OPENBLAS_NUM_THREADS"] = "1"
        subprocess.run(
            [env.get("KANPAI_PYTHON", "python3"), str(script), str(inputs), str(outputs)],
            check=True,
            env=env,
        )
        with np.load(outputs) as result:
            rr, p, marks, which = [result[k] for k in ("rotation", "root", "arrival", "side")]
    strength = {"02": 0.74, "06": 0.87, "17": 0.72, "18": 0.81, "30b": 0.945}[t.shot]
    blend = np.full(b - a, strength)
    if t.shot == "02":
        blend *= 1.0 - sweep(np.arange(b - a), 55, 75)
    if t.shot == "17":
        blend *= sweep(np.arange(b - a), 0, 15)
    # Keep the capture's chest acting in world orientation. Translate all
    # held props with the root and take out the lumbar lever arm exactly.
    old = t.R["Pelvis"].copy()
    R = old.copy()
    R[a:b] = partial(rr @ T(old[a:b]), blend) @ old[a:b]
    d = np.zeros((t.F, 3))
    d[a:b] = (p - t.at("Pelvis")[a:b]) * blend[:, None]
    before = t.at("Lumbar").copy()
    t.place("Pelvis", R, t.at("Pelvis"))
    for name in t.parents:
        if name != "Pelvis":
            t.place(name, t.R[name])
    twist = t.at("Lumbar") - before
    translate(t, mul(t.world[:, :3, :3], d))
    residual = mul(t.world[:, :3, :3], twist)
    for name in ("stack", "badge"):
        if hasattr(t, name):
            getattr(t, name)[:, :3, 3] += residual
    if t.shot == "17":
        t.dial = t.dial + residual
    t.transfers = dict(
        landings=(marks + a + 1).tolist(),
        leg=which.tolist(),
        vertical_mm=[round(float(x) * 1e3, 3) for x in (d[:, 2].min(), d[:, 2].max())],
    )


def run_roll(lock, rotation):
    """Roll off the loaded toe, then catch the weight on the next heel.

    The capture was lengthened to chase the train. There is already a toe
    dip partway through the swing, but the heel left the floor too late.
    Blend pitch before fitting the contact path. Keep yaw and roll from
    the capture and leave the final stationary shoe at its resting pitch.
    """
    keys = np.arange(len(lock))
    added = np.zeros(len(keys))
    fixed = np.zeros(len(keys), dtype=bool)
    for start, end in contact_spans(lock):
        if end == len(keys):
            fixed[start + 6 :] = True
            continue
        if start == 0 and end <= 2:
            # The opening right leg is already pushing off as we cut in.
            added += 16.0 * np.exp(-((keys / 1.89) ** 2))
            continue
        if end - start < 3:
            continue
        toe_off = end - 1
        added += 27.0 * np.exp(-(((keys - toe_off - 1.60) / 2.39) ** 2))
        if start:
            added -= 6.5 * np.exp(-(((keys - start + 0.95) / 1.85) ** 2))
    pitch = np.rad2deg(np.arctan2(rotation[:, 2, 1], rotation[:, 2, 2]))
    return fair_curve(pitch + added, 0.59, fixed=fixed) - pitch


def walk(t, soles, work):
    k = t.shot
    run = k == "22"
    keys = np.arange(t.F)
    captures = [shoe(t, s) for s in SIDES]
    before = []
    for tag, (a, R) in zip(SIDES, captures):
        p = soles[t.who + tag]
        if run:
            base = floor(t, a, R, p)
        else:
            base = t.world[:, 2, 3] - (R[:, 2] @ p.T).min(1)
        before.append(a[:, 2] - base)
    gap = np.array(before)
    gait = step_marks(work)
    active = bridge_support(t, gap, gait)
    stance = dict(zip(SIDES, active))
    targets = {}
    orient = {}
    for j, (tag, (a, r)) in enumerate(zip(SIDES, captures)):
        p = soles[t.who + tag]
        lock = active[j]
        angle = run_roll(lock, r) if run else np.zeros(t.F)
        # Pivot on the old shoe while weight reaches the new heel.
        # Do not add a second pivot after the character comes to rest.
        for start, end in (() if run else contact_spans(lock)):
            if end == t.F or end - start < 3:
                continue
            scale = 2.59
            if k == "02" and end >= 95:
                scale = 4.1
            if k == "17" and start == 0:
                scale = 2.95
            angle += scale * np.exp(-(((keys - end + 1) / 1.64) ** 2))
        if k == "17":
            # A foot turning through 70 degrees with a flat sole scuffs
            # the floor. Unload the forefoot, pivot on the heel, and roll
            # over the ball of the foot once the other heel takes weight.
            if j == 0:
                angle -= 5.18 * pulse(keys, 63, 72, 79, 85)
            else:
                angle -= 2.76 * pulse(keys, 84, 87, 92, 95)
        if k == "02":
            if j == 1:
                # Keep the pressure on the heel as he turns to the entrance.
                # A completely flat sole can swivel across the whole tread
                # before the toe takes over on the step up to the curb.
                angle -= 1.38 * pulse(keys, 79, 86, 89, 93)
            angle += (
                24.0 * pulse(keys, 113, 125, 129, 136)
                if j == 0
                else 13.0 * pulse(keys, 116, 124, 127, 138)
            )
        R = r @ xr(np.deg2rad(angle))
        # Rehearsal 17 held the rear foot in a mid-stride pose as the
        # badge came off. Set the heel down until the turn begins.
        if k == "17" and j == 1:
            from joints import partial

            ease = 1.0 - sweep(keys, 63, 76)
            R = R @ partial(T(R) @ t.world[:, :3, :3], ease)
        v = a.copy()
        v[:, :2] = smooth_path(a, R, p, lock)
        lift = np.where(lock, 0.00064, np.maximum(gap[j], 0.0043))
        if k == "17" and j == 1:
            lift = np.where(keys < 77, 0.00064 + lift * sweep(keys, 68, 76), lift)
        if k == "02":
            # Move the landing marks onto the curb and then across the
            # shoji rail. The support stays in *world* coordinates.
            if j == 0:
                v[:, 0] += 0.052 * (sweep(keys, 67, 91) - sweep(keys, 126, 138))
                v[:, 1] -= 0.075 * (sweep(keys, 67, 91) - sweep(keys, 126, 138))
            else:
                v[:, 0] += 0.080 * (sweep(keys, 95, 125) - sweep(keys, 139, 149))
                # The right shoe must pass beside the left shoe as he
                # turns through the entrance, without crossing its heel.
                v[:, 1] -= 0.058 * (sweep(keys, 99, 111) - sweep(keys, 139, 149))
        if k == "17" and j == 0:
            # Round the outside of the planted shoe on the crossover.
            v[:, 1] -= 0.051 * pulse(keys, 86, 92.5, 94, 97)
        if k == "30b":
            # A 150-key take cut to 145 exposures opens the shutter just
            # before some heel strikes. Finish travel in the preceding
            # swing, so pressure can transfer without a horizontal skid.
            for on in early_landings(lock, t.output):
                heel = pivots(t, v[on : on + 1], R[on : on + 1], p)[0]
                step = v[on, :2] - v[on - 1, :2] + ((R[on] - R[on - 1]) @ heel)[:2]
                v[on - 5 : on, :2] += smooth(np.linspace(0.0, 1.0, 5))[:, None] * step
        if k in ("02", "22"):
            v = align_set(t, v, R, p, lock)
        if k != "30b":
            v[:, :2] = fair_curve(v[:, :2], 0.64 if run else 1.32, lock)
        threshold = floor(t, v, R, p)
        if k == "02" and j == 0:
            lift = lift + 0.119 * pulse(keys, 126, 131, 133, 138)
        need = threshold + np.where(lock, lift, 0.00335)
        landing_path = protect(threshold + lift, lock)
        v[:, 2] = fair_curve(landing_path, 2.82 if k == "02" else 0.91, lock, need)
        targets[tag] = v
        orient[tag] = R
    # The planted leg accepts the centre of mass before the other toe
    # leaves. Keep the file stack and bag attached to their grips.
    bias = lowpass(active[0].astype(float) - active[1].astype(float), 12)
    gain = {"02": 0.010, "06": 0.012, "17": 0.008, "18": 0.012, "22": 0.012, "30b": 0.013}[k]
    dip = -0.008 * lowpass((active[0] & active[1]).astype(float), 6)
    if k == "02":
        dip += 0.039 * pulse(keys, 90, 104, 110, 121)
    if k == "22":
        receive = lowpass((active[0] | active[1]).astype(float), 3)
        dip += 0.013 * (1.0 - receive)
    if k == "17":
        bias *= sweep(keys, 65, 81)
    translate(t, mul(t.world[:, :3, :3], vec(gain * bias, 0, dip)))
    absorb(t, stance, targets)
    carrier = point(t.world, t.at("Pelvis"))[:, :2]
    delta = fair_curve(carrier, 0.77) - carrier
    translate(t, np.column_stack([delta, np.zeros(t.F)]))
    # Smooth the pelvis and knee accelerations together with the suspended
    # shoe. The table, curtain and train have independent floor elevations.
    carrier = point(t.world, t.at("Pelvis"))
    hips = np.stack([point(t.world, t.at("Thigh" + s)) for s in SIDES])
    levels = np.stack([floor(t, targets[s], orient[s], soles[t.who + s]) for s in SIDES])
    bones = np.array([[t.L("Thigh" + s), t.L("Shin" + s)] for s in SIDES])
    tune = dict(gain=0.008, bias=1.7, weight=0.73) if run else {}
    root_z, foot_z = settle_knees(
        carrier, hips, np.stack([targets[s] for s in SIDES]), levels, bones, **tune
    )
    for j, s in enumerate(SIDES):
        if np.max(abs(foot_z[j, stance[s]]), initial=0.0) > 1.0e-8:
            raise ValueError("Support lost while settling knee")
        targets[s][:, 2] += foot_z[j]
    translate(t, vec(0, 0, root_z))
    shift = landing(t, targets, orient)
    if np.min(shift) < -1.0e-6:
        raise ValueError("Unplanned vertical correction")
    t.footwork = report(t, soles, stance, root_z)
    t.footwork["swing_adjustment_mm"] = round(float(abs(foot_z).max()) * 1000, 3)


def turn_load(t, stance):
    """Lead a pivot with the hips. Keep shoulders, palms and board targets still.

    The standing leg accepts the pelvis just ahead of toe-off. Rotate the
    lumbar and pelvic segments around the root of the chest and solve their
    heads backwards. The weight moves across without disturbing the contact
    between partners. Neither spine segment changes length.
    """
    from joints import yr

    support = stance[".L"].astype(float) - stance[".R"].astype(float)
    now = np.arange(len(support))
    weight = np.interp(now + 1.45, now, lowpass(support, 16))
    chest = t.at("Chest").copy()
    lower = yr(np.deg2rad(-5.5 * weight)) @ t.R["Lumbar"]
    hips = yr(np.deg2rad(-3.7 * weight)) @ t.R["Pelvis"]
    socket = chest - mul(lower, t.rest["Chest"][0] - t.rest["Lumbar"][0])
    origin = socket - mul(hips, t.rest["Lumbar"][0] - t.rest["Pelvis"][0])
    t.place("Pelvis", hips, origin)
    t.place("Lumbar", lower)
    if length(t.joint("Chest") - chest).max() > 1.0e-7:
        raise ValueError("Chest moved while settling the turn")
    for tag in SIDES:
        for name in ("Thigh", "Shin", "Foot"):
            t.place(name + tag, t.R[name + tag])


# The two outside players finish farther apart and closer to the camera.
# Both translations are baked into the alternating steps, before foot lock.
BOARD_MARKS = {"Bob": (-0.112, -0.093), "Senior": (0.147, -0.107)}


def board_mark(t):
    mark = BOARD_MARKS.get(t.who)
    if mark is None:
        return
    yaw = np.unwrap(np.arctan2(t.world[:, 1, 0], t.world[:, 0, 0]))
    if abs(yaw[-1] - yaw[0]) < 1.0e-3:
        raise ValueError("No turn to carry the new standing position")
    turn = (yaw - yaw[0]) / (yaw[-1] - yaw[0])
    t.mark_shift = turn[:, None] * np.asarray([*mark, 0.0])
    translate(t, t.mark_shift)


def pivot(t, soles):
    """Place two small turns on alternating feet for the notice-board reveal."""
    board_mark(t)
    f = np.arange(t.F)
    previous = {s: shoe(t, s) for s in SIDES}
    turns = np.unwrap(np.arctan2(t.world[:, 1, 0], t.world[:, 0, 0]))
    sign = np.sign(turns[-1] - turns[0])
    low, high = np.flatnonzero(abs(np.gradient(turns)) > 0.004)[[0, -1]]
    marks = np.rint(np.linspace(low - 5, high + 6, 5)).astype(int)
    stance = {}
    ankles = {}
    mats = {}
    for j, tag in enumerate(SIDES):
        p = soles[t.who + tag]
        old, R = previous[tag]
        v = old.copy()
        first = 0 if (j == 0) == (sign > 0) else 1
        turn = np.zeros(t.F)
        elevation = np.zeros(t.F)
        for n in (first, first + 2):
            start = marks[n]
            end = marks[n + 1]
            goal = (0.409 if first == 0 else 0.595) if n == first else 1.0
            part = smooth((f - start) / (end - start))
            turn = turn + part * (goal - turn[start])
            elevation += 0.038 * np.sin(np.pi * part)
        yaw = turn * (turns[-1] - turns[0])
        R = zr(yaw) @ R[0]
        center = t.world[0, :2, 3] + turn[:, None] * (t.world[-1, :2, 3] - t.world[0, :2, 3])
        off = old[0] - t.world[0, :3, 3]
        v[:, :2] = center + mul(zr(yaw), off)[:, :2]
        contact = elevation < 0.002
        v[:, :2] = smooth_path(v, R, p, contact)
        v[:, 2] = floor(t, v, R, p) + 0.00045 + np.where(contact, 0, elevation)
        stance[tag] = contact
        ankles[tag] = v
        mats[tag] = R
    turn_load(t, stance)
    shift = landing(t, ankles, mats)
    t.footwork = report(t, soles, stance, shift)

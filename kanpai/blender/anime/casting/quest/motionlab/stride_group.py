"""Retain the five layered departures and fill only missing weight transfers in 30a."""

import argparse
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from apply_take import archive, load, save, source_digest
from gait_trial import SIDES, UPSTREAM, cycle, norms, reorient
from joints import aim, mul, xr
from motion_guide import CAST, source
from plant import floor, gaps, solve
from stride_take import sha

SHOT = "30a"
PLAYERS = CAST[SHOT]
COUNT = 72
REST = 0.00075
THRESHOLD = 0.003
PROFILES = (
    (0.09, 0.51, 1.0, 0.62, 0.21, 0.03),
    (0.04, 0.27, 1.0, 0.53, 0.17, 0.02),
    (0.02, 0.14, 1.0, 0.60, 0.25, 0.05),
    (0.08, 0.34, 1.0, 0.68, 0.28, 0.04),
    (0.04, 0.22, 1.0, 0.77, 0.34, 0.05),
)


class Unreachable(ValueError):
    """The ankle target is incompatible with the original pelvis."""


def landings(mask, src):
    """Derive half-cycle starts separately. A pre-existing overlap needs no extra frame."""
    changes = np.diff(mask.astype(int), axis=1)
    starts = sorted((int(i + 1), int(j)) for j, i in zip(*np.where(changes == 1)))
    if not starts or any(
        b == d or not 8 <= c - a <= 15 for (a, b), (c, d) in zip(starts, starts[1:])
    ):
        raise ValueError("Unexpected sequence of support feet")
    phase = 0.5 * (np.arange(len(starts)) + starts[0][1])
    samples = reorient(src, phase)
    share = np.logical_and(*(samples[side][-1] < THRESHOLD for side in SIDES))
    events = [
        (f, 1 - j)
        for (f, j), ok in zip(starts, share, strict=True)
        if ok and mask[1 - j, f - 1] and not mask[1 - j, f]
    ]
    if any(not mask[1 - j, f] and (f, 1 - j) not in events for f, j in starts):
        raise ValueError("Source cycle does not support a landing")
    return starts, events


def shift(t, soles, src, choices):
    d = gaps(t, soles)
    contact = d < THRESHOLD
    starts, events = landings(contact, src)
    base = t.world[:, :3, :3]
    if not np.allclose(base, base[0], rtol=0, atol=1.0e-8):
        raise ValueError("Expected constant street heading")
    path = mul(base.transpose(0, 2, 1), t.world[:, :3, 3])
    feet, orientations, poles = {}, {}, {}
    schedule = []
    for j, s in enumerate(SIDES):
        foot = "Foot" + s
        local = t.at(foot)
        v = local.copy()
        r = t.R[foot].copy()
        shoe = soles[t.who + s]
        for k, side in events:
            if j != side:
                continue
            if k < 3 or not contact[j, k - 3 : k].all() or contact[j, k : k + 5].any():
                raise ValueError("Not enough time to roll the heel")
            if not THRESHOLD <= d[j, k] < 0.015:
                raise ValueError("Refusing to plant a raised foot")
            deg, profile = choices[k]
            angle = np.deg2rad(deg)
            schedule.append(
                dict(
                    frame=k + 1,
                    trailing=s[-1],
                    profile=profile,
                    roll_deg=round(float(np.rad2deg(angle)), 4),
                    before_mm=round(float(1000 * d[j, k]), 4),
                )
            )
            for step, w in zip(range(-2, 4), PROFILES[profile], strict=True):
                i = k + step
                if i >= t.F:
                    continue
                r[i] = r[i] @ xr(angle * w)
                if i <= k:
                    # Keep the preceding support vertex fixed in street space.
                    pivot = shoe[np.argmin(r[i - 1, 2] @ shoe.T)]
                    v[i, :2] = (v[i - 1] + path[i - 1] + (r[i - 1] - r[i]) @ pivot - path[i])[:2]
                gap = (
                    d[j, i] if i < k else d[j, i] - (d[j, k] - REST) * (1.0, 0.44, 0.13, 0.02)[step]
                )
                if i > k and gap < THRESHOLD:
                    raise ValueError("Delayed take-off")
                v[i, 2] = floor(t)[i] - (r[i, 2] @ shoe.T).min() + gap
            offset = v[k, :2] - local[k, :2]
            for n, decay in enumerate((0.75, 0.43, 0.20, 0.06), 1):
                if k + n < t.F:
                    v[k + n, :2] += decay * offset
        feet[s] = v
        orientations[s] = r
        poles[s] = t.at("Shin" + s) - t.at("Thigh" + s)
    trial = deepcopy(t)
    solve(trial, t.at("Pelvis").copy(), t.R["Pelvis"], feet, orientations, poles, polish=False)
    if not np.allclose(t.at("Pelvis"), trial.at("Pelvis"), atol=1e-8, rtol=0):
        raise Unreachable("Leg correction would lower the torso")
    for s in SIDES:
        hip, knee, foot = [name + s for name in ("Thigh", "Shin", "Foot")]
        change = norms(feet[s] - t.at(foot)) > 1.0e-9
        for a, b in [(hip, knee), (knee, foot)]:
            swing = aim(t.at(b) - t.at(a), trial.at(b) - trial.at(a))
            trial.place(a, np.where(change[:, None, None], swing @ t.R[a], t.R[a]))
        trial.place(foot, orientations[s])
        if norms(trial.at(foot) - feet[s]).max() > 1.0e-6:
            raise ValueError("Lost the heel pivot")
    return trial, [k + 1 for k, j in starts], sorted(schedule, key=lambda z: z["frame"])


def plan(t, soles, src):
    """Fit the toe roll to each shoe and stride. The event windows are disjoint."""
    _, events = landings(gaps(t, soles) < THRESHOLD, src)
    best = {}
    for deg, profile in ((d, p) for d in np.arange(0.8, 4.41, 0.2) for p in range(len(PROFILES))):
        try:
            probe, _, _ = shift(t, soles, src, {k: (deg, profile) for k, _ in events})
        except Unreachable:
            continue
        for k, side in events:
            span = slice(max(0, k - 4), k + 7)
            s = SIDES[side]
            score = 0.0
            for label in ("Shin", "Foot"):
                name = label + s
                r = probe.R[name][span]
                omega = np.rad2deg(
                    Rotation.from_matrix(r[1:] @ r[:-1].transpose(0, 2, 1)).as_rotvec()
                )
                accel = norms(np.diff(omega, axis=0))
                change = 1000 * norms(probe.world_at(name)[span] - t.world_at(name)[span])
                # Penalise a single abrupt bend as well as oscillation. One degree of
                # angular acceleration is about 7 mm at the end of a 40 cm shin.
                ref = t.R[name][span]
                omega0 = np.rad2deg(
                    Rotation.from_matrix(ref[1:] @ ref[:-1].transpose(0, 2, 1)).as_rotvec()
                )
                jerk = norms(np.diff(omega, n=2, axis=0))
                excess = np.maximum(norms(omega).max() - max(5.6, norms(omega0).max()), 0.0)
                w = 2.5 if label == "Shin" else 0.65
                score += float(
                    w
                    * (
                        (accel**2).mean()
                        + 0.22 * accel.max() ** 2
                        + 0.31 * np.mean(jerk**2)
                        + 0.4 * np.mean(norms(np.diff(omega - omega0, axis=0)) ** 2)
                    )
                    + 3.5 * excess**2
                    + (0.07 * change.max()) ** 2
                    + (0.10**2) * np.mean(change**2)
                )
            best[k] = min(best.get(k, (np.inf, 0.0)), (score, (round(float(deg), 1), profile)))
    if len(best) != len(events):
        raise ValueError("No admissible heel lift")
    return shift(t, soles, src, {k: pair[1] for k, pair in best.items()})


def metrics(t, soles):
    c = gaps(t, soles) < THRESHOLD
    speed = []
    accel = []
    slip = []
    for j, s in enumerate(SIDES):
        shin = t.R["Shin" + s]
        delta = np.rad2deg(
            Rotation.from_matrix(shin[1:] @ shin[:-1].transpose(0, 2, 1)).as_rotvec()
        )
        speed.extend(norms(delta))
        accel.extend(norms(np.diff(delta, axis=0)))
        r = t.world[:, :3, :3] @ t.R["Foot" + s]
        v = soles[t.who + s]
        pivot = v[(r[:-1, 2] @ v.T).argmin(axis=1)]
        motion = np.diff(t.world_at("Foot" + s), axis=0) + mul(np.diff(r, axis=0), pivot)
        slip.extend(1.0e3 * norms(motion[c[j, 1:] & c[j, :-1], :2]))
    return dict(
        double=(np.flatnonzero(c.sum(0) == 2) + 1).tolist(),
        flight=int((c.sum(0) == 0).sum()),
        sole_shift_mm=round(float(max(slip)), 5),
        peak_shin_deg=round(float(max(speed)), 4),
        shin_accel_p95=round(float(np.percentile(accel, 95)), 4),
    )


def compare(t, ref, soles, marks, schedule):
    if t.F != COUNT or not np.array_equal(t.world, ref.world):
        raise ValueError("Path or duration changed")
    for n in t.parents:
        if n.startswith(("Foot.", "Thigh.", "Shin.")):
            continue
        if (
            not np.array_equal(t.R[n], ref.R[n])
            or norms(t.world_at(n) - ref.world_at(n)).max() > 1.0e-7
        ):
            raise ValueError(f"Changed {n}")
    a, b = metrics(ref, soles), metrics(t, soles)
    change = {
        part: round(
            float(
                max(
                    1000 * norms(t.world_at(part + s) - ref.world_at(part + s)).max() for s in SIDES
                )
            ),
            3,
        )
        for part in ("Foot", "Shin")
    }
    if (
        set(b["double"]) != set(a["double"]) | {e["frame"] for e in schedule}
        or not set(marks) <= set(b["double"])
        or b["flight"]
        or gaps(t, soles).min() < 0
        or b["sole_shift_mm"] > 0.01
        or b["peak_shin_deg"] > a["peak_shin_deg"] + 0.1
        or b["shin_accel_p95"] > a["shin_accel_p95"] + 0.02
        or max(change.values()) > 15
    ):
        raise ValueError((t.who, a, b, change))
    return dict(
        actor=t.who,
        source=source_digest(ref),
        pose=source_digest(t),
        landings=marks,
        added=schedule,
        before=a,
        after=b,
        max_shift_mm=change,
    )


def translate(t, offset):
    """Apply one rigid blocking correction. Keep both feet and every relative key."""
    if not np.any(offset):
        return t
    local = mul(t.world[:, :3, :3].transpose(0, 2, 1), np.broadcast_to(offset, (t.F, 3)))
    result = deepcopy(t)
    for name in t.parents:
        result.place(name, t.R[name], t.at(name) + local if name == "Pelvis" else None)
        if not np.allclose(result.world_at(name) - t.world_at(name), offset, rtol=0, atol=1.0e-8):
            raise ValueError("Non-rigid change in walking lane")
    return result


def released(work, raw):
    """Recreate the last published layers, including the 30a L arm coat correction.

    Older render folders hold a pre-clearance rehearsal for Lead under layers/bakes.
    Require each armature to match the verified performance, not a folder name.
    """
    from motion_layers import compose

    key = f"{SHOT}-{raw.who}"
    expected = json.loads(Path(__file__).with_name("walk-contacts.json").read_bytes())[
        "final_takes"
    ][key]
    control = load(deepcopy(raw), work / "control")
    hybrid = load(deepcopy(raw), work)
    result = compose(control, hybrid)
    if source_digest(result) != expected["take"] or expected["hits"]:
        raise ValueError(f"Not the approved layered take: {key}")
    return result


def bake(work, examples, out, *, old_lanes=False):
    if out.resolve() in (work.resolve(), (work / "layers").resolve()):
        raise ValueError("Choose a new folder for 30a")
    out.mkdir(parents=True, exist_ok=True)
    for item in ("motion", "textiles"):
        link, src = out / item, (work / "layers" / item).resolve(strict=True)
        if not link.exists():
            link.symlink_to(src, target_is_directory=True)
        if link.resolve() != src:
            raise ValueError(f"Unexpected input {link}")
    release = out / "release"
    release.mkdir(exist_ok=True)
    for item in ("motion", "textiles"):
        src, link = (out / item).resolve(strict=True), release / item
        if not link.exists():
            link.symlink_to(src, target_is_directory=True)
        if link.resolve() != src:
            raise ValueError(f"Unexpected input {link}")
    with np.load(work / "soles.npz", allow_pickle=False) as z:
        soles = dict(z)
    src = cycle(examples)
    results = {}
    for who in PLAYERS:
        raw = source(out, SHOT, who)
        original = source_digest(raw)
        approved = released(work, raw)
        save(approved, release, original)
        ref = load(source(release, SHOT, who), release)
        if source_digest(ref) != source_digest(approved):
            raise ValueError("Layered take did not round-trip")
        t, marks, schedule = plan(ref, soles, src)
        compare(t, ref, soles, marks, schedule)
        # The lead's toe used to intersect the back of Pony's shoe late in
        # the walk. Keep everyone else's blocking, including the loose scarf.
        offset = [-0.100, -0.120, 0.0] if who == "Pony" and not old_lanes else [0.0, 0.0, 0.0]
        save(translate(t, offset), out, original)
        saved = load(source(out, SHOT, who), out)
        data = compare(saved, translate(ref, offset), soles, marks, schedule)
        data["source"] = source_digest(ref)
        data["local_pose_before_spacing"] = source_digest(t)
        data["lane_offset_mm"] = [round(v * 1000) for v in offset]
        data["archive_sha256"] = sha(archive(t, out))
        results[who] = data
        print("GROUP", who, len(data["added"]), data["after"], data["max_shift_mm"], flush=True)
    report = dict(
        shot=SHOT,
        frames=COUNT,
        fps=25,
        actors=results,
        upstream=UPSTREAM,
        examples={k: sha(examples / k) for k in ("walk.bvh", "walk.csv", "mix.csv")},
    )
    (out / "stride-group.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "examples", "out"):
        p.add_argument(name, type=Path)
    p.add_argument(
        "--old-lanes", action="store_true", help="Uncorrected blocking for comparison only"
    )
    bake(**vars(p.parse_args()))

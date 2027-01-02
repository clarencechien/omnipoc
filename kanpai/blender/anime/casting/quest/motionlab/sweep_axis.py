"""Fit the skin, armhole and sleeve cap to the same posed upper arm.

A good cloth-to-skin distance can coexist with the humerus being entirely
outside that skin. Select the current pattern in the stage constructor so
that earlier takes can still be reconstructed for a registered comparison.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from math import isfinite

import numpy as np

REVISION = "carry the upper arm v2"
SIDES = (".R", ".L")
STATIONS = tuple(i / 20 for i in range(4, 15))


@dataclass(frozen=True)
class Sleeve:
    chest: float
    ease: float
    cap: float

    def __post_init__(self):
        if not (0 <= self.chest <= 1 and 0 <= self.cap <= 1 and 0 < self.ease < 0.12):
            raise ValueError("Check chest weight, cap influence and inward ease in metres")


@dataclass(frozen=True)
class Pair:
    right: Sleeve
    left: Sleeve

    def side(self, tag):
        return (self.right, self.left)[SIDES.index(tag)]

    def yoke(self):
        # Original pattern block lists the left weight first.
        return self.left.chest, self.right.chest, 0.59, 0.43

    def allowance(self):
        return self.right.ease, self.left.ease

    def recipe(self):
        return {s: [self.side(s).chest, self.side(s).ease, self.side(s).cap] for s in SIDES}


APPLAUD = Sleeve(0.06, 0.082, 1.0)
REACH = Sleeve(0.062, 0.077, 0.93)
FITS = {k: {"Junior": Pair(APPLAUD, APPLAUD)} for k in ("09", "10", "26", "27", "29a")}
# At the till the last clap crosses the chest. Carry the medial edge
# farther under the right arm before projecting either side of that fold.
FITS["29a"]["Junior"] = Pair(Sleeve(0.06, 0.100, 1.0), APPLAUD)
FITS["26"]["Lead"] = Pair(REACH, Sleeve(0.0, 0.024, 0.0))
FITS["27"]["Lead"] = Pair(REACH, Sleeve(0.105, 0.024, 0.0))
_ACTIVE = ContextVar("upper_arm_fitting", default=None)


@contextmanager
def fitting(shot):
    token = _ACTIVE.set(shot)
    try:
        yield
    finally:
        _ACTIVE.reset(token)


def pattern(actor):
    return FITS.get(actor.shot, {}).get(actor.who) if _ACTIVE.get() == actor.shot else None


def profile(shot):
    return dict(
        revision=REVISION,
        turn_mm=8,
        **({"lining_mm": 3.1} if shot == "10" else {}),
        **({"invite_fold": 4, "lining_mm": 3.1} if shot in ("09", "27") else {}),
        cast={who: part.recipe() for who, part in FITS[shot].items()}
    )


def confirm_actor(shot, who, a):
    part = FITS[shot][who]
    if shot == "10" and who == "Junior" and not getattr(a, "invite_liner", False):
        raise ValueError("Inspect the upper sleeve lining on the last three claps")
    if (
        shot in ("09", "27")
        and who == "Junior"
        and (getattr(a, "invite_fold", None) != 4 or not getattr(a, "invite_liner", False))
    ):
        raise ValueError("Missing elbow and lining check on the invitation")
    if (
        a.shot != shot
        or getattr(a, "turned_root", set()) != set(SIDES)
        or getattr(a, "axis_skin", None) != part.yoke()
        or getattr(a, "axis_inset", None) != part.allowance()
        or getattr(a.take, "axis_cap", None) != {s: part.side(s).cap for s in SIDES}
    ):
        raise ValueError((shot, who, "Upper arm, inset and both caps must use the same fitting"))


def confirm(shot, actors):
    for who in FITS[shot]:
        confirm_actor(shot, who, actors[who])
    return profile(shot)


def require(shot, settings):
    if shot in FITS:
        if not settings or any(row.get("humerus") != profile(shot) for row in settings):
            raise ValueError((shot, "Do not mix earlier shoulder fittings with the new take"))


def offsets(start, end, rings):
    """Perpendicular distance from a skin loop centre to the finite bone, in mm.

    Use the original section centres for comparability with the sleeve rays.
    Flag a missed centre separately from a strongly displaced loop. Its largest
    sampled radius is a conservative bound, not an inside-outside proof.
    """
    from sweep_sections import compass

    v = end - start
    size = np.linalg.norm(v)
    if not isfinite(size) or size < 1e-6 or len(rings) != len(STATIONS):
        raise ValueError("Missing upper arm or section")
    axis = v / size
    samples = []
    for height, section in zip(STATIONS, rings, strict=True):
        centre, _ = compass(section)
        closest = start + np.clip((centre - start) @ axis, 0.0, size) * axis
        radii = np.linalg.norm(section - centre, axis=1)
        distance = np.linalg.norm(centre - closest)
        samples.append(
            (height, *(round(float(x * 1000), 3) for x in (distance, min(radii), max(radii))))
        )
    return samples


def read(actor, arm, tag, graph):
    from joints import point
    from sweep_sections import arm_points, loop

    # Read the constrained rig at this subframe, not the unbaked take.
    rig = actor.rig.evaluated_get(graph)
    bones = rig.pose.bones
    ends = np.array([bones[key + tag].head[:] for key in ("Arm", "Forearm")])
    shoulder, elbow = point(np.asarray(rig.matrix_world), ends)
    matrix = np.asarray(arm.evaluated_get(graph).matrix_world)
    skin = arm_points(arm, graph)
    return offsets(shoulder, elbow, [point(matrix, loop(*skin, h)) for h in STATIONS])


def peak(readings):
    if tuple(r[0] for r in readings) != STATIONS or any(
        len(r) != 4 or not all(map(isfinite, r)) or not (0 < r[2] <= r[3]) or r[1] < 0
        for r in readings
    ):
        raise ValueError("Invalid axis sample")
    worst = max(readings, key=lambda row: row[1])
    return [worst[0], worst[1], sum(d > radius for _, d, _, radius in readings)]


def measure(shot, rays, graph):
    return {
        who + tag: peak(read(rays[who][0], rays[who][1][tag][0], tag, graph))
        for who in FITS[shot]
        for tag in SIDES
    }


def check_frame(shot, row):
    require(shot, [row["config"]])
    expected = {name + side for name in FITS[shot] for side in SIDES}
    measured = row.get("upper_arm", {})
    if set(measured) != expected:
        raise ValueError((shot, "Missing arm measurement", sorted(expected - set(measured))))
    for name, sample in measured.items():
        if (
            len(sample) != 3
            or sample[0] not in STATIONS
            or not 0 <= sample[1] < 22.0
            or sample[2] != 0
        ):
            raise ValueError((shot, row.get("index"), name, "Review displaced upper arm", sample))
    return measured


def summary(shot, rows):
    """Preserve comparison cuts, reject mixed takes and missing observations."""
    if shot not in FITS or not any("humerus" in r.get("config", {}) for r in rows):
        return {}
    from score import LENGTH

    if [r["index"] for r in rows] != list(range(1, LENGTH[shot] + 1)):
        raise ValueError((shot, "Inspect every posed elbow and shoulder"))
    data = [check_frame(shot, row) for row in rows]

    def record(key):
        i = max(range(len(data)), key=lambda i: data[i][key][1])
        station, mm, _ = data[i][key]
        return dict(
            frames=len(data),
            rings=len(data) * len(STATIONS),
            peak_mm=mm,
            tick=i + 1,
            station=station,
        )

    return {key: record(key) for key in sorted(data[0])}

"""Keep the three pairs' attention on their new partners around the table.

The eyes leave the previous focus first. The neck and head follow on their
own timing. Recompute pupil directions inside the moving skull frame.
"""

from pathlib import Path
import sys

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from cheers_blocking import MARKS, PAIRS, world
from izakaya_lens import features
from joints import lowpass, point, smooth, zr, xr

# Closest approach, first glance, length of the last answering glance,
# pupil limits (horizontal and vertical), strength of the shift to the rim.
ATTENTION = {
    "Junior": (56, 29, 19, 0.55, 0.43, 0.93),
    "Lead": (56, 25, 24, 0.46, 0.31, 0.88),
    "Bob": (64, 42, 19, 0.51, 0.36, 0.81),
    "Senior": (64, 38, 24, 0.47, 0.32, 0.86),
    "Pony": (97, 68, 24, 0.54, 0.36, 0.92),
    "Host": (97, 70, 20, 0.57, 0.43, 0.74),
}


def targets(t):
    marks = features(t)
    change = world(t.who) @ np.linalg.inv(t.world[0])
    return {key: point(change, marks[key]) for key in ("top", "eye")}


def direction(t, eye, focus):
    # face.py rotates an iris .365 radians per horizontal unit. Bob has a
    # slightly lower neutral gaze, Pony a slightly shorter vertical range.
    basis = world(t.who)[:3, :3] @ t.R["Skull"]
    x, y, z = np.einsum("fij,fi->fj", basis, focus - eye).T
    h = np.arctan2(x, -y)
    v = np.arctan2(z, np.hypot(x, y))
    bias = 0.026 if t.who == "Bob" else 0.006
    return np.stack((h / 0.365, (v + bias) / (0.274 if t.who == "Pony" else 0.285)), 1)


def attend(t, own, partner, *, dry=False):
    peak, first, last, width, height, strength = ATTENTION[t.who]
    f = np.arange(1, t.F + 1, dtype=float)
    c = t.controls
    initial = np.stack((c["look_x"], c["look_up"]), 1)
    # Look near the other rim. The two glasses can be at different heights,
    # so an absolute world target shared by all six is not sufficient.
    rim = 0.73 * partner["top"] + 0.27 * own["top"]
    target = direction(t, own["eye"], lowpass(rim, 3))
    return_to = direction(t, own["eye"], lowpass(partner["eye"], 6))
    limits = np.array([width, height])
    # Limit the excursion separately to keep the near pupil visible behind
    # the spectacles. Keep a trace of the underlying recorded eye movement.
    near = np.clip(target, -limits, limits)
    back = np.clip(return_to, -limits, limits)
    pause = {"Bob": -1.2, "Senior": 1.1, "Pony": 0.6, "Host": -2.1}.get(t.who, 0.0)
    shift = smooth((f - peak + 12 - pause) / 4.3) * smooth((peak + 6 + pause - f) / 4.7)
    share = smooth((f - first) / 6.5) * smooth((peak + last - f) / 7.3)
    # Watch the changing expression first, find the glass a few frames
    # before meeting, then follow the smile on the return.
    mixture = (0.65 + 0.35 * shift * strength)[:, None]
    focus = back + (near - back) * (shift * strength)[:, None]
    result = initial + (focus - initial) * mixture * share[:, None]
    result = np.where(share[:, None] > 0, lowpass(result, 1), initial)
    if not np.isfinite(result).all() or np.max(abs(result)) > 1:
        raise ValueError("Invalid gaze for " + t.who)
    if not dry:
        c["look_x"], c["look_up"] = result.T.copy()

    # This is an angular control error, not a pixel score. Use the actual
    # rim marks without the smoothing applied to the eye animation.
    indices = slice(peak - 7, peak + 1)
    angles = np.array([0.365, 0.274 if t.who == "Pony" else 0.285])
    aim = direction(t, own["eye"], rim)

    def error(curve):
        delta = np.rad2deg((curve - aim) * angles)
        return round(float(np.linalg.norm(delta[indices], axis=1).mean()), 4)

    measured = dict(
        cue=peak,
        range=[peak - 6, peak + 1],
        before_deg=error(initial),
        after_deg=error(result),
        max_step_deg=round(
            float(np.linalg.norm(np.rad2deg(np.diff(result, axis=0) * angles), axis=1).max()),
            4,
        ),
    )

    if not dry:
        t.table_gaze = measured
    return measured


# Start toward partner, tilt on approach, take a beat to acknowledge them.
# Yaw and pitch in degrees around moving head axes; bias head after eye.
NODS = {
    "Junior": (21.6, -1.7, 8.8, 1.75, 3.4, 0.35),
    "Lead": (-18.2, 0.6, -14.9, 2.68, 3.7, 0.36),
    "Bob": (16.8, -2.9, -3.1, 5.65, 2.1, 0.29),
    "Senior": (-16.4, 0.72, 3.8, 5.24, 2.65, 0.32),
    "Pony": (24.3, -1.3, 10.4, 3.62, 2.5, 0.33),
    "Host": (-3.7, 2.23, 7.75, 7.95, 3.1, 0.38),
}


def nod(t):
    head, lift, aim, tip, lag, share = NODS[t.who]
    peak, open_at, release, *_ = ATTENTION[t.who]
    f = np.arange(1, t.F + 1, dtype=float)

    def cycle(frame):
        invite = smooth((frame - open_at + 1.6) / 10.8) * smooth(
            (peak + release + 8 - frame) / 16
        )
        meet = smooth((frame - peak + 14) / 10.0) * smooth((peak + 10 - frame) / 10.8)
        return np.stack(
            ((head + meet * (aim - head)) * invite, (lift + meet * (tip - lift)) * invite), 1
        )

    moving = cycle(f - lag)
    start = {k: t.R[k].copy() for k in ("Neck", "Skull")}
    for k, amount in (("Neck", share), ("Skull", 1.0)):
        curves = cycle(f - lag - 1.6) if k == "Neck" else moving
        yaw, pitch = np.deg2rad(curves.T * amount)
        t.place(k, zr(yaw) @ start[k] @ xr(pitch))
    t.check()
    return moving


def company(work, take):
    players = {name: take(Path(work), name) for name in MARKS}
    links = [(n, m) for a, b in PAIRS for n, m in ((a, b), (b, a))]
    base = {n: targets(t) for n, t in players.items()}
    # Record the unchanged target and the eye-only take before turning.
    baseline = {n: attend(players[n], base[n], base[m], dry=True) for n, m in links}
    nods = {n: nod(t) for n, t in players.items()}
    after = {n: targets(t) for n, t in players.items()}
    for name, partner in links:
        t = players[name]
        proof = attend(t, after[name], after[partner])
        r = t.R["Skull"]
        turn = r[1:] @ np.swapaxes(r[:-1], 1, 2)
        steps = np.arccos(np.clip((np.trace(turn, axis1=1, axis2=2) - 1) * 0.5, -1, 1))
        proof.update(
            head_only_deg=proof["before_deg"],
            before_deg=baseline[name]["before_deg"],
            pupils_only_deg=baseline[name]["after_deg"],
            peak_added_yaw_pitch_deg=np.max(np.abs(nods[name]), axis=0).round(3).tolist(),
            max_head_step_deg=round(float(np.rad2deg(steps).max()), 4),
        )
    return players


def inspect(work):
    """Measure the baked lids, pupils, lip seams and spectacle geometry in Blender."""
    from actor import Actor
    from cheers_faces import CloseHead
    from cheers_motion import take
    from inspect_character import validate
    from inspect_reaction import measure
    from studio import clear

    result = {}
    for name, t in company(work, take).items():
        scene = clear()
        scene.frame_end = t.F
        actor = Actor(name, detail=1, shot="28d").setup(parts=("face",), head_type=CloseHead)
        row = measure(scene, actor, t, 1, t.F, world=False, full_check=True)
        result[name] = dict(attention=t.table_gaze, surface=row)
        print("TABLE EYES", name, result[name], flush=True)
    for name, item in result.items():
        validate(name, item["surface"])
    return result


if __name__ == "__main__":
    import json

    work, out = sys.argv[sys.argv.index("--") + 1 :]
    proof = inspect(Path(work))
    Path(out).write_text(json.dumps(proof, indent=2, allow_nan=False) + "\n")

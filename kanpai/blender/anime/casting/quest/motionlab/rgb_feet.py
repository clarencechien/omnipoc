"""What does GEM-X's static-joint score tell us about a walk?

Score those logits against two *different* references, a slow moving joint
and the actual animated shoe near the floor. As a separate diagnostic, try
to recover horizontal travel from predicted feet without a camera track.
"""

import numpy as np
from scipy.special import softmax

NAMES = ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase", "LeftHand", "RightHand")
IDS = (69, 70, 74, 75, 14, 42)
GAP_MM = 3.0
SPEED_MPS = 0.15


def counts(guess, truth):
    if guess.shape != truth.shape:
        raise ValueError("Incompatible labels")
    hit = int((guess & truth).sum())
    return {
        "total": int(guess.size),
        "positive": int(truth.sum()),
        "proposed": int(guess.sum()),
        "correct_positive": hit,
        "false_positive": int((guess & ~truth).sum()),
        "missed": int((~guess & truth).sum()),
        "precision": round(hit / int(guess.sum()), 5) if guess.any() else None,
        "recall": round(hit / int(truth.sum()), 5) if truth.any() else None,
    }


def ground_track(feet, logits):
    """Estimate 2D stage travel. No recorded translation or contact labels.

    A stationary ankle or toe should move backwards relative to the pelvis
    by the actor's forward displacement. Use positive logits as given by
    the model. Interpolate velocity through gaps rather than resetting it.
    """
    if feet.shape != (len(logits), 4, 3) or logits.shape != (len(feet), 4):
        raise ValueError("Need four foot joints")
    if not np.isfinite(feet).all() or not np.isfinite(logits).all():
        raise ValueError("Nonfinite foot inputs")
    votes = logits[:-1]
    valid = (votes > 0).any(axis=1)
    if not valid.any():
        raise ValueError("No usable support intervals")
    w = softmax(np.where(votes > 0, votes, -1e6), axis=1)
    delta = -np.sum(w[:, :, None] * np.diff(feet[:, :, :2], axis=0), axis=1)
    for axis in range(2):
        delta[~valid, axis] = np.interp(
            np.flatnonzero(~valid), np.flatnonzero(valid), delta[valid, axis]
        )
    return np.vstack([np.zeros(2), np.cumsum(delta, axis=0)]), valid


def foot_cues(work, t, estimate, rotations, logits, ids):
    from plant import gaps
    from joints import length, mul

    if tuple(ids[j] for j in IDS) != NAMES or logits.shape != (len(estimate), 6):
        raise ValueError("Not the native77 static-joint layout")
    n = len(estimate)
    # Both witness cameras follow an unchanged heading. The two ankle
    # rotations plus the character's own foot bones provide toe proxies.
    world = t.world[0, :3, :3]
    if not np.allclose(t.world[:n, :3, :3], world):
        raise ValueError("Heading changed")
    estimated = []
    keys = ["Foot.L", "Foot.R"]
    for i, key in enumerate(keys):
        ankle = estimate[:, 10 + i]
        toe = ankle + mul(rotations[key], t.bone(key))
        estimated.extend([ankle @ world.T, toe @ world.T])
    path, valid = ground_track(np.stack(estimated, axis=1), logits[:, :4])
    predicted = logits[:-1, :4] > 0
    cue = predicted.reshape(-1, 2, 2).any(axis=2)

    # Reference data only enter the scoring below.
    points = np.stack([t.world_at(k, j)[:n] for k in keys for j in (0, 1)], 1)
    slow = length(np.diff(points, axis=0)) * 25 < SPEED_MPS
    with np.load(work / "soles.npz", allow_pickle=False) as shoes:
        clearance = gaps(t, shoes).T[:n] * 1000
    support = clearance[:-1] <= GAP_MM
    pelvis = t.world_at("Pelvis")[:n, :2]
    ref = pelvis - pelvis[0]
    error = length(path - ref)
    return dict(
        intervals=n - 1,
        static_mps=SPEED_MPS,
        support_mm=GAP_MM,
        slow_ankles=counts(predicted[:, ::2], slow[:, ::2]),
        slow_ankles_and_toe_proxies=counts(predicted, slow),
        near_ground=counts(cue, support),
        contact_test_mm={
            str(level): counts(cue, clearance[:-1] <= level) for level in (1, 3, 5, 10)
        },
        ambiguous_intervals=(np.flatnonzero(~valid) + 1).tolist(),
        timeline={
            name: [[int(v) for v in pair] for pair in a]
            for name, a in [("observed", support), ("estimated", cue)]
        },
        displacement_xy_m=dict(
            reference=ref[-1].round(4).tolist(),
            estimated=path[-1].round(4).tolist(),
            mean_error=round(float(error[1:].mean()), 4),
            endpoint_error=round(float(error[-1]), 4),
            peak_error=round(float(error.max()), 4),
            peak_frame=int(np.argmax(error)) + 1,
        ),
    )

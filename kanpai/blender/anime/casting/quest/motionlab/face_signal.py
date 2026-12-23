"""Test what a single camera can recover from our own stylized performances.

Google GLR supplies sparse image measurements, not facial controls. The
mapping, camera-plane ratios and calibration below are specific to this test.
"""

import hashlib
from pathlib import Path

import numpy as np

CHECKS = {
    "gnm_head.npz": "89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44",
    "gnm_openxr_head.npz": "92b12b276fa9612c529ff58ff68847691ba31ec3551f498f8f7e32a5dc544229",
    "model.tflite": "3bc19356b095dd4973e9781c771eb0838787f7dc5c3e1544b56c7670d01cb174",
    "metadata.json": "6e3426d4e9d84eeef0fc6fd29b00ed01ce7ea57d7da85e729a00c16bf41102b2",
    "head_sparse_68.txt": "d8b6066a87ca37c48bcf4d0834542db841709b65cb983e873fa1e441a22219d0",
}
THRESHOLD = 0.70
KEYS = ("blink", "jaw")


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def anchors(vertices, samples):
    # The official 68 anchors are barycentric combinations of three vertices.
    # The published text rounds to 3 decimals. Restore affine weights.
    weights = samples[:, :, 1:]
    weights = weights / weights.sum(1, keepdims=True)
    return (vertices[samples[:, :, 0].astype(int)] * weights).sum(1)


def correspondence(poses, indices, samples):
    """Local, nonnegative interpolation. Separate the two lips before matching."""
    from scipy.optimize import nnls
    from scipy.spatial import cKDTree

    points = np.hstack(poses) * 1000
    landmarks = points[indices]
    target = anchors(points, samples)
    dist, ids = cKDTree(landmarks).query(target, k=12)
    result = np.zeros((len(target), len(indices)))
    for k, (d, at, ref) in enumerate(zip(dist, ids, target)):
        # Penalize distant landmarks and enforce a unit sum independently
        # of world origin. Do not fit anything to a particular movie frame.
        design = np.vstack(
            [(landmarks[at] - ref).T, np.diag(d * 0.08), np.full((1, len(at)), 50.0)]
        )
        rhs = np.zeros(design.shape[0])
        rhs[-1] = 50.0
        weights = nnls(design, rhs)[0]
        result[k, at] = weights / weights.sum()
    if not np.allclose(result.sum(1), 1.0) or result.min() < 0:
        raise ValueError("Invalid landmark interpolation")
    return result


def ratios(points):
    """Signed lid and inner-lip apertures perpendicular to their own corners.

    Input uses image coordinates with +Y down. Rotation in the image plane
    cancels. Yaw, large glasses and perspective can still bias a result.
    """

    def gap(i, j, top, bottom):
        span = points[:, j] - points[:, i]
        width2 = np.sum(span * span, axis=1)
        if np.any(width2 < 1e-10):
            raise ValueError("Degenerate feature width")
        vertical = np.stack([-span[:, 1], span[:, 0]], axis=1)
        opening = (points[:, bottom] - points[:, top]).mean(1)
        return (vertical * opening).sum(1) / width2

    return np.column_stack(
        [
            gap(36, 39, [37, 38], [41, 40]),
            gap(42, 45, [43, 44], [47, 46]),
            gap(60, 64, [61, 62, 63], [67, 66, 65]),
        ]
    )


def head_map(folder, indices):
    from gnm.shape import gnm_numpy

    sparse = np.loadtxt(folder / "head_sparse_68.txt").reshape(68, 3, 2)

    def shape(name):
        return gnm_numpy.GNM.from_custom_file(str(folder / "model" / name))

    head = shape("gnm_head.npz")
    model = shape("gnm_openxr_head.npz")
    neutral = head()
    np.testing.assert_allclose(neutral, model(), rtol=0, atol=1e-7)
    if (head.expression_dim, model.expression_dim) != (383, 68):
        raise ValueError("Expected the licensed v4.0 head models")

    def pose(**values):
        controls = np.zeros(model.expression_dim)
        for name, value in values.items():
            controls[model.expression_names.index(name)] = value
        return model(expression=controls)

    jaw = pose(jaw_drop=0.8)
    eyes = pose(eyes_closed_l=1, eyes_closed_r=1)
    smile = pose(
        cheek_raiser_l=0.6, cheek_raiser_r=0.6, lip_corner_puller_l=1, lip_corner_puller_r=1
    )
    weights = correspondence([neutral, jaw, eyes, smile], indices, sparse)
    report = {}
    for label, v in [
        ("unseen_wink", pose(eyes_closed_l=0.95, cheek_raiser_r=0.65)),
        (
            "unseen_lips",
            pose(
                jaw_drop=0.54, lips_toward=0.35, lip_corner_puller_l=0.54, lip_corner_puller_r=0.85
            ),
        ),
    ]:
        # Internal 3D interpolation check only. This does not score the
        # image detector, the actor's identity or a transfer to a human face.
        error = (weights @ v[indices] - anchors(v, sparse))[36:68]
        mm = np.linalg.norm(error, axis=1) * 1000
        report[label] = dict(
            mean_mm=round(float(mm.mean()), 4), maximum_mm=round(float(mm.max()), 4)
        )

    def frontal(v):
        return ratios((weights @ v[indices])[None, :, :2] * [1, -1])[0]

    # A simple scale-only baseline, using a zero gap for a closed lid.
    report["neutral_eye_ratio"] = float(frontal(neutral)[:2].mean())
    if not (
        frontal(jaw)[2] > frontal(neutral)[2] + 0.25
        and np.all(frontal(eyes)[:2] < frontal(neutral)[:2] - 0.2)
    ):
        raise ValueError("Recheck upper and lower lid/lip correspondence")
    return weights, report


def fit(ratios_on_original, controls):
    """Only shot 03's original 102 frames set the scale."""
    lids = ratios_on_original[:, :2].mean(1)
    blinks = controls[:, 0]
    anchors_open = lids[blinks <= 0.25]
    anchors_closed = lids[blinks >= THRESHOLD]
    if not len(anchors_open) or not len(anchors_closed):
        raise ValueError("Need open and closed reference frames")
    x, y = map(float, (np.median(anchors_open), np.median(anchors_closed)))
    if x - y <= 1e-6:
        raise ValueError("Cannot distinguish open and closed references")
    jaw = np.polyfit(ratios_on_original[:, 2], controls[:, 1], 1)
    return dict(
        open=x,
        closed=y,
        open_frames=len(anchors_open),
        closed_frames=len(anchors_closed),
        jaw=jaw.tolist(),
    )


def read_controls(tracks, cal, neutral):
    """No actor curves are accepted by this function. Filter one take at a time."""
    from scipy.ndimage import median_filter

    eyes = tracks[:, :2].mean(1)
    raw = np.clip(1.0 - eyes / neutral, 0, 1)
    calibrated = np.clip((cal["open"] - eyes) / (cal["open"] - cal["closed"]), 0, 1)
    eyelid = median_filter(calibrated, size=3, mode="nearest")
    jaw = np.clip(np.polyval(cal["jaw"], tracks[:, 2]), 0, 1)
    return raw, np.column_stack([eyelid, jaw])


def windows(active, first):
    change = np.diff(np.r_[0, np.asarray(active, dtype=int), 0])
    return [
        [int(a) + first, int(b) + first - 1]
        for a, b in zip(np.where(change == 1)[0], np.where(change == -1)[0])
    ]


def score(first, reference, raw, observed, tracks):
    if not all(np.isfinite(a).all() for a in (reference, raw, observed, tracks)):
        raise ValueError("Nonfinite prediction")
    shut = reference[:, 0] >= THRESHOLD
    hit = observed[:, 0] >= THRESHOLD

    def frames(mask):
        return (np.flatnonzero(mask) + first).tolist()

    return dict(
        first=first,
        frames=len(reference),
        target=windows(shut, first),
        predicted=windows(hit, first),
        uncalibrated_hits=int(np.count_nonzero((raw >= THRESHOLD) & shut)),
        hits=int(np.count_nonzero(shut & hit)),
        missed=frames(shut & ~hit),
        extra=frames(hit & ~shut),
        blink_mae=round(float(np.abs(reference[:, 0] - observed[:, 0]).mean()), 5),
        jaw_mae=round(float(np.abs(reference[:, 1] - observed[:, 1]).mean()), 5),
        jaw_lip_correlation=round(float(np.corrcoef(reference[:, 1], tracks[:, 2])[0, 1]), 5),
    )

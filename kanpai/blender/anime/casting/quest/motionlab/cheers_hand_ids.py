"""Match subdivided 28d skin by its undeformed material coordinates.

The exported layers use the order in the actor's pressure bake. OpenSubdiv
can enumerate the same vertices in another order in an assembled scene.
Never match by the moving 3D positions that the distance test will measure.
"""

import numpy as np
from scipy.spatial import cKDTree

TOL = 1.0e-6


def correspondence(baked, live):
    """Return one fixed capture index per live point, rejecting ambiguous keys."""
    a, b = np.asarray(baked), np.asarray(live)
    if (
        a.shape != b.shape
        or a.ndim != 2
        or a.shape[1] != 3
        or len(a) < 2
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
    ):
        raise ValueError("Mismatched material keys")
    distances, index = cKDTree(a).query(b, k=2, p=np.inf)
    order = index[:, 0]
    if (
        np.max(distances[:, 0]) > TOL
        or np.min(distances[:, 1]) < 5.0 * TOL
        or not np.array_equal(np.sort(order), np.arange(len(a)))
    ):
        raise ValueError("Missing, repeated or ambiguous material key")
    return order


def error(expected, current):
    if np.shape(expected) != np.shape(current):
        raise ValueError("Arm vertex count changed")
    peak = float(np.abs(expected - current).max())
    if not 0 <= peak <= TOL:
        raise ValueError("Arm material changed after the first frame")
    return peak


def check_receipt(data, sha):
    if (
        data["material_script"] != sha
        or data["material_frames"] != data["frames"]
        or data["frames"] != 146
        or not 0 <= data["reindexed"] <= data["vertices"]
        or not 0 <= data["max_material_error"] <= TOL
        or not 0 <= data["max_delta_mm"] <= 0.01
    ):
        raise ValueError("Missing or invalid material verification")

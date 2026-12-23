"""Ease the six toast sleeves in pose, for skinned previews without drape.costume."""

import numpy as np

from blocks import Block, interpolate
from deform import assign, cache, skin
from joints import length, smooth, unit
from tailoring import cap_delta

KNIT_EASE = "Ease | Bunched knit"


def displacement(actor, take, panel):
    """Minimise bending along the sleeve grain while retaining both sewn ends."""
    p = panel
    side = p.name[-2:]
    sh, el, wr = (take.at(k + side) for k in ("Arm", "Forearm", "Wrist"))
    posed = skin(take, p.grid, p.groups)
    rows = p.rows / (len(p.q) - 1)
    cols = p.cols / p.q.shape[1]
    # A fold at the yoke can double back as the arm swings up. Fair it
    # against the moving armhole itself, rather than a fixed world plane.
    cap = smooth((0.41 - rows) / 0.17)
    # The elbow is low in a blouse, about halfway along the jackets and
    # right at the cuff of the short indigo wrap. Keep the turned hems.
    elbow = np.interp(actor.block.elbow[2], actor.art(p.grid)[..., 2].mean(1), rows)
    hinge = smooth((0.21 - np.abs(rows - elbow)) / 0.115)
    hinge *= smooth(((0.77 if actor.host else 0.95) - rows) / 0.13)
    # Keep the ridges of the bunched cardigan sleeve and lantern gathers.
    resist = 12 * cap + (2.1 if actor.suit else 0.36) * hinge
    resist[[0, -1]] = 0
    eye = np.eye(len(rows))
    # Scale the second derivative to the spacing of the original 25
    # cloth intervals, independent of the number of mesh rows.
    curvature = np.diff(eye, n=2, axis=0) * ((len(rows) - 1) / 25) ** 2
    fair = np.linalg.inv(eye + resist[:, None] * (curvature.T @ curvature))
    eased = (fair @ posed.reshape(take.F, len(rows), -1)).reshape(posed.shape)
    if actor.suit:
        eased += 0.74 * cap_delta(eased, sh, el, rows, cols)
    # Use the actual flexion angle so a resting elbow retains its cut.
    flex = smooth((1 - (unit(el - sh) * unit(wr - el)).sum(-1)) / 0.85)
    span = length(el - sh)
    delta = eased - posed
    bound = span[:, None] * (0.22 * cap + 0.055 * hinge * flex[:, None])
    delta *= np.minimum(1.0, bound[..., None] / np.maximum(length(delta), 1e-9))[..., None]
    delta[:, (0, -1)] = 0
    delta[:, :, -1] = delta[:, :, 0]
    return delta.reshape(take.F, -1, 3).astype("f")


def follow_dart(actor, panel, source, indices, coords):
    """Give the topstitch exactly the same offsets as its parent column."""
    n, m = panel.q.shape[:2]
    prefix = "Sleeve seam" + panel.name[-2:]
    for seam in actor.rig.children:
        if not seam.name.startswith(prefix):
            continue
        xyz = np.empty(3 * len(seam.data.vertices), dtype="f")
        seam.data.vertices.foreach_get("co", xyz)
        tube = xyz.reshape(n, -1, 3)
        error = length(panel.q - tube.mean(axis=1)[:, None]).max(axis=0)
        col = error.argmin()
        if error[col] > 1.0e-6:
            raise ValueError(f"Detached {seam.name} on {actor.who}")
        rows = np.repeat(np.arange(n) * m + col, tube.shape[1])
        assign(seam, source, indices[rows], coords[rows])


def ease_knit(panel):
    """Relax tiny ridges where the cardigan folds over an already bent elbow."""
    ob = panel.ob
    rows, columns = panel.q.shape[:2]
    # Purl shading still carries the stitch detail. Ramp into the bunched
    # fabric below the shoulder, then release it before the turned cuff.
    group = ob.vertex_groups.new(name=KNIT_EASE)
    for i in range(23, rows - 1):
        weight = min(1.0, (i - 22) / 14, (rows - 1 - i) / 7)
        group.add(list(range(i * columns, (i + 1) * columns)), weight, "REPLACE")
    edge = next(i for i, mod in enumerate(ob.modifiers) if mod.type == "SOLIDIFY")
    mod = ob.modifiers.new(KNIT_EASE, "SMOOTH")
    mod.factor = 0.83
    mod.iterations = 10
    mod.vertex_group = group.name
    ob.modifiers.move(len(ob.modifiers) - 1, edge)


def fit(actor, take=None):
    """Call once after setup, before bake. A static fitting needs no cache."""
    if take is None:
        return actor
    if take.who != actor.who or hasattr(actor, "sleeve_cache") or hasattr(actor, "fabric"):
        raise ValueError("Use one matching take on newly fitted clothing")
    pieces = []
    for seam in actor.seams:
        p = Block(actor, *seam)
        if not p.sleeve:
            continue
        # Interpolating only 25 rows introduces a visible crease between
        # adjacent cloth notches. Retain every row along the grain while
        # keeping the economical wraparound sampling of the original cut.
        n, m = p.q.shape[:2]
        p.rows = np.arange(n)
        p.grid = p.q[:, p.cols]
        p.groups = {k: w.reshape(n, m)[:, p.cols] for k, w in seam[3].items()}
        p.interpolator = interpolate(p.rows, p.seq, n, m, p.loop)
        pieces.append(p)
    if len(pieces) != 2:
        raise ValueError("Expected two sewn sleeves")
    corrections = np.concatenate([displacement(actor, take, p) for p in pieces], axis=1)
    source = cache(actor.who + " | Sleeve ease", corrections)
    offset = 0
    for p in pieces:
        ix, uv = p.interpolator
        ix = ix + offset
        assign(p.ob, source, ix, uv)
        if actor.who == "Pony" and p.name.startswith("Bunched sleeve."):
            ease_knit(p)
        follow_dart(actor, p, source, ix, uv)
        offset += p.grid.shape[0] * p.grid.shape[1]
    actor.sleeve_cache = source
    return actor

"""Carry the two waist flaps on the moving foreparts.

Using the closest control point separately for each of 612 points can
snap half the trim to a different piece of cloth when the actor sits.
Sample the coat in its own pattern coordinates, then rebuild the rolled
lip and its seam along the two long edges of the flap.
"""

import numpy as np

REVISION = "waist pockets v1"


CAST = {"04": ("Lead",), "15": ("Lead", "Senior")}


def verify(shot, actors):
    for who in CAST[shot]:
        if getattr(actors[who], "waist_pockets", None) != REVISION:
            raise ValueError("Pocket motion does not match the pattern")
    return REVISION


def require_settings(shot, settings):
    if shot in CAST and (not settings or any(r.get("pockets") != REVISION for r in settings)):
        raise ValueError("Missing the moving pocket flaps")


def active(t):
    return t.who in CAST.get(t.shot, ())


def pattern(grid, small):
    """Locate one flap on an open coat before posing it. Return (row,col)."""
    v = -grid[:, :, 2].mean(axis=1)
    if not np.all(np.diff(v) > 0):
        raise ValueError("Use the standing paper pattern")
    # Project the top edge first and the turned corners last. The cut
    # has a slight slope; do not flatten the lower two corners.
    r = np.interp(-small[..., 2], v, np.arange(len(v)))
    lo = np.minimum(r.astype(int), len(v) - 2)
    t = (r - lo)[..., None, None]
    row = (1.0 - t) * grid[lo] + t * grid[lo + 1]
    delta = np.diff(row, axis=2)
    rel = small[:, :, None] - row[:, :, :-1]
    w = np.clip(
        np.sum(rel * delta, axis=-1) / np.maximum(1.0e-16, np.sum(delta**2, axis=-1)), 0.0, 1.0
    )
    nearest = np.argmin(np.sum((rel - w[..., None] * delta) ** 2, axis=-1), axis=-1)
    c = nearest + np.take_along_axis(w, nearest[..., None], axis=-1)[..., 0]
    # Least-squares in the warp direction, regularise the arc length in
    # the weft direction to preserve the facing's straight grain.
    for axis, width in [(0, 39.0), (1, 62.0)]:
        eye = np.eye(c.shape[axis])
        diff = np.diff(eye, n=2, axis=0)
        relax = np.linalg.inv(eye + width * diff.T @ diff)
        c = relax @ c if not axis else c @ relax.T
    if np.min(np.diff(c, axis=1)) <= 0 or np.min(np.diff(r, axis=0)) <= 0:
        raise ValueError("The pocket fold inverted")
    return r, c


def sample(fabric, r, c):
    row = r.astype(int)
    col = c.astype(int)
    u = (c - col)[None, ..., None]
    v = (r - row)[None, ..., None]
    a = fabric[:, row, col] * (1.0 - u) + fabric[:, row, col + 1] * u
    b = fabric[:, row + 1, col] * (1.0 - u) + fabric[:, row + 1, col + 1] * u
    return a * (1.0 - v) + b * v


def support(a, p, outer, small):
    from deform import skin
    from joints import unit

    r, c = pattern(p.q, small)
    low = np.floor([r.min(), c.min()]).astype(int) - 3
    high = np.ceil([r.max(), c.max()]).astype(int) + 3
    if np.any(low < 0) or np.any(high >= p.q.shape[:2]):
        raise ValueError("Keep the trim on the coat")
    region = np.s_[low[0] : high[0] + 1, low[1] : high[1] + 1]
    ids = p.surface_index[region]
    ix, uv = p.interpolator
    u, v = np.moveaxis(uv[ids], -1, 0)
    weights = np.stack([(1.0 - u) * (1.0 - v), u * (1.0 - v), (1.0 - u) * v, u * v], axis=-1)
    anchor = p.assign.ravel()[ix[ids]]
    rest = p.q[region]
    cloth = skin(a.take, rest, a.torso(a.art(rest))) + np.einsum(
        "ijk,fijkp->fijp", weights, outer[:, anchor]
    )
    # Match one Catmull-Clark pass on the interior of the coat. Keep
    # the material frame continuous where two coarse panels meet.
    for axis in (1, 2):
        cloth = 0.68 * cloth + 0.16 * (np.roll(cloth, 1, axis) + np.roll(cloth, -1, axis))
    r -= low[0]
    c -= low[1]
    sign = 1 if p.name.endswith(".L") else -1
    down = sample(np.gradient(cloth, axis=1), r, c)
    across = sample(np.gradient(cloth, axis=2), r, c)
    normal = sign * unit(np.cross(down, across))
    anchor = sample(cloth, r, c)
    t = np.linspace(0, 1, len(small))[None, :, None, None]
    gap = (3.87 + 1.27 * t - 0.38 * np.sin(np.pi * t)) * a.scale
    return anchor + normal * gap, normal


def vertices(ob):
    xyz = np.empty(3 * len(ob.data.vertices), dtype=np.float32)
    ob.data.vertices.foreach_get("co", xyz)
    return xyz.reshape(-1, 3).astype(float)


def follow_grain(a, p, outer, inner):
    """Blend last rows to the transported material grid when tightly folded."""
    from joints import smooth

    r = p.rows[:, None] / (p.q.shape[0] - 1)
    c = p.cols[None, :] / (p.q.shape[1] - 1)
    if a.shot == "04" and p.name.endswith(".R"):
        # Keep the free front corner clear of the raised thigh while
        # easing the jacket down onto the lap.
        pressure = 0.0075 * smooth((r - 0.74) / 0.23) * smooth((0.19 - c) / 0.115)
        for layer in (outer, inner):
            layer[:, p.assign, 2] += pressure
    from deform import skin
    from drape import normals

    posed = skin(a.take, p.grid, p.groups) + outer[:, p.assign]
    if a.senior:
        # Avoid a narrow buckle across the physician's middle. Ease
        # compression along the grain without touching the sleeve cap.
        mid = smooth((r - 0.397) / 0.129) * smooth((0.793 - r) / 0.136) * smooth((0.7 - c) / 0.182)
        eased = posed.copy()
        for _ in range(5):
            eased[:, 1:-1] += 0.209 * (eased[:, :-2] + eased[:, 2:] - 2.0 * eased[:, 1:-1])
            eased[:, :, 1:-1] += 0.126 * (
                eased[:, :, :-2] + eased[:, :, 2:] - 2.0 * eased[:, :, 1:-1]
            )
        roll = smooth((0.129 - abs(r - 0.25)) / 0.079) * smooth((0.155 - abs(c - 0.145)) / 0.093)
        shift = np.maximum(mid, roll)[..., None] * (eased - posed)
        for layer in (outer, inner):
            layer[:, p.assign] += shift
        posed += shift
    # Leave a little turning allowance around the upper front notch,
    # inside the fold at the waist, and at the end of the facing.
    shape = normals(p, posed)
    notch = smooth((0.36 - abs(c - 0.36)) / 0.21) * smooth((0.25 - abs(r - 0.16)) / 0.19)
    waist = (
        smooth((r - 0.403) / 0.097) * smooth((0.802 - r) / 0.145) * smooth((0.73 - c) / 0.21)
        if a.senior
        else 0.0
    )
    corner = smooth((r - 0.83) / 0.089) * smooth((0.23 - c) / 0.121)
    inner[:, p.assign] -= (0.0032 * notch + 0.0022 * waist + 0.0021 * corner)[..., None] * shape
    if a.senior:
        target = outer[:, p.assign] - 0.0069 * shape
        live = inner[:, p.assign]
        inner[:, p.assign] += (target - live) * waist[..., None]
    ix, uv = p.interpolator
    u, v = uv.T
    w = np.stack([(1.0 - u) * (1.0 - v), u * (1.0 - v), (1.0 - u) * v, u * v], axis=1)
    patch = np.einsum("nj,njc->nc", w, p.grid.reshape(-1, 3)[ix]).reshape(p.q.shape)
    r, c = np.indices(p.q.shape[:2]) / (np.array(p.q.shape[:2])[:, None, None] - 1)
    change = smooth((r - 0.782) / 0.126) * smooth((0.79 - c) / 0.14)
    if a.senior:
        mid = smooth((r - 0.431) / 0.085) * smooth((0.75 - r) / 0.089) * smooth((0.72 - c) / 0.156)
        roll = smooth((0.123 - abs(r - 0.25)) / 0.069) * smooth((0.152 - abs(c - 0.145)) / 0.074)
        change = np.maximum(np.maximum(change, mid), roll)
    rest = p.q + change[..., None] * (patch - p.q)
    p.ob.data.vertices.foreach_set("co", rest.astype("f").ravel())
    p.ob.data.update()


def lay(a, panels, outer, inner):
    if not active(a.take):
        return
    if a.shot == "04":
        from clinic import finish_hem

        finish_hem(a, panels, outer, inner)
    a.flaps = {}
    for p in panels:
        if p.name.startswith("Coat forepart"):
            follow_grain(a, p, outer, inner)
            side = p.name[-2:]
            ob = a.surfaces["Pocket flap" + side]
            rest = vertices(ob).reshape(17, 36, 3)
            path, normal = support(a, p, outer, rest)
            a.flaps[side] = (ob, path, normal)


def piping(centers, normals, radius):
    """Sweep circular piping with a consistent seam frame."""
    from joints import unit

    axis = unit(np.gradient(centers, axis=1))
    transverse = unit(np.cross(axis, normals))
    height = unit(np.cross(transverse, axis))
    u = np.arange(7)[None, None, :, None] * (2.0 * np.pi / 7.0)
    return centers[:, :, None] + radius * (
        np.cos(u) * transverse[:, :, None] + np.sin(u) * height[:, :, None]
    )


def bind(a):
    if not active(a.take):
        return
    if set(a.flaps) != {".R", ".L"}:
        raise ValueError("Check both waist pockets")
    from deform import skin, cache, assign

    def attach(ob, xyz):
        base = vertices(ob)
        displacement = xyz.reshape(a.take.F, len(base), 3) - skin(
            a.take, base, a.torso(a.art(base))
        )
        # Replace only the nearest-anchor motion layer of the old trim.
        (old,) = [m for m in ob.modifiers if m.name.startswith("Motion | ")]
        ob.modifiers.remove(old)
        data = cache("Flap | " + ob.name, displacement)
        rows = np.arange(len(base))
        assign(ob, data, np.repeat(rows[:, None], 4, axis=1), np.zeros((len(rows), 2)))

    for side, (ob, path, normal) in a.flaps.items():
        attach(ob, path)
        cut = vertices(ob).reshape(17, 36, 3)
        for label, at, r in [("Welt", 0, 1.236), ("Press", -1, 0.604)]:
            (trim,) = [
                child
                for child in a.rig.children
                if child.name.split(".")[0] == label
                and np.linalg.norm(np.mean(vertices(child), axis=0) - cut[at].mean(axis=0)) < 0.003
            ]
            attach(trim, piping(path[:, at], normal[:, at], r * a.scale))
    ease_front(a)
    a.waist_pockets = REVISION


def ease_front(a):
    """Ease the small compression pleat below the rolled edge of the lapel."""
    if a.shot != "15" or not a.senior:
        return
    from joints import smooth

    for side in (".L", ".R"):
        ob = a.surfaces["Coat forepart" + side]
        r, c = np.indices((97, 98))
        w = smooth((12.0 - abs(r - 24)) / 8.0) * smooth((15.0 - abs(c - 17)) / 7.0)
        group = ob.vertex_groups.new(name="Ease at chest" + side)
        strength = np.rint(32 * w.ravel()).astype(int)
        for v in range(1, 33):
            ix = np.flatnonzero(strength == v)
            if len(ix):
                group.add(ix.tolist(), v / 32.0, "REPLACE")
        mod = ob.modifiers.new("Chest | spread compression", "SMOOTH")
        mod.factor = 0.82
        mod.iterations = 5
        mod.vertex_group = group.name
        n = next(i for i, m in enumerate(ob.modifiers) if m.type in {"SUBSURF", "SOLIDIFY"})
        ob.modifiers.move(len(ob.modifiers) - 1, n)

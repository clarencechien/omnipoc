"""Pose-space cloth contacts and spatial broad phase for the animated hair guides."""

import numpy as np


def body(a):
    """Capsules follow the skinned pose in character coordinates."""
    from dynamics import frames

    spine = frames(a)

    def attach(p):
        return (spine @ np.asarray([*p, 1.0]))[:, :3]

    head = frames(a, True)[:, :3, 3]
    volumes = [
        (attach((0, 0, 0.415)), attach((0, 0, 0.553)), 0.069),
        (head, head + np.array([0, 0, 0.052]), 0.145),
    ]
    for i in (-1, 1):
        # Torso uses three overlapping longitudinal capsules.
        volumes.append((attach((i * 0.071, 0, 0.016)), attach((i * 0.081, 0, 0.37)), 0.086))
    volumes.append((attach((0, 0, 0)), attach((0, 0, 0.375)), 0.119))
    for side, suf in [(-1, ".R"), (1, ".L")]:

        def limb(label):
            p = np.asarray([q[label + suf].translation for q in a.motion])
            return np.einsum("fij,fj->fi", spine[:, :3, :3], p) + spine[:, :3, 3]

        shoulder = np.array([q["Socket" + suf] for q in a.motion])
        shoulder = np.einsum("fij,fj->fi", spine[:, :3, :3], shoulder) + spine[:, :3, 3]
        elbow, hand = limb("Elbow"), limb("Hand")
        hip = attach((side * 0.102, 0, 0))
        knee, foot = [
            np.asarray([q[name + suf].translation for q in a.motion]) for name in ("Knee", "Foot")
        ]
        volumes.extend(
            [
                (shoulder, elbow, 0.051),
                (elbow, hand, 0.043),
                (hand, hand, 0.039),
                (hip, knee, 0.064),
                (knee, foot, 0.051),
                (foot, foot + np.array([0, -0.136, -0.037]), 0.047),
            ]
        )
    return volumes


def cloth(a, points, local=False, fixed=None):
    from dynamics import transform, frames

    if not hasattr(a, "volumes"):
        a.volumes = body(a)
    root = frames(a)
    shape = points.shape
    points = points.reshape(len(root), -1, 3)
    p = transform(root, points) if local else points.copy()
    original = p.copy()
    free = (
        np.ones((1, p.shape[1], 1)) if fixed is None else 1.0 - np.asarray(fixed).reshape(1, -1, 1)
    )
    count = 0
    after = 0
    before = 0.0
    residual = 0.0
    for it in range(5):
        for A, B, radius in a.volumes:
            dl = (B - A)[:, None, :]
            offset = p - A[:, None, :]
            fraction = np.clip(
                np.einsum("fvi,fvi->fv", offset, dl)[:, :, None]
                / np.maximum(1.0e-10, (dl * dl).sum(axis=2, keepdims=True)),
                0,
                1,
            )
            delta = offset - fraction * dl
            distance = np.sqrt(np.einsum("fvi,fvi->fv", delta, delta))[:, :, None]
            depth = np.maximum(0.0, radius + 0.003 - distance) * free
            if it == 0:
                count += np.count_nonzero(depth > 0.00001)
                before += float(depth.sum())
            if it == 4:
                after += np.count_nonzero(depth > 0.00001)
                residual += float(depth.sum())
                continue
            p += delta * (depth / np.maximum(distance, 1.0e-8))
        # Limit strain near stitched panels and at the elbow crease.
        displacement = p - original
        p = original + displacement * np.minimum(
            1.0, 0.024 / np.maximum(np.linalg.norm(displacement, axis=-1, keepdims=True), 1.0e-9)
        )
    a.rig["cloth_contacts"] = int(a.rig.get("cloth_contacts", 0) + count)
    a.rig["before_body"] = a.rig.get("before_body", 0.0) + before
    a.rig["after_body"] = a.rig.get("after_body", 0.0) + residual
    a.rig["capsules"] = len(a.volumes)
    if local:
        p = transform(np.linalg.inv(root), p)
    return p.reshape(shape)


def separate(a, locks, bend):
    """Project overlapping hair samples onto a pair of bend modes per guide."""
    n = len(locks)
    sample = np.linspace(0.27, 1, 15)
    guides = []
    radii = []
    for o, start, _, _ in locks:
        rows = np.array([v.co[:] for v in o.data.vertices]).reshape(-1, 10, 3)
        center = rows.mean(axis=1)
        r = np.linalg.norm(rows[:, 0] - center, axis=1)
        t = np.linspace(0, 1, len(r))
        guides.append(
            np.column_stack([np.interp(sample, t, c) for c in center.T]) + start - center[0]
        )
        # Each sampled core represents a guide fibre. Hair shells overlap at rest.
        radii.append(np.clip(np.interp(sample, t, r) * 0.39, 0.0019, 0.0078))
    guides = np.asarray(guides).reshape(-1, 3)
    radii = np.ravel(radii)
    ids = np.repeat(np.arange(n), len(sample))
    u = np.tile(sample, n)
    weights = np.column_stack([u**2.24, 4 * u * (1 - u)])
    result = np.zeros((len(bend), n, 2, 3))
    row = np.arange(len(ids))
    limit = np.array(
        [
            min(0.064, np.linalg.norm(end - start) * 0.16) * softness
            for _, start, end, softness in locks
        ]
    )
    total = 0
    before = 0.0
    residual = 0.0
    for frame, tips in enumerate(bend):
        state = result[frame]
        state[:, 0] = tips
        if frame:
            state[:, 1] = result[frame - 1, :, 1] * 0.65
        for it in range(6):
            p = guides + (weights[:, :, None] * state[ids]).sum(axis=1)
            # Bucket by a uniform grid. Adjacent cells in all three dimensions
            # are queried once, without allocating a dense all-pair matrix.
            cell = np.floor(p / 0.016).astype(np.int64) @ np.array([1, 256, 65536])
            order = np.argsort(cell)
            offsets = np.array(
                [
                    x + y * 256 + z * 65536
                    for x in (-1, 0, 1)
                    for y in (-1, 0, 1)
                    for z in (-1, 0, 1)
                    if x + y * 256 + z * 65536 >= 0
                ]
            )
            query = (cell[:, None] + offsets).ravel()
            lo = np.searchsorted(cell[order], query)
            hi = np.searchsorted(cell[order], query, side="right")
            reps = hi - lo
            grp = np.repeat(np.arange(len(reps)), reps)
            l = grp // len(offsets)
            r = order[lo[grp] + np.arange(len(grp)) - (np.cumsum(reps) - reps)[grp]]
            use = (ids[l] != ids[r]) & ((cell[l] != cell[r]) | (r > l))
            l, r = l[use], r[use]
            delta = p[l] - p[r]
            norm = np.linalg.norm(delta, axis=1)
            depth = radii[l] + radii[r] - norm
            hit = depth > 0
            if not np.any(hit):
                break
            if it == 0:
                total += int(hit.sum())
                before += float(depth[hit].sum())
            if it == 5:
                residual += float(depth[hit].sum())
                break
            l, r = l[hit], r[hit]
            dl = delta[hit] * (depth[hit] / np.maximum(norm[hit], 1.0e-8))[:, None]
            corr = np.zeros_like(state)
            cnt = np.zeros(n)
            for q, sign in ((l, 1), (r, -1)):
                np.add.at(corr, ids[q], sign * weights[q, :, None] * dl[:, None, :])
                np.add.at(cnt, ids[q], 1)
            state += 0.64 * corr / np.maximum(cnt[:, None, None], 1)
            state[:, 0] *= np.minimum(
                1,
                limit[:, None]
                / np.maximum(np.linalg.norm(state[:, 0], axis=-1, keepdims=True), 1.0e-8),
            )
            state[:, 1] *= np.minimum(
                1, 0.014 / np.maximum(np.linalg.norm(state[:, 1], axis=-1, keepdims=True), 1.0e-8)
            )
    a.rig["hair_contacts"] = total
    a.rig["before_hair"] = before
    a.rig["after_hair"] = residual
    print(a.who, "hair contacts", total, flush=True)
    return result

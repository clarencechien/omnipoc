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
    before = residual = peak = 0.0
    # Broad phase per capsule. Keep pinned anchors at their prescribed
    # coordinates. Solve the active set to convergence near narrow creases.
    free = np.broadcast_to(free[:, :, 0] > 0, p.shape[:2])
    candidates = []
    for A, B, radius in a.volumes:
        q = B - A
        radius += 0.003
        off = p - A[:, None]
        length = (q * q).sum(1).clip(min=1e-10)
        u = np.clip(np.einsum("fvi,fi->fv", off, q) / length[:, None], 0, 1)
        delta = off - u[:, :, None] * q[:, None]
        distance = np.linalg.norm(delta, axis=2)
        f, v = np.where(free & (distance < radius + 0.118))
        depth = np.maximum(0, radius - distance[f, v])
        count += np.count_nonzero(depth > 1e-5)
        before += float(depth.sum())
        candidates.append((A, q, length, radius, f, v))
    for it in range(8):
        worst = 0.0
        for A, q, length, radius, f, v in candidates:
            off = p[f, v] - A[f]
            u = np.clip(np.einsum("ij,ij->i", off, q[f]) / length[f], 0, 1)
            delta = off - q[f] * u[:, None]
            norm = np.linalg.norm(delta, axis=1)
            depth = np.maximum(0, radius - norm)
            worst = max(worst, float(depth.max(initial=0)))
            hit = depth > 1e-7
            p[f[hit], v[hit]] += (
                delta[hit] * ((depth[hit] + 0.00015) / np.maximum(norm[hit], 1e-9))[:, None]
            )
        # Avoid pulling a panel through a neighbouring limb during a deep contact.
        move = p - original
        p = original + move * np.minimum(
            1.0, 0.064 / np.maximum(np.linalg.norm(move, axis=2, keepdims=True), 1.0e-9)
        )
        if worst < 0.00001:
            break
    # In a closed elbow or hip crease the two projections can oppose one
    # another. Resolve only these active points, considering *all* capsules
    # together rather than oscillating between neighbours.
    active = np.zeros(p.shape[:2], bool)
    for A, q, length, radius, f, v in candidates:
        off = p[f, v] - A[f]
        u = np.clip(np.einsum("ij,ij->i", off, q[f]) / length[f], 0, 1)
        depth = radius - np.linalg.norm(off - q[f] * u[:, None], axis=1)
        active[f[depth > 1.0e-7], v[depth > 1.0e-7]] = True
    f, v = np.where(active)
    if len(f):
        start = np.stack([a0 for a0, _, _, _, _, _ in candidates], axis=1)[f]
        vec = np.stack([q for _, q, _, _, _, _ in candidates], axis=1)[f]
        length = np.stack([l for _, _, l, _, _, _ in candidates], axis=1)[f]
        radius = np.array([r for _, _, _, r, _, _ in candidates])
        x = p[f, v].copy()
        for it in range(65):
            off = x[:, None] - start
            frac = np.clip(np.sum(off * vec, axis=2) / length, 0, 1)
            delta = off - frac[:, :, None] * vec
            norm = np.linalg.norm(delta, axis=2)
            depth = np.maximum(0, radius + 0.00025 - norm)
            if np.max(depth) < 0.00024:
                break
            advance = (delta * (depth / np.maximum(norm, 1e-8))[:, :, None]).sum(1)
            x += advance * 0.92
        p[f, v] = x
        assert np.max(np.linalg.norm(x - original[f, v], axis=1)) < 0.118, "expand broad phase"
    for A, q, length, radius, f, v in candidates:
        off = p[f, v] - A[f]
        u = np.clip(np.einsum("ij,ij->i", off, q[f]) / length[f], 0, 1)
        depth = np.maximum(0, radius - np.linalg.norm(off - q[f] * u[:, None], axis=1))
        residual += float(depth.sum())
        peak = max(peak, float(depth.max(initial=0)))
    a.rig["cloth_peak"] = max(float(a.rig.get("cloth_peak", 0.0)), peak)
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
    worst = 0.0
    corrections = np.zeros((len(bend), len(ids), 3))
    total = 0
    before = 0.0
    residual = 0.0
    for frame, tips in enumerate(bend):
        state = result[frame]
        state[:, 0] = tips
        if frame:
            state[:, 1] = result[frame - 1, :, 1] * 0.65
        for it in range(19):
            p = guides + corrections[frame] + (weights[:, :, None] * state[ids]).sum(axis=1)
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
            if it == 18:
                worst = max(worst, float(depth.max(initial=0)))
                residual += float(depth[hit].sum())
                break
            all_l, all_r = l, r
            l, r = l[hit], r[hit]
            dl = delta[hit] * (depth[hit] / np.maximum(norm[hit], 1.0e-8))[:, None]
            if it >= 5:
                # Solve residual overlaps in the sampled guide, independently of
                # the broad two-mode bend. A final neighbour sweep checks new pairs.
                # Inner Jacobi sweeps reuse a neighbour list for a short
                # displacement; each outer sweep rebuilds the spatial grid.
                near = depth > -0.0025
                # Restore close pairs discarded by the narrow-phase mask.
                l, r = all_l[near], all_r[near]
                for inner in range(5):
                    delta = p[l] - p[r]
                    norm = np.maximum(np.linalg.norm(delta, axis=1), 1e-8)
                    depth = radii[l] + radii[r] + 0.00008 - norm
                    close = depth > 0
                    if not np.any(close):
                        break
                    dl = delta[close] * (depth[close] / norm[close])[:, None]
                    updates = np.zeros_like(p)
                    count = np.zeros(len(p))
                    for q, sign in ((l[close], 1), (r[close], -1)):
                        np.add.at(updates, q, sign * dl)
                        np.add.at(count, q, 1)
                    move = 0.71 * updates / np.maximum(1, count[:, None])
                    p += move
                    corrections[frame] += move
                continue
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
    a.rig["hair_peak"] = worst
    a.rig["hair_contacts"] = total
    a.rig["before_hair"] = before
    a.rig["after_hair"] = residual
    print(a.who, "hair contacts", total, flush=True)
    import groom

    motion = corrections + np.einsum("ij,fijk->fik", weights, result[:, ids])
    groom.skin(a, locks, guides.reshape(n, -1, 3), motion)
    return result

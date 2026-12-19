"""Deterministic secondary motion in metres at 25 fps. Bake before rendering."""

import numpy as np
import contact

FPS = 25


def frames(a, head=False):
    return np.array([p["Spine"] @ p["Head"] if head else p["Spine"] for p in a.motion])


def transform(basis, pts):
    return np.einsum("fij,f...j->f...i", basis[:, :3, :3], pts) + basis[:, :3, 3].reshape(
        (len(basis),) + (1,) * (pts.ndim - 2) + (3,)
    )


def load(basis, rest, wind=False):
    """Acceleration in the moving frame. Root motion is stationary or constant-speed."""
    pos = transform(basis, rest)
    force = -np.gradient(np.gradient(pos, axis=0), axis=0) * FPS**2
    force[..., 2] -= 9.81
    force = np.einsum("fji,f...j->f...i", basis[:, :3, :3], force)
    if wind:
        t = np.arange(len(basis)) / FPS
        gust = np.array(
            [
                2 * np.cos(4.1 * t),
                5 + 3 * np.sin(3.8 * t) + 1.8 * np.cos(6.1 * t),
                2 * np.sin(5 * t),
            ]
        ).T
        force += gust.reshape((len(basis),) + (1,) * (rest.ndim - 2) + (3,))
    return np.clip(force, -35, 35)


def springs(forces, omega, limit, axis=None):
    """Semi-implicit damped mass-spring system. Optional coupling along cloth rings."""
    dt = 1 / (FPS * 5)
    out = []
    x = np.zeros_like(forces[0])
    vel = x.copy()
    for f in range(-10, len(forces)):
        for j in range(5):
            w = (j + 1) / 5
            a = (1 - w) * forces[max(0, f - 1)] + w * forces[max(0, f)]
            if axis is not None:
                # Neighbouring rings share tensile load. Free ends are not joined.
                strain = np.diff(x, axis=axis)
                a[:-1] += 490 * strain
                a[1:] -= 490 * strain
            vel += dt * (a - omega**2 * x - 1.04 * omega * vel)
            x += dt * vel
            x *= np.minimum(1, limit / np.maximum(1e-9, np.linalg.norm(x, axis=-1, keepdims=True)))
        if f >= 0:
            out.append(x.copy())
    return np.array(out)


def drape(a, pts, free, wind, body_space=False):
    """A spring per cross-section, with radial contact against the fitted garment."""
    basis = frames(a) if body_space else np.repeat(np.eye(4)[None], len(pts), axis=0)
    centers = pts.mean(axis=2)
    force = load(basis, centers, wind)
    # Resolve the static weight mostly in the cut of the fabric.
    force[..., 2] += 7.9
    free = np.asarray(free)[:, None]
    offset = springs(force, 25 + 16 * (1 - free), 0.014 * free, 0)
    delta = offset[:, :, None] * free[None, :, None]
    radial = pts - centers[:, :, None]
    radial /= np.maximum(np.linalg.norm(radial, axis=-1, keepdims=True), 1e-6)
    compression = (radial * delta).sum(-1, keepdims=True)
    return pts + delta + radial * np.maximum(-0.003 - compression, 0)


def hair(a, locks, wind):
    """Drive three editable bending coordinates per lock from its simulated guide tip."""
    basis = frames(a, head=True)
    rest = np.array([q[1] for q in locks])
    tips = np.array([q[2] for q in locks])
    axis = tips - rest
    length = np.linalg.norm(axis, axis=1, keepdims=True)
    axis /= np.maximum(length, 0.001)
    force = load(basis, np.broadcast_to(tips, (len(basis), *tips.shape)), wind)
    force[..., 2] += 8.2
    force -= 0.91 * axis * (force * axis).sum(-1, keepdims=True)
    # Soft long tails and stiffer bangs have different natural frequencies.
    softness = np.array([q[3] for q in locks])[:, None]
    omega = (28 - 16 * np.minimum(1, length / 0.46)) / softness
    limit = np.minimum(0.064, length * 0.16) * softness
    bend = springs(force, omega, limit)
    solved = contact.separate(a, locks, bend)
    for k, (o, start, end, _) in enumerate(locks):
        n = len(o.data.vertices)
        stations = np.repeat(np.linspace(0, 1, n // 10), 10)
        o["guide_limit"] = float(limit[k, 0])
        o.shape_key_add(name="Root")
        base = np.array([v.co[:] for v in o.data.vertices])
        for jmode, values in enumerate([stations**2.24, 4 * stations * (1 - stations)]):
            for i, name in enumerate("XYZ"):
                key = o.shape_key_add(
                    name=("Flex " if not jmode else "Bend ") + name, from_mix=False
                )
                key.slider_min = -1
                pts = base.copy()
                pts[:, i] += 0.1 * values
                key.data.foreach_set("co", pts.astype("f").ravel())
                for j in range(0, len(basis), 2):
                    key.value = solved[j, k, jmode, i] * 10
                    key.keyframe_insert("value", frame=j + 1)
                key.value = solved[-1, k, jmode, i] * 10
                key.keyframe_insert("value", frame=len(basis))


def silk(a):
    """Two hanging woven panels. Position-based stretch, shear and bend constraints."""
    basis = frames(a)
    r, c = 24, 7
    u = np.arange(r)[None, :, None]
    w = np.arange(c)[None, None, :] - 3
    side = np.arange(2)[:, None, None]
    length = 0.0275 - 0.006 * side
    rest = np.zeros((2, r, c, 3))
    rest[..., 0] = 0.082 + w * 0.017 - 0.04 * side
    rest[..., 1] = 0.163 + u * length * 0.78
    rest[..., 2] = 0.531 - 0.038 * side - u * length * 0.625 + 0.004 * np.sin(w * 2.0)
    force = load(basis, np.broadcast_to(rest, (len(basis), *rest.shape)))
    ids = np.arange(r * c).reshape(r, c)
    links = []
    # Colour constraints so independent edges can be projected in one batch.
    for dr, dc, k in [
        (1, 0, 1),
        (0, 1, 0.98),
        (1, 1, 0.42),
        (1, -1, 0.42),
        (2, 0, 0.52),
        (0, 2, 0.36),
    ]:
        for group in (0, 1):
            y, x = np.indices((r - dr, c - abs(dc)))
            x -= min(0, dc)
            mask = ((y // dr if dr else x // dc) % 2) == group
            i, j = ids[y, x][mask], ids[y + dr, x + dc][mask]
            dist = np.linalg.norm(
                rest.reshape(2, -1, 3)[:, j] - rest.reshape(2, -1, 3)[:, i], axis=-1, keepdims=True
            )
            weight = (i >= c).astype(float)[None, :, None]
            links.append((i, j, dist, k * weight / (1 + weight), k / (1 + weight)))
    pos = rest.copy()
    vel = np.zeros_like(pos)
    out = []
    dt = 1 / (FPS * 5)
    for f in range(-24, len(basis)):
        for sub in range(5):
            t = (f + sub / 5) / FPS
            gust = 3.8 * t - 2.1 * u / r + side * 0.64
            accel = force[max(f, 0)].copy()
            accel[..., 1] += 10 + 4 * np.sin(gust) + 1.65 * np.sin(7 * t)
            accel[..., 2] += 4.1 + 4.9 * np.sin(gust - 0.91) + w * 0.43 * np.sin(gust * 1.36)
            accel[..., 0] += 2.8 * np.cos(4.3 * t - 0.14 * u) - side * 2
            vel += dt * (accel - 5.8 * vel)
            prev = pos.copy()
            pos += dt * vel
            pos[:, 0] = rest[:, 0]
            q = pos.reshape(2, -1, 3)
            for iteration in range(4):
                for i, j, length, wi, wj in links:
                    d = q[:, j] - q[:, i]
                    correction = d * (
                        1 - length / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-7)
                    )
                    q[:, i] += wi * correction
                    q[:, j] -= wj * correction
                # Keep the scarf outside the coat and separate overlapping layers.
                pos[..., 1] = np.maximum(pos[..., 1], 0.16)
                delta = pos[0] - pos[1]
                gap = np.where(
                    np.abs(delta[..., 1]) < 0.035, np.maximum(0.014 - delta[..., 2], 0), 0
                )
                pos[0, ..., 2] += gap * 0.5
                pos[1, ..., 2] -= gap * 0.5
            vel = (pos - prev) / dt
        if f >= 0:
            out.append(pos.copy())
    return np.stack(out)

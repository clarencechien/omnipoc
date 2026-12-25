"""Seven contact patches for 28d, in the moving handle frame.

Force on the prop in N, moment in N m. The inverse problem has many
solutions. A grip preference plus a friction-constrained load distribution
gives animation controls, not a measurement of a performer's hand.
"""

from types import SimpleNamespace

import numpy as np

from handpose import STEIN_RADIUS, post_size, sizes
from joints import T, bell, crossmat, length, lowpass, mul, point, rotvec, unit
from slosh import solve as liquid_slope

PATCHES = ("upper_palm", "heel", "thumb", "index", "middle", "ring", "little")
MU = 0.62
GLASS_KG = 0.53
DENSITY = 998.0
G = 9.80665
# Muscle preference and timing, in hand order from radial to ulnar.
# Timing is relative to the recorded lift, not the frame of the edit.
STYLE = {
    "Bob": ((1.09, 1.12, 1.01, 0.88, 0.83), 1.35, 1.12),
    "Junior": ((0.94, 1.02, 1.09, 1.04, 0.91), -0.63, 0.89),
    "Lead": ((1.01, 1.04, 1.05, 0.98, 0.91), 0.17, 0.94),
    "Senior": ((1.10, 0.87, 1.03, 1.05, 1.17), 1.18, 0.78),
    "Pony": ((0.91, 1.13, 0.99, 0.92, 1.02), -0.72, 1.25),
    "Host": ((1.03, 0.92, 0.96, 1.14, 1.14), 0.82, 1.06),
}


def acceleration(p, dt):
    a = np.diff(p, 2, axis=0) / (dt * dt)
    return lowpass(np.concatenate([a[:1], a, a[-1:]]), 3)


def wrench(t):
    """Re-use the glassmaker's centreline, depth and free-surface response."""
    (tag,) = t.props
    m = t.world @ t.props[tag]
    r = m[:, :3, :3]
    dt = t.output / (25 * t.F)
    _, h, span = post_size(t.who)
    sign = 1 if tag == ".R" else -1
    z = max(89.0, h + 21.2)
    centre = np.array([sign * (STEIN_RADIUS + span), 0.0, 0.0]) * 0.001
    depth = (2 * z - 39.0) * 0.001
    radius = 0.051
    fluid = np.pi * radius**2 * depth * DENSITY
    mass = GLASS_KG + fluid
    slope = liquid_slope(t, tag, centre, radius, depth)
    # Centroid of a column with free surface z = h + ax + by over a disk.
    com = np.broadcast_to(centre, (t.F, 3)).copy()
    com[:, :2] += fluid / mass * slope * radius**2 / (4 * depth)
    com[:, 2] += (-0.014 * GLASS_KG - 0.0045 * fluid) / mass
    pos = point(m, com)
    a = acceleration(pos, dt)
    force = mul(T(r), mass * (a + [0, 0, G]))
    # Rotational term for an equivalent cylinder about its centre, expressed
    # in post space. The free-surface correction affects translation only.
    radius_g = 0.001 * STEIN_RADIUS
    transverse = mass * (3 * radius_g**2 + (0.002 * z) ** 2) / 12
    inertia = np.array([transverse, transverse, 0.5 * mass * radius_g**2])
    angular = rotvec(T(r[:-1]) @ r[1:]) / dt
    omega = lowpass(np.vstack((angular[:1], (angular[1:] + angular[:-1]) * 0.5, angular[-1:])), 3)
    moment = (
        np.cross(com, force)
        + inertia * np.gradient(omega, dt, axis=0)
        + np.cross(omega, inertia * omega)
    )
    return SimpleNamespace(
        force=force,
        moment=moment,
        mass=mass,
        com=com,
        acceleration=a,
        velocity=lowpass(np.gradient(pos, dt, axis=0), 4),
        omega=omega,
    )


def template(t):
    """Seed the finger solve before a subdivided cage is available.

    Approximate contact centroids in mm, fitted to the two handle profiles.
    The tissue pass substitutes patch centroids from evaluated triangles.
    """
    (tag,) = t.props
    sign = 1 if tag == ".R" else -1
    thick = t.who in ("Senior", "Host")
    azimuth = np.deg2rad([178, 189, 96, -8, 2, 2, -21] if thick else [183, 187, 98, -4, 3, 2, -12])
    height = (
        [26.3, -27.4, 34.5, 41.0, 8.5, -11.6, -41.0] if thick else [24, -26, 33, 34, 8, -10, -36]
    )
    r = post_size(t.who)[0] * 0.9898
    return np.stack(
        (sign * r * np.cos(azimuth), r * np.sin(azimuth), np.array(height) * sizes(t.who)), axis=1
    )


def activation(t, w):
    """Anticipation and staggered recruitment across the two sides of the hand."""
    style, offset, energy = STYLE[t.who]
    f = np.arange(t.F, dtype=float)
    speed = length(w.velocity)
    drive = np.clip(speed / 0.43, 0.0, 1.5)
    brake = np.clip(-w.acceleration[:, 2] / 0.96, -1.2, 1.2)
    ramp = np.clip(w.velocity[:, 2] / 0.47, -1, 1)
    lead = np.interp(f + 3.4, f, drive)

    def phase(v, k):
        return np.interp(f + k + offset, f, v)

    # The index prepares for the tipping moment. The smaller digits steady
    # the moving post, with a short ulnar regrasp while braking.
    return np.array(style) * np.stack(
        [
            1
            + energy
            * (0.16 * phase(drive, 3.1) + 0.24 * phase(t.load, 1) + 0.12 * phase(brake, 1.8)),
            1
            + energy
            * (0.30 * phase(drive, 4.2) + 0.21 * phase(t.load, 2.4) - 0.18 * phase(brake, 2.2)),
            1
            + energy
            * (0.27 * phase(lead, -1) + 0.26 * phase(t.load, 1.1) + 0.11 * phase(ramp, 0.4)),
            1
            + energy
            * (0.14 * phase(drive, -0.4) + 0.38 * phase(t.load, -0.7) + 0.14 * phase(brake, -0.2)),
            1
            + energy
            * (0.42 * phase(drive, -2.2) + 0.28 * phase(t.load, -2.7) + 0.24 * phase(brake, -1.8)),
        ],
        axis=1,
    )


def frame(contacts):
    """Local basis columns are inward normal, circumferential and axial."""
    n = -contacts.copy()
    n[..., 2] = 0
    n = unit(n)
    z = np.broadcast_to([0.0, 0.0, 1.0], n.shape)
    return np.stack((n, np.cross(z, n), z), axis=-1)


def system(contacts):
    # Scale the moment equations only for conditioning, not their priority.
    axes = frame(contacts)
    torque = crossmat(contacts / 40.0) @ axes
    block = np.concatenate([axes, torque], axis=-2)
    return np.swapaxes(block, -3, -2).reshape((*contacts.shape[:-2], 6, 21))


def cone():
    """An inscribed octagon guarantees the circular Coulomb bound."""
    theta = np.arange(8) * np.pi / 4
    contact = np.vstack((np.tile(MU * np.cos(np.pi / 8), 8), np.sin(theta), np.cos(theta))).T
    return np.kron(np.eye(7), np.vstack(([1.0, 0.0, 0.0], contact)))


LIMITS = cone()


def constrained(goal, weights, equality, rhs, floors):
    """Weighted minimum change in 21 force components subject to balance.

    The usual case has no saturated patches. Add binding cone planes or
    normal minima one at a time, releasing any with negative multipliers.
    """
    bound = np.zeros(63)
    bound[::9] = floors
    active = []
    for _ in range(50):
        a = np.vstack((equality, LIMITS[active])) if active else equality
        b = np.r_[rhs, bound[active]] if active else rhs
        weighted = weights[:, None] * a.T
        mult = np.linalg.solve(a @ weighted, b - a @ goal)
        x = goal + weighted @ mult
        if active and np.min(mult[6:]) < -1.0e-8:
            active.pop(int(np.argmin(mult[6:])))
            continue
        slack = LIMITS @ x - bound
        if np.min(slack) >= -1.0e-8:
            return x
        active.append(int(np.argmin(slack)))
    raise ValueError("Infeasible post grasp")


def distribute(t, w, contacts):
    contacts = np.broadcast_to(contacts, (t.F, 7, 3))
    a = system(contacts)
    b = np.concatenate([w.force, w.moment / 0.04], axis=-1)
    request = activation(t, w)
    # Preferred power grip in N. A firm heel below the post centre
    # supplies the couple supporting the cantilevered glass.
    scale = w.mass * G / 16.0 / sizes(t.who) ** 0.44
    preferred = request * np.array([11.0, 26.0, 24.0, 15.0, 8.3]) * scale
    desired = np.zeros((t.F, 7, 3))
    desired[:, 2:, 0] = preferred
    total = preferred[:, 1:].sum(1)
    desired[:, 0, 0] = total * 0.29
    desired[:, 1, 0] = total * 0.71
    desired[:, :, 2] = w.force[:, 2:] * desired[:, :, 0] / desired[:, :, 0].sum(1, keepdims=True)
    variance = (
        np.array(
            [
                [12.0, 6.0, 6.0],
                [14, 6, 6],
                [4.0, 2.0, 2.0],
                [9, 5, 5],
                [7, 4.0, 4.0],
                [5.0, 3.0, 3.0],
                [3.0, 1.9, 1.9],
            ]
        )
        ** 2
    )
    floors = np.array([4.0, 8.0, 3.5, 6.0, 6.0, 3.0, 2.0]) * scale
    f = np.stack(
        [constrained(g.ravel(), variance.ravel(), c, d, floors) for g, c, d in zip(desired, a, b)]
    ).reshape(t.F, 7, 3)
    gap = mul(a, f.reshape(t.F, 21)) - b
    ratio = length(f[..., 1:]) / (f[..., 0] * MU)
    if (
        not np.isfinite(f).all()
        or np.min(f[..., 0]) <= 0
        or np.max(ratio) > 1.00001
        or np.max(abs(gap)) > 1.0e-6
    ):
        raise ValueError("Invalid force balance")
    return SimpleNamespace(
        local=f,
        vectors=mul(frame(contacts), f),
        normal=f[..., 0],
        friction=ratio,
        contacts=contacts,
        gap=gap,
        demand=w,
    )


def recruitment(forces):
    """Bounded shortening control, normalized per muscle in the shot.

    Retain a tonic contribution for the held mass. Fascia and muscles relax
    more slowly than the direct deformation at the glass contact.
    """
    f = forces.normal
    tonic = f / (f + [18.0, 37.0, 9.0, 22.0, 17.0, 11.0, 6.0])
    q = (f - f.min(0)) / (np.ptp(f, axis=0) + 0.5)
    drive = 0.41 * tonic + 0.79 * q
    signal = np.empty_like(drive)
    signal[0] = drive[0]
    for i in range(1, len(signal)):
        rate = np.where(drive[i] > signal[i - 1], 0.59, 0.32)
        signal[i] = signal[i - 1] + rate * (drive[i] - signal[i - 1])
    return np.clip(lowpass(signal, 1), 0.0, 1.0)

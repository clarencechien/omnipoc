"""Anatomical deformation controls for the post-subdivision cage in shot 28d.

The bellies shorten at constant ellipsoid volume. Their surface envelope and
the long tendons affect visible skin. The same contractions reshape the arm
obstacles in the two-layer garment simulation, including under long sleeves.
"""

import numpy as np

from grip_load import recruitment
from handpose import sizes
from izakaya_motion import palm_frame, wrist_angles
from joints import T, aim, angle, around, dot, length, lowpass, mul, smooth, twist, unit

MUSCLES = ("flexors", "extensors", "brachioradialis", "pronator")
# Normalized distance from elbow, half-length, relative transverse radius,
# maximum voluntary shortening and starting azimuth (radial to dorsal).
REST = np.array(
    [
        [0.372, 0.351, 0.43, 0.153, -78.0],
        [0.347, 0.328, 0.38, 0.139, 97.0],
        [0.306, 0.346, 0.39, 0.127, 14.0],
        [0.264, 0.254, 0.29, 0.112, -31.0],
    ]
)


def gauss(x, w):
    return np.exp(-((x / w) ** 2))


def shorten(activation):
    """Return longitudinal fraction, relative radius and belly centre."""
    lam = 1.0 - REST[:, 3] * activation
    return lam, 1.0 / np.sqrt(lam), REST[:, 0] - 0.57 * REST[:, 1] * (1.0 - lam)


class Fibres:
    def __init__(self, t, forces):
        (tag,) = t.props
        self.scale = sizes(t.who)
        self.sign = 1 if tag == ".L" else -1
        self.side = tag
        self.wrist = t.at("Wrist" + tag)
        self.elbow = t.at("Forearm" + tag)
        self.extent = length(self.wrist - self.elbow) * 1000
        self.axis = unit(self.wrist - self.elbow)
        p, r, inner = palm_frame(t, tag)
        # palm_frame's third vector points into the handle in the grip pose.
        self.palm = np.stack((p, r, -inner), axis=-1)
        self.base = aim(p, self.axis) @ self.palm
        self.roll = twist(t.R["Twist" + tag], t.R["Forearm" + tag], self.axis)
        self.mcp = (
            np.stack(
                [mul(T(self.palm), t.at(f"Finger.{j}.1" + tag) - self.wrist) for j in range(2, 6)],
                1,
            )
            * 1000
            / self.scale
        )
        self.act = lowpass(recruitment(forces), 3)
        elbow_angle = angle(self.elbow - t.at("Arm" + tag), self.wrist - self.elbow)
        lever = length(np.cross(self.wrist - self.elbow, [0, 0, 1])) * 1000 / self.extent
        crease = wrist_angles(t, tag)
        f = self.act
        radial = f[:, 3] * 0.54 + f[:, 4] * 0.46
        ulnar = f[:, 5] * 0.61 + f[:, 6] * 0.39
        drive = 0.36 * radial + 0.38 * ulnar + 0.18 * f[:, 2] + 0.08 * f[:, 1]
        # Co-contraction of the extensors checks the load on the way down.
        resist = np.tanh(-forces.demand.acceleration[:, 2] / 0.68)
        turning = np.tanh(self.sign * forces.demand.omega[:, 1] * 13.0)
        flexors = 0.83 * drive + 0.17 * f[:, 1]
        extensors = (
            0.62 * radial + 0.17 * ulnar + 0.12 * (0.5 + resist) + 0.12 * np.tanh(crease[1] / 6)
        )
        brachio = (
            0.54 * drive
            + 0.21 * np.sin(elbow_angle)
            + 0.16 * lever
            + 0.12 * np.maximum(0.0, -resist)
        )
        pronation = (
            0.48 * f[:, 2] + 0.26 * radial + 0.15 * (0.5 + turning) + 0.10 * np.sin(elbow_angle)
        )
        self.recruit = lowpass(
            np.clip(np.stack([flexors, extensors, brachio, pronation], 1), 0, 1), 4
        )
        self.lam, self.expansion, self.center = shorten(self.recruit)
        self.flex = np.deg2rad(crease[2])
        # Joint landmarks for dorsal folds. Keep the distal nail bed free.
        self.pips = np.stack([t.at(f"Finger.{j}.2" + tag) for j in range(2, 6)], axis=1)
        self.distal = np.stack([t.at(f"Finger.{j}.3" + tag) for j in range(2, 6)], axis=1)

    def directions(self, i, x):
        """Twisted local muscle sectors for fractional elbow-to-wrist lengths."""
        az = np.deg2rad(REST[:, 4]) + self.roll[i] * self.sign * smooth(
            (0.84 - x[..., None]) / 0.65
        )
        az[..., 3] += np.deg2rad(46.0) * (0.35 - x) * 2.2
        return np.cos(az), np.sin(az)

    def forearm(self, i, points, normal):
        """Longitudinal contraction, transverse bulge and distal cords, in mm."""
        q = points - self.elbow[i] * 1000
        u = self.axis[i]
        x = q @ u / self.extent[i]
        v = unit(q - (q @ u)[:, None] * u)
        radial, back = self.base[i, :, 1], self.base[i, :, 2]
        c, s = self.directions(i, x)
        facing = (v @ radial)[:, None] * c + (v @ back)[:, None] * s
        width = np.array([0.45, 0.38, 0.31, 0.26])
        sectors = gauss(1.0 - facing, width)
        local = x[:, None] - self.center[i]
        chord = REST[:, 1] * self.lam[i]
        belly = smooth((1.0 - np.abs(local) / chord) / 0.72)
        intensity = sectors * belly
        # Broad contact with the fascia. Valleys between adjacent bellies
        # remain softer than the ridges; avoid adding four full radii.
        n = np.maximum(1.0, intensity.sum(1))
        radius = self.extent[i] * 0.164 * REST[:, 2]
        full = radius * (self.expansion[i] - 1.0)
        dis = (intensity @ full - 0.13 * np.mean(belly * full, axis=1)) / n
        shift = -(intensity * local * (1.0 - self.lam[i])).sum(1) / n * self.extent[i] * 0.46
        # Separate the flexor and extensor bands at the distal radius.
        # Lead the cords into the retinaculum and taper at the wrist fold.
        v1 = (q @ radial) / self.scale
        y = (q @ back) / self.scale
        distal = (x - 1.0) * self.extent[i] / self.scale
        bands = gauss(distal + 40, 52) * smooth((-distal + 7) / 24)
        flexor = (gauss(v1 - 11, 7.2) + 0.67 * gauss(v1 + 14, 7.5) - 0.22) * smooth(-y / 17)
        extensor = (gauss(v1 - 9, 7.9) + 0.81 * gauss(v1 + 8, 6.1) - 0.31) * smooth(y / 17)
        cord = (
            bands
            * self.scale
            * (0.93 * self.recruit[i, 0] * flexor + 0.87 * self.recruit[i, 1] * extensor)
        )
        fade = smooth((x + 0.03) / 0.18) * smooth((1.045 - x) / 0.12)
        occlusion = np.clip(dot(normal, v), 0, 1)
        return normal * ((dis + cord) * fade * occlusion)[:, None] + u * (shift * fade)[:, None]

    def hand(self, i, points, normal, w, end):
        """Two palmar eminences, four tendon tracks and separate knuckle pads."""
        scale = self.scale
        q = (points - self.wrist[i] * 1000) / scale
        x, y, z = (q @ self.palm[i]).T
        back = normal @ self.palm[i, :, 2]
        dorsal = smooth((back + 0.07) / 0.87)
        volar = smooth((0.17 - back) / 0.99)
        thenar, heel, thumb, *digits = self.act[i]
        knuckles = self.mcp[i]
        v = np.array(digits)
        ray = knuckles[:, 1]
        spread = 0.36 + 0.64 * smooth((x - 5) / knuckles[:, 0].mean())
        lanes = y[:, None] - spread[:, None] * ray
        heel_drive = 0.56 * heel + 0.27 * digits[2] + 0.17 * digits[3]
        opp = 0.44 * thenar + 0.56 * thumb
        intrinsic = gauss(x - 37 + 2.1 * opp, 26) * gauss(y - 18, 17) * opp
        hypo = gauss(x - 38 + 1.9 * heel_drive, 32) * gauss(y + 19, 15) * heel_drive
        cup = gauss(x - 42, 24) * gauss(y, 13)
        heelpad = 2.34 * intrinsic + 1.98 * hypo - 0.73 * cup * heel_drive
        retreat = gauss(x - 61, 31) * volar * (intrinsic + hypo)
        # The dorsal rays merge at the retinaculum and split around each
        # knuckle. Use the actual MCP positions, not four parallel lines.
        stop = knuckles[:, 0] + 2.35 * v
        shaft = gauss(x[:, None] - 0.6 * stop, 0.49 * stop)
        strand = (gauss(lanes, 5.6) - 0.44 * gauss(lanes, 9.7)) * shaft
        ridge = np.sum(strand * (0.21 + 1.54 * v), axis=1)
        dips = gauss(x[:, None] - stop, 12.2) * gauss(lanes, 8.95)
        heads = np.max(dips * (0.38 + 1.41 * v), axis=1)
        carpus = gauss(x - 2.2 + 0.009 * y**2, 6.8) * gauss(y, 23)
        fold = carpus * volar * (0.19 + 0.37 * opp + 1.21 * self.flex[i])
        edge = smooth((x + 10) / 27)
        skin = (volar * heelpad + dorsal * (ridge + heads)) * edge - fold
        skin *= w[:, 0]
        # Give the PIP heads a crown with paired shallow furrows, following
        # the articulated finger rather than the palm. Limit the response
        # to the outer surface, away from neighbouring finger webs.
        for j, activation in enumerate(v):
            ix = np.flatnonzero((w[:, j + 2] > 0.01) & (end < 0.93))
            axis = unit(self.distal[i, j] - self.pips[i, j])
            r = (points[ix] - 1000 * self.pips[i, j]) / scale
            dist = r @ axis
            relief = (
                0.66 * gauss(dist, 9.1)
                - 0.37 * gauss(dist - 6.4, 2.77)
                - 0.40 * gauss(dist + 6.8, 3)
            )
            highlight = smooth((dorsal[ix] + 0.63 * smooth((x[ix] - 91) / 19) - 0.13) / 0.81)
            skin[ix] += (
                w[ix, j + 2] * (1 - end[ix]) * relief * (0.26 + 0.91 * activation) * highlight
            )
        slide = -0.65 * retreat * w[:, 0]
        return scale * (normal * skin[:, None] + slide[:, None] * self.palm[i, :, 0])

    def deform(self, i, xyz, normal, w, distal):
        """Displacement on the post-subdivision skin, in actor-local mm."""
        u = (xyz - self.wrist[i] * 1000) @ self.axis[i] / self.scale
        a = np.flatnonzero(u < 10)
        b = np.flatnonzero(u > -18)
        delta = np.zeros_like(xyz)
        delta[a] = self.forearm(i, xyz[a], normal[a])
        delta[b] += self.hand(i, xyz[b], normal[b], w[b], distal[b])
        return delta


def colliders(a, base):
    """Split the held forearm proxy at each belly and move it before cloth integration."""
    t = a.take
    muscle = t.fibres
    tag = muscle.side
    elbow = t.at("Forearm" + tag)
    wrist = t.at("Wrist" + tag)
    from joints import point
    from sizing import CHART

    c = CHART[t.who]
    _, e, mid, end = np.asarray(c.arm) * c.unit
    # Find the held links by endpoints rather than relying on bone order.
    origin = point(t.world, elbow)
    tip = point(t.world, wrist)
    keep = ~(
        (length(base[:, :, :3] - origin[:, None]).max(0) < 1.0e-6)
        | (length(base[:, :, 4:7] - tip[:, None]).max(0) < 1.0e-6)
    )
    if keep.sum() != len(keep) - 2:
        raise ValueError("Ambiguous forearm obstacles")
    x = np.array([0.0, 0.19, 0.36, 0.53, 0.76, 1.0])
    extent = np.interp(x, [0.0, 0.53, 1.0], [0.926 * e, 0.8315 * mid, 0.979 * end])
    volumes = []
    increase = []
    for i in range(t.F):
        ctr = elbow[i] + x[:, None] * (wrist[i] - elbow[i])
        normal, back = muscle.directions(i, x)
        dist = (x[:, None] - muscle.center[i]) / (REST[:, 1] * muscle.lam[i])
        gain = smooth((1 - abs(dist)) / 0.72) * REST[:, 2] * (muscle.expansion[i] - 1.0)
        # Eccentric split of a non-circular envelope into variable-radius
        # sections. Its first angular moment gives the centreline offset.
        lift = gain * extent[:, None]
        drift = 0.68 * (
            (lift * normal).sum(1)[:, None] * muscle.base[i, :, 1]
            + (lift * back).sum(1)[:, None] * muscle.base[i, :, 2]
        )
        swell = 0.64 * lift.max(1) + 0.15 * lift.sum(1)
        increase.append(swell)
        p = point(t.world[i], ctr + drift)
        segments = np.column_stack((p, extent + swell))
        volumes.append(np.column_stack((segments[:-1], segments[1:])))
    a.muscle_radius_mm = float(1000 * np.max(increase))
    return np.concatenate((base[:, keep], volumes), axis=1)

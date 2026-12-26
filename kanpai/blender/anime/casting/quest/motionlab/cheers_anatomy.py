"""28d | Asymmetric wrist cross-sections on the moving subdivided skin.

Coordinates are actor-local mm. X travels distally, Y towards the index
finger and Z towards the back of the hand. Always deform before post contact.
"""

import numpy as np

from grip_contact import Pads, PRESSURE
from grip_muscles import Fibres, gauss
from joints import length, smooth, unit


class Carpus(Fibres):
    def __init__(self, t, forces):
        super().__init__(t, forces)
        self.name = t.who
        self.big = t.who == "Host"
        self.senior = t.who == "Senior"
        # Normalised anchor for each finger's first segment.
        self.roots = np.stack([t.at(f"Finger.{j}.1" + self.side) for j in range(2, 6)], axis=1)
        self.rays = unit(self.pips - self.roots)

    def wrist_profile(self, i, p, n):
        r = (p - 1000 * self.wrist[i]) / self.scale
        u = r @ self.axis[i]
        x = unit(self.axis[i] + self.palm[i, :, 0])
        y, z = self.base[i, :, 1], self.base[i, :, 2]
        d = r @ x
        depth = r @ z
        across = r @ y
        vy, vz = n @ y, n @ z
        grip, brake, lift, twist = self.recruit[i]
        active = 0.55 * grip + 0.45 * brake
        fade = smooth((d + 158) / 68) * smooth((69 - d) / 37)
        fade *= smooth((51 - abs(across)) / 15) * smooth((47 - abs(depth)) / 12)
        # The distal radial epiphysis sits farther forward. Let the small
        # dorsal head of the ulna peek up proximal to the little finger.
        radius = gauss(d + 6.9, 16.6) * smooth((vy - 0.14) / 0.75) * gauss(depth + 1, 18)
        ulna = (
            gauss(d + 14.6, 12.5)
            * smooth((0.51 * vz - 0.86 * vy - 0.35) / 0.55)
            * gauss(depth - 10, 12)
        )
        styloid = (1.10 + 0.61 * lift) * radius + (1.04 + 1.12 * active) * ulna
        # A short hollow at the thumb root. Carry the wrist tendon onto
        # the index metacarpal and soften it on the release.
        edge = smooth((vz + 0.69 * vy - 0.37) / 0.67)
        line = across - (13.4 + 0.21 * d + 2.0 * twist)
        hollow = edge * gauss(d - 15, 22.1) * gauss(line - 7.6, 7.6)
        track = gauss(line, 5.3) * gauss(d - 9, 46) * edge
        back = track * (0.42 + 0.96 * brake) - 0.98 * hollow
        # A soft crease on the inside of the bend, with a much shallower
        # secondary fold. Never carve a circumferential ring.
        line = d + 0.0094 * across**2 + 0.16 * across - 2.3 * grip
        crease = (
            0.37 * gauss(line + 6.9, 3.2) + gauss(line - 1.2, 3.9) - 0.38 * gauss(line - 6.5, 5.6)
        )
        crease *= (
            smooth((-vz - 0.08) / 0.86)
            * gauss(across, 24)
            * (0.45 + 0.51 * grip + 1.35 * self.flex[i])
        )
        # A broader, shallow section at the end of the radius. In the
        # cook's rolled sleeve, carry this taper far enough up the arm
        # that the wrist no longer reads as the end of a straight cylinder.
        if self.big:
            taper = (4.8 - 0.78 * active) * gauss(u + 5, 45) + 2.06 * gauss(u + 58, 63)
            width = (0.83 - 0.39 * lift) * gauss(d + 1, 31)
        elif self.senior:
            taper = (1.69 - 0.58 * active) * gauss(d - 1, 29)
            width = -0.13 * gauss(u + 12, 24)
        else:
            taper = (1.48 - 0.48 * active) * gauss(d + 1, 31)
            width = -0.52 * gauss(u + 13, 21)
        delta = n * (styloid + back - crease)[:, None]
        # Compress about the local axis, not along mesh normals. This
        # leaves the radial and ulnar silhouettes independent of thickness.
        delta -= (taper * np.tanh(depth / 17))[:, None] * z
        delta -= (width * np.tanh(across / 16))[:, None] * y
        return self.scale * delta * fade[:, None]

    def fingers(self, i, xyz, normal, w, distal):
        """Round the proximal cushions, leaving the post side for the solver."""
        amount = np.zeros(len(xyz))
        scale = self.scale
        for j, how in enumerate((0.87, 0.97, 1.0, 0.78)):
            k = np.flatnonzero(w[:, j + 2] > 0.012)
            root = self.roots[i, j]
            ray = self.rays[i, j]
            extent = 1000 * length(self.pips[i, j] - root) / scale
            q = (xyz[k] - 1000 * root) / scale
            u = q @ ray
            load = self.act[i, j + 3]
            toward = unit(np.cross(ray, self.palm[i, :, 1]))
            if toward @ self.palm[i, :, 2] < 0:
                toward = -toward
            show = smooth((normal[k] @ toward + 0.1) / 0.96)
            # A narrow neck between knuckle and pad. A little more mass
            # rolls away from the inside under pressure in the power digits.
            pad = gauss(u - 0.58 * extent, 0.38 * extent)
            root_pad = gauss(u - 1.8, 8.1)
            neck = gauss(u - 10.1, 6.5)
            shape = (0.5 + 0.54 * load) * pad + 0.85 * root_pad - 0.58 * neck
            amount[k] += how * shape * show * w[k, j + 2] * (1 - distal[k])
        return scale * normal * amount[:, None]

    def deform(self, i, xyz, normal, w, distal):
        delta = super().deform(i, xyz, normal, w, distal)
        u = (xyz - self.wrist[i] * 1000) @ self.axis[i] / self.scale
        k = np.flatnonzero((u > -183) & (u < 80) & (w[:, 0] > 0.001))
        mask = smooth(w[k, 0])
        delta[k] += mask[:, None] * self.wrist_profile(i, xyz[k], normal[k])
        delta += self.fingers(i, xyz, normal, w, distal)
        return delta


class Recoil(Pads):
    """Allow a loaded pad to spring back out of excessive contact.

    The old inward-only fit saturates at minimum indentation if an articulated
    knuckle is already too close. A second, bounded outward degree of freedom
    on each *actual* finger allows the contact area to fall on unloading.
    Pressure, tangential slip and the glass clearance use the same units
    and quadrature as the original solver.
    """

    def __init__(self, q, w, distal, r, tris, edges, scale):
        super().__init__(q, w, distal, r, tris, edges, scale)
        side = (self.groups >= 3)[:, None]
        self.skin = smooth(w[self.index, 2:] / 0.76) * side
        self.base_area = scale**1.43 * np.array([59.0, 54.0, 48.0 * max(1.0, scale**0.81), 47.0])

    def pressure(self, q, contact_force):
        p = super().pressure(q, contact_force)
        goal = self.base_area * (contact_force[3:, 0] / PRESSURE[3:]) ** (2 / 3)
        area = self.contact(p, area_only=True)[3:]
        if np.max(area - goal) <= 0:
            return p
        # The material under a web is shared. Keep a vertex's response
        # continuous through the weight transition between two phalanges.
        xy = p[:, :2]
        gap = length(xy) - self.r
        lift = unit(xy) * gauss(gap, 2.45 * self.scale)[:, None]

        def expand(d):
            trial = p.copy()
            trial[:, :2] += lift * (self.skin @ d)[:, None]
            return trial

        # Keep a finite restoring stiffness so a large increase in load
        # cannot pull an entire digit off the post on a single tick.
        lo = np.zeros(4)
        hi = np.full(4, 0.31)
        for _ in range(8):
            mid = (hi + lo) * 0.5
            contact = self.contact(expand(mid), area_only=True)[3:]
            excess = contact - goal - 6.0 * mid
            lo = np.where(excess > 0, mid, lo)
            hi = np.where(excess > 0, hi, mid)
        return expand(lo)

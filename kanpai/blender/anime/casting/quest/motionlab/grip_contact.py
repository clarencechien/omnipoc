"""Lagrangian grip pads, tangential compliance and triangle contact quadrature."""

import numpy as np

from joints import dot, length, smooth, unit

# Seven positive triangle samples. Integrate a soft contact band around
# the post instead of counting vertices on meshes of unequal density.
QUAD = np.array(
    [
        [1 / 3, 1 / 3, 1 / 3],
        [0.6, 0.2, 0.2],
        [0.2, 0.6, 0.2],
        [0.2, 0.2, 0.6],
        [0.125, 0.4375, 0.4375],
        [0.4375, 0.125, 0.4375],
        [0.4375, 0.4375, 0.125],
    ]
)
PRESSURE = np.array([30, 60, 11, 34, 30, 17, 8.0])


def project_lines(xy, links, r):
    """Project the most deeply embedded points on the linear triangle chords."""
    a, b = links.T
    normal = unit(xy)
    radius = r + 0.066
    xy = np.maximum(length(xy), radius)[:, None] * normal
    for _ in range(6):
        da = xy[a]
        ab = xy[b] - da
        u = np.clip(-dot(da, ab) / np.maximum(1.0e-9, dot(ab, ab)), 0, 1)
        under = radius - length(da + ab * u[:, None])
        ix = under > 0.00015
        if not ix.any():
            break
        push = np.zeros(len(xy))
        for j in a, b:
            np.maximum.at(push, j[ix], 1.055 * under[ix])
        xy += normal * push[:, None]
    return xy


class Pads:
    def __init__(self, q, w, distal, r, tris, edges, scale):
        self.scale = scale
        self.r = r
        gap = length(q[:, :2]) - r
        group = w.argmax(1)
        labels = group + 1
        labels[(group == 0) & (q[:, 2] > 0)] = 0
        # The lower counter-bearing is fixed on the hypothenar pad. A
        # global nearest palm vertex would always select the index side.
        penalty = 0.013 * ((q[:, 2] + 27.0 * scale) / scale) ** 2
        search = gap + np.where(labels == 1, penalty, 0.0)
        seeds = np.array(
            [np.flatnonzero(labels == k)[search[labels == k].argmin()] for k in range(7)]
        )
        widths = np.array([14.1, 16.8, 11.3, 10.2, 10.6, 9.7, 8.6])
        depth = np.array([13.5, 20.6, 10.3, 9.2, 9.8, 9.3, 8.0])
        influence = []
        for i, j in enumerate(seeds):
            d = (q - q[j]) / scale
            j0 = max(0, i - 1)
            soft = smooth((w[:, j0] - 0.035) / 0.76)
            place = np.exp(-dot(d[:, :2], d[:, :2]) / widths[i] ** 2 - (d[:, 2] / depth[i]) ** 2)
            # Include the neighbouring web but not the other side of the
            # grasp. Blending across a free air gap gives sticky fingertips.
            place *= 0.095 + 0.905 * soft
            if i >= 2:
                place *= 1.0 - 0.36 * smooth((distal - 0.55) / 0.43) * smooth((gap - 2.0) / 3.0)
            influence.append(place / place[j])
        field = np.stack(influence, axis=1)
        # Open the support region only within the same digit. Broad
        # pressure on a fingertip must not travel across the air beside it.
        local = smooth((w[:, [0, 0, 1, 2, 3, 4, 5]] - 0.22) / 0.5)
        field += local * (field ** [1.0, 1.0, 0.66, 0.56, 0.47, 0.76, 0.78] - field)
        chosen = (np.max(field, axis=1) > 0.0005) | (gap < 8.5)
        use = edges[(np.min(gap[edges], axis=1) < 8.0)]
        use_tris = tris[np.min(gap[tris], axis=1) < 7.8]
        chosen[use] = True
        chosen[use_tris] = True
        self.index = np.flatnonzero(chosen)
        rename = np.cumsum(chosen) - 1
        self.links = rename[use]
        self.tris = rename[use_tris]
        self.seeds = rename[seeds]
        self.field = np.clip(field[self.index], 0.0, 1.0)
        # A proximal little-finger web carries the hypothenar reaction,
        # not the opposing distal phalanx. Keep the two sides of the post
        # separate even where armature weights assign both to the digit.
        sign = np.sign(q[seeds[4], 0])
        behind = (q[:, 0] * sign < -0.29 * r) & (group > 1)
        labels[behind & (q[:, 2] < 0)] = 1
        labels[behind & (q[:, 2] >= 0)] = 0
        self.groups = labels[self.index]
        self.faces = np.sort(labels[use_tris], axis=1)[:, 1]
        self.lane = self.field / np.maximum(self.field.sum(1, keepdims=True), 0.005)
        self.neighbours = self.relaxer()

    def relaxer(self):
        # Isotropic surface springs soften the boundary between two pads.
        # The graph is kept fixed for the full animation.
        a, b = self.links.T
        ix, adj = np.r_[a, b], np.r_[b, a]
        return ix, adj, np.maximum(1.0, np.bincount(ix, minlength=len(self.index)))

    def contact(self, p, area_only=False):
        tri = p[self.tris]
        pa, pb, pc = tri.transpose(1, 0, 2)
        area = 0.5 * length(np.cross(pb - pa, pc - pa))
        points = QUAD @ tri
        gap = length(points[:, :, :2]) - self.r
        # Effective contact area from a smooth quadrature window. Nearly
        # touching patches are counted at their physical scale in mm^2.
        fraction = smooth((0.52 - gap) / 0.37) / len(QUAD)
        load = area * fraction.sum(1)
        count = np.bincount(self.faces, load, minlength=7)
        if area_only:
            return count
        m = (points * fraction[:, :, None]).sum(1) * area[:, None]
        if count.min() <= 0.01:
            raise ValueError(("No load-bearing triangle", count))
        centres = (
            np.stack([np.bincount(self.faces, v, minlength=7) for v in m.T], 1) / count[:, None]
        )
        centres[:, :2] = unit(centres[:, :2]) * self.r
        return centres, count

    def pressure(self, q, contact_force):
        p = q[self.index].copy()
        r, scale = self.r, self.scale
        gap = length(p[:, :2]) - r
        # Compliant Hertz-like indentation and a short displaced rim.
        # N^(2/3) is a shaping law, not a calibrated tissue modulus.
        normal = contact_force[:, 0]
        squeeze = (normal / PRESSURE) ** (2.0 / 3.0)
        target = (
            scale**1.43
            * squeeze
            * np.array([102.0, 121.0, 28.8, 59.0, 54.0, 48.0 * max(1.0, scale**0.81), 47.0])
        )
        depth = scale * squeeze * np.array([1.35, 2.05, 1.72, 2.84, 3.18, 1.77, 1.08])
        slack = np.maximum(gap[self.seeds], 0.0)
        patch = self.field
        # Small tangential displacement opposite the force on the mug.
        # The end of the post cannot act as a frictionless hinge.
        traction = self.lane @ (-contact_force[:, 1:] / normal[:, None])
        shear = (0.76 * scale * patch.max(1))[:, None] * traction
        xy = p[:, :2]
        toward = -unit(xy)
        tangent = toward[:, ::-1] * [-1.0, 1.0]
        xy += tangent * shear[:, 0:1]
        p[:, 2] += shear[:, 1]
        # Where flesh meets the glass, redistribute some of the indentation
        # toward the periphery. Restrict it to the same connected skin.
        collar = (4.0 * patch * (1.0 - patch)) * np.exp(-(((gap - 4.3) / 2.4) ** 2))[:, None]
        ix, adj, degree = self.neighbours
        radial = unit(xy)

        def press(d):
            draw = (patch * (slack + d)[None, :]).max(1)
            fill = collar @ (np.minimum(d, 2.0 * scale) * 0.19)
            correction = fill - draw
            constraint = np.maximum(correction, 0.078 - gap)
            for _ in range(4):
                near = np.bincount(ix, constraint[adj], minlength=len(p)) / degree
                constraint = np.maximum(0.73 * correction + 0.27 * near, 0.078 - gap)
            moved = p.copy()
            moved[:, :2] = project_lines(xy + radial * constraint[:, None], self.links, r)
            return moved

        # Correct the contact footprint on the actual triangles. A pad can
        # rest on a sparsely sampled chord and still have near-zero area.
        # Regularize the area match by the elastic indentation, and limit
        # travel so the skin cannot swallow the nail or a neighbouring web.
        def residual(d):
            return self.contact(press(d), area_only=True) - target + 1.12 * (d - depth)

        lo = np.full(7, 0.19) * scale
        hi = np.array([2.7, 3.65, 3.3, 6.85, 7.15, 4.0, 4.05]) * scale
        lower = residual(lo)
        upper = residual(hi)
        for _ in range(7):
            mid = (lo + hi) * 0.5
            error = residual(mid)
            mask = error < 0.0
            lo = np.where(mask, mid, lo)
            lower = np.where(mask, error, lower)
            hi = np.where(mask, hi, mid)
            upper = np.where(mask, upper, error)
        blend = np.clip(-lower / np.maximum(upper - lower, 1.0e-6), 0.0, 1.0)
        return press(lo + (hi - lo) * blend)

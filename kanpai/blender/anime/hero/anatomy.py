"""Continuous head surface with concentric eye and lip topology."""

from math import pi
import numpy as np
from forms import grid
from dataclasses import dataclass


@dataclass
class Pose:
    smile: float = 0.52
    jaw: float = 0
    upper: float = 0
    purse: float = 0
    wide: float = 0
    blink: float = 0
    brow: float = 0.25
    skew: float = 0.6
    gaze: float = 0
    up: float = 0.04


# z, half breadth, front plane, occiput. Coordinates follow the three design views.
profile = np.array(
    [
        (-263, 3, -124, -118),
        (-259, 40, -143, -96),
        (-247, 71, -160, -49),
        (-225, 99, -166, 15),
        (-194, 130, -165, 61),
        (-160, 151, -161, 99),
        (-123, 165, -161, 128),
        (-76, 170, -163, 152),
        (-34, 169, -163, 170),
        (4, 164, -163, 185),
        (55, 166, -174, 192),
        (108, 164, -167, 184),
        (155, 151, -148, 167),
        (198, 128, -115, 145),
        (232, 74, -67, 94),
        (248, 2, 6, 10),
    ]
)
N = 240
Z = np.arange(-263, 249, 3)


def gauss(x):
    return np.exp(-x * x)


def planes(x, z, p):
    a = abs(x)

    def g(cx, cz, rx, rz):
        return gauss((a - cx) / rx) * gauss((z - cz) / rz)

    # Nose, alar groove, nostril and columella
    y = -13 * g(0, -32, 22, 72) - 33 * g(0, -83, 37, 32) - 21 * g(30, -89, 15, 17)
    y += 6 * g(19, -99, 10, 6) + 4 * g(45, -94, 7, 14) - 7 * g(0, -104, 8, 10)
    y += 10 * g(66, 0, 46, 32) - 9 * g(67, 42, 54, 22)
    y -= (16 + 11 * p.smile) * g(99, -68 + 21 * p.smile, 53, 45)
    y -= 7 * g(26, -138, 55, 35) + 5 * g(0, -217, 51, 33)
    y += 5 * g(0, -178, 41, 13) + 2 * g(0, -121, 6, 13)
    y += (0.7 + 3.1 * p.smile) * g(57 - 0.58 * (z + 110), -114, 8, 27)
    y += (2 + 6 * p.smile) * g(77, -128 + 12 * p.smile, 10, 13)
    y -= (1 + 1.9 * p.brow) * g(16, 53, 9, 25)
    y += 2.6 * p.smile * g(109, -26 + (0.19 * (a - 94)), 20, 2.4)
    y += 1.6 * p.brow * g(9, 59, 4, 29)
    y += 0.8 * p.brow * g(0, 85 - 0.001 * x * x, 87, 3)
    return y


def section(z):
    t, w, f, b = profile.T

    def interp(q):
        j = (np.searchsorted(t, z) - 1).clip(0, len(t) - 2)
        h = t[j + 1] - t[j]
        u = ((z - t[j]) / h).clip(0, 1)
        m = np.gradient(q, t)
        return (
            q[j]
            + (q[j + 1] - q[j]) * u * u * (3 - 2 * u)
            + h * u * (1 - u) * (m[j] * (1 - u) - m[j + 1] * u)
        )

    return interp(w), interp(f), interp(b)


def front(x, z, p):
    w, f, b = section(z)
    return (f + b) / 2 - (b - f) / 2 * np.maximum(0, 1 - (x / w) ** 2) ** 0.385 + planes(x, z, p)


def hinge(x, z, p):
    return np.clip((-z - 108) / 99, 0, 1) * np.clip((162 - abs(x)) / 66, 0, 1) * p.jaw


def surface(p):
    z = Z[:, None] + np.zeros(N)
    angle = np.arange(N) * 2 * pi / N
    w, f, b = section(z)
    x = w * np.sin(angle)
    c = np.cos(angle)
    y = (b + f) / 2 + (b - f) / 2 * np.where(c > 0, -np.maximum(0, c) ** 0.77, -c)
    y += planes(x, z, p) * np.clip(c * 3, 0, 1)
    h = hinge(x, z, p) * np.clip(-y * 0.014, 0, 1)
    return np.stack((x, y + 11 * h, z - 26 * h), axis=2)


def eyeborder(p, s, t):
    u = np.cos(t)
    v = np.sin(t)
    # Inner and outer canthi stay fixed. The lid margins meet over the globe.
    a = u * s
    top = 28 * (1 - 0.19 * p.smile) * (1 - 0.106 * p.skew * s)
    low = 18.3 - 15.6 * p.smile
    z = (
        1.2 * a
        - 2
        + p.smile * 1.75
        + (1 - p.blink) * np.where(v > 0, top, low) * v * abs(v) ** 0.25
    )
    z += p.blink * (11 * p.smile - 5) * (1 - u * u)
    x = s * 66 + u * 36.8
    return x, z


def lipborder(p, t):
    u = np.cos(t)
    v = np.sin(t)
    a = abs(u)
    w = 49 + 18 * p.smile + 6 * p.wide - 20 * p.purse
    x = u * w
    z = -146 + (1.8 + 18 * p.smile - 6 * p.purse) * a**2.65 + 4.3 * p.skew * u
    z += 1.5 * gauss((a - 0.30) / 0.21) * abs(v)
    z += np.where(v > 0, (p.upper * 13 + 5 * p.jaw) * v, 41 * p.jaw * v) * abs(v) ** (
        0.32 - 0.21 * p.purse
    )
    return x, z


def lower_face(z):
    # Move the mouth, teeth and chin closer to the eye line together.
    return z + 0.20 * np.maximum(-z - 39, 0)


def shell(p, layout=False):
    body = surface(p)
    h, n = body.shape[:2]
    verts = [body.reshape(-1, 3)]
    keep = np.ones((h - 1, n), bool)
    tags = [np.zeros((h * n, 3))]
    facets = []
    seams = {}

    def ix(i, j):
        return i * n + j % n

    for s, mid, rx, cz, rz in [(-1, -17, 14, 1, 15), (1, 17, 14, 1, 15), (0, 0, 25, -150, 17)]:
        center = int(np.argmin(abs(Z - cz)))
        lo, hi = center - rz, center + rz
        l, r = mid - rx, mid + rx
        keep[lo:hi, np.arange(l, r) % n] = False
        edge = (
            [ix(i, r) for i in range(center, hi)]
            + [ix(hi, j) for j in range(r, l, -1)]
            + [ix(i, l) for i in range(hi, lo, -1)]
            + [ix(lo, j) for j in range(l, r)]
            + [ix(i, r) for i in range(lo, center)]
        )
        outer = verts[0][edge]
        k = len(edge)
        t = np.arange(k) * (2 * pi / k)
        u, v = np.cos(t), np.sin(t)
        steps = [
            0,
            0.072,
            0.16,
            0.27,
            0.38,
            0.49,
            0.58,
            0.66,
            0.74,
            0.80,
            0.85,
            0.89,
            0.925,
            0.95,
            0.971,
            0.987,
            1,
        ]
        x, z = eyeborder(p, s, t) if s else lipborder(p, t)
        px = outer[:, 0]
        pz = Z[np.array(edge) // n].astype(float)
        for q in steps[1:]:
            X = x * q + px * (1 - q)
            H = z * q + pz * (1 - q)
            Y = front(X, H, p)
            if s:
                sphere = -120 - np.sqrt(np.maximum(0.01, 43.3**2 - (X - s * 66) ** 2 - H**2))
                # Soft max of orbital fat and the globe's supporting surface.
                Y = 0.5 * (Y + sphere - 3 - np.sqrt((Y - sphere + 3) ** 2 + 25))
                margin = -120 - np.sqrt(43.3**2 - (x - s * 66) ** 2 - z**2) - 0.38
                blend = np.clip((q - 0.78) / 0.22, 0, 1)
                Y = Y * (1 - blend) + np.minimum(Y, margin) * blend
                Y += (margin - Y) * np.clip((q - 0.925) / 0.075, 0, 1) ** 2
                Y += (
                    gauss((q - 0.61) / 0.089)
                    * abs(v)
                    * np.where(v > 0, 3.7, 1.8)
                    * (1 - 0.7 * p.blink)
                )
                Y -= gauss((q - 0.86) / 0.094) * abs(v) * np.where(v > 0, 1.85, 3.1)
                tag = np.stack(
                    [np.zeros(k), gauss((q - 0.96) / 0.1) * abs(v), np.zeros(k)], axis=1
                )
            else:
                # Remap the perioral rings for an even vermilion width at a full gape.
                baseZ = lipborder(Pose(smile=p.smile, skew=p.skew), t)[1]
                unposed = pz * (1 - q) + baseZ * q
                rest_depth = front(X, unposed, p)
                dh = hinge(px, pz, p)
                H = unposed + (z - baseZ) * q - 26 * dh * (1 - q)
                Y = rest_depth + 11 * dh * (1 - q) + 5 * p.jaw * np.maximum(-v, 0) * q
                Y -= (4 + 10 * p.purse) * q * q
                Y -= (
                    gauss((q - 0.878) / 0.088) * (0.22 + 0.78 * abs(v)) * np.where(v > 0, 5.3, 7.1)
                )
                Y += 6.6 * gauss((q - 1) / 0.034)
                Y += p.smile * 2.8 * abs(u) ** 5 * q
                tag = np.stack(
                    [
                        np.clip((q - 0.75) * 6, 0, 1) * (0.68 + 0.32 * abs(v)),
                        np.zeros(k),
                        q * abs(v),
                    ],
                    axis=1,
                )
            pts = np.stack([X, Y, H], axis=1)
            start = sum(len(row) for row in verts)
            inner = np.arange(start, start + k)
            if layout:
                facets.extend(
                    np.stack([edge, np.roll(edge, -1), np.roll(inner, -1), inner], axis=1).tolist()
                )
            verts.append(pts)
            tags.append(tag)
            edge = inner
        seams[s] = pts
    if layout:
        facets.extend(np.array(grid(h, n))[keep.ravel()].tolist())
    mesh = np.concatenate(verts)
    mesh[:, 2] = lower_face(mesh[:, 2])
    seams[0][:, 2] = lower_face(seams[0][:, 2])
    return mesh, facets, np.concatenate(tags), seams


def makeup(xyz, tags):
    x, y, z = xyz.T

    def spot(cx, cz, sx, sz):
        return gauss((abs(x) - cx) / sx) * gauss((z - cz) / sz) * np.clip(-y / 110, 0, 1)

    rgb = np.ones_like(xyz) * [0.68, 0.334, 0.19]

    def tint(mask, c):
        rgb[:] *= 1 - mask[:, None] * (1 - np.array(c))

    tint(spot(103, -53, 56, 38), [1.16, 0.61, 0.72])
    tint(spot(0, -80, 44, 43), [1.05, 0.7, 0.72])
    tint(spot(66, 8, 55, 37), [0.84, 0.71, 0.67])
    tint(spot(88, -26, 50, 13), [0.95, 0.85, 0.84])
    tint(spot(24, -85, 15, 7), [0.28, 0.15, 0.12])
    tint(spot(0, -223, 112, 53), [0.88, 0.83, 0.84])
    tint(spot(0, -125, 69, 14), [0.94, 0.88, 0.89])
    tint(tags[:, 1], [0.99, 0.65, 0.68])
    tint(tags[:, 0], [0.83, 0.436, 0.48])
    tint(spot(72, -107, 11, 15), [0.75, 0.63, 0.62])
    return rgb

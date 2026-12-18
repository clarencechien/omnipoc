"""Small mesh tools for stylised characters and set dressing."""

from math import sin, cos, pi
import bpy
from mathutils import Vector
from model import obj, ZERO


def pigment(c):
    mat = bpy.data.materials.get(hex(c))
    if not mat:
        mat = bpy.data.materials.new(hex(c))
        mat.diffuse_color = (*[(((c >> i) & 255) / 255) ** 2.15 for i in (16, 8, 0)], 1)
    return mat


def mesh(p, name, points, faces, c, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.materials.append(pigment(c))
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    data.update()
    return obj(name, ZERO, p, data)


def surface(p, name, rings, c, caps=True):
    n = len(rings[0])
    points = [pt for row in rings for pt in row]
    faces = []
    for j in range(len(rings) - 1):
        for k in range(n):
            a, b = j * n + k, j * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    if caps:
        faces += [tuple(reversed(range(n))), tuple(range(len(points) - n, len(points)))]
    return mesh(p, name, points, faces, c)


def lathe(p, name, c, rows, n=28):
    # rings of (height, x radius, y radius, optional y offset)
    angles = [2 * pi * i / n for i in range(n)]
    rings = [
        [(r[1] * cos(a), r[2] * sin(a) + (r[3] if len(r) > 3 else 0), r[0]) for a in angles]
        for r in rows
    ]
    return surface(p, name, rings, c)


def disc(p, name, c, profile, n=28):
    return lathe(p, name, c, [(z, r, r) for z, r in profile], n)


def strip(p, c, pts, r=0.005, name="Trim", n=7, steps=3):
    # A tapered Catmull-Rom sweep with parallel transport.
    path = [Vector(q if len(q) == 4 else (*q, r)) for q in pts]
    pad = path[:1] + path + path[-1:]
    samples = []
    for a, b, d, e in zip(pad, pad[1:], pad[2:], pad[3:]):
        for j in range(steps):
            u = j / steps
            samples.append(
                b
                + 0.5
                * u
                * ((d - a) + u * ((2 * a - 5 * b + 4 * d - e) + u * (3 * b - 3 * d + e - a)))
            )
    samples.append(path[-1])
    rings = []
    for j, q in enumerate(samples):
        v = (samples[min(j + 1, len(samples) - 1)] - samples[max(j - 1, 0)]).xyz.normalized()
        x = v.orthogonal().normalized() if j == 0 else (x - x.project(v)).normalized()
        y = v.cross(x)
        rings.append(
            [
                q.xyz + max(0.0001, q.w) * (x * cos(2 * pi * k / n) + y * sin(2 * pi * k / n))
                for k in range(n)
            ]
        )
    return surface(p, name, rings, c)


def patch(p, c, points, name="Fold"):
    return mesh(p, name, points, [tuple(range(len(points)))], c, False)


def hoop(p, at, r, tube, c, name="Trim", n=32):
    o = disc(
        p, name, c, [(tube * sin(j * pi / 4), r + tube * cos(j * pi / 4)) for j in range(9)], n
    )
    o.location = at
    return o

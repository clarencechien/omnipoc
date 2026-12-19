"""Personalize the five supporting faces without breaking their original performance."""

import bpy
import numpy as np
from cast3d import coordinates, family, strands
from forms import material
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Jaw taper, chin length, brow attitude, iris factor, hair in linear color
CAST = {
    "Junior": (0.169, 0.046, -0.082, 1.13, (0.225, 0.049, 0.027)),
    "Senior": (0.052, 0.078, 0.041, 0.98, (0.69, 0.485, 0.32)),
    "Bob": (0.134, 0.035, 0.024, 1.14, (0.087, 0.031, 0.028)),
    "Pony": (0.104, 0.055, -0.04, 1.1, (0.11, 0.048, 0.03)),
    "Host": (0.032, 0.069, 0.056, 1.04, (0.105, 0.049, 0.035)),
}


def sculpt(face, taper, chin):
    data = face.data

    def change(pts):
        x, y, z = pts.T
        # Preserve the animated mouth aperture and the insertion of the nose.
        side = np.clip((abs(x) - 0.064) / 0.066, 0, 1)
        x *= 1 - taper * side**1.5 * np.clip((-z - 0.024) / 0.133, 0, 1)
        z -= chin * np.maximum(-z - 0.138, 0)
        y -= 0.0048 * np.exp(-(((abs(x) - 0.093) / 0.045) ** 2) - ((z + 0.055) / 0.037) ** 2)
        return pts

    data.vertices.foreach_set("co", change(coordinates(data)).ravel())
    for k in data.shape_keys.key_blocks:
        pts = np.empty((len(k.data), 3), "f")
        k.data.foreach_get("co", pts.ravel())
        k.data.foreach_set("co", change(pts).ravel())
    data.update()


def topcoat(head, who, lib, sc):
    # Trace the actual surface comb field. Host uses individual shaped locks.
    rng = np.random.default_rng(319)
    locks = [o for o in head.children_recursive if family(o) == "Tress"]
    paths = []
    cap = next((o for o in head.children_recursive if family(o) == "Coiffure"), None)
    if cap:
        pts = coordinates(cap.data)
        vec = np.empty_like(pts)
        cap.data.attributes["Comb"].data.foreach_get("vector", vec.ravel())
        faces = [p.vertices[:] for p in cap.data.polygons]
        tree = BVHTree.FromPolygons(pts, faces)
        for idx in rng.choice(len(pts), 540, replace=False):
            if len(paths) >= 275:
                break
            base = Vector(pts[idx])
            path = []
            direction = Vector(vec[idx]).normalized()
            if direction.z > 0.28:
                direction.negate()
            lift = rng.uniform(0.0018, 0.006)
            for i in range(11):
                hit = tree.find_nearest(base)
                if not hit or hit[3] > 0.012:
                    break
                co, n, idx, _ = hit
                path.append(tuple(co + n * (0.00064 + lift * np.sin(i * np.pi / 10))))
                tangent = Vector(vec[faces[idx][0]]).normalized()
                if tangent.dot(direction) < 0:
                    tangent.negate()
                direction = direction.lerp(tangent, 0.26)
                direction = (direction - n * n.dot(direction)).normalized()
                base = co + direction * 0.0086
            if len(path) == 11:
                paths.append(path)
        parent = cap.parent
    else:
        parent = locks[0].parent
        for o in locks:
            rings = coordinates(o.data).reshape(-1, 10, 3)
            for _ in range(14):
                k = rng.integers(0, 10)
                paths.append(rings[np.linspace(0, len(rings) - 1, 11).astype(int), k] * 1.012)
    assert len(paths) > 60
    return strands(
        sc, parent, np.array(paths), material(who + " hair", CAST[who][4]), lib, who, False
    )


def colleagues(sc, lib):
    report = {}
    for who, (taper, chin, attitude, iris, _) in CAST.items():
        head = sc.objects.get(who + ".Head")
        if not head:
            continue
        sc.frame_set(1)
        for o in head.children_recursive:
            tag = family(o)
            if tag == "Face":
                sculpt(o, taper, chin)
            if tag == "Sclera" and "optics" in o:
                o["eye_size"] = iris
            if tag == "Brow":
                o.delta_rotation_euler.y = attitude * (1 if o.location.x > 0 else -1)
                o.delta_location.z = 0.004 if who != "Senior" else 0.002
            if tag == "Portrait":
                o.scale.x *= 0.974 if who != "Host" else 1.018
            if tag == "Coiffure":
                o["look"] = 25
        report[who] = topcoat(head, who, lib, sc)
    return report

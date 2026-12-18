"""One continuous hair envelope bound to moving guide samples, in head coordinates."""

import numpy as np
from mathutils.kdtree import KDTree
from craft import mesh
from cast import CAST


def surface_net(sdf, origin, step):
    # Place one vertex at the mean of edge crossings in each occupied voxel.
    shape = np.array(sdf.shape) - 1
    coord = np.zeros((*shape, 3), "f")
    weight = np.zeros(shape, "f")
    quads = []
    axes = np.eye(3, dtype=int)
    for i in range(3):
        edge = axes[i]
        u, v = axes[(i + 1) % 3], axes[(i + 2) % 3]
        lower = tuple(slice(0, s - e + 1) for s, e in zip(shape, edge))
        upper = tuple(slice(e, None) for e in edge)
        a, b = sdf[lower], sdf[upper]
        ijk = np.argwhere((a < 0) != (b < 0))
        start = a[tuple(ijk.T)]
        end = b[tuple(ijk.T)]
        pts = ijk + edge * (start / (start - end))[:, None]
        blocks = ijk[:, None] - np.array([u + v, v, u * 0, u])
        blocks[start > 0] = blocks[start > 0, ::-1, :]
        for block in blocks.transpose(1, 0, 2):
            coord[tuple(block.T)] += pts
            weight[tuple(block.T)] += 1
        quads.append(blocks)
    valid = weight > 0
    ids = np.full(shape, -1, dtype=int)
    ids[valid] = np.arange(valid.sum())
    faces = ids[tuple(np.concatenate(quads).transpose(2, 0, 1))]
    pts = origin + step * (coord[valid] / weight[valid, None])
    # Tangential relaxation removes voxel contours without shrinking the silhouette.
    for k in (0.42, -0.43, 0.38, -0.39, 0.41):
        delta = np.zeros_like(pts)
        total = np.zeros(len(pts))
        for i in range(4):
            np.add.at(delta, faces[:, i], pts[faces[:, i - 1]] + pts[faces[:, (i + 1) % 4]])
            np.add.at(total, faces[:, i], 2)
        pts += k * (delta / total[:, None] - pts)
    return pts, faces


def skin(a, locks, centers, motion):
    root = locks[0][0].parent
    # Leave tied ribbons and ponytail free ends articulated independently.
    if a.who == "Host":
        return
    step = 0.0054
    origin = np.array([-0.27, -0.28, -0.37])
    dims = np.array([102, 108, 133])
    x, y, z = np.ogrid[: dims[0], : dims[1], : dims[2]]
    x = x * step + origin[0]
    y = y * step + origin[1] - 0.014
    z = z * step + origin[2]
    r = np.sqrt((x / 0.188) ** 2 + (y / 0.199) ** 2)
    height = -0.15 + 0.251 * np.maximum(0, -y / 0.185) ** 2.95
    if a.who == "Bob":
        height -= 0.078
    field = np.maximum((np.sqrt(r * r + ((z - 0.047) / 0.228) ** 2) - 1) * 0.18, height - z)
    # Clear the face, ears and nape.
    field = np.maximum(field, (-y - 0.064) * 1.45 - z - 0.11)
    field = np.maximum(field, 0.077 - z - 0.40 * (y + 0.174) - 2.55 * abs(x) ** 1.6)
    field = np.maximum(field, -z - 0.135)
    if a.who == "Lead":
        field = np.maximum(field, 0.144 - z - 3.97 * (x - 0.033) ** 2 - 1.13 * (y + 0.17))
        # Connect the quiff to the temple and skull without cutting a hole at the part.
        for cx, cy, cz, rx, ry, rz in [
            (-0.071, -0.102, 0.147, 0.122, 0.086, 0.083),
            (-0.137, -0.061, 0.111, 0.066, 0.086, 0.079),
            (-0.096, -0.091, 0.156, 0.079, 0.094, 0.086),
            (0.063, -0.082, 0.153, 0.113, 0.072, 0.069),
        ]:
            core = (
                np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2) - 1.0
            )
            core *= min(rx, ry, rz)
            field = np.minimum(field, core) - np.maximum(0, 0.026 - abs(core - field)) ** 2 / 0.104
    lookup = KDTree(centers.size // 3)
    for k, (o, start, end, _) in enumerate(locks):
        if o.parent != root:
            continue
        rows = np.array([v.co[:] for v in o.data.vertices]).reshape(-1, 10, 3)
        axis = rows.mean(1)
        w = np.max(np.linalg.norm(rows - axis[:, None], axis=2), axis=1)
        if w.max() < 0.0065:
            continue
        o.hide_render = True
        o.hide_set(True)
        for j, point in enumerate(centers[k]):
            lookup.insert(point, k * centers.shape[1] + j)
        for point, width in zip(axis, w):
            radius = max(0.001, width * 0.69)
            pad = radius + 0.016
            low = np.maximum(0, np.floor((point - pad - origin) / step).astype(int))
            high = np.minimum(dims, np.ceil((point + pad - origin) / step).astype(int) + 1)
            region = tuple(slice(i, j) for i, j in zip(low, high))
            if np.any(low >= high):
                continue
            local = field[region]
            X = x[region[0]] - point[0]
            Y = y[:, region[1]] + 0.014 - point[1]
            Z = z[:, :, region[2]] - point[2]
            # A polynomial smooth union fills cracks between neighbouring partings.
            normal = point - [0, 0.009, 0.035]
            normal /= np.linalg.norm(normal)
            dist = (
                np.sqrt(
                    X * X
                    + Y * Y
                    + Z * Z
                    + 0.63 * (normal[0] * X + normal[1] * Y + normal[2] * Z) ** 2
                )
                - radius
            )
            blend = np.maximum(0, 0.011 - abs(local - dist))
            local[:] = np.minimum(local, dist) - blend * blend / (4 * 0.011)
    lookup.balance()
    # Low pass the field before extracting the skin to suppress sampling ripples.
    for _ in range(4):
        for dim in range(3):
            field = 0.5 * field + 0.25 * (np.roll(field, 1, dim) + np.roll(field, -1, dim))
    for child in root.children:
        if child.name.split(".")[0] == "Hair":
            child.hide_render = True
            child.hide_set(True)
    for dim in range(3):
        boundary = field.swapaxes(0, dim)
        boundary[0] = boundary[-1] = 0.01
    pts, faces = surface_net(field, origin, step)
    shell = mesh(root, "Coiffure", pts, faces, CAST[a.who][1])
    sample = np.array([[(i, d) for _, i, d in lookup.find_n(p, 7)] for p in pts])
    idx = sample[:, :, 0].astype(int)
    dist = sample[:, :, 1]
    weights = np.exp(-(((dist - dist[:, :1]) / 0.017) ** 2))
    weights = weights / weights.sum(1, keepdims=True) * np.exp(-((dist[:, :1] / 0.065) ** 2))
    tangent = np.gradient(centers, axis=1).reshape(-1, 3)
    guide = np.einsum("ij,ijk->ik", weights, tangent[idx])
    guide /= np.maximum(1.0e-7, np.linalg.norm(guide, axis=1, keepdims=True))
    attr = shell.data.attributes.new(name="Comb", type="FLOAT_VECTOR", domain="POINT")
    attr.data.foreach_set("vector", guide.astype("f").ravel())
    shell.shape_key_add(name="Root")
    flat = motion.reshape(len(motion), -1)
    ev, axes = np.linalg.eigh(flat @ flat.T)
    modes = []
    for j, curve in enumerate(axes.T[::-1][:6]):
        curve = curve / max(abs(curve))
        mode = (curve @ flat / (curve @ curve)).reshape(-1, 3)
        key = shell.shape_key_add(name=f"Groom {j+1}", from_mix=False)
        key.slider_min = -1
        warped = pts + np.einsum("ij,ijk->ik", weights, mode[idx])
        modes.append((curve, warped - pts))
        key.data.foreach_set("co", warped.astype("f").ravel())
        for f, weight in enumerate(curve, 1):
            key.value = weight
            key.keyframe_insert("value", frame=f)
    shell["retained_energy"] = float(sum(ev[-6:]) / max(1e-12, sum(ev)))
    if a.who == "Lead":
        comb(shell, root, pts, faces, guide, modes)


def comb(shell, root, pts, faces, guide, modes):
    """Trace tapering ribbons over the moving scalp, with sparse loose ends."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from math import sin, cos, pi
    from random import Random

    rng = Random(9301)
    bvh = BVHTree.FromPolygons(pts, faces)
    # Precalculate a vertex normal and an oriented comb direction for each face.
    vectors = []
    for f in faces:
        u = Vector(pts[f].mean(axis=0))
        v = Vector(guide[f].mean(axis=0))
        x, y, z = u
        if y < -0.076 and z > 0.042:
            if x < 0.052:
                v = (
                    Vector((-0.82, 0.08, 1.35 * (x + 0.036) * 7 - 0.12)).normalized() * 0.71
                    + v * 0.29
                )
            else:
                v = Vector((0.57, 0.12, -0.7)).normalized() * 0.7 + v * 0.3
        else:
            v = Vector((x * 0.27, 0.27, -0.8)).normalized() * 0.55 + v * 0.45
        vectors.append(v)
    verts = []
    ribbon = []
    anchors = []
    tangent = []
    rngs = []
    for j in range(2350):
        index = rng.randrange(len(pts))
        pos = Vector(pts[index])
        if pos.z < -0.06 or (pos.y > 0 and j % 3) or pos.length < 0.155:
            continue
        width = rng.uniform(0.00031, 0.00094)
        flyaway = rng.random() < 0.096
        if flyaway:
            width *= 0.62
        lift = rng.uniform(0.004, 0.014) if flyaway else rng.uniform(0.00085, 0.0027)
        phase = rng.uniform(-0.86, 0.86)
        speed = rng.uniform(0.0028, 0.0068)
        tone = rng.uniform(-1.0, 1.0)
        prev = None
        for k in range(19):
            t = k / 18
            point, normal, face, distance = bvh.find_nearest(pos)
            if face is None or point.z < -0.099:
                break
            vec = vectors[face]
            if prev is not None:
                vec = prev * 0.79 + vec * 0.21
            travel = vec - normal * normal.dot(vec)
            if travel.length < 0.02:
                break
            travel.normalize()
            across = travel.cross(normal)
            path = (travel + across * (0.14 * phase + 0.025 * sin(6 * t))).normalized()
            if k and (point - base).length > speed * 1.8:
                break
            base = point
            prev = path
            crest = point + normal * (0.0003 + lift * sin(pi * t) ** 1.2)
            v = across * (width * sin(pi * t) ** 0.64)
            a = len(verts)
            verts.extend([tuple(crest + v), tuple(crest - v)])
            if k:
                ribbon.append((a - 2, a - 1, a + 1, a))
            anchors.extend([face, face])
            tangent.extend([tuple(path), tuple(path)])
            rngs.extend([tone, tone])
            pos = point + path * speed
    obj = mesh(root, "Hair fibres", verts, ribbon, CAST["Lead"][1])
    obj["filaments"] = len(verts) // 2 - len(ribbon)
    obj.data.attributes.new(name="Comb", type="FLOAT_VECTOR", domain="POINT").data.foreach_set(
        "vector", np.asarray(tangent, "f").ravel()
    )
    obj.data.attributes.new(name="Tint", type="FLOAT", domain="POINT").data.foreach_set(
        "value", np.array(rngs, "f")
    )
    obj.shape_key_add(name="Root")
    for j, (curve, mode) in enumerate(modes):
        key = obj.shape_key_add(name=f"Groom {j+1}", from_mix=False)
        key.slider_min = -1
        delta = mode[faces].mean(axis=1)[anchors]
        key.data.foreach_set("co", (verts + delta).astype("f").ravel())
        for f, weight in enumerate(curve, 1):
            key.value = weight
            key.keyframe_insert("value", frame=f)

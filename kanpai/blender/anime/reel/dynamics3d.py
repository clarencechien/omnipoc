"""Bind moving garment layers and groom guides in world space to the stage rig."""

import ctypes as C
import numpy as np
import bpy


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-9)


def world(x, m):
    return x @ m[:, :3, :3].transpose(0, 2, 1) + m[:, None, :3, 3]


def local(x, m):
    return (x - m[:, None, :3, 3]) @ np.linalg.inv(m[:, :3, :3]).transpose(0, 2, 1)


def solve(lib, target, w, links, wind, parts=None, pairs=None, normal=None, stride=0):
    target = np.ascontiguousarray(target, "f")
    out = np.empty_like(target)
    f, n, _ = target.shape
    weight = np.ascontiguousarray(w, "f")
    edges = np.empty(len(links), dtype=[("a", "i4"), ("b", "i4"), ("k", "f4")])
    edges["a"], edges["b"], edges["k"] = np.asarray(links).T
    assert target.shape == (f, n, 3) and weight.shape == (n,)
    assert np.isfinite(target).all() and np.isfinite(weight).all()
    assert stride == 0 or (stride >= 2 and n % stride == 0)
    assert all(edges[key].min() >= 0 and edges[key].max() < n for key in ("a", "b"))
    if not stride:
        assert len(pairs) == len(parts) == n and normal.shape == target.shape
    part = np.ascontiguousarray([] if stride else parts, "i")
    pair = np.ascontiguousarray([] if stride else pairs, "i")
    if not stride:
        assert pair.min() >= -1 and pair.max() < n
    axes = np.ascontiguousarray([] if stride else normal, "f")
    stats = np.zeros(5, "d")
    handle = C.CDLL(str(lib.resolve()))
    handle.solve.restype = None

    def addr(x):
        return C.c_void_p(x.ctypes.data)

    handle.solve(
        f,
        n,
        stride,
        addr(target),
        addr(out),
        addr(weight),
        addr(part),
        addr(pair),
        addr(axes),
        len(edges),
        addr(edges),
        C.c_float(wind),
        addr(stats),
    )
    assert np.isfinite(out).all() and stats[4] < 0.08, stats
    return out, stats.tolist()


def bake(ob, sequence, name, step=1):
    from wardrobe import cache

    if ob.data.shape_keys:
        ob.shape_key_clear()
    for m in ob.modifiers:
        if m.type == "ARMATURE":
            m.show_render = m.show_viewport = False
    indices = sorted(set(range(0, len(sequence), step)) | {len(sequence) - 1})
    cache(ob, [i + 1 for i in indices], sequence[indices])
    for i, k in zip(indices, ob.data.shape_keys.key_blocks):
        k.name = f"{name} {i+1:03}"


def family(o):
    return o.name.split(".")[0]


def garments(sc, lib):
    # The old rig supplies kinematic targets. Sample after skinning, before any
    # new cache is installed. Armhole and wrist seams share their exact targets.
    actors = {}
    for rig in (o for o in sc.objects if o.type == "ARMATURE"):
        who = rig.name.split(".")[1]
        actors[who] = [
            o
            for o in sc.objects[who].children_recursive
            if o.type == "MESH"
            and family(o)
            in ("Wool", "Trouser", "Tailoring", "Silk", "Lapel", "Shirt collar", "Cashmere")
            and not o.hide_render
            and not o.get("preview_only")
            and (family(o) != "Cashmere" or o.data.shape_keys)
        ]
    data = {}
    frames = sc.frame_end
    for group in actors.values():
        for ob in group:
            data[ob] = (
                np.empty((frames, 4, 4), "f"),
                np.empty((frames, len(ob.data.vertices), 3), "f"),
            )
    for i in range(frames):
        sc.frame_set(i + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        for ob, (m, x) in data.items():
            m[i] = ob.matrix_world
            ob.evaluated_get(dg).data.vertices.foreach_get("co", x[i].ravel())
    report = {}
    for who, objects in actors.items():
        pieces = []
        masses = []
        layers = []
        axes = []
        targets = []
        relations = []
        links = []

        def add(ob, base, weight, axis=None, width=0):
            start = len(relations)
            n = len(weight)
            targets.append(base)
            pieces.append((ob, slice(start, start + n)))
            masses.extend(weight)
            axes.append(np.zeros_like(base) if axis is None else axis)
            layers.extend([len(pieces)] * n)
            relations.extend(range(start + n, start + 2 * n) if axis is not None else [-1] * n)
            edges = set()
            # Mesh edges, cross-panel bias and two-ring bend resistance.
            for poly in ob.data.polygons:
                ids = list(poly.vertices)
                for a, b in zip(ids, ids[1:] + ids[:1]):
                    edges.add((min(a, b), max(a, b), 0.86))
                if len(ids) == 4:
                    edges.add((ids[0], ids[2], 0.39))
                    edges.add((ids[1], ids[3], 0.39))
            if width:
                for a in range(n - 2 * width):
                    edges.add((a, a + 2 * width, 0.20))
                for a in range(n):
                    edges.add((a, a // width * width + (a + 2) % width, 0.16))
            links.extend((a + start, b + start, k) for a, b, k in sorted(edges))

        for ob in objects:
            m, x = data[ob]
            n = x.shape[1]
            tag = family(ob)
            w = np.ones(n, "f")
            base = world(x, m)
            if tag in ("Wool", "Trouser", "Tailoring"):
                width = 28 if tag == "Tailoring" else 18
                ring = base.reshape(frames, -1, width, 3)
                direction = unit(ring - ring.mean(axis=2, keepdims=True)).reshape(base.shape)
                if tag == "Tailoring":
                    w = np.clip((0.394 - x[0, :, 2]) * 4, 0, 1)
                    for piece in objects:
                        if "seam_indices" in piece:
                            w[list(piece["seam_indices"])] = 0
                else:
                    u = np.arange(n) // width / (n // width - 1)
                    w = np.clip(np.minimum(u, 1 - u) * 7, 0, 1)
                    w[:width] = 0
                add(ob, base, w, direction, width)
                # Independent tailored lining: same cut, inner rest radius,
                # lighter inertia. The virtual body is 1.8 mm inside this layer.
                add(ob, base - 0.0062 * direction, w * 0.77, None, width)
            else:
                if tag == "Cashmere":
                    # Lock both ends of each decorative stripe and its tassels.
                    w[:7] = w[-7:] = 0
                    if n > 60:
                        w *= 0.93
                elif tag == "Silk" and n == 36:
                    w = np.clip((x[0, :, 2].max() - x[0, :, 2]) * 11, 0, 1)
                elif tag == "Lapel":
                    w = 0.32 * np.sin((np.arange(n) % 9) * np.pi / 8)
                else:
                    w *= 0.12
                add(ob, base, w)
        wind = -5.2 if sc.name == "30b" else 0.0
        result, stats = solve(
            lib,
            np.concatenate(targets, axis=1),
            masses,
            links,
            wind,
            layers,
            relations,
            np.concatenate(axes, axis=1),
        )
        print("Wardrobe", who, len(masses), stats, flush=True)
        report[who] = dict(nodes=len(masses), panels=len(pieces), stats=stats)
        for ob, span in pieces:
            mat = data[ob][0]
            seq = local(result[:, span], mat)
            if relations[span.start] < 0 and family(ob) in ("Wool", "Trouser", "Tailoring"):
                # Store the lining as an editable mesh. The opaque outer cloth
                # hides it for final rendering. Inspect it by toggling visibility.
                mesh = ob.data.copy()
                o = bpy.data.objects.new("Lining " + ob.name, mesh)
                sc.collection.objects.link(o)
                o.parent = ob.parent
                o.matrix_parent_inverse = ob.matrix_parent_inverse
                o.matrix_basis = ob.matrix_basis
                o.hide_render = True
                o.hide_set(True)
                o["under"] = ob.name
                bake(o, seq, "Lining", 2)
            elif family(ob) != "Cashmere" or len(ob.data.vertices) > 60:
                bake(ob, seq, "Cloth")
    sc.frame_set(1)
    return report

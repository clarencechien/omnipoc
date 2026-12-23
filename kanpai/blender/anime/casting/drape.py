"""Two physical layers per cut, stitched on a sparse cage, evaluated in world space."""

from pathlib import Path
import json, ctypes as C, subprocess, time, os
from collections import defaultdict
import bpy
import numpy as np
from blocks import panels, BANK, D
from joints import length, vec, smooth, unit
from shapes import material
from deform import skin, world, relative, cache, assign


def compiled(work, name):
    src = D / (name + ".cpp")
    out = work / (name + ".so")
    if not out.exists() or out.stat().st_mtime_ns < src.stat().st_mtime_ns:
        tmp = out.with_suffix(f".{os.getpid()}.so")
        subprocess.run(
            [
                os.getenv("CXX", "g++"),
                "-std=c++17",
                "-fPIC",
                "-O3",
                "-shared",
                str(src),
                "-o",
                str(tmp),
            ],
            check=True,
        )
        tmp.replace(out)
    return C.CDLL(str(out))


def colliders(a):
    t = a.take
    c = a.block
    limb = []

    def add(p, q, u, v):
        limb.append(
            np.concatenate(
                (world(t, p), np.full((t.F, 1), u), world(t, q), np.full((t.F, 1), v)), axis=-1
            )
        )

    for k in [".L", ".R"]:
        sh, e = t.at("Arm" + k), t.at("Forearm" + k)
        mid, wr = t.at("Twist" + k), t.at("Wrist" + k)
        ar = np.array(c.arm) * c.unit
        add(sh, e, 0.84 * ar[0], 0.87 * ar[1])
        add(e, mid, 0.926 * ar[1], 0.823 * ar[2])
        add(mid, wr, 0.84 * ar[2], 0.979 * ar[3])
        add(wr, t.at("Wrist" + k, 1), ar[3], c.unit * c.palm * 0.106)
        hip, knee = t.at("Thigh" + k), t.at("Shin" + k)
        ankle = t.at("Foot" + k)
        cal = np.array(c.calf) * c.unit
        add(hip, knee, cal[0], 0.812 * cal[1])
        add(knee, ankle, 0.922 * cal[1], 0.944 * cal[2])
    waist = t.at("Lumbar")
    chest = t.at("Chest")
    p = t.at("Pelvis")
    size = {
        "Lead": 0.098,
        "Junior": 0.094,
        "Bob": 0.074,
        "Pony": 0.069,
        "Senior": 0.179,
        "Host": 0.146,
    }[a.who]
    add(p, waist, 1.03 * size, 0.87 * size)
    add(waist, chest, 0.87 * size, 1.07 * size)
    add(chest, t.at("Neck"), size, c.unit * c.neck * 0.92)
    return np.stack(limb, axis=1)


def parameters(p):
    # Maximum ease (mm) varies along the grain. Facings, belt, wrists
    # and the notches around the armscye remain attached to the rig.
    x, y, z = np.moveaxis(p.grid, -1, 0)
    t = p.rows[:, None] / (len(p.q) - 1)
    j = p.cols[None, :] / (p.q.shape[1] - 1)
    if p.pants:
        loose = (6.5 + 5.0 * smooth((t - 0.72) / 0.28)) * smooth((t - 0.067) / 0.27)
        loose *= 1 - 0.56 * smooth((t - 0.88) / 0.117)
    elif p.skirt:
        loose = 25 * smooth((t - 0.077) / 0.91)
    elif p.name == "Full apron":
        loose = (4.1 + 11.34 * smooth((t - 0.623) / 0.348)) * smooth(t) ** 1.21
    elif p.name.startswith("Ribbon"):
        loose = 11.0 * smooth(t / 0.938)
    elif p.sleeve:
        loose = (
            (7.7 if p.associated.male else 9.6)
            * smooth((t - 0.037) / 0.245)
            * smooth((1.0 - t) / 0.216)
        )
    elif p.blouse:
        loose = 7.1 * smooth((t - 0.14) / 0.23) * smooth((1 - t) / 0.221)
        if p.name == "Cardigan":
            loose = loose * smooth((abs(x) - 0.008) / 0.046)
    elif p.name.startswith("Coat"):
        loose = (6.4 + 12 * smooth((t - 0.717) / 0.269)) * smooth((t - 0.17) / 0.23)
        loose = loose * (
            0.13
            + 0.87 * smooth((j - 0.048) / 0.17)
            + 0.82 * smooth((t - 0.74) / 0.19) * smooth((0.21 - j) / 0.15)
        )
    else:
        loose = 4.57 * smooth((t - 0.123) / 0.24) * smooth((1 - t) / 0.24) * smooth(j / 0.079)
    loose = np.broadcast_to(loose, x.shape).copy()
    if p.opening:
        valid = p.valid
        inner = np.pad(~valid, ((1, 1), (1, 1)))
        caught = inner[1:, 1:] | inner[:-1, 1:] | inner[1:, :-1] | inner[:-1, :-1]
        for k, r in enumerate([0.0, 0.156, 0.481]):
            loose[caught] = np.minimum(loose[caught], r * 8)
            border = np.pad(caught, 1)
            caught = (
                caught | border[1:-1, :-2] | border[1:-1, 2:] | border[2:, 1:-1] | border[:-2, 1:-1]
            )
    ease_mm = loose * 0.001
    # Normal gap includes real shell thickness and a small air layer.
    allowance = np.minimum(0.00574, p.thickness + 0.00165)
    stiffness = 0.000007 + 0.00074 * (1 - np.exp(-loose / 12))
    mass = {"jersey": 0.893, "silk": 1.21, "shirt": 1.14, "linen": 0.998, "wool": 0.758}.get(
        p.ob.data.materials[0].get("weave"), 1.0
    )
    return vec(ease_mm, allowance, 0.000947 + 0.65 * ease_mm, stiffness, mass)


def normals(p, x):
    across = np.gradient(x, axis=2)
    down = np.gradient(x, axis=1)
    if p.loop:
        across[:, 0] = across[:, -1] = x[:, 1] - x[:, -2]
    axis = unit(np.cross(down, across))
    if p.name.endswith(".R"):
        axis *= -1
    if p.name.startswith("Back trouser"):
        axis *= -1
    return axis


def structure(q, flat, mask, start):
    # Warp, weft, both shear directions and second-neighbour bending.
    # Rest lengths come from the 2-D pattern, bounded locally at areas
    # compressed into pleats in the original drawing.
    n, m = q.shape[:2]
    active = np.zeros((n, m), bool)
    y, x = np.where(mask)
    for i, j in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        active[y + i, x + j] = True
    idx = np.arange(n * m).reshape(n, m) + start
    ends = []
    dist = []
    alpha = []
    for di, dj, k in [
        (1, 0, 0.0000021),
        (0, 1, 0.000004),
        (1, 1, 0.000035),
        (1, -1, 0.000035),
        (2, 0, 0.000379),
        (0, 2, 0.00041),
    ]:
        f = slice(0, n - di), slice(max(0, -dj), min(m, m - dj))
        g = slice(di, n), slice(max(0, dj), min(m, m + dj))
        keep = active[f] & active[g]
        if di == 2:
            keep &= active[1:-1]
        if dj == 2:
            keep &= active[:, 1:-1]
        if di == 1 and abs(dj):
            keep &= mask
        d = length(flat[g] - flat[f])[keep]
        p = length(q[g] - q[f])[keep]
        L = np.clip(d, p * 0.849, p * 1.139)
        if di + dj == 2 and di != 1:
            L = 0.703 * p + 0.297 * L
        ends.append(np.stack((idx[f][keep], idx[g][keep]), axis=-1))
        dist.append(L)
        alpha.append(np.full(len(p), k))
    return idx, np.vstack(ends), np.concatenate(dist), np.concatenate(alpha)


def standing_lap(a, p, raw, legs):
    """Clear the swinging trouser fronts over the standing and walking stride."""
    t = a.take
    hip = t.at("Pelvis")[:, None, None, :]
    ref = np.concatenate(list(legs.values()), axis=1) - hip[:, 0]
    n = 76

    def polar(q):
        return (
            (np.arctan2(q[..., 0], -q[..., 1]) / (2 * np.pi) + 0.5) * n,
            np.clip((q[..., 2] + 0.27) / 0.018, 0.0, 38.99),
        )

    angle, z = polar(ref)
    grid = np.zeros((len(raw), n, 40))
    np.maximum.at(
        grid,
        (np.arange(t.F)[:, None], np.rint(angle).astype(int) % n, np.rint(z).astype(int)),
        length(ref[..., :2]),
    )
    env = np.maximum.reduce([np.roll(grid, k, axis=1) for k in range(-2, 3)])
    env = np.maximum.reduce([np.roll(env, k, axis=2) for k in range(-2, 3)])
    for k in range(3):
        for axis in (0, 1, 2):
            u = 0.23 * (np.roll(env, -1, axis=axis) + np.roll(env, 1, axis=axis)) + 0.54 * env
            if axis == 0:
                u[[0, -1]] = env[[0, -1]]
            env = u
    q = raw - hip
    angle, z = polar(q)
    u = angle.astype(int)
    v = z.astype(int)

    def at(m):
        r = env[np.arange(t.F)[:, None, None], (u + m) % n, v]
        return r + (env[np.arange(t.F)[:, None, None], (u + m) % n, v + 1] - r) * (z - v)

    radius = at(0) * (1.0 - (angle - u)) + at(1) * (angle - u)
    drift = radius + 0.0256 - length(q[..., :2])
    lift = 0.5 * (drift + np.sqrt(0.000152 + drift**2))
    expand = lift * smooth((0.211 - q[..., 2]) / 0.13)
    return raw + unit(q * [1, 1, 0]) * expand[..., None]


def seated_lap(a, p, raw, trousers):
    """Route a vent onto, then around, the posed thigh before draping.

    A standing fit transported by the spine puts the forepart completely
    *through* the leg. A nearest-point solve then picks the underside.
    Instead transfer the compression of the hip to the fronts as a fold
    and use the upper and side supports of the trousers as unilateral stops.
    """
    from joints import lowpass

    s = 1 if p.name.endswith(".L") else -1
    t = a.take
    hip = t.at("Thigh" + p.name[-2:])[:, None, None, :]
    length = (a.art(p.grid)[..., 2] - (435 if a.senior else 457)) * a.scale
    # Face inwards at the front edge, gradually roll off the side.
    dept = a.art(p.grid)[..., 1]
    front = smooth((dept + (2 if a.senior else 5)) / (105 if a.senior else 79))
    side = smooth((dept + (86 if a.senior else 46)) / (64 if a.senior else 51))
    u = np.maximum(length + 0.023, 0)
    fold = u * smooth(u / 0.196)
    fall = smooth(u / 0.191)
    x, y, z = np.moveaxis(raw, -1, 0)
    left = np.clip(s * x, 0, 0.35)
    d = -y + (0.432 if a.senior else 0.602) * fold * front**0.831
    d += 0.0068 * np.sin(u * 71 - left * 24) * fall * front
    d -= 0.019 * smooth((u + 0.038) / 0.104) * smooth((-dept - 18) / 25)
    x = s * x + (0.037 + 0.093 * front) * fold * side
    # Tabulate one-dimensional support functions of the actual trousers
    # in the current pose, including the small asymmetry of the two legs.
    leg = trousers[p.name[-2:]]
    bins = np.arange(-0.3, 0.76, 0.01)
    support = np.full((len(leg), len(bins), 2), -0.9)
    i = np.clip(np.rint((0.30 - leg[..., 1]) / 0.01).astype(int), 0, len(bins) - 1)
    np.maximum.at(support, (np.arange(t.F)[:, None], i), leg[..., [0, 2]] * [s, 1])
    env = np.maximum.reduce([np.roll(support, k, axis=1) for k in range(-3, 4)])
    for _ in range(4):
        env[:, 1:-1] = 0.5 * env[:, 1:-1] + 0.25 * (env[:, 2:] + env[:, :-2])
    env = lowpass(env, 4)

    def read(q):
        r = np.clip((q + 0.30) / 0.01, 0, len(bins) - 1.01)
        k = r.astype(int)
        h = np.arange(t.F)[:, None, None]
        e = env[h, k]
        return e + (r - k)[..., None] * (env[h, k + 1] - e)

    # Smooth maximum prevents a sharp kink at first contact.
    def pos(q):
        return 0.5 * (q + np.sqrt(0.000428 + q * q))

    edge, top = np.moveaxis(read(d), -1, 0)
    top = np.maximum(top, hip[..., 2] - 0.001 - 0.51 * np.maximum(d - 0.379, 0.0))
    # Roll over the side of the leg. The lower edge of each panel
    # converges to the cloth rather than an unsupported horizontal shelf.
    ratio = x / np.maximum(edge, 0.086)
    over = side * smooth((front - 0.072) / 0.264)
    pad = 0.019 + 0.0048 * np.sin(38 * d + 77 * u) + 0.004 * smooth(u / 0.12)
    if a.senior and (t.desk or s < 0):
        # The footrest lifts his thighs. At the table only the reaching
        # arm needs more support under its panel. Keep the other panel
        # low under the forearm resting on that knee.
        pad += (0.021 if t.desk else 0.039) * smooth((d - 0.192) / 0.113)
    pad -= 0.026 * smooth((ratio - 0.707) / 0.344)
    z += over * pos(top + pad - z) * smooth(u / 0.114)
    z -= (
        0.018 * smooth((ratio - 0.752) / 0.27) * smooth((1.41 - ratio) / 0.33) * smooth(u / 0.22) * side
    )
    swing = smooth((ratio - 0.707) / 0.186) * (1 - smooth((front - 0.483) / 0.396))
    x += pos(edge + 0.038 - x) * side * np.maximum(swing, 1.0 - over) * smooth(u / 0.109)
    return vec(x * s, -d, z)


def compute(a, work, sub=3, iters=4):
    t = a.take
    began = time.perf_counter()
    rest = []
    last = {}
    pose = []
    axis = []
    joins = []
    fabric = []
    edges = []
    dist = []
    compliance = []
    blocks = list(panels(a))
    source = []
    legs = {}
    if a.suit:
        for name in [".R", ".L"]:
            legs[name] = np.concatenate(
                [
                    skin(t, p.grid, p.groups).reshape(t.F, -1, 3)
                    for p in blocks
                    if p.pants and p.name.endswith(name)
                ],
                axis=1,
            )
    size = 0
    count = 0

    def sew(key, i):
        if key in last:
            joins.append((last[key], i))
        else:
            last[key] = i

    with np.load(BANK) as patterns:
        for p in blocks:
            raw = skin(t, p.grid, p.groups)
            xyz = world(t, raw)
            source.append(
                xyz.reshape(t.F, -1, 3)
                if len(p.chunks) == 1
                else np.concatenate([xyz[:, :, l:r].reshape(t.F, -1, 3) for l, r in p.chunks], axis=1)
            )
            # A shot may tailor its sleeve cap in the posed arm frame.
            # Keep the original skinned baseline for both playback layers.
            fit = getattr(t, "fit_sleeve", None)
            if p.sleeve and fit is not None:
                xyz = world(t, fit(t, p, raw))
            if legs and p.name.startswith("Coat forepart"):
                xyz = world(t, (seated_lap if t.seated else standing_lap)(a, p, raw, legs))
            direction = normals(p, xyz)
            params = parameters(p)
            p.assign = np.empty(p.grid.shape[:2], int)

            for k, (left, right) in enumerate(p.chunks):
                key = p.get(k)
                q, mask = p.pattern(k)
                flat = patterns[key].astype("d")
                assert flat.shape == q.shape[:2] + (2,)
                idx, E, L, C0 = structure(q, flat, mask, size)
                pose.append(xyz[:, :, left:right].reshape(t.F, -1, 3))
                axis.append(direction[:, :, left:right].reshape(t.F, -1, 3))
                rest.append(q.reshape(-1, 3))
                fabric.append(params[:, left:right].reshape(-1, 5))
                edges.append(E)
                dist.append(L)
                compliance.append(C0)
                p.assign[:, left:right] = idx
                for j in [0, -1]:
                    # Match notches by original material index, including
                    # the fly, trouser fork and the seams of closed tubes.
                    for row, node in enumerate(idx[:, j]):
                        sew((p.ob.name, int(p.indices[row, left if j == 0 else right - 1])), node)
                size += idx.size
                count += 1
            if p.name.startswith(("Coat forepart", "Jinbei", "Shirt front")):
                for i, node in enumerate(p.assign[:, -1]):
                    sew(("Back", p.name[:-2], i), node)
    rest = np.vstack(rest)
    ends = np.ascontiguousarray(np.vstack(edges), "i4")
    distances = np.ascontiguousarray(np.concatenate(dist), "f")
    compliance = np.ascontiguousarray(np.concatenate(compliance), "f")
    stitch = np.ascontiguousarray(joins, "i4").reshape(-1, 2)
    material = np.ascontiguousarray(np.vstack(fabric), "f")
    poses = np.ascontiguousarray(np.concatenate(pose, axis=1), "f")
    normals0 = np.ascontiguousarray(np.concatenate(axis, axis=1), "f")
    cols = np.ascontiguousarray(colliders(a), "f")
    rest = np.ascontiguousarray(rest, "f")
    # Give sewn edges a unique normal even at the centre back and fork.
    for k in range(2):
        m, n = stitch.T
        normals0[:, m] = normals0[:, n] = unit(normals0[:, m] + normals0[:, n])
        material[m, 0] = material[n, 0] = np.minimum(material[m, 0], material[n, 0])
    coating = np.empty_like(poses)
    lining = np.empty_like(poses)
    contacts = np.zeros(3, "d")
    arrays = (
        ends,
        distances,
        compliance,
        stitch,
        rest,
        material,
        poses,
        normals0,
        cols,
        coating,
        lining,
        contacts,
    )
    assert np.max(ends) < size and poses.shape == (t.F, size, 3)
    assert np.min(material[:, 0]) >= 0 and np.isfinite(poses).all()
    solve = compiled(work, "cloth").tailor
    solve.restype = None
    solve.argtypes = [C.c_int] * 5 + [C.c_float] + [C.c_int] * 2 + [C.c_void_p] * len(arrays)
    rate = 25.0 * t.F / t.output
    solve(
        t.F,
        size,
        len(ends),
        len(stitch),
        cols.shape[1],
        rate,
        sub,
        iters,
        *(v.ctypes.data for v in arrays),
    )
    assert np.isfinite(coating).all() and np.isfinite(lining).all()
    # At a four-way fork, multiple notch pairs share an endpoint. Weld
    # the whole equivalence class after sequential pair projection.
    parent = np.arange(size)

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    for i, j in stitch:
        parent[root(i)] = root(j)
    clusters = defaultdict(list)
    for i in np.unique(stitch):
        clusters[root(i)].append(i)
    for pts in clusters.values():
        if len(pts) > 2:
            for arr in [coating, lining]:
                arr[:, pts] = arr[:, pts].mean(1, keepdims=True)
    m, n = stitch.T
    opening = length(coating[:, m] - coating[:, n])
    thickness = np.sum((coating - lining) * normals0, -1)
    baseline = np.concatenate(source, axis=1)
    assert baseline.shape == poses.shape
    delta = relative(t, coating - baseline).astype("f")
    inside = relative(t, lining - baseline).astype("f")
    stride = length(coating - poses) * 1000
    stats = dict(
        frames=t.F,
        patterns=count,
        layers=2,
        particles_per_layer=size,
        links_per_layer=len(ends),
        darts=len(stitch),
        capsules=cols.shape[1],
        substeps=sub,
        iterations=iters,
        max_seam_mm=round(float(opening.max() * 1000), 4),
        layer_mm=list(np.round(np.percentile(thickness, [0, 1, 50, 100]) * 1000, 4)),
        outer_motion_mm=list(np.round(np.percentile(stride, [50, 95, 100]), 3)),
        pulse_mm=round(float(1000 * np.percentile(length(np.diff(delta, axis=0)), 95)), 3),
        contacts=dict(zip(("point", "capsule", "interlining"), map(int, contacts))),
    )
    print("CLOTH", t.shot, t.who, round(time.perf_counter() - began, 2), json.dumps(stats), flush=True)
    return blocks, delta, inside, stats


def update_detail(a, items, animation):
    from mathutils.kdtree import KDTree

    # Carry hems and topstitching with the nearest high-resolution anchor.
    # Limiting the set to applied details keeps lapel, collar and belt pins.
    tags = (
        "Outseam",
        "Iron crease",
        "Sleeve seam",
        "Facing",
        "Hem",
        "Waist dart",
        "Centre back",
        "Pick stitch",
        "Turned hem",
        "French seam",
        "Patch pocket",
        "Pocket stitch",
        "Pocket binding",
        "Jetted back pocket",
        "Pocket welt",
        "Apron binding",
        "Binding stitch",
        "Tie hem",
        "Waist fastening",
        "Keyhole",
        "Pocket flap",
        "Welt",
        "Press",
    )
    keep = [
        o for o in a.rig.children if o.type == "MESH" and o.name.startswith(tags) and o not in items
    ]
    if not keep:
        return
    length0 = sum(len(o.data.vertices) for o in items)
    tree = KDTree(length0)
    mapping = []
    tex = []
    i = 0
    for ob, (ix, uv) in items.items():
        for v in ob.data.vertices:
            tree.insert(v.co, i)
            i += 1
        mapping.append(ix)
        tex.append(uv)
    tree.balance()
    mapping = np.vstack(mapping)
    tex = np.vstack(tex)
    for ob in keep:
        if ob.name.startswith("Waist fastening"):
            pos = np.mean([v.co[:] for v in ob.data.vertices], axis=0)
            ix = [tree.find(pos)[1]] * len(ob.data.vertices)
        else:
            ix = [tree.find(v.co)[1] for v in ob.data.vertices]
        assign(ob, animation, mapping[ix], tex[ix])


def costume(scene, a, work, *, sub=3, iters=4):
    work = Path(work)
    panels, outer, inner, stats = compute(a, work, sub, iters)
    # A take may require a fitted edge after the physical solve, before the
    # hem piping and the lining are bound to their animated material points.
    finish = getattr(a.take, "finish_hem", None)
    if finish is not None:
        finish(a, panels, outer, inner)
    samples = cache(a.who + " | Warp and weft", np.concatenate((outer, inner), axis=1))
    items = {}
    for p in panels:
        n = len(p.ob.data.vertices)
        if p.ob not in items:
            items[p.ob] = (np.zeros((n, 4), int), np.zeros((n, 2), "f"))
        idx, tex = items[p.ob]
        ix, uv = p.interpolator
        rows = p.surface_index.ravel()
        idx[rows] = p.assign.ravel()[ix]
        tex[rows] = uv
    layers = {}
    from contact import secondary

    for ob, (ix, uv) in items.items():
        # The lining is its own deforming mesh. It shares only the bind
        # and the material coordinates, not the simulated displacements.
        under = ob.copy()
        under.data = ob.data.copy()
        under.name = "Lining | " + ob.name
        for mod in list(under.modifiers):
            if mod.type != "ARMATURE":
                under.modifiers.remove(mod)
        bpy.context.scene.collection.objects.link(under)
        key = ob.data.materials[0]
        if key not in layers:
            tint = np.asarray(key.diffuse_color[:3]) * 0.557
            layers[key] = material("Inside | " + key.name, tint, 0.619, 0.19, sheen=0.18)
        under.data.materials[0] = layers[key]
        assign(under, samples, ix + outer.shape[1], uv)
        assign(ob, samples, ix, uv)
        secondary(a, ob, under, ob.name.split(" | ")[0])
    update_detail(a, items, samples)
    from contact import clear_surface

    if a.suit:
        for key, ob in a.surfaces.items():
            if key.startswith(("Barrel cuff", "Sleeve hem", "Shirt sleeve lining", "Watch band")):
                gap = 0.0047 if key.startswith("Watch band") else 0.0042
                clear_surface(ob, a.surfaces["Arm" + key[-2:]], gap, 0.028)
        for tag, edge in a.cuff_edges.items():
            clear_surface(edge, a.surfaces["Arm" + tag], 0.0042, 0.028)
    if a.host:
        for ob in a.rig.children:
            if ob.name.startswith(("Kitchen cuff", "Inside turn-up")):
                side = ".L" if ".L" in ob.name else ".R"
                clear_surface(ob, a.surfaces["Arm" + side], 0.0051, 0.031)
    a.fabric = samples
    a.costume = stats
    a.interlining = items
    folder = work / "cloth"
    folder.mkdir(exist_ok=True)
    (folder / (a.shot + "-" + a.who + ".json")).write_text(json.dumps(stats, indent=2) + "\n")
    return samples

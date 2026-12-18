"""Active cheek muscles in a skull-relative frame. Positions and lengths in metres."""

import itertools
import numpy as np
from craft import mesh
from dynamics import frames, load, FPS


def volume_gradient(x, cells):
    a, b, c, d = x[cells].transpose(1, 0, 2)
    u, v, w = b - a, c - a, d - a
    gb, gc, gd = np.cross(v, w), np.cross(w, u), np.cross(u, v)
    return (u * gb).sum(1), np.stack((-gb - gc - gd, gb, gc, gd), axis=1)


def solve(a, track, front):
    # Both pads: three sheets of connected tetrahedra with a deep fixed fascia.
    ids = np.arange(2 * 4 * 4 * 3).reshape(2, 4, 4, 3)
    rest = np.zeros((*ids.shape, 3))
    cells = []
    fibers = []
    for i, side in enumerate([-1, 1]):
        for j, k, l in np.ndindex(4, 4, 3):
            x = side * (0.041 + 0.028 * j)
            z = -0.134 + 0.029 * k
            rest[i, j, k, l] = (x, front(x, z) + 0.003 + 0.012 * l, z)
        for origin in np.ndindex(3, 3, 2):
            for perm in itertools.permutations(range(3)):
                p = np.array(origin)
                tetra = [ids[i][tuple(p)]]
                for axis in perm:
                    p[axis] += 1
                    tetra.append(ids[i][tuple(p)])
                cells.append(tetra)
        # Zygomaticus, buccinator, and the lower orbital sling. Contractile
        # diagonals act on internal nodes, not on the visible lip border.
        suffix = ".R" if i == 0 else ".L"
        for u, v, label, amount in [
            ((0, 0, 1), (3, 2, 2), "AU12 Zygomaticus", 0.22),
            ((1, 1, 1), (3, 3, 2), "AU12 Zygomaticus", 0.18),
            ((0, 1, 1), (3, 1, 2), "AU14 Buccinator", 0.15),
            ((2, 1, 1), (2, 3, 1), "AU06 Orbicularis oculi", 0.24),
            ((1, 2, 1), (3, 3, 1), "AU06 Orbicularis oculi", 0.12),
        ]:
            fibers.append((ids[i][u], ids[i][v], label + suffix, amount))
    rest = rest.reshape(-1, 3)
    cells = np.asarray(cells)
    vol, _ = volume_gradient(rest, cells)
    free = np.tile([1.0, 0.92, 0.0], 32)
    edges = sorted({tuple(sorted(e)) for q in cells for e in itertools.combinations(q, 2)})
    ends = np.array(edges + [(u, v) for u, v, _, _ in fibers])
    u, v = ends.T
    lengths = np.linalg.norm(rest[u] - rest[v], axis=1)
    strength = np.r_[np.full(len(edges), 0.090), np.full(len(fibers), 0.34)]
    force = load(frames(a, True), np.broadcast_to(rest, (len(track), *rest.shape)))
    x = rest.copy()
    velocity = np.zeros_like(x)
    dt = 1 / (FPS * 4)
    history = []
    volumes = []
    for f, controls in enumerate(track):
        target = lengths.copy()
        target[-len(fibers) :] *= [1 - s * controls[k] for _, _, k, s in fibers]
        for sub in range(4):
            old = x.copy()
            x += (velocity * 0.76 * dt + force[f] * dt**2 * 0.32) * free[:, None]
            for it in range(3):
                dl = x[v] - x[u]
                distance = np.maximum(1e-8, np.linalg.norm(dl, axis=1))
                corr = (
                    dl
                    * ((1 - target / distance) * strength / np.maximum(free[u] + free[v], 1))[
                        :, None
                    ]
                )
                dx = np.zeros_like(x)
                np.add.at(dx, u, corr)
                np.add.at(dx, v, -corr)
                x += free[:, None] * (dx + 0.024 * (rest - x))
                value, grad = volume_gradient(x, cells)
                scale = (vol - value) / np.maximum(
                    ((grad * grad).sum(2) * free[cells]).sum(1), 1e-14
                )
                dx.fill(0)
                np.add.at(dx, cells, scale[:, None, None] * grad)
                x += 0.058 * dx * free[:, None]
            velocity = (x - old) / dt
        value, _ = volume_gradient(x, cells)
        volumes.append(value / vol)
        history.append(x - rest)
    history = np.array(history)
    print("tissue volume", np.min(volumes), np.max(volumes), flush=True)
    assert np.isfinite(history).all() and np.min(volumes) > 0
    a.rig["cheek_min_volume_ratio"] = float(np.min(volumes))
    a.rig["cheek_max_volume_ratio"] = float(np.max(volumes))
    a.rig["cheek_tets"] = len(cells)
    a.rig["cheek_excursion_mm"] = float(1000 * np.max(np.linalg.norm(history, axis=-1)))
    return rest, cells, history


def bake(a, h, head, skin, track, front):
    rest, tetra, history = solve(a, track, front)
    # Store the actual lattice for inspection, including the muscle layer.
    faces = {tuple(sorted(f)) for q in tetra for f in itertools.combinations(q, 3)}
    cage = mesh(h, "Malar tissue", rest, sorted(faces), 0xA1353B)
    cage.hide_render = True
    cage.display_type = "WIRE"
    cage.hide_set(True)
    cage.shape_key_add(name="Fascia")
    # Bind the cheek skin to surface nodes only. Protect the mobile eyelids,
    # constrained oral boundary and the back of the head.
    surface = np.arange(0, len(rest), 3)
    X, Y, Z = skin.T
    delta = (skin[:, None] - rest[surface]) / np.array([0.028, 0.052, 0.028])
    influence = np.exp(-np.sum(delta * delta, axis=2))
    envelope = (
        np.clip((abs(X) - 0.038) / 0.046, 0, 1)
        * np.clip((-0.042 - Z) / 0.04, 0, 1)
        * np.clip((Z + 0.168) / 0.05, 0, 1)
    )
    influence *= (envelope / np.maximum(1.4, influence.sum(1)))[:, None]
    influence[-head["lip_vertices"] * 3 :] = 0
    # Orthonormal modal compression keeps the rig small. Both driven meshes
    # use exactly the same time coefficients.
    flat = history.reshape(len(track), -1)
    eigen, axes = np.linalg.eigh(flat @ flat.T)
    for k, curve in enumerate(axes.T[::-1][:8]):
        curve = curve / np.max(np.abs(curve))
        mode = (curve @ flat / (curve @ curve)).reshape(-1, 3)
        for ob, points in ((cage, rest + mode), (head, skin + influence @ mode[surface])):
            key = ob.shape_key_add(name=f"Tissue {k+1}", from_mix=False)
            key.slider_min = -1
            key.data.foreach_set("co", points.astype("f").ravel())
            for f, weight in enumerate(curve, 1):
                key.value = weight
                key.keyframe_insert("value", frame=f)
    print(
        a.who,
        "tissue",
        len(tetra),
        "tets",
        round(a.rig["cheek_excursion_mm"], 2),
        "mm",
        round(a.rig["cheek_min_volume_ratio"], 3),
        round(a.rig["cheek_max_volume_ratio"], 3),
        flush=True,
    )

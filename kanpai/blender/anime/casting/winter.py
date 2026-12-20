"""The last train home. Bias-folded merino collar and two freely trailing ends."""

import ctypes as C
import json
from math import pi
import numpy as np
from shapes import sample, vec, smooth, grid, geom, thick, gauss, tube
from needle import cloth, facing, rows, angles, ribbing
from deform import world, local, skin, cache, assign
from drape import compiled, colliders


def collar(a, ruby, port):
    u = angles(146)
    t = rows(44)
    c = np.cos(u)
    s = np.sin(u)
    front = np.maximum(c, 0.0) ** 1.83

    def affix(p):
        groups = a.torso(p)
        blend = 0.287 * smooth((265.0 - p[..., 2]) / 44.0).ravel()
        return {**{k: v * (1 - blend) for k, v in groups.items()}, "Neck": blend}

    # A folded inner length and a second diagonal turn. Model the roll
    # at each opening rather than leaving two sharp concentric tubes.
    for i in range(2):
        if i:
            # The lower edge is cut to the shoulder slope. It needs the
            # most ease just above the notch and beside the top button.
            x0, d0, h0 = sample(
                [
                    (0, 0, 80, 246),
                    (28, 34, 70, 241),
                    (50, 52, 56, 235),
                    (72, 61, 30, 232),
                    (91, 62, 4, 230),
                    (120, 53, -30, 233),
                    (145, 37, -49, 233),
                    (180, 0, -63, 236),
                ],
                abs(u) * 180 / pi,
            )
            x1, d1, h1 = sample(
                [
                    (0, 0, 115, 332),
                    (20, 37, 109, 325),
                    (35, 62, 97, 302),
                    (50, 78, 78, 282),
                    (65, 86, 52, 264),
                    (80, 87, 24, 257),
                    (90, 86, 6, 256),
                    (110, 78, -31, 256),
                    (130, 62, -54, 264),
                    (150, 41, -68, 274),
                    (180, 0, -77, 278),
                ],
                abs(u) * 180 / pi,
            )
            z = h0 + t * (h1 - h0) - s * (4.4 + 4.6 * front) * (1.0 - t * 0.557)
            lateral = np.sign(u) * (x0 + t * (x1 - x0))
            depth = d0 + t * (d1 - d0)
            phase = 2.1 * t - 0.272 * s - 0.123 * np.sin(3.0 * u + 4.0 * t)
        else:
            z = 222.0 + 0.96 * s + 13.93 * front + t * (32.0 + 33.4 * front) - 13.0 * front * s
            snug = 1.0 - smooth(t / 0.725)
            w = 45.8 + 19.1 * t - 7.16 * snug
            depth = 51.0 + (15.2 + 19.6 * front) * t + 10.7 * front - (7.1 + 10.22 * front) * snug
            phase = 2.45 * t + 0.346 * s + 0.146 * np.sin(3.0 * u + 4.0 * t)
        lip = np.sin(pi * t) ** 0.49 - 1.2 * gauss(t - 0.012, 0.029) - 1.2 * gauss(t - 0.994, 0.032)
        folds = 0.962 * np.cos(2 * pi * phase) + 0.46 * np.sin(pi * 4 * phase + 0.59)
        relief = 1.89 * folds + 3.46 * lip + 0.166 * ribbing(u, t, 66)
        if i:
            p = vec(lateral + relief * s, depth + relief * c, z + 1.61 * np.sin(2 * u + 2.6 * t))
        else:
            p = vec((w + relief) * s, 5.8 + (depth + relief) * c, z + 2.46 * np.sin(2 * u + 2.6 * t))
        facing(a, "Scarf bias wrap " + str(i), p, port if not i else ruby, affix, 1, 3.54, True)
    # At the inside of the loop turn the merino under, covering the
    # upper edge of the shirt. The fold sinks gently toward the throat.
    t = rows(14)
    arc = t * pi
    r = 36.3 + 2.34 * np.sin(arc) + 0.777 * np.cos(11 * u - 0.7 * t)
    h = 224.43 + 14.69 * front + 1.31 * s - 11.3 * front * s - 4.17 * np.sin(arc) + 6.24 * t
    d = 40.9 + 3.62 * front + 2.46 * np.sin(arc) - 6.94 * t
    q = vec((r - 5.73 * t) * s, 4.11 + d * c, h - 1.69 * np.sin(2 * u - 0.1 * t))
    facing(a, "Inner selvedge", q, port, affix, 1, 2.59, True)
    # Tucked, compressed fold at the join on the back of the left turn.
    u = angles(52)
    t = rows(35)
    w = 15.3 + 5.3 * np.sin(pi * t) ** 0.5 + 0.963 * np.cos(4.1 * pi * t + 0.69 * np.sin(u))
    q = vec(
        -34.7 + w * np.cos(u) - 10.8 * t,
        -49.1 + w * 0.821 * np.sin(u) - 11.1 * t,
        231.0 + 37.0 * t + 3.78 * np.cos(u),
    )
    facing(a, "Scarf tuck", q, ruby, affix, 1, 3.04, True)


def tails(a, work, colors):
    t = a.take
    n, m = 36, 11
    s = rows(n)
    u = np.linspace(-0.5, 0.5, m)[None]
    guide = []
    flat = []
    for j, (length, width) in enumerate([(0.623, 0.109), (0.403, 0.099)]):
        twist = (
            -0.123 - 0.894 * s + 0.417 * np.sin(s * 8.6 + j * 2.0)
            if not j
            else 0.061 + 0.791 * s + 0.121 * np.cos(s * 11.0)
        )
        transverse = width * u * (0.631 + 0.369 * smooth(s / 0.165))
        fold = 0.00539 * np.sin(12.4 * u + 3.9 * s - 0.5 * j)
        spread = 0.0261 + 0.0537 * smooth(s / 0.474)
        x = -0.0683 + (j - 0.5) * spread - 0.058 * s + transverse * np.sin(twist) + fold * np.cos(twist)
        y = 0.098 + 0.006 * j + length * s * (0.965 - 0.026 * j) - 0.0074 * u
        z = (
            1.438
            - 0.006 * j
            - (0.112 + 0.077 * j) * s
            - 0.026 * s * s
            + transverse * np.cos(twist)
            - fold * np.sin(twist)
        )
        guide.append(vec(x, y, z))
        flat.append(vec(length * s, transverse, j))
    q = np.stack(guide)
    factor = 0.35 * (1.0 - s)
    weights = np.broadcast_to(factor, q.shape[:-1])
    guides = world(t, skin(t, q, {"Chest": 1.0 - weights, "Neck": weights}))
    obstacles = colliders(a)
    values = np.empty_like(guides, dtype="f")
    count = np.zeros(2, dtype=np.int64)
    arrays = [np.ascontiguousarray(p, "f") for p in [flat, guides, obstacles]] + [values, count]
    solve = compiled(work, "cloth").muffler
    solve.argtypes = [C.c_int] * 6 + [C.c_float] + [C.c_void_p] * 5
    solve.restype = None
    solve(t.F, n, m, obstacles.shape[1], 5, 10, t.output / (25 * t.F), *(v.ctypes.data for v in arrays))
    assert np.isfinite(values).all()
    posed = local(t, values)
    delta = posed - posed[0]
    base = cache("Floating scarf", delta.reshape(t.F, -1, 3))
    for j in range(2):
        # Material-space bound stripes. The outlying edge yarns continue
        # below the last row as separate plied strands with tapered ends.
        stripe = [0] * n
        stripe[-5] = stripe[-8] = 1
        if not j:
            stripe[-10] = 2
        v = posed[0, j]
        ob = geom(
            "Trailing muffler " + str(j), v, grid(n, m, False), colors[0], a.rig, sub=2, recalc=False
        )
        a.surfaces["Trailing scarf " + str(j)] = ob
        for color in colors[1:]:
            ob.data.materials.append(color)
        for face in ob.data.polygons:
            face.material_index = stripe[face.index // (m - 1)]
        indices = np.arange(n * m) + j * n * m
        assign(ob, base, np.repeat(indices[:, None], 4, 1), np.zeros((len(indices), 2)))
        thick(ob, 0.00427)
        paths = []
        faces = []
        locks = []
        for k in range(m):
            l = np.linspace(0, 1, 9)
            center = posed[:, j, -1, k]
            ray = center - posed[:, j, -2, k]
            ray = ray / np.maximum(1.0e-7, np.linalg.norm(ray, axis=-1, keepdims=True))
            h = 0.044 + 0.0043 * np.cos(7.09 * k)
            line = center[:, None] + ray[:, None] * ((h * l - 0.00273)[None, :, None])
            line[:, :, 2] -= 0.009 * l[None] ** 2
            line[:, :, 0] += 0.00169 * np.sin(l[None] * 7.1 + k) * l[None]
            curl = l[None] ** 2 * 0.0062 * np.sin(9.79 * l[None] - 13.44 * t.t[:, None] + 0.474 * k)
            line[:, :, 0] += curl
            p = tube(line[0], 0.00262 * (1.06 - l**3 * 0.654), 6, axis=(0, 0, 1))
            start = k * p.shape[0] * p.shape[1]
            faces += [[start + i for i in face] for face in grid(*p.shape[:2], caps=True)]
            paths.append(p)
            locks.append(line)
        ob = geom("Knotted tassels " + str(j), np.asarray(paths), faces, colors[0], a.rig, sub=1)
        lines = np.stack(locks, 1).reshape(t.F, -1, 3)
        tassels = cache("Fringe " + str(j), lines - lines[0])
        indices = np.repeat(np.arange(lines.shape[1]), 6)
        assign(ob, tassels, np.repeat(indices[:, None], 4, 1), np.zeros((len(indices), 2)))
    tips = posed[:, :, -1, m // 2]
    length = np.linalg.norm(np.diff(values, axis=2), axis=-1).sum(2)
    stats = {
        "substeps": 5,
        "iterations": 10,
        "dynamic_nodes": 2 * n * m,
        "self": int(count[0]),
        "body": int(count[1]),
        "length_m": np.round(np.quantile(length, [0.05, 0.95], axis=(0, 2)), 4).tolist(),
        "tip_range_m": np.round(np.ptp(tips, axis=0), 3).tolist(),
    }
    print("SCARF", json.dumps(stats), flush=True)
    (work / "muffler.json").write_text(json.dumps(stats, indent=2) + "\n")
    return stats


def scarf(a, work):
    ruby = cloth("Madder wool", "9e111d", "jersey")
    port = cloth("Wool reverse", "771021", "jersey")
    gold = cloth("Woven ochre stripe", "efb962", "jersey")
    collar(a, ruby, port)
    a.scarf = tails(a, work, [ruby, gold, port])

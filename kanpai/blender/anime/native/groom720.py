"""Attach hair directly to the sculpt. Head-space units are converted to SI during contact."""

import bpy, ctypes as C, numpy as np
from math import pi
from forms import material, fibers
from stagecraft import points
from anatomy import Z, N
from fibers import silk


def smooth(x):
    x = x.clip(0, 1)
    return x * x * (3 - 2 * x)


def boundary(a):
    # Asymmetric hairline, recessed corners, taper into the sideburn and behind the ear.
    u = abs(a)
    edge = np.interp(
        u,
        [0, 0.28, 0.52, 0.71, 0.91, 1.05, 1.19, 1.28, 1.39, 1.47, 1.7, 1.89, 2.15, 2.64, pi],
        [123, 128, 133, 122, 94, 84, 44, 9, -39, -12, 12, -30, -78, -108, -131],
    )
    return (
        edge
        + 4 * np.sin(9 * a + 0.4)
        + 2 * np.sin(26 * a)
        + 1.3 * np.sin(51 * a + 0.8)
        + 1.6 * np.cos(15 * a)
    )


def roots(s):
    # Tint the actual scalp instead of covering it with an offset solid cap.
    s.objects["Hair undercoat"].hide_render = True
    s.objects["Hair undercoat"].hide_set(True)
    mesh = s.objects["New sculpt"].data
    p = points(mesh)
    full = len(Z) * N
    a = np.arange(N) * 2 * pi / N
    a = np.where(a > pi, a - 2 * pi, a)
    edge = boundary(a)
    x, y, z = p[:full].reshape(-1, 3).T
    rise = z - np.tile(edge, len(Z))
    mask = smooth((rise + 2) / 19)
    part = (
        np.exp(-(((x - 47 + 0.13 * y) / 6) ** 2)) * smooth((z - 127) / 36) * smooth((62 - y) / 90)
    )
    color = mesh.color_attributes["Tone"]
    data = np.empty((len(p), 4), "f")
    color.data.foreach_get("color", data.ravel())
    k = (mask * (1 - 0.16 * part))[:, None]
    dark = np.array([0.028, 0.013, 0.009]) * (0.97 + 0.15 * np.sin(x * 0.55 + z * 0.11))[:, None]
    data[:full, :3] = (1 - k) * data[:full, :3] + k * dark
    color.data.foreach_set("color", data.ravel())
    mesh.update()
    return p[:full].reshape(-1, N, 3)


def hairs(surface, p, rng):
    # Project root bands to the same sculpt the camera sees. Keep the loose fringe
    # and the sweep of the part; de-bulk only the radial loft of the long locks.
    def skin(a, z):
        v = ((z - Z[0]) / 3).clip(0, len(Z) - 1.001)
        u = a * N / (2 * pi)
        i = v.astype(int)
        j = np.floor(u).astype(int)
        t = (v - i)[..., None]
        f = (u - j)[..., None]

        def row(i):
            return (1 - f) * surface[i, j % N] + f * surface[i, (j + 1) % N]

        return row(i) * (1 - t) + row(i + 1) * t

    origin = np.array([0, 9, 31])
    normal = p - origin
    mag = np.linalg.norm(normal, axis=-1, keepdims=True)
    normal /= mag
    # Directional distance field sampled from the sculpt, including the temples.
    table = surface[42:] - origin
    th = np.arctan2(table[:, :, 2], np.linalg.norm(table[:, :, :2], axis=2))
    grid = np.linspace(-1.2, pi / 2, 256)
    lut = np.array([np.interp(grid, t, r) for t, r in zip(th.T, np.linalg.norm(table, axis=2).T)])
    a = np.arctan2(normal[:, :, 0] / 0.91, -normal[:, :, 1])
    u = np.rint(a * N / (2 * pi)).astype(int) % N
    v = np.arcsin(np.clip(normal[:, :, 2], -1, 1))
    r = lut[u, np.rint((v + 1.2) * 255 / (pi / 2 + 1.2)).astype(int).clip(0, 255)]
    t = np.linspace(0, 1, 11)[None, :]
    height = mag[:, :, 0] - r
    lift = rng.uniform(1.6, 6.4, (len(p), 1)) + 0.95 * np.sin(t * pi)
    loft = lift + np.logaddexp(0, (height - 4) * 0.5) * 1.67
    loft *= smooth(t / 0.28)
    loft[:, 0] = -0.3
    p = origin + normal * (r + loft)[..., None]
    # The frontal arc sweeps outwards from each follicle to its own side.
    n = 3150

    def rnd():
        return rng.random((n, 1))

    base = (rnd() - 0.5) * 3.4
    root = boundary(base) + 25 * rnd() ** 2 - 6 * rnd()
    direction = np.where(base < 0.39, -1.0, 1.0)
    temple = smooth((abs(base) - 0.74) / 0.59)
    length = (0.28 + 0.56 * rnd()) * (1 - 0.73 * temple)
    beta = base + direction * length * (0.21 * t + 0.79 * t**1.45)
    z = (
        root
        + (20 + 35 * rnd()) * np.sin(t * pi * 0.86) * (1 - 0.88 * temple)
        - (18 + 36 * rnd()) * t * t
    )
    bottom = boundary(beta) - 5 - 13 * rnd()
    z += smooth(t) * np.maximum(0, bottom - z)
    q = skin(beta, z)
    norm = q - origin
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    extra = (-0.6 + (6 + 15 * rnd()) * np.sin(t * pi * 0.77) ** 0.9) * (1 - 0.62 * temple)
    q += norm * extra[..., None]
    # Each of the face-framing tufts starts on the part and falls differently.
    # The loose ends break the outline without a hard polygon along the forehead.
    bunches = []
    values = []
    for sign, num in [(-1, 14), (1, 9)]:
        for j in range(num):
            count = 104
            h = j / (num - 1)

            def draw():
                return rng.uniform(-1, 1, (count, 1))

            row = h + draw() * 0.019
            a0 = 0.35 + 0.014 * draw() + 0.028 * sign
            stop = (1.32 + 0.64 * row + 0.07 * draw()) * sign
            a = a0 + (stop - a0) * (t**1.26)
            root = 137 + 82 * row + 3 * draw()
            fall = 27 + 78 * row + 8 * draw()
            low = 80 + 77 * row if sign < 0 else 114 + 64 * row
            a1 = smooth(t / 0.46)
            a2 = smooth((t - 0.34) / 0.66)
            z = root * (1 - a1) + low * a1 + (fall - low) * a2
            peak = 21 if sign < 0 else 13
            z += peak * np.sin(t * pi * 2) * (1 - 0.43 * row) + 3 * draw()
            z = np.minimum(243, z)
            tuft = skin(a, z)
            normal = tuft - origin
            normal /= np.linalg.norm(normal, axis=2, keepdims=True)
            loft = 26 + 6 * np.sin(2.71 * j) + 6 * draw() + (10 if sign < 0 else 3)
            shape = np.sin(t * pi) ** 0.72
            tuft += normal * ((loft * shape + 5 * t - 0.4)[..., None])
            bunches.append(tuft)
            values.extend(
                (np.array([0.58, 0.93, 0.31, 0.48, 0.79, 0.18])[j % 6] + draw() * 0.13).flatten()
            )
    return np.concatenate([p, q, *bunches]), np.clip(values, 0, 1)


def ptr(a):
    assert a.flags.c_contiguous
    return C.c_void_p(a.ctypes.data)


def solve(lib, p, w, r, steps):
    count = np.zeros(steps, "d")
    lib.fibers.restype = None
    lib.fibers(p.size // 3, ptr(p), ptr(w), ptr(r), steps, ptr(count))
    assert np.isfinite(p).all()
    return count.astype(int).tolist()


def measure(lib, p, r):
    out = np.zeros(3, "d")
    lib.remaining.restype = None
    lib.remaining(p.size // 3, ptr(p), ptr(r), ptr(out))
    return out.tolist()


def setup(s, lib):
    scalp = roots(s)
    report = {}
    for o in [o for o in s.objects if "strands" in o]:
        main = o.name == "Combed Lead"
        n = 6 if main else 4
        rng = np.random.default_rng(245 + o["strands"])
        m = points(o.data).reshape(-1, 1, 11, 3, 3)
        a, b, c = (m[:, :, :, j, :] for j in range(3))
        mid = (a + c) * 0.5

        def rand():
            return rng.uniform(-1, 1, (len(m), n, 1, 1))

        t = np.linspace(0, 1, 11)[None, None, :, None]
        off = (
            (np.arange(n)[None, :, None, None] + 0.5) * 2 / n
            - 1
            + rand() * 0.62 / n
            + rand() * 0.27 * t
        )
        path = mid + (a - c) * 0.56 * off + (b - mid) * (0.42 + rand() * 0.91 + rand() * 0.4 * t)
        p = path.reshape(-1, 11, 3)
        if main:
            p, tones = hairs(scalp, p, rng)
        h = len(p)
        sizes = rng.uniform(0.000049, 0.000073, (h, 1))
        if main:
            sizes[len(path.reshape(-1, 11, 3)) : -len(tones)] *= 0.84
        r = np.ascontiguousarray(sizes * (1 - 0.86 * np.linspace(0, 1, 11) ** 3.6), "f")
        scale = np.asarray(o.matrix_world.to_scale(), "f")
        p = np.ascontiguousarray(p * scale, "f")
        # Distribute roots tangentially at bind time. Rebuild the tree after
        # each relaxation because the set of candidate pairs changes.
        weights = np.ones_like(r)
        start = measure(lib, p, r)
        for i in range(6):
            solve(lib, p, weights, r, 6)
        after = measure(lib, p, r)
        mat = silk(o)
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Roughness"].default_value = 0.46
        bs.inputs["Specular IOR Level"].default_value = 0.31
        if main:
            mix = next(q for q in mat.node_tree.nodes if q.type == "MIX_RGB")
            mix.inputs[1].default_value = (0.012, 0.005, 0.003, 1)
            mix.inputs[2].default_value = (0.092, 0.047, 0.026, 1)
        obj = fibers("Strands " + o.name[7:], o.parent, p / scale, r / scale.mean(), mat)
        obj["source"] = o.name
        mesh = obj.data
        if main:
            tree = mat.node_tree
            shade = mesh.attributes.new("Chestnut", "FLOAT", "CURVE")
            f = np.concatenate([rng.uniform(0.04, 0.46, h - len(tones)), tones])
            shade.data.foreach_set("value", f.astype("f"))
            attr = tree.nodes.new("ShaderNodeAttribute")
            attr.attribute_name = "Chestnut"
            tree.links.new(attr.outputs["Fac"], mix.inputs[0])
            tree.links.new(mix.outputs[0], bs.inputs["Emission Color"])
            bs.inputs["Emission Strength"].default_value = 0.20
            bs.inputs["Roughness"].default_value = 0.36
        kind = mesh.attributes.get("curve_type") or mesh.attributes.new(
            "curve_type", "INT8", "CURVE"
        )
        kind.data.foreach_set("value", np.ones(h, "b"))
        o.hide_render = True
        o.hide_set(True)
        report[o.name] = dict(count=h, before=start, after=after)
    return report


class Hair:
    def __init__(self, o, lib):
        self.o = o
        self.lib = lib
        n = len(o.data.points)
        self.r = np.empty(n, "f")
        self.p = np.empty((n, 3), "f")
        o.data.attributes["position"].data.foreach_get("vector", self.p.ravel())
        o.data.attributes["radius"].data.foreach_get("value", self.r)
        self.scale = np.array(o.matrix_world.to_scale(), "f")
        self.r *= self.scale.mean()
        self.p *= self.scale
        self.w = np.tile(np.minimum(1, np.linspace(0, 4, 11)) ** 0.9, n // 11).astype("f")
        self.previous = None
        self.lib.allocate.restype = C.c_void_p
        self.lib.update.restype = None
        self.lib.release.restype = None
        self.cache = C.c_void_p(self.lib.allocate(n, ptr(self.p), ptr(self.r)))
        # Low-frequency motion falls away towards the scalp.
        if o.name == "Strands Lead":
            pos = self.p / self.scale
            normal = pos - [0, 9, 31]
            depth = np.linalg.norm(normal / [170, 189, 220], axis=1)
            self.motion = smooth((depth - 0.994) / 0.18).astype("f")
        else:
            self.motion = 0.27 * self.w

    def close(self):
        self.lib.release(self.cache)

    def frame(self, s):
        # Coherent acceleration field in head space. A displacement gradient
        # drives the exposed tips; the relaxing contact solve keeps roots fixed.
        m = np.array(self.o.matrix_world)
        x, y, z = self.p.T
        k = s.frame_current
        phase = k * 0.205 + x * 13 + y * 11
        w = self.motion
        p = self.p.copy()
        wind = 0.0016 if s.name == "30b" else 0.00057
        if self.previous is not None:
            m0, m1 = self.previous
            accel = (m[:3, 3] - 2 * m1 + m0) @ m[:3, :3] / self.scale
            delta = np.clip(accel, -0.006, 0.006)
        else:
            delta = np.zeros(3)
        self.previous = (m[:3, 3] if self.previous is None else self.previous[1], m[:3, 3])
        p[:, 0] += w * (wind * np.sin(phase) - 0.24 * delta[0])
        p[:, 1] += w * (0.42 * wind * np.cos(phase * 1.3) - 0.24 * delta[1])
        p[:, 2] += w * (0.3 * wind * np.sin(phase * 1.1) - 0.18 * delta[2])
        stats = np.zeros(5, "d")
        self.lib.update(self.cache, ptr(p), ptr(self.w), len(stats), ptr(stats))
        stats = stats.astype(int).tolist()
        self.o.data.attributes["position"].data.foreach_set("vector", (p / self.scale).ravel())
        self.o.data.update_tag()
        return stats, p

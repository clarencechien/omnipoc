"""Comb all visible fibre families into one collision space per actor."""

import bpy, ctypes as C
import numpy as np
from forms import fibers
from groom720 import ptr, smooth, measure
from likeness import reshape
from meshwork import LANDMARKS
from stagecraft import name


def draw(label, parent, paths, radius, mat):
    # Use a common polyline layout for the ten-segment capsule solver.
    a = np.asarray(paths)
    v = np.linspace(0, a.shape[1] - 1, 11)
    i = np.minimum(v.astype(int), a.shape[1] - 2)
    u = v - i
    r = np.broadcast_to(radius, a.shape[:2])
    p = a[:, i] + (a[:, i + 1] - a[:, i]) * u[None, :, None]
    r = r[:, i] + (r[:, i + 1] - r[:, i]) * u
    o = fibers(label, parent, p, r, mat)
    o.data.attributes.new("curve_type", "INT8", "CURVE").data.foreach_set(
        "value", np.ones(len(a), "b")
    )
    o["comb"] = True
    return o


def style(s, h, who):
    hero = who == "Lead"
    unit = 1 if hero else 1000
    amount = LANDMARKS[who][-1]

    def shape(p):
        p *= unit
        x, y, z = p.T
        top = smooth((z - 63) / 187)
        fall = smooth((35 - y) / 143)
        part = {"Junior": -12, "Lead": 52, "Bob": -19, "Pony": -26, "Senior": 60, "Host": -5}[who]
        u = np.tanh((x - part) / 28)
        flow = np.sin(0.061 * x + 0.032 * z + 0.029 * y + 0.37 * np.cos(0.05 * y))
        roll = np.sin(0.046 * x - 0.034 * y + 0.045 * z)
        lift = top * (0.52 + fall * 0.58)
        # Lift the root plane on both sides, allowing the part to sink.
        z += amount * lift * (0.47 + 0.43 * u * u + 0.18 * flow + 0.13 * roll)
        x += amount * (0.33 * u - 0.32 * fall + 0.22 * roll) * top
        y -= amount * (0.48 + 0.24 * flow) * top * fall
        if who in ("Junior", "Senior"):
            x += np.sign(x) * (0.5 + 0.5 * flow) * 14 * smooth((z + 12) / 103)
        if who == "Bob":
            x *= 1 - 0.106 * smooth((35 - z) / 159)
        p /= unit

    reshape(s.objects["Crown " + who], shape)
    comb_shader(s.objects["Crown " + who], who)
    for o in h.children_recursive:
        if o.type == "MESH" and name(o) == "Tress":
            o.hide_render = True
            o.hide_set(True)
        if o.type != "CURVES" or o.hide_render:
            continue
        if not ("source" in o or "comb" in o):
            continue
        attr = o.data.attributes
        count = len(o.data.points)
        scale = np.array(o.matrix_world.to_scale()).mean()
        p = np.empty((count, 3), "f")
        attr["position"].data.foreach_get("vector", p.ravel())
        if name(o) != "Copper wave":
            shape(p)
            q = p.reshape(-1, 11, 3)
            phase = 0.015 * q[:, 0:1, 0] * unit + 0.01 * q[:, 0:1, 1] * unit
            t = np.linspace(0, 1, 11)[None, :]
            k = smooth((q[:, :, 2] * unit - 90) / 118) * np.sin(t * np.pi)
            q[:, :, 2] += k * (5 + 6 * np.sin(phase + 4 * t)) / unit
            q[:, :, 0] += k * np.sin(phase + 5 * t) * 5 / unit
        attr["position"].data.foreach_set("vector", p.ravel())
        if "comb" in o:
            # The old sculptural wisps represented bundles up to a millimetre
            # wide. Choose individual strand diameters before fitting contacts.
            r = np.empty(count, "f")
            attr["radius"].data.foreach_get("value", r)
            r = r.reshape(-1, 11)
            amp = r.max(1, keepdims=True) * scale
            rad = 0.000064 + 0.000038 * np.clip(amp / 0.00058, 0, 1)
            r[:] = rad / scale * (1 - 0.91 * np.linspace(0, 1, 11) ** 3.4)
            attr["radius"].data.foreach_set("value", r.ravel())
        o.data.update_tag()


def origin(o):
    return o.parent if o.name == "Strands Lead" else o.parent.parent


def families(o):
    h = origin(o)
    group = [o] + [
        t for t in h.children_recursive if "comb" in t and len(t.data.curves) and not t.hide_render
    ]
    assert len(group) > 1
    return group


def frame_basis(h):
    return np.asarray(h.matrix_world.to_quaternion().to_matrix()).T


def transform(o, h, rot):
    M = np.asarray(o.matrix_world)
    return rot @ M[:3, :3], rot @ (M[:3, 3] - np.asarray(h.matrix_world.translation))


def collect(o):
    h = origin(o)
    rot = frame_basis(h)
    groups = []
    pos = []
    radii = []
    n = 0
    for ob in families(o):
        m = ob.data
        count = len(m.points)
        assert len(m.curves) * 11 == count
        p = np.empty((count, 3), "f")
        r = np.empty(count, "f")
        m.attributes["position"].data.foreach_get("vector", p.ravel())
        m.attributes["radius"].data.foreach_get("value", r)
        M, b = transform(ob, h, rot)
        groups.append((ob, slice(n, n + count), M, b))
        n += count
        pos.append(p @ M.T + b)
        radii.append(r * np.array(ob.matrix_world.to_scale()).mean())
    return groups, np.asarray(np.concatenate(pos), "f"), np.concatenate(radii).astype("f")


def apply(group, p, h):
    rot = frame_basis(h)
    for ob, sl, _, _ in group:
        M, b = transform(ob, h, rot)
        q = np.ascontiguousarray((p[sl] - b) @ np.linalg.inv(M).T, "f")
        ob.data.attributes["position"].data.foreach_set("vector", q.ravel())
        ob.data.update_tag()


def allocate(lib, p, r):
    lib.allocate.restype = C.c_void_p
    lib.release.restype = None
    lib.project.restype = None
    return C.c_void_p(lib.allocate(len(p), ptr(p), ptr(r)))


def project(lib, cache, p, w, bind):
    stats = np.zeros(5, "d")
    lib.project(cache, ptr(p), ptr(w), ptr(stats), int(bind))
    assert np.isfinite(p).all()
    return stats.astype(int).tolist()


def settle(o, lib):
    group, p, r = collect(o)
    before = measure(lib, p, r)
    original = p.copy()
    w = np.ones_like(r)
    for k in range(2):
        cache = allocate(lib, p, r)
        project(lib, cache, p, w, True)
        lib.release(cache)
        after = measure(lib, p, r)
        if not after[0]:
            break
    apply(group, p, origin(o))
    shift = np.linalg.norm(p - original, axis=1) * 1000
    # Select the actual rest groom once. Never hide contacts or switch
    # strands on and off at runtime. The independent audit reads Blender
    # geometry back after this operation.
    rejected = np.zeros(len(r) // 11, np.int32)
    cache = allocate(lib, p, r)
    lib.comb.restype = None
    lib.comb(cache, ptr(p), len(o.data.curves), ptr(rejected))
    lib.release(cache)
    for ob, sl, _, _ in group:
        ids = np.flatnonzero(rejected[sl.start // 11 : sl.stop // 11])
        if len(ids) == len(ob.data.curves):
            ob.hide_render = True
            ob.hide_set(True)
        elif len(ids):
            ob.data.remove_curves(indices=ids.tolist())
            ob.data.update_tag()
    group, p, r = collect(o)
    bind = measure(lib, p, r)
    print("COMBED", o.name, len(p) // 11, before, after, bind, flush=True)
    return dict(
        mean_mm=float(shift.mean()),
        max_mm=float(shift.max()),
        before=before,
        relaxed=after,
        after=bind,
        rejected=int(rejected.sum()),
        original_kept=len(o.data.curves),
        fibres=len(p) // 11,
        passes=k + 1,
    )


class Hair:
    def __init__(self, o, lib):
        self.o = o
        self.lib = lib
        self.h = origin(o)
        self.group, self.p, self.r = collect(o)
        self.previous = None
        self.w = np.tile(np.linspace(0.07, 1, 11) ** 0.6, len(self.p) // 11).astype("f")
        self.tail = o.name == "Strands Pony"
        self.cache = None if self.tail else allocate(lib, self.p, self.r)

    def close(self):
        if self.cache:
            self.lib.release(self.cache)

    def frame(self, s):
        # Continuous wind in head coordinates so adjacent shafts drift
        # together. The animated tie turns gradually below its attachment.
        h = self.h
        rot = frame_basis(h)
        now = np.array(self.o.matrix_world)[:3, 3]
        accel = (
            0
            if self.previous is None
            else np.clip(rot @ (now - 2 * self.previous[1] + self.previous[0]), -0.008, 0.008)
        )
        self.previous = (now if self.previous is None else self.previous[1], now)
        p = self.p.copy()
        for ob, sl, mat, b in self.group:
            if name(ob) != "Copper wave":
                continue
            M, c = transform(ob, h, rot)
            free = (p[sl] - b) @ (M @ np.linalg.inv(mat)).T + c
            u = smooth((np.linalg.norm(p[sl] - b, axis=1) - 0.078) / 0.21)
            p[sl] += (free - p[sl]) * u[:, None]
        x, y, z = p.T
        phase = s.frame_current * 0.158 + 14 * x + 17 * y
        wind = 0.00185 if s.name == "30b" else 0.00079
        amp = smooth((np.linalg.norm(p - [0, 0.006, 0.019], axis=1) - 0.092) / 0.105)
        p += amp[:, None] * (
            wind
            * np.stack([np.sin(phase), 0.3 * np.cos(phase), 0.44 * np.sin(phase * 0.9)], axis=1)
            - 0.23 * accel
        )
        cache = allocate(self.lib, p, self.r) if self.tail else self.cache
        stats = project(self.lib, cache, p, self.w, False)
        if self.tail:
            self.lib.release(cache)
        # Measure again with a fresh BVH. A contact not present in the
        # resting neighbourhood can occur at a swinging tip. Refit locally
        # on the posed points, without changing the strand count.
        for retry in range(4):
            self.verified = measure(self.lib, p, self.r)
            if self.verified[0] == 0 or retry == 3:
                break
            dynamic = allocate(self.lib, p, self.r)
            more = project(self.lib, dynamic, p, self.w, True)
            self.lib.release(dynamic)
            stats = [x + y for x, y in zip(stats, more)]
        apply(self.group, p, h)
        return stats, p


def comb_shader(cap, who):
    """Interpolated comb coordinates carry the undercoat sheen across rotations."""
    obj = cap.data
    n, k = 99, 212
    a = np.linspace(-np.pi, np.pi, k, endpoint=False)[None, :]
    t = np.clip(np.arange(n)[:, None] / 95, 0, 1)
    sweep = {
        "Junior": 0.09,
        "Lead": 0.34,
        "Bob": -0.06,
        "Pony": 0.07,
        "Senior": 0.29,
        "Host": 0.01,
    }[who]
    front = np.clip(np.cos(a), 0, 1)
    bend = (0.54 * np.tanh(3 * (a - sweep)) - 0.27) * front
    q = a - bend * (1 - t) ** 1.34 + 0.094 * np.sin(6 * t + 3 * a) + 0.05 * np.cos(8 * a - 4 * t)
    phi = q * 14 + np.sin(6 * t + a * 3)
    spot = np.cos(phi + 0.53 * np.sin(phi * 2))
    val = np.stack([np.cos(q), np.sin(q), 0.056 * t + np.zeros_like(a)], axis=-1).astype("f")
    obj.attributes.new("Comb flow", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", val.ravel())
    co = np.empty((n, k, 3), "f")
    obj.vertices.foreach_get("co", co.ravel())
    unit = 1 if who == "Lead" else 0.001
    ridge = (2.8 * spot + 1.4 * np.sin(2 * phi) + 1.7 * np.cos(3 * phi)) * smooth(t / 0.4)
    co[:, :, 0] += unit * np.sin(a) * ridge
    co[:, :, 1] -= unit * np.cos(a) * ridge
    co[:, :, 2] += (
        unit * smooth((t - 0.82) / 0.18) * front * (7 * np.sin(46 * q) + 3 * np.sin(71 * q))
    )
    # Turn the flat underside into the scalp instead of showing a wall.
    if who != "Bob":
        co[-3:, :, 2] += unit * front * np.array([[4], [13], [29]])
        co[-4:-1, :, 1] += unit * front * np.array([[5], [8], [5]])
    obj.vertices.foreach_set("co", co.ravel())
    tint = np.empty((n, k, 4), "f")
    attr = obj.color_attributes["Tone"]
    attr.data.foreach_get("color", tint.ravel())
    tint[:, :, :3] *= (1 + 0.21 * spot + 0.13 * np.sin(27 * q) + 0.08 * np.sin(57 * q + 0.8))[
        :, :, None
    ]
    if who == "Senior":
        tint[-5:, :, :3] *= 0.64
    attr.data.foreach_set("color", tint.ravel())
    obj.update()
    tree = cap.active_material.node_tree
    bs = tree.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = 0.29
    bs.inputs["Roughness"].default_value = 0.395
    src = tree.nodes.new("ShaderNodeAttribute")
    src.attribute_name = "Comb flow"
    link = tree.links.new
    color = bs.inputs[0].links[0].from_socket
    for freq, dist, strength in [(16, 0.0046, 0.6), (96, 0.00125, 0.45)]:
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = freq
        noise.inputs["Detail"].default_value = 1.5
        link(src.outputs["Vector"], noise.inputs["Vector"])
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        for j, (loc, v) in enumerate([(0.28, 0.31), (0.72, 1.63)]):
            e = ramp.color_ramp.elements[j]
            e.position = loc
            e.color = (v, v, v, 1)
        link(noise.outputs[0], ramp.inputs[0])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.81
        link(color, mix.inputs[1])
        link(ramp.outputs[0], mix.inputs[2])
        color = mix.outputs[0]
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = dist
        bump.inputs["Strength"].default_value = strength
        link(noise.outputs[0], bump.inputs["Height"])
        if bs.inputs["Normal"].links:
            link(bs.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        link(bump.outputs[0], bs.inputs["Normal"])
    link(color, bs.inputs[0])


def hairline(s, who, art):
    """Fit both sides of the part to the forehead and project design highlights."""
    from measure import MARKS, EDGE

    cap = s.objects["Crown " + who]
    m = cap.data
    p = np.empty((99, 212, 3), "f")
    m.vertices.foreach_get("co", p.ravel())
    unit = 1 if who == "Lead" else 1000
    p *= unit
    a = np.linspace(-np.pi, np.pi, 212, endpoint=False)[None, :]
    t = np.minimum(np.arange(99)[:, None] / 95, 1)
    x, y, z = p.transpose(2, 0, 1)
    fr = MARKS[who][0]
    eye = MARKS[who][3]
    edge = np.array(EDGE[who])
    front = smooth((np.cos(a) - 0.26) / 0.54)
    if who != "Host":
        # Carry the overhang all the way to the skin. The last 20 rings
        # return on an arc, so no flat underside is visible in a low angle.
        low = smooth((t - 0.69) / 0.31)
        lead = who == "Lead"
        fall = {"Lead": 24, "Senior": 49, "Bob": 15, "Pony": 22, "Junior": 25}[who]
        fringe = front * low
        z -= fringe * (fall + 8 * np.sin(11 * a) + 6 * np.cos(16 * a))
        rise = smooth((t - 0.74) / 0.26)
        target = -174 + 48 * (x / 132) ** 2
        y += front * rise**2 * np.maximum(0, target - y + 7)
        z[-3:] += np.array([[4], [9], [14]]) * front
        y[-3:] += np.array([[4], [12], [16]]) * front
        if who == "Senior":
            z -= front * low * 15 * np.sin(4 * a - 0.9)
        if who == "Junior":
            x += np.sin(11 * a + 7 * t) * front * 12 * low
    xx = fr[0] + fr[1] * 0.90 * x / np.max(abs(x))
    hi = fr[2]
    bottom = np.interp(xx, edge[:, 0], edge[:, 1]) - 5
    row = hi + (0.972 - z / z.max()) * (eye - hi) * 1.02 + 7
    row = np.minimum(row, bottom)
    row = np.maximum(row, hi + 7)
    uv = m.uv_layers.new(name="Root colour")
    ij = np.empty(len(m.loops), "i")
    m.loops.foreach_get("vertex_index", ij)
    coords = np.stack([xx / art.size[0], 1 - row / art.size[1]], axis=2)
    uv.data.foreach_set("uv", np.ascontiguousarray(coords.reshape(-1, 2)[ij], "f").ravel())
    strength = front * smooth((0.995 - t) / 0.10) * smooth((t - 0.025) / 0.15)
    if who == "Host":
        strength *= 0
    m.attributes.new("Frontal", "FLOAT", "POINT").data.foreach_set(
        "value", strength.astype("f").ravel()
    )
    m.vertices.foreach_set("co", (p / unit).ravel())
    m.update()
    tree = cap.active_material.node_tree
    bs = tree.nodes["Principled BSDF"]
    link = tree.links.new

    def node(t):
        return tree.nodes.new("ShaderNode" + t)

    def calc(op, u, v):
        n = node("Math")
        n.operation = op
        for endpoint, var in zip(n.inputs, [u, v]):
            if isinstance(var, float):
                endpoint.default_value = var
            else:
                link(var, endpoint)
        return n.outputs[0]

    tex = node("TexImage")
    tex.image = art
    artuv = node("UVMap")
    artuv.uv_map = uv.name
    link(artuv.outputs[0], tex.inputs[0])
    mask = node("Attribute")
    mask.attribute_name = "Frontal"
    lum = node("RGBToBW")
    link(tex.outputs[0], lum.inputs[0])
    # Reject background, face, ears and the white headband from the
    # undercoat. Preserve the shader's natural occlusion along the temples.
    rgb = node("SeparateXYZ")
    link(tex.outputs[0], rgb.inputs[0])
    ok = calc("LESS_THAN", lum.outputs[0], 0.64 if who == "Senior" else 0.26)
    warm = calc("GREATER_THAN", rgb.outputs[0], calc("MULTIPLY", rgb.outputs[2], 1.095))
    if who == "Senior":
        warm = calc("LESS_THAN", rgb.outputs[0], calc("MULTIPLY", rgb.outputs[2], 2.2))
    k = calc("MULTIPLY", calc("MULTIPLY", ok, warm), mask.outputs["Fac"])
    mix = node("MixRGB")
    link(calc("MULTIPLY", k, 0.79), mix.inputs[0])
    link(bs.inputs[0].links[0].from_socket, mix.inputs[1])
    link(tex.outputs[0], mix.inputs[2])
    link(mix.outputs[0], bs.inputs[0])
    bs.inputs["Roughness"].default_value = 0.45

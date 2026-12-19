"""Generate individual renderable fibres and project their capsule contacts."""

import bpy, ctypes as C, numpy as np
from stagecraft import points
from forms import material, fibers


def silk(o):
    color = np.array(o.active_material.diffuse_color[:3])
    mat = material("Strand " + o.name, color, 0.4)
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = 0.42
    t = mat.node_tree
    info = t.nodes.new("ShaderNodeHairInfo")
    mix = t.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*(color * 0.47), 1)
    mix.inputs[2].default_value = (*(color * 1.75), 1)
    t.links.new(info.outputs["Random"], mix.inputs[0])
    t.links.new(mix.outputs[0], bs.inputs[0])
    return mat


class Groom:
    def __init__(self, o, lib, copies):
        self.o = o
        o.hide_render = True
        self.lib = lib
        lib.fibers.restype = None
        n = o["strands"]
        h = n * copies
        self.count = h
        r = np.random.default_rng(253 + h)
        t = np.linspace(0, 1, 11, dtype="f")[None, None, :, None]

        def noise():
            return r.uniform(-1, 1, (n, copies, 1, 1)).astype("f")

        # Stable follicle coordinates in each moving guide's material frame.
        u = 2 * (np.arange(copies)[None, :, None, None] + 0.5) / copies - 1
        self.x = (u + noise() * 0.52 / copies + noise() * 0.42 * t**2).astype("f")
        self.z = (0.48 + noise() * 0.69 + t * noise() * 0.38).astype("f")
        self.phase = noise() * np.pi
        self.w = np.broadcast_to(np.minimum(1, t * 4) ** 1.1, (n, copies, 11, 1)).copy()
        self.r = ((0.000225 + noise() * 0.00005) * (1 - 0.83 * t**4)).astype("f")
        curve = fibers(
            "Fibres " + o.name[7:], None, np.zeros((h, 11, 3)), self.r.reshape(h, 11), silk(o)
        )
        self.mesh = curve.data
        kind = self.mesh.attributes.get("curve_type") or self.mesh.attributes.new(
            "curve_type", "INT8", "CURVE"
        )
        kind.data.foreach_set("value", np.ones(h, "b"))

    def set(self, dg, frame, measure=None):
        o = self.o
        m = np.array(o.matrix_world, "f")
        q = points(o.evaluated_get(dg).data).reshape(-1, 1, 11, 3, 3) @ m[:3, :3].T + m[:3, 3]
        a, b, c = q[:, :, :, 0, :], q[:, :, :, 1, :], q[:, :, :, 2, :]
        mid = (a + c) * 0.5
        path = mid + (a - c) * (0.5 * self.x) + (b - mid) * self.z
        path[:, :, :, 0:1] += 0.00038 * self.w * np.sin(frame * 0.217 + self.phase)
        path = np.ascontiguousarray(path, "f")

        def addr(x):
            assert x.flags.c_contiguous and x.dtype == np.float32
            return C.c_void_p(x.ctypes.data)

        def measure_pairs():
            a = np.zeros(3, "d")
            self.lib.remaining.restype = None
            self.lib.remaining(self.count * 11, addr(path), addr(self.r), C.c_void_p(a.ctypes.data))
            return a.tolist()

        if measure is not None:
            measure["before"] = measure_pairs()
        stats = np.zeros(3, "d")
        self.lib.fibers(
            self.count * 11,
            addr(path),
            addr(self.w),
            addr(self.r),
            len(stats),
            C.c_void_p(stats.ctypes.data),
        )
        if measure is not None:
            measure["after"] = measure_pairs()
        assert np.isfinite(path).all()
        self.mesh.attributes["position"].data.foreach_set("vector", path.ravel())
        self.mesh.update_tag()
        return stats.astype(int).tolist()

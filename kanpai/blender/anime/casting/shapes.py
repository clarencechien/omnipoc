"""Drawing coordinates are right, towards viewer, down. Mesh data is stored in metres."""

from math import pi
import bpy, bmesh
import numpy as np

ACTORS = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"]


def col(hex):
    if not isinstance(hex, str):
        return np.array(hex)
    c = np.array(list(bytes.fromhex(hex))) / 255
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def vec(*values):
    return np.stack(np.broadcast_arrays(*values), -1)


def weight(t):
    return np.clip(t, 0, 1)


def smooth(t):
    x = weight(t)
    return x * x * (3 - 2 * x)


def gauss(x, w=1):
    return np.exp(-((x / w) ** 2))


def mix(a, b, t):
    return np.asarray(a) + (np.asarray(b) - a) * np.asarray(t)[..., None]


def unit(v):
    return np.asarray(v) / np.maximum(1e-12, np.linalg.norm(v, axis=-1, keepdims=True))


def sample(keys, u):
    """Shape-preserving cubic Hermite interpolation of authored section values."""
    k = np.asarray(keys, float)
    x = k[:, 0]
    i = np.clip(np.searchsorted(x, u) - 1, 0, len(k) - 2)
    h = np.diff(x)
    w = h[i]
    t = weight((u - x[i]) / w)
    for y in k.T[1:]:
        slopes = np.diff(y) / h
        m, n = slopes[:-1], slopes[1:]
        d = np.where(m * n > 0, 2 * m * n / (m + n + 1e-12), 0)
        d = np.r_[slopes[0], d, slopes[-1]]
        yield y[i] + (y[i + 1] - y[i]) * smooth(t) + w * t * (1 - t) * (d[i] * (1 - t) - d[i + 1] * t)


def grid(rows, cols, loop=True, caps=False, flip=False):
    a = np.arange(rows * cols).reshape(rows, cols)
    b = np.roll(a, -1, 1)
    f = np.stack((a[:-1], b[:-1], b[1:], a[1:]), axis=-1)
    if not loop:
        f = f[:, :-1]
    if flip:
        f = f[..., ::-1]
    faces = f.reshape(-1, 4).tolist()
    if caps:
        lo, hi = a[0, ::-1].tolist(), a[-1].tolist()
        faces.extend([lo[::-1] if flip else lo, hi[::-1] if flip else hi])
    return faces


def driver(obj, key, ctrl, expr, names, idx=None):
    curve = obj.driver_add(key, idx) if idx is not None else obj.driver_add(key)
    for word in names.split():
        var = curve.driver.variables.new()
        var.name = word
        var.targets[0].id = ctrl
        var.targets[0].data_path = '["' + word + '"]'
    curve.driver.expression = expr
    return curve


def slider(ctrl, name, v=0.0, low=0.0, high=1.0):
    ctrl[name] = float(v)
    ctrl.id_properties_ui(name).update(default=float(v), min=float(low), max=float(high))


def setv(bs, **kwargs):
    for k, v in kwargs.items():
        k = k.replace("_", " ")
        bs.inputs[k].default_value = v


def material(
    label,
    color,
    rough=0.52,
    spec=0.22,
    *,
    paint=False,
    sss=0,
    metal=0,
    sheen=0,
    coat=0,
    emit=0,
    bump=None,
):
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    rgb = (*col(color), 1)
    m.diffuse_color = rgb
    tree = m.node_tree
    n = tree.nodes.new
    link = tree.links.new
    shader = tree.nodes.get("Principled BSDF")
    setv(shader, Base_Color=rgb, Roughness=rough, Metallic=metal, Specular_IOR_Level=spec)
    if sss:
        setv(
            shader, Subsurface_Weight=sss, Subsurface_Scale=0.0045, Subsurface_Radius=(1.0, 0.46, 0.24)
        )
    if sheen:
        setv(shader, Sheen_Weight=sheen, Sheen_Roughness=0.58, Sheen_Tint=(*np.sqrt(col(color)), 1))
    if coat:
        setv(shader, Coat_Weight=coat, Coat_Roughness=0.23)
    if emit:
        setv(shader, Emission_Color=rgb, Emission_Strength=emit)
    if paint:
        p = n("ShaderNodeVertexColor")
        p.layer_name = "Pigment"
        p.location = (-520, 330)
        link(p.outputs["Color"], shader.inputs["Base Color"])
    if bump:
        freq, strength, distance = bump
        p = n("ShaderNodeTexNoise")
        p.location = (-880, -100)
        setv(p, Scale=freq, Detail=1.46, Roughness=0.6)
        q = n("ShaderNodeBump")
        q.location = (-370, -70)
        setv(q, Strength=strength, Distance=distance)
        link(p.outputs["Fac"], q.inputs["Height"])
        link(q.outputs["Normal"], shader.inputs["Normal"])
    return m


def blank(name, parent=None, loc=(0.0, 0.0, 0.0), size=0.02):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    ob.location = loc
    ob.empty_display_size = size
    return ob


def normals(m):
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(m)
    bm.free()


def setco(mesh, points):
    mesh.foreach_set("co", np.ascontiguousarray(points, dtype="f").ravel())


def geom(name, vs, faces, mat, parent=None, colors=None, sub=0, recalc=True):
    data = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    vs = np.asarray(vs).reshape(-1, 3)
    # Invalid references can otherwise reach Blender's native mesh code.
    if not np.isfinite(vs).all() or any(min(f) < 0 or max(f) >= len(vs) for f in faces):
        raise ValueError("Invalid mesh " + name)
    data.from_pydata(vs.tolist(), [], faces)
    if recalc:
        normals(data)
    data.materials.append(mat)
    if mat.get("weave"):
        coords = data.attributes.new(name="Loom", type="FLOAT_VECTOR", domain="POINT")
        coords.data.foreach_set("vector", np.asarray(vs, dtype="f").ravel())
    data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), bool))
    if colors is not None:
        a = data.color_attributes.new(name="Pigment", type="FLOAT_COLOR", domain="POINT")
        rgb = np.asarray(colors).reshape(-1, 3)
        assert len(rgb) == len(vs), (name, len(rgb), len(vs))
        a.data.foreach_set("color", np.column_stack([rgb, np.ones(len(rgb))]).astype("f").ravel())
    if sub:
        mod = ob.modifiers.new("Limit surface", "SUBSURF")
        mod.levels = min(1, sub)
        mod.render_levels = sub
        mod.subdivision_type = "CATMULL_CLARK"
        mod.quality = 1
        mod.use_limit_surface = False
    return ob


def tube(path, radii, segments=10, axis=(0, 1, 0), depth=1):
    path = np.array(path, float)
    d = unit(np.gradient(path, axis=0))
    x = unit(np.cross(d, axis))
    y = unit(np.cross(d, x))
    t = np.linspace(0, 2 * pi, segments, endpoint=False)[None, :, None]
    return path[:, None] + np.broadcast_to(radii, (len(path),))[:, None, None] * (
        x[:, None] * np.cos(t) + depth * y[:, None] * np.sin(t)
    )


def ball(c, r, rows=16, cols=24):
    phi = np.linspace(-1.565, 1.565, rows)[:, None]
    t = np.linspace(0, 2 * pi, cols, endpoint=False)[None]
    return c + np.asarray(r) * vec(np.cos(phi) * np.cos(t), np.cos(phi) * np.sin(t), np.sin(phi))


def ctrlkey(ob, label, xyz, ctrl, expr=None, names=None):
    if not ob.data.shape_keys:
        ob.shape_key_add(name="Rest", from_mix=False)
    key = ob.shape_key_add(name=label, from_mix=False)
    setco(key.data, xyz)
    driver(key, "value", ctrl, expr or label, names or label)
    return key


def thick(ob, size, offset=0):
    m = ob.modifiers.new("Cloth edge", "SOLIDIFY")
    m.thickness = size
    m.offset = offset
    return ob


class Model:
    def __init__(self, parent, scale):
        self.parent = parent
        self.scale = scale
        self.axes = np.asarray([scale, -scale, -scale])

    def xyz(self, q):
        return np.asarray(q) * self.axes

    def mesh(self, name, p, f, mat, colors=None, sub=0, parent=None, recalc=True):
        return geom(name, self.xyz(p), f, mat, parent or self.parent, colors, sub, recalc)

    def panel(
        self, name, p, mat, colors=None, sub=0, *, loop=True, caps=False, parent=None, flip=False
    ):
        if caps and p.shape[1] > 43:
            sub = 0
        return self.mesh(
            name, p, grid(*p.shape[:2], loop, caps, flip), mat, colors, sub, parent, recalc=caps
        )

    def oval(self, name, center, radii, mat, parent=None, sub=1, rows=16, cols=24):
        return self.panel(name, ball(center, radii, rows, cols), mat, sub=sub, caps=True, parent=parent)

    def tube(self, name, path, radii, mat, sub=1, segments=10, axis=(0, 1, 0), depth=1, parent=None):
        p = tube(path, radii, segments, axis, depth)
        return self.panel(name, p, mat, sub=sub, caps=True, parent=parent)

    def cable(self, name, paths, mat, segments=6, sub=1, parent=None):
        verts = []
        faces = []
        k = 0
        for path, radii, axis, depth in paths:
            q = tube(path, radii, segments, axis, depth)
            verts.append(q.reshape(-1, 3))
            faces.extend([[v + k for v in f] for f in grid(*q.shape[:2], True, True)])
            k += q.size // 3
        return self.mesh(name, np.concatenate(verts), faces, mat, sub=sub, parent=parent)

"""Scene primitives in portrait coordinates. One design unit is half a millimetre."""

from math import pi
import bpy
import numpy as np

S = 0.0005


def obj(name, data=None, parent=None):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def material(name, rgb, rough=0.52, ss=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    if ss:
        shader.inputs["Subsurface Weight"].default_value = ss
        shader.inputs["Subsurface Scale"].default_value = 0.0023
    return mat


def mesh(name, parent, xyz, faces, mat, sub=0):
    m = bpy.data.meshes.new(name)
    xyz = np.asarray(xyz).reshape(-1, 3)
    m.from_pydata(xyz.tolist(), [], faces)
    m.materials.append(mat)
    m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool))
    m.update()
    ob = obj(name, m, parent)
    if sub:
        mod = ob.modifiers.new("Finish", "SUBSURF")
        mod.levels = mod.render_levels = sub
    return ob


def grid(m, n, loop=True, reverse=False):
    a = np.arange(m * n).reshape(m, n)
    b = np.roll(a, -1, axis=1)
    f = np.stack([a[:-1], b[:-1], b[1:], a[1:]], axis=2)
    if not loop:
        f = f[:, :-1]
    if reverse:
        f = f[:, :, ::-1]
    return f.reshape(-1, 4).tolist()


def patch(name, parent, xyz, mat, sub=1, loop=True, reverse=False):
    pts = np.asarray(xyz)
    return mesh(name, parent, pts, grid(*pts.shape[:2], loop, reverse), mat, sub)


def ball(name, parent, c, r, mat, n=32, expo=1):
    u, v = np.meshgrid(
        np.linspace(0, 2 * pi, n, endpoint=False), np.linspace(-pi / 2, pi / 2, n // 2 + 1)
    )
    p = np.stack([np.cos(v) * np.sin(u), -np.cos(v) * np.cos(u), np.sin(v)], axis=2)
    return patch(name, parent, c + r * (np.sign(p) * np.abs(p) ** expo), mat, 1)


def spline(points, count):
    p = np.array(points, float)
    t = np.linspace(0, len(p) - 1, count)
    j = np.minimum(t.astype(int), len(p) - 2)
    w = (t - j).reshape(-1, *([1] * (p.ndim - 1)))
    s = np.gradient(p, axis=0)
    return (
        p[j]
        + (p[j + 1] - p[j]) * w * w * (3 - 2 * w)
        + w * (1 - w) * ((1 - w) * s[j] - w * s[j + 1])
    )


def ring_points(path, r, loop=False, n=10):
    path = np.asarray(path)
    d = np.gradient(path, axis=0)
    if loop:
        d = np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    a = []
    prev = np.eye(3)[np.argmin(abs(d[0]))]
    for axis in d:
        prev = prev - axis * axis.dot(prev)
        prev /= np.linalg.norm(prev)
        a.append(prev)
    b = np.cross(d, a)
    u = np.arange(n)[:, None] * (2 * pi / n)
    rings = path[:, None, :] + np.broadcast_to(r, (len(path),))[:, None, None] * (
        np.cos(u) * np.array(a)[:, None] + np.sin(u) * b[:, None]
    )
    return rings


def tube(name, parent, path, r, mat, loop=False, n=10, sub=1):
    rings = ring_points(path, r, loop, n)
    faces = grid(len(path), n)
    if loop:
        faces.extend([[i - n, (i + 1) % n - n, (i + 1) % n, i] for i in range(n)])
    else:
        faces.extend([list(range(n))[::-1], list(range((len(path) - 1) * n, len(path) * n))])
    return mesh(name, parent, rings, [[k % (n * len(path)) for k in f] for f in faces], mat, sub)


def fibers(name, parent, paths, radius, mat):
    pts = np.array(paths, "f")
    m = bpy.data.hair_curves.new(name)
    m.add_curves([pts.shape[1]] * len(pts))
    m.attributes["position"].data.foreach_set("vector", pts.ravel())
    m.attributes.new("radius", "FLOAT", "POINT").data.foreach_set(
        "value", np.broadcast_to(radius, pts.shape[:2]).astype("f").ravel()
    )
    m.materials.append(mat)
    return obj(name, m, parent)


def colors(m, c):
    col = m.color_attributes.new(name="Tone", type="FLOAT_COLOR", domain="POINT")
    col.data.foreach_set("color", np.column_stack((c, np.ones(len(c)))).astype("f").ravel())


def pigment(mat):
    nodes = mat.node_tree.nodes
    vc = nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Tone"
    mat.node_tree.links.new(vc.outputs[0], nodes["Principled BSDF"].inputs["Base Color"])
    return vc.outputs[0]


def grain(mat, scale, distance, strength):
    tree = mat.node_tree
    tex = tree.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 2
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = distance
    bump.inputs["Strength"].default_value = strength
    tree.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], tree.nodes["Principled BSDF"].inputs["Normal"])
    return tex.outputs["Fac"]

"""Lagrangian sampling, skinning and a native, editable Blender point cache."""

import numpy as np
from joints import length


def times(q, r):
    # Quaternion product in Blender's wxyz convention.
    v, w = q[..., 1:], r[..., 1:]
    a, b = q[..., :1], r[..., :1]
    return np.concatenate(
        (a * b - np.sum(v * w, -1, keepdims=True), a * w + b * v + np.cross(v, w)), axis=-1
    )


def skin(t, q, maps):
    """Evaluate dual-quaternion skinning just at material sample points."""
    from performer import quaternion

    tags = [k for k in maps if np.max(maps[k]) > 0.0003]
    W = np.stack([maps[k].reshape(-1) for k in tags])
    rotation = np.stack([quaternion(t.R[k]) for k in tags], 1)
    pos = np.stack([t.D[k][:, :3, 3] for k in tags], 1)
    dual = times(np.pad(pos, ((0, 0), (0, 0), (1, 0))), rotation)
    # Signed average local to this connected part, all relative to its
    # highest weighted link. Preserve the hemisphere across a half-turn.
    dominant = W.sum(1).argmax()
    sign = np.where(np.sum(rotation * rotation[:, dominant : dominant + 1], axis=-1) < 0, -1.0, 1.0)

    def average(r):
        return np.einsum("fbc,bv->fvc", sign[:, :, None] * r, W)

    raw = average(rotation)
    size = length(raw)[..., None]
    real = raw / size
    second = average(dual) / size
    x = real[..., 1:]
    pts = np.asarray(q).reshape(-1, 3)
    rotated = pts + 2 * np.cross(x, np.cross(x, pts) + real[..., :1] * pts)
    return (rotated + times(second, real * [1, -1, -1, -1])[..., 1:]).reshape(t.F, *q.shape)


def world(t, q):
    return np.einsum("fab,f...b->f...a", t.world[:, :3, :3], q) + t.world[:, :3, 3].reshape(
        t.F, *([1] * (q.ndim - 2)), 3
    )


def relative(t, v):
    return np.einsum("fba,f...b->f...a", t.world[:, :3, :3], v)


def local(t, x):
    return relative(t, x - t.world[:, :3, 3].reshape(t.F, *([1] * (x.ndim - 2)), 3))


def cache(tag, values):
    """Animate sparse displacement samples with linear absolute shape keys."""
    import bpy

    seq = np.asarray(values, dtype="f")
    assert np.isfinite(seq).all() and seq.ndim == 3
    n = len(seq[0])
    data = bpy.data.meshes.new("Samples | " + tag)
    data.vertices.add(n)
    data.vertices.foreach_set("co", seq[0].ravel())
    data.update()
    ob = bpy.data.objects.new("Playback | " + tag, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.hide_render = True
    ob.display_type = "WIRE"
    key = ob.shape_key_add(name="001", from_mix=False)
    key.interpolation = "KEY_LINEAR"
    keys = data.shape_keys
    keys.use_relative = False
    start = key.frame
    for i, x in enumerate(seq[1:], 2):
        key = ob.shape_key_add(name=f"{i:03d}", from_mix=False)
        key.interpolation = "KEY_LINEAR"
        key.data.foreach_set("co", x.ravel())
    end = key.frame
    np.testing.assert_allclose(end - start, 10.0 * (len(seq) - 1), atol=0.01)
    for t, k in enumerate(keys.key_blocks, 1):
        keys.eval_time = k.frame
        keys.keyframe_insert(data_path="eval_time", frame=t)
    for f in keys.animation_data.action.fcurves:
        for k in f.keyframe_points:
            k.interpolation = "LINEAR"
    ob.hide_set(True)
    return ob


def node_group():
    """One four-tap material-coordinate interpolator shared by the entire cast."""
    import bpy

    name = "Sewing | sample displacement"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    for pin, kind, direction in [
        ("Geometry", "Geometry", "INPUT"),
        ("Playback", "Object", "INPUT"),
        ("Geometry", "Geometry", "OUTPUT"),
    ]:
        tree.interface.new_socket(name=pin, in_out=direction, socket_type="NodeSocket" + kind)

    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        return n

    link = tree.links.new
    inp = node("NodeGroupInput", -1180, 500)
    out = node("NodeGroupOutput", 815, 541)
    info = node("GeometryNodeObjectInfo", -911, 326)
    info.transform_space = "ORIGINAL"
    link(inp.outputs["Playback"], info.inputs["Object"])
    pos = node("GeometryNodeInputPosition", -910, 65)
    sample = []

    def attr(tag, kind, x, y):
        n = node("GeometryNodeInputNamedAttribute", x, y)
        n.data_type = kind
        n.inputs["Name"].default_value = tag
        return n.outputs["Attribute"]

    for i in range(4):
        y = 412 - 246 * i
        tap = node("GeometryNodeSampleIndex", -440, y)
        tap.data_type = "FLOAT_VECTOR"
        tap.domain = "POINT"
        link(info.outputs["Geometry"], tap.inputs["Geometry"])
        link(pos.outputs["Position"], tap.inputs["Value"])
        link(attr("Anchor " + str(i), "INT", -651, y - 56), tap.inputs["Index"])
        sample.append(tap.outputs["Value"])

    def mix(a, b, t, x, y):
        n = node("ShaderNodeMix", x, y)
        n.data_type = "VECTOR"
        link(a, n.inputs[4])
        link(b, n.inputs[5])
        link(t, n.inputs[0])
        return n.outputs[1]

    uv = node("ShaderNodeSeparateXYZ", -217, 601)
    link(attr("Material coordinate", "FLOAT_VECTOR", -441, 618), uv.inputs[0])
    a = mix(*sample[:2], uv.outputs[0], -31, 391)
    b = mix(*sample[2:], uv.outputs[0], -31, -78)
    final = mix(a, b, uv.outputs[1], 218, 296)
    move = node("GeometryNodeSetPosition", 568, 537)
    link(inp.outputs[0], move.inputs["Geometry"])
    link(final, move.inputs["Offset"])
    link(move.outputs[0], out.inputs[0])
    return tree


def assign(ob, source, indices, uv, first=None):
    import bpy

    data = ob.data
    n = len(data.vertices) if ob.type == "MESH" else len(data.points)
    assert len(indices) == n and len(uv) == n
    for i in range(4):
        layer = data.attributes.get("Anchor " + str(i)) or data.attributes.new(
            "Anchor " + str(i), "INT", "POINT"
        )
        layer.data.foreach_set("value", np.ascontiguousarray(indices[:, i], dtype="i4"))
    tex = data.attributes.get("Material coordinate") or data.attributes.new(
        "Material coordinate", "FLOAT_VECTOR", "POINT"
    )
    tex.data.foreach_set("vector", np.column_stack((uv, np.zeros(n))).astype("f").ravel())
    m = ob.modifiers.new("Motion | " + source.name, "NODES")
    m.node_group = tree = node_group()
    socket = next(k for k in tree.interface.items_tree if k.name == "Playback")
    m[socket.identifier] = source
    if first is None:
        first = sum(1 for mod in ob.modifiers if mod.type == "ARMATURE")
    ob.modifiers.move(len(ob.modifiers) - 1, first)
    return m

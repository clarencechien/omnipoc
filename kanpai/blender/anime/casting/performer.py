"""Bake the local rotations onto the armature. The bind pose remains editable."""

from mathutils import Matrix
import numpy as np
import bpy
from joints import point, length
from blocking import Take
from shapes import blank, ctrlkey, slider


def keys(obj, path, value, group, bone=None):
    if not obj.animation_data:
        obj.animation_data_create()
    if not obj.animation_data.action:
        obj.animation_data.action = bpy.data.actions.new("Performance | " + obj.name)
    action = obj.animation_data.action
    ticks = np.arange(1, len(value) + 1)
    values = np.asarray(value)
    if bone:
        path = bone.path_from_id(path)
    for i, channel in enumerate(np.atleast_2d(values.T)):
        f = action.fcurves.new(path, index=i, action_group=group)
        f.keyframe_points.add(len(ticks))
        f.keyframe_points.foreach_set("co", np.column_stack((ticks, channel)).astype("f").ravel())
        for p in f.keyframe_points:
            p.interpolation = "LINEAR"
        f.update()


def quaternion(m):
    q = np.array([Matrix(v).to_quaternion() for v in m])
    sign = np.where((q[1:] * q[:-1]).sum(1) < 0.0, -1.0, 1.0)
    q[1:] *= np.cumprod(sign)[:, None]
    return q


def lip_contact(a):
    """Pair the vermilion borders on scored p, m and b sounds.

    The upper and lower portions have different vertex counts. Mirror
    the construction angle, not the vertex index. The tiny remaining
    clearance keeps the dark contact line from overlapping. Two bases
    handle a closed mouth that is already rounding into the next vowel.
    """
    if "press" in a.ctrl:
        return
    h = a.head
    (obj,) = [child for child in a.anchor.children if child.name.startswith("Face | orbital")]
    slider(a.ctrl, "press")
    v, _, _, _, mouth = h.surface()
    edge = v[mouth]
    mirror = edge.copy()
    mirror[:, 2] = 2.0 * h.Y - edge[:, 2]
    z = np.arctan2((edge[:, 2] - h.Y) / 29.0, edge[:, 0] / (h.M + 12.0))
    base = np.empty((len(obj.data.vertices), 3), "f")
    obj.data.vertices.foreach_get("co", base.ravel())
    correction = []
    for rounding in (0, 1):
        rings = h.lips(edge, rounding=rounding)[0]
        opposite = h.lips(mirror, rounding=rounding)[0]
        n = rings.size // 3
        if not rounding:
            np.testing.assert_allclose(base[-n - 1 : -1], h.xyz(rings).reshape(-1, 3), atol=2.0e-6)
        offset = (opposite[16] - rings[16]) * 0.5
        offset[:, 2] += 0.049 * np.sin(z)
        w = np.zeros((len(rings), 1, 1))
        w[11:21, 0, 0] = [0.036, 0.116, 0.246, 0.47, 0.728, 1.0, 0.828, 0.541, 0.256, 0.036]
        delta = np.zeros_like(base)
        delta[-n - 1 : -1] = h.xyz(w * offset).reshape(-1, 3)
        correction.append(delta)
    ctrlkey(obj, "Lip press", base + correction[0], a.ctrl, "press", "press")
    ctrlkey(
        obj,
        "Lip press + purse",
        base + correction[1] - correction[0],
        a.ctrl,
        "press*round",
        "press round",
    )


def key_object(obj, transforms, group):
    obj.rotation_mode = "QUATERNION"
    keys(obj, "rotation_quaternion", quaternion(transforms[:, :3, :3]), group)
    keys(obj, "location", transforms[:, :3, 3], group)


def bake(a, t, world=True, props=True):
    r = a.rig
    a.take = t
    if world:
        key_object(r, t.world, "Blocking")
    for pb in r.pose.bones:
        k = pb.name
        rest = np.asarray(pb.bone.matrix_local)
        m = t.D[k]
        if t.parents[k]:
            m = np.linalg.inv(t.D[t.parents[k]]) @ m
        local = np.linalg.inv(rest) @ m @ rest
        keys(r, "rotation_quaternion", quaternion(local[:, :3, :3]), k, pb)
        if not t.parents[k]:
            keys(r, "location", local[:, :3, 3], k, pb)
        else:
            assert length(local[:, :3, 3]).max() < 0.000002, k
    if a.ctrl:
        lip_contact(a)
        for k, v in t.controls.items():
            keys(a.ctrl, '["' + k + '"]', v, "Acting")
    a.drinks = {}
    for tag, m in t.props.items():
        obj = blank("Drink | " + a.who + tag, r)
        key_object(obj, m, "Handle")
        a.drinks[tag] = obj
        if props:
            from glassware import Stein

            Stein(a, t, tag, obj)
    return a


def check(s, a, frames, world=True):
    err = 0.0
    for i in frames:
        s.frame_set(i)
        t = a.take
        for p in a.rig.pose.bones:
            expected = t.D[p.name][i - 1] @ np.asarray(p.bone.matrix_local)
            err = max(err, float(np.max(abs(expected - np.asarray(p.matrix)))))
        if world:
            err = max(err, float(np.max(abs(t.world[i - 1] - np.asarray(a.rig.matrix_world)))))
        if a.ctrl:
            for k, v in t.controls.items():
                err = max(err, abs(float(v[i - 1]) - a.ctrl[k]))
        if a.head:
            expected = point(t.D["Skull"][i - 1], a.xyz(a.block.head))
            pos = a.anchor.matrix_world.translation
            if world:
                expected = point(t.world[i - 1], expected)
            err = max(err, float(length(np.asarray(pos) - expected)))
    print("Baked rig", a.who, "max matrix error", err, flush=True)
    assert err < 0.00006, (a.who, err)
    return err

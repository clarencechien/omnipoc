"""Transfer animated hand controls to the armatures and bound free-wrist extension."""

from math import radians, degrees, pi
from mathutils import Vector, Matrix, Quaternion
import numpy as np
import bpy
from stagecraft import name, points
from cloth720 import coords, write

Z = Vector((0, 0, 1))
X = Matrix.Rotation(pi / 2, 4, "X")


def tree(rig, side, scene):
    wrist = scene.objects[rig.name[4:] + ".Hand" + side]
    palm = next(o for o in wrist.children if name(o) in ("Palm roll", "Grip roll"))
    grip = name(palm) == "Grip roll"
    seg = [(palm, "Palm" + side, "Hand" + side, 0.048, Matrix.Identity(4))]
    for i, k in enumerate(
        sorted((o for o in palm.children if o.type == "EMPTY"), key=lambda o: o.name)
    ):
        j = 0
        while k:
            child = next((o for o in k.children if o.type == "EMPTY"), None)
            id = "Digit.%d.%d%s" % (i + 1, j + 1, side)
            length = child.location.length if child else (0.024 if grip else 0.015)
            # The old grip meshes have their origin inside the glass handle.
            # Place the new pivot at the first real ring, pointing at the second.
            offset = Matrix.Identity(4)
            if grip:
                mesh = next(o for o in k.children if o.type == "MESH")
                rings = points(mesh.data).reshape(-1, 10, 3).mean(1)
                dr = Vector(rings[4] - rings[0])
                offset = (
                    Matrix.Translation(Vector(rings[0]))
                    @ dr.to_track_quat("Z", "Y").to_matrix().to_4x4()
                )
                length = dr.length
            parent = "Palm" + side if j == 0 else seg[-1][1]
            seg.append((k, id, parent, length, offset))
            k = child
            j += 1
    return seg, grip


def wrist_pose(r, side, palm, grip, s):
    hand = r.pose.bones["Hand" + side]
    arm = r.pose.bones["Cuff" + side]
    P = r.matrix_world.inverted() @ palm.matrix_world
    u = arm.vector.normalized()
    v = (P.to_3x3() @ Z).normalized()
    angle = u.angle(v)
    # Preserve the handle and typing contact targets. The free palm follows
    # the forearm, retaining its twist and allowing a soft range for waving.
    typing = s.name == "19" and r.name[4:] not in ("Pony", "Bob")
    if not (grip or typing):
        target = radians(24 if s.name == "19" else 18)
        if angle > target:
            reduction = (angle - target) * 0.80
            R = Quaternion(v.cross(u).normalized(), reduction).to_matrix().to_4x4()
            center = P.translation.copy()
            P = R @ P
            P.translation = center
    return P, degrees(angle), degrees(u.angle(P.to_3x3() @ Z))


def build(s):
    s.frame_set(1)
    arms = [o for o in s.objects if o.type == "ARMATURE"]
    specs = {(r, k): tree(r, k, s) for r in arms for k in (".L", ".R")}
    tracks = {}
    stats = {}
    for (rig, k), (seg, grip) in specs.items():
        tracks[rig, k] = []
        stats[rig.name + k] = {"grip": grip, "before": [], "after": []}
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for (r, k), (seg, grip) in specs.items():
            palm = seg[0][0]
            mat, a, b = wrist_pose(r, k, palm, grip, s)
            rows = {"Hand" + k: r.pose.bones["Hand" + k].matrix.copy()}
            local = {}
            for o, n, parent, length, T in seg:
                if o == palm:
                    m = mat
                else:
                    m = mat @ palm.matrix_world.inverted() @ o.matrix_world
                rows[n] = m @ T @ X
                local[n] = rows[parent].inverted() @ rows[n]
            tracks[r, k].append(local)
            stats[r.name + k]["before"].append(a)
            stats[r.name + k]["after"].append(b)
    s.frame_set(1)
    for r in arms:
        bpy.context.view_layer.objects.active = r
        r.hide_set(False)
        r.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bones = r.data.edit_bones
        neck = bones.new("Cervical")
        neck.head = bones["Spine"].tail
        neck.tail = bones["Head"].head
        neck.parent = bones["Spine"]
        neck.use_connect = True
        for side in (".L", ".R"):
            for o, n, parent, length, T in specs[r, side][0]:
                bone = bones.new(n)
                bone.parent = bones[parent]
                base = bone.parent.matrix @ tracks[r, side][0][n]
                bone.head = base.translation
                bone.tail = bone.head + base.to_3x3().col[1].normalized() * length
                bone.align_roll(base.to_3x3().col[2])
        bpy.ops.object.mode_set(mode="POSE")
        neck = r.pose.bones["Cervical"]
        follow = neck.constraints.new("STRETCH_TO")
        follow.target = r
        follow.subtarget = "Head"
        follow.volume = "NO_VOLUME"
        follow.rest_length = neck.bone.length
        for side in (".L", ".R"):
            for o, n, parent, length, T in specs[r, side][0]:
                b = r.pose.bones[n]
                b.rotation_mode = "QUATERNION"
                rest = b.bone.matrix_local.inverted() @ b.parent.bone.matrix_local
                previous = None
                for frame, row in enumerate(tracks[r, side], 1):
                    pose = rest @ row[n]
                    q = pose.to_quaternion()
                    if previous is not None and q.dot(previous) < 0:
                        q.negate()
                    previous = q.copy()
                    b.rotation_quaternion = q
                    b.location = pose.translation
                    b.keyframe_insert("location", frame=frame, group=n)
                    b.keyframe_insert("rotation_quaternion", frame=frame, group=n)
        bpy.ops.object.mode_set(mode="OBJECT")
        r.select_set(False)
        for side in (".L", ".R"):
            for o, n, parent, length, T in specs[r, side][0]:
                for part in list(o.children):
                    if part.type != "MESH":
                        continue
                    part.parent = r
                    part.parent_type = "BONE"
                    part.parent_bone = n
                    part.matrix_parent_inverse = (
                        Matrix.Translation((0, -r.data.bones[n].length, 0)) @ (T @ X).inverted()
                    )
                    if name(part) == "Digit":
                        part.scale.x *= 0.94
                        part.scale.y *= 0.96
                o.hide_set(True)
        r.show_in_front = True
        r.data.display_type = "STICK"
    for k, data in stats.items():
        for key in ("before", "after"):
            vals = np.array(data[key])
            data[key] = [
                round(float(x), 3) for x in (vals.min(), vals.max(), abs(np.diff(vals)).max())
            ]
    s.frame_set(1)
    return stats

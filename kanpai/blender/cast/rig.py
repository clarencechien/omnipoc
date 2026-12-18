"""Transfer the blocking targets to Blender bones. No handlers needed at playback."""

from math import pi, sin, cos, radians
import bpy
from mathutils import Matrix, Vector, Euler
from model import Actor, obj, ZERO

RX = Matrix.Rotation(pi / 2, 4, "X")
Z = Vector((0, 0, 1))
SIDES = {-1: ".R", 1: ".L"}


class Player(Actor):
    instances = []

    def __init__(self, who, x, y, yaw=0, seated=False):
        super().__init__(who, x, y, yaw, seated)
        self.seated = seated
        self.index = len(self.instances)
        self.instances.append(self)

    def sample(self, scene):
        t = (scene.frame_current - 1) / (scene.frame_end - 1)
        phase = self.index * 2.35
        walk = scene.name == "30b"
        # A small anticipation and staggered follow-through on the original targets.
        bounce = sin(5 * pi * t + phase)
        party = scene.name in ("11", "28d")
        cheer = max(0, sin(pi * (t - 0.13) / 0.88)) if party else 0
        chest = self.body.matrix_basis.copy()
        head = self.head.matrix_basis.copy()
        chest.translation.z += 0.006 * bounce + 0.012 * cheer * sin(9 * pi * t + phase)
        chest @= Euler((0, 0.024 * bounce, 0.025 * sin(3 * pi * t + phase))).to_matrix().to_4x4()
        head @= (
            Euler(
                (
                    0.046 * sin(6 * pi * t + phase) - 0.085 * cheer,
                    0.06 * sin(3 * pi * t + phase),
                    0.063 * bounce,
                )
            )
            .to_matrix()
            .to_4x4()
        )
        if scene.name == "19" and self.who not in ("Bob", "Pony"):
            head @= Matrix.Rotation(0.14, 4, "X")
        if scene.name == "11":
            head @= Matrix.Rotation(0.14, 4, "X")
        if walk:
            chest = Matrix.Translation(
                (0.025 * sin(12 * pi * t), 0, 0.903 - 0.022 * cos(24 * pi * t))
            )
            chest @= (
                Euler((0.05, -0.032 * sin(12 * pi * t), 0.105 * cos(12 * pi * t)))
                .to_matrix()
                .to_4x4()
            )
        pose = {"Spine": chest, "Head": head}
        for i, suffix in SIDES.items():
            wrist = self.hands[i].matrix_basis.copy()
            elbow = self.arms[i][1].location.copy()
            if scene.name == "11" and i in self.grip:
                # Cancel the extra chest motion so the five rims retain the clink.
                wrist = chest.inverted() @ self.body.matrix_basis @ wrist
            if walk:
                swing = i * cos(12 * pi * t)
                wrist = Matrix.Translation(
                    (i * 0.263, -0.081 + 0.212 * swing, -0.107 + 0.067 * abs(swing))
                )
                elbow = Vector((i * 0.266, 0.026 + 0.119 * swing, 0.143))
            pose["Hand" + suffix] = wrist
            pose["Elbow" + suffix] = Matrix.Translation(elbow)
            if self.seated:
                knee = Vector((i * 0.125, -0.39, 0.51))
                ankle = Vector((i * 0.125, -0.395, 0.09))
                pitch = 0
            elif walk:
                # In stance, local motion exactly cancels root travel. In swing,
                # the foot travels two steps with a smooth landing.
                length = 6.29 / 12
                u = (t * 6 + (0.5 if i < 0 else 0)) % 1
                v = max(0, 2 * u - 1)
                y = length * (2 * u - 0.5 - 2 * v * v * (3 - 2 * v))
                ankle = Vector((i * 0.104, y, 0.09 + 0.117 * sin(pi * v) ** 2))
                pitch = 0.32 * sin(2 * pi * v)
                hip = chest @ Vector((i * 0.102, 0, 0))
                delta = ankle - hip
                front = Vector((0, -1, 0))
                bend = (front - front.project(delta)).normalized()
                knee = (hip + ankle) * 0.5 + bend * max(
                    0.0001, 0.428**2 - delta.length_squared / 4
                ) ** 0.5
            else:
                knee = Vector((i * 0.109, -0.046, 0.5))
                ankle = Vector((i * 0.122, 0, 0.09))
                pitch = 0
            pose["Knee" + suffix] = Matrix.Translation(knee)
            pose["Foot" + suffix] = Matrix.Translation(ankle) @ Matrix.Rotation(pitch, 4, "X")
        return pose

    def build_rig(self, samples):
        data = bpy.data.armatures.new(self.who + " • skeleton")
        rig = self.rig = obj("Rig." + self.who, ZERO, self.root, data)
        data.display_type = "OCTAHEDRAL"
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = data.edit_bones
        rest = {}
        stretch = {}

        def control(name, point, parent=None, length=0.068):
            bone = eb.new(name)
            if parent:
                bone.parent = eb[parent]
            bone.head = point
            bone.tail = Vector(point) + Z * length
            bone.align_roll(Vector((0, -1, 0)))
            rest[name] = Vector(point)

        def span(name, offset, parent, target):
            bone = eb.new(name)
            bone.parent = eb[parent]
            bone.head = rest[parent] + Vector(offset)
            bone.tail = rest[target]
            stretch[name] = (target, bone.length)

        h = 0.55 if self.seated else 0.92
        control("Spine", (0, 0, h), length=0.49)
        control("Head", (0, -0.016, h + 0.705), "Spine", 0.18)
        for i, s in SIDES.items():
            control("Hand" + s, (i * 0.26, -0.32, h + 0.13), "Spine")
            control("Elbow" + s, (i * 0.24, -0.02, h + 0.17), "Spine")
            control("Knee" + s, (i * 0.12, -0.39 if self.seated else -0.05, 0.5))
            control("Foot" + s, (i * 0.12, -0.395 if self.seated else 0, 0.09))
            if "ClavicleTip" + s in samples[0][1]:
                control("ClavicleTip" + s, (i * 0.192, 0, h + 0.412), "Spine", 0.034)
                span("Clavicle" + s, (i * 0.037, 0, 0.45), "Spine", "ClavicleTip" + s)
                span("Sleeve" + s, ZERO, "ClavicleTip" + s, "Elbow" + s)
            else:
                span("Sleeve" + s, (i * 0.192, 0, 0.412), "Spine", "Elbow" + s)
            span("Cuff" + s, ZERO, "Elbow" + s, "Hand" + s)
            span("Thigh" + s, (i * 0.102, 0, 0), "Spine", "Knee" + s)
            span("Shin" + s, ZERO, "Knee" + s, "Foot" + s)
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.select_set(False)
        bones = rig.pose.bones
        self.mount = {}
        self.lengths = {}
        for b in bones:
            name = b.name
            if name in stretch:
                target, length = stretch[name]
                c = b.constraints.new("STRETCH_TO")
                c.target, c.subtarget = rig, target
                c.volume = "NO_VOLUME"
                c.rest_length = length
                b.color.palette = "THEME04"
            else:
                b.color.palette = "THEME03"
            self.lengths[name] = b.length
            mount = self.mount[name] = obj(self.who + "." + name, ZERO, rig)
            mount.parent_type = "BONE"
            mount.parent_bone = name
            mount.location = (0, -b.length, 0)
            mount.rotation_euler.x = -pi / 2
        # Convert local object targets into relative pose space. Controls stay
        # independent of the stretch constraints, including the mug orientation.
        for name in rest:
            b = bones[name]
            base = b.bone.matrix_local.inverted()
            if b.parent:
                base @= b.parent.bone.matrix_local @ RX.inverted()
            previous = None
            for frame, values in samples:
                m = base @ values[name] @ RX
                q = m.to_quaternion()
                if previous is not None and q.dot(previous) < 0:
                    q.negate()
                previous = q
                b.location = m.translation
                b.rotation_quaternion = q
                b.keyframe_insert("location", frame=frame, group=name)
                b.keyframe_insert("rotation_quaternion", frame=frame, group=name)
        for f in rig.animation_data.action.fcurves:
            for k in f.keyframe_points:
                k.interpolation = "LINEAR"
        rig.animation_data.action.name = self.who + " • " + bpy.context.scene.name


def transfer(scene):
    actors = Player.instances
    for a in actors:
        a.grip = {
            i
            for i, hand in a.hands.items()
            if any(o.name.startswith("Mug") for o in hand.children)
        }
    if scene.name == "30b":
        for f in actors[0].root.animation_data.action.fcurves:
            if f.data_path == "location":
                for k in f.keyframe_points:
                    k.interpolation = "LINEAR"
                    if f.array_index == 0:
                        # Remove sub-frame drift from rounded quarter marks.
                        k.co.y = -2.73 + 6.29 * (k.co.x - 1) / (scene.frame_end - 1)
            elif f.data_path == "rotation_euler":
                for k in f.keyframe_points:
                    if f.array_index == 2:
                        k.co.y = radians(90)
                        k.interpolation = "LINEAR"
    samples = {a: [] for a in actors}
    for frame in range(1, scene.frame_end + 1):
        scene.frame_set(frame)
        for a in actors:
            samples[a].append((frame, a.sample(scene)))
    scene.frame_set(1)
    bpy.data.batch_remove([o for a in actors for o in a.root.children_recursive])
    for a in actors:
        a.build_rig(samples[a])
    scene.frame_set(1)
    return actors

"""One editable Blender armature with six NLA strips and a rigid study mannequin."""

from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from sample import read

CLIPS = ["drink", "pickup-table", "celebration", "sitting-talking", "idle-talking", "walk-formal"]
NAMES = ["舉手喝飲料", "拿取桌上物品", "慶祝", "坐著交談", "站著交談", "正式步行"]


def actions(s):
    base = None
    curves = []
    for i, name in enumerate(CLIPS):
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(D / (name + ".glb")))
        imported = set(bpy.data.objects) - old
        rig = next(o for o in imported if o.type == "ARMATURE")
        assert len(rig.pose.bones) == 65
        act = rig.animation_data.action
        act.name = f"{i+1:02d}  /  {name}"
        act.use_fake_user = True
        curves.append(act)
        if base is None:
            base = rig
            rig.animation_data_clear()
            imported.discard(rig)
        else:
            for b in rig.data.bones:
                assert (b.head_local - base.data.bones[b.name].head_local).length < 0.0001
        bpy.data.batch_remove(ids=list(imported))
    base.name = "Quaternius • 65 joints"
    base.data.display_type = "STICK"
    base.show_in_front = True
    track = base.animation_data_create().nla_tracks.new()
    track.name = "6 個動作   /   每段 120 格"
    for i, (name, act) in enumerate(zip(CLIPS, curves)):
        frame = 1 + i * 120
        s.timeline_markers.new(f"{i+1:02d}  {NAMES[i]}", frame=frame)
        strip = track.strips.new(act.name, frame, act)
        strip.blend_type = "REPLACE"
        strip.extrapolation = "HOLD_FORWARD"
        strip.repeat = [1, 4, 1, 1, 1, 3][i]
        if strip.frame_end >= frame + 120:
            strip.frame_end = frame + 119.999
    return base


def check(s, rig):
    for i, name in enumerate(CLIPS):
        t, p = read(name)
        worst = 0
        for j in range(0, len(t) - 1, 3):
            s.frame_set(1 + i * 120 + j)
            for bone in rig.pose.bones:
                err = (rig.matrix_world @ bone.head - Vector(p[bone.name][j, :3, 3])).length
                worst = max(err, worst)
        print("ACTION", name, "max error", round(worst * 1000, 4), "mm", flush=True)
        assert worst < 0.0002
    s.frame_set(1)


def model(rig):
    def colour(name, rgb):
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*rgb, 1)
        mat.roughness = 0.47
        return mat

    cloth = colour("Carmine", (0.7, 0.107, 0.04))
    dark = colour("Twilight", (0.024, 0.055, 0.084))
    slate = colour("Denim", (0.076, 0.128, 0.193))
    skin = colour("Maple", (0.96, 0.692, 0.36))
    edge = colour("Honey", (0.61, 0.315, 0.098))
    whites = colour("Ceramic", (0.98, 0.954, 0.86))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16)
    template = bpy.context.object
    for f in template.data.polygons:
        f.use_smooth = True
    collection = bpy.data.collections.new("Mannequin")
    bpy.context.scene.collection.children.link(collection)

    def head(key):
        return rig.data.bones[key].head_local.copy()

    def blob(key, center, radii, material, axis=Vector((0, 0, 1))):
        b = rig.data.bones[key]
        part = bpy.data.objects.new(key, template.data.copy())
        collection.objects.link(part)
        part.data.materials.append(material)
        part.parent = rig
        part.parent_type = "BONE"
        part.parent_bone = key
        bind = b.matrix_local.copy()
        bind.translation = b.tail_local
        m = Matrix.Translation(center) @ axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
        part.matrix_basis = bind.inverted() @ m @ Matrix.Diagonal(Vector((*radii, 1)))
        part.hide_select = True

    def span(key, end, width, colour, extra):
        u, v = head(key), head(end)
        blob(key, (u + v) / 2, (width, width, (v - u).length / 2 + extra), colour, v - u)

    blob("pelvis", head("pelvis"), (0.156, 0.115, 0.133), slate)
    blob("spine_01", head("spine_01") + Vector((0, 0.007, 0.081)), (0.141, 0.11, 0.209), cloth)
    blob("spine_03", head("spine_03") + Vector((0, 0.015, 0.053)), (0.199, 0.12, 0.181), cloth)
    span("neck_01", "Head", 0.055, edge, 0.044)

    def face(pos, radii, mat):
        blob("Head", head("Head") + Vector(pos), radii, mat)

    face((0, 0, 0.059), (0.11, 0.114, 0.141), skin)
    face((0, -0.113, 0.035), (0.018, 0.022, 0.018), edge)
    for side, sign in [("r", -1), ("l", 1)]:

        def k(key):
            return key + "_" + side

        face((sign * 0.042, -0.105, 0.067), (0.012, 0.011, 0.016), dark)
        face((sign * 0.039, -0.115, 0.073), (0.0035, 0.0025, 0.0035), whites)
        face((sign * 0.106, 0, 0.038), (0.016, 0.022, 0.026), edge)
        for bone, radius, mat in [
            ("upperarm", 0.079, cloth),
            ("lowerarm", 0.048, dark),
            ("hand", 0.03, edge),
            ("calf", 0.061, dark),
            ("foot", 0.043, dark),
        ]:
            blob(k(bone), head(k(bone)), (radius,) * 3, mat)
        span(k("upperarm"), k("lowerarm"), 0.062, cloth, 0.02)
        span(k("lowerarm"), k("hand"), 0.047, skin, 0.02)
        mid = (head(k("hand")) + head(k("middle_01"))) / 2
        blob(k("hand"), mid, (0.078, 0.049, 0.024), skin)
        for digit in ["thumb", "index", "middle", "ring", "pinky"]:
            keys = [k(digit + "_0" + str(i)) for i in (1, 2, 3)] + [k(digit + "_04_leaf")]
            for j in range(3):
                span(keys[j], keys[j + 1], 0.011 - 0.00085 * j, skin, 0.006)
        span(k("thigh"), k("calf"), 0.081, slate, 0.042)
        span(k("calf"), k("foot"), 0.06, slate, 0.032)
        blob(k("foot"), head(k("foot")) + Vector((0, -0.083, -0.054)), (0.065, 0.139, 0.05), dark)
    bpy.data.objects.remove(template, do_unlink=True)


def setup(s, rig):
    target = Vector((0, 0, 0.94))

    def aim(obj, p):
        obj.location = Vector(p)
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add()
    s.camera = bpy.context.object
    s.camera.data.type = "ORTHO"
    s.camera.data.ortho_scale = 2.18
    aim(s.camera, (-2.1, -4, 1.62))
    for pos, power in [((-1.45, -1.63, 3.1), 140), ((1.8, -1.3, 2.1), 83), ((-0.6, 1.31, 2.3), 135)]:
        bpy.ops.object.light_add(type="AREA")
        obj = bpy.context.object
        aim(obj, pos)
        obj.data.energy = power
        obj.data.size = 1.6
    s.world = bpy.data.worlds.new("Twilight")
    s.world.color = (0.04, 0.066, 0.10)
    s.render.engine = "CYCLES"
    s.cycles.samples = 8
    s.cycles.use_denoising = False
    s.render.resolution_x, s.render.resolution_y = 720, 900
    s.render.resolution_percentage = 100
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                sp = area.spaces.active
                sp.region_3d.view_perspective = "CAMERA"
                sp.shading.color_type = "MATERIAL"
                sp.overlay.show_overlays = False
    bpy.context.preferences.filepaths.save_version = 0


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, 720
    s.render.fps = 30
    rig = actions(s)
    check(s, rig)
    model(rig)
    setup(s, rig)
    bpy.ops.wm.save_as_mainfile(filepath=str(D / "Actions.blend"), compress=True)

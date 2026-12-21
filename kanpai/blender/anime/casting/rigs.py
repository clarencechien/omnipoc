"""Build individual, editable armatures with IK goals, FK digits and expression dials.

The production animation is sampled from the contact solver. These separate
characters are for posing, untimed art direction and costume fitting.
"""

import sys, math, argparse
from pathlib import Path

import bpy
from mathutils import Vector, Matrix

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from actor import Actor
from sizing import CHART
from shapes import driver, slider
from studio import clear, configure, expressions, point
from viewer import runway

ARMS = ("Arm", "Forearm", "Twist", "Wrist")
LEGS = ("Thigh", "Shin", "Foot")
LIMBS = [(chain, side) for side in (".L", ".R") for chain in (ARMS, LEGS)]


def names(chain, side):
    tip = chain[-1] + side
    return "Reach " + tip, "Pole " + chain[1] + side


def ctrlbones(rig):
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ed = rig.data.edit_bones
    for chain, side in LIMBS:
        a, b, t = (ed[s + side].head.copy() for s in (chain[0], chain[1], chain[-1]))
        axis = (t - a).normalized()
        bend = (b - a) - (b - a).dot(axis) * axis
        assert bend.length > 1.0e-4
        pole = b + bend.normalized() * (0.31 if chain == ARMS else 0.39)
        for i, (name, p) in enumerate(zip(names(chain, side), (t, pole))):
            h = ed.new(name)
            h.head = p
            h.tail = p + Vector((0.0, 0.0, 0.074 if i else 0.107))
            h.use_deform = False
            if i:
                h.align_roll(Vector((0.0, 1.0, 0.0)))
            else:
                eff = ed[chain[-1] + side]
                h.tail = p + eff.vector.normalized() * 0.114
                h.roll = eff.roll
    bpy.ops.object.mode_set(mode="OBJECT")


def make_ik(rig):
    ctrlbones(rig)
    pb = rig.pose.bones
    for chain, side in LIMBS:
        k = pb[chain[-2] + side].constraints.new("IK")
        k.name = "Reach"
        k.target = k.pole_target = rig
        k.subtarget, k.pole_subtarget = names(chain, side)
        k.chain_count = len(chain) - 1
        k.use_stretch = False
        k.iterations = 192
        rot = pb[chain[-1] + side].constraints.new("COPY_ROTATION")
        rot.target = rig
        rot.subtarget = k.subtarget
        prop = chain[-1] + "_ik_" + side[-1]
        slider(rig, prop, 1.0)
        driver(k, "influence", rig, prop, prop)
        driver(rot, "influence", rig, prop, prop)
        a = pb[chain[0] + side].bone
        p = pb[k.pole_subtarget].bone.head_local - a.head_local
        span = pb[k.subtarget].bone.head_local - a.head_local
        x, y = (a.matrix_local.to_3x3().col[i] for i in (0, 1))
        dst = span.cross(p).cross(y).normalized()
        k.pole_angle = -math.atan2(y.dot(x.cross(dst)), x.dot(dst))
        if chain == ARMS:
            twist = pb["Twist" + side]
            twist.lock_ik_x = twist.lock_ik_y = twist.lock_ik_z = True
    bpy.context.view_layer.update()


def report(rig, moving=False):
    bpy.context.view_layer.update()
    evalrig = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pb = evalrig.pose.bones
    stats = []
    for chain, side in LIMBS:
        goal, pole = names(chain, side)
        a, b, t = (pb[s + side] for s in (chain[0], chain[1], chain[-1]))
        axis = (t.head - a.head).normalized()

        def transverse(q):
            v = q - a.head
            return v - axis * v.dot(axis)

        q = transverse(b.head)
        r = transverse(pb[pole].head)
        delta = abs(math.atan2(axis.dot(q.cross(r)), q.dot(r)))
        err = (pb[goal].head - t.head).length
        rest = (b.bone.head_local - b.head).length
        stats.append([round(err * 1000, 4), round(delta * 180.0 / math.pi, 2), round(rest * 1000, 4)])
    print("IK", rig["charted"], moving, stats, flush=True)
    assert max(s[0] for s in stats) < 0.045, stats
    assert max(s[1] for s in stats) < 0.2, stats
    if not moving:
        assert max(s[2] for s in stats) < 0.04, stats
    if not moving:
        mismatch = max(
            (pb[b.name].matrix.col[i] - b.matrix_local.col[i]).length
            for b in rig.data.bones
            if b.use_deform
            for i in range(4)
        )
        print("ALIGNMENT", rig["charted"], mismatch, flush=True)
        assert mismatch < 0.007, mismatch
    return stats


def exercise(rig):
    rest = report(rig)
    for chain, side in LIMBS:
        tip, pole = names(chain, side)
        ctrl = rig.pose.bones[tip]
        offset = (
            Vector((0.021 if side == ".L" else -0.021, -0.206, 0.155))
            if chain == ARMS
            else Vector((0.013, 0.14, 0.121))
        )
        ctrl.location = ctrl.bone.matrix_local.to_3x3().inverted() @ offset
    moved = report(rig, True)
    for chain, side in LIMBS:
        tip, pole = names(chain, side)
        rig.pose.bones[tip].location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    return dict(standing=rest, reaching=moved)


def objects(rig):
    """Arrange controls and mark the two sides. Widgets have no renderable instances."""

    def widget(name, diamond):
        obj = bpy.data.meshes.new(name)
        verts = []
        edges = []
        count = 4 if diamond else 32
        radius = 0.45 if diamond else 0.59
        for a in range(3):
            offset = len(verts)
            for i in range(count):
                t = 2.0 * math.pi * i / count
                xyz = (0.0, radius * math.cos(t), radius * math.sin(t))
                verts.append(xyz[a:] + xyz[:a])
                edges.append((offset + i, offset + (i + 1) % count))
        obj.from_pydata(verts, edges, [])
        return bpy.data.objects.new(name, obj)

    target = widget("Handle", False)
    pole = widget("Pole", True)
    rig.show_in_front = True
    rig.data.display_type = "STICK"
    cols = {
        k: rig.data.collections.new(k)
        for k in ("01 Goals", "02 Spine", "03 Arms", "04 Legs", "05 Fingers")
    }
    for pb in rig.pose.bones:
        k = pb.name
        pb.color.palette = (
            "THEME04" if k.endswith(".L") else "THEME01" if k.endswith(".R") else "THEME03"
        )
        if k.startswith(("Reach ", "Pole ")):
            ctl = k.startswith("Reach ")
            pb.custom_shape = target if ctl else pole
            pb.lock_scale = (True,) * 3
            if not ctl:
                pb.lock_rotation = (True,) * 3
            dest = "01 Goals"
        elif k.startswith("Finger."):
            dest = "05 Fingers"
        elif k.startswith(LEGS):
            dest = "04 Legs"
        elif k.startswith(ARMS + ("Clavicle",)):
            dest = "03 Arms"
        else:
            dest = "02 Spine"
        cols[dest].assign(pb.bone)
    for c in list(rig.data.collections):
        if c.name not in cols:
            rig.data.collections.remove(c)
    rig.data.bones.active = rig.data.bones["Reach Wrist.L"]


def pose_controls(rig, face):
    for name, v in expressions("soft").items():
        lo = -1.0 if name in ("brows", "look_x", "look_up", "asym") else 0.0
        slider(rig, name, float(v), low=lo)
        driver(face, '["' + name + '"]', rig, name, name)


def layout(s, a):
    rig = a.rig
    objects(rig)
    pose_controls(rig, a.ctrl)
    runway(s, a)
    point(s, z=0.5 * a.block.height, scale=a.block.height * 1.133)
    s.render.resolution_x = 900
    s.render.resolution_y = 1386
    s.render.filepath = "//" + a.who + ".png"
    s.render.use_file_extension = True
    s.render.use_persistent_data = False
    s.name = a.who + " | Fitting room"
    # Distinguish animator controls and support meshes in the Outliner.
    col = {}
    for key in ("01 Rig", "02 Face", "03 Costume and skin", "04 Lighting", "05 Fitting"):
        col[key] = bpy.data.collections.new(key)
        s.collection.children.link(col[key])
    for obj in list(s.collection.objects):
        parent = obj
        while parent.parent and parent not in (rig, a.anchor):
            parent = parent.parent
        if obj == rig or obj == a.ctrl:
            group = "01 Rig"
        elif obj.type in ("LIGHT", "CAMERA"):
            group = "04 Lighting"
        elif obj.hide_render:
            group = "05 Fitting"
        elif parent == a.anchor:
            group = "02 Face"
        else:
            group = "03 Costume and skin"
        col[group].objects.link(obj)
        s.collection.objects.unlink(obj)
        if obj != rig:
            obj.hide_select = True
        if obj.type == "EMPTY":
            obj.empty_display_size = 0.002
        if obj.type in ("CAMERA", "LIGHT"):
            obj.hide_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    for area in bpy.context.screen.areas:
        space = area.spaces.active
        if area.type == "VIEW_3D":
            rv = space.region_3d
            rv.view_location = (0.0, 0.0, 0.5 * a.block.height)
            rv.view_distance = 1.83
            rv.view_rotation = Matrix.Rotation(0.5 * math.pi, 3, "X").to_quaternion()
            rv.view_perspective = "ORTHO"
            space.overlay.show_floor = False
            space.overlay.show_cursor = False
            space.overlay.show_relationship_lines = False
            space.shading.color_type = "MATERIAL"
        if area.type == "PROPERTIES":
            space.context = "OBJECT"
    note = bpy.data.texts.new("Posing.txt")
    note.write("""乾杯クエスト  /  CASTING
Pose Mode 裡移動 Reach Wrist 和 Reach Foot，旋轉同一圈來調整掌心和腳底方向。
Pole 控制肘或膝的彎曲面。左右側以角色自己的左右為準。
在 Skeleton 的 Object Properties / Custom Properties 可調 IK 權重和十項表情參數。
IK 設為零後可直接旋轉 FK 鏈。手指為三節 FK。按 Alt-G、Alt-R 可重設已選骨頭。
此檔供自由擺姿。成片的逐格動捕、布料與接觸解算見 export.py 和 sequence.py。
""")
    bpy.context.view_layer.update()


def check_expression(rig):
    """Check an edited performance after serialisation, including material drivers."""
    skin = bpy.data.objects["Face | orbital and oral rings"]
    keys = skin.data.shape_keys
    for field in ("Facial gloss", "Smile warmth"):
        assert skin.data.attributes[field].domain == "POINT"
    for amount in (0.0, 0.74):
        rig["look_x"] = amount
        rig["jaw"] = 0.11 if amount else 0.0
        rig["smile"] = amount
        rig["cheek"] = 0.9 * amount
        rig.update_tag()
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()

        def read(label):
            return bpy.data.objects[label].evaluated_get(graph)

        for side, sign in ((".L", 1), (".R", -1)):
            iris = read("Gaze" + side).rotation_euler.z
            gleam = read("Corneal reflection" + side).rotation_euler.z
            assert abs(iris - (amount * 0.365 - sign * 0.038)) < 1.0e-5
            assert abs(gleam - (amount * 0.159 - sign * 0.019)) < 1.0e-5
        lip = keys.evaluated_get(graph).key_blocks["Upper lip roll"].value
        assert lip > 0.48 if amount else lip == 0.0, lip
        material = skin.active_material.evaluated_get(graph)
        pressure = material.node_tree.nodes["Malar response"].inputs[1].default_value
        assert abs(pressure - (0.77 * 0.9 + 0.23) * amount) < 1.0e-5, pressure


def check(path, who):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rig = bpy.data.objects["Skeleton | " + who]
    face = bpy.data.objects["Expression " + who]
    assert sum(b.use_deform for b in rig.data.bones) == 51 and len(rig.data.bones) == 59
    assert len(rig.data.collections) == 5
    assert all(rig.pose.bones[names(c, k)[0]].custom_shape is not None for c, k in LIMBS)
    assert all(rig.pose.bones[c[-2] + k].constraints["Reach"].influence > 0.999 for c, k in LIMBS)
    records = exercise(rig)
    rig["jaw"] = 0.783
    rig["Wrist_ik_L"] = 0.0
    rig.update_tag()
    bpy.context.view_layer.update()
    ev = bpy.context.evaluated_depsgraph_get()
    assert abs(face.evaluated_get(ev)["jaw"] - 0.783) < 1.0e-5
    assert rig.evaluated_get(ev).pose.bones["Twist.L"].constraints["Reach"].influence < 0.001
    check_expression(rig)
    print("CHECKED", who, path.stat().st_size, records, flush=True)


def main():
    if not bpy.app.background:
        raise RuntimeError(
            "Run with blender -b --factory-startup, as this builder loads a clean scene for each rig."
        )
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("cast", nargs="*")
    p.add_argument("--bones", action="store_true")
    p.add_argument("--draft", action="store_true")
    p.add_argument("--check", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for who in args.cast or CHART:
        assert who in CHART
        s = clear()
        actor = Actor(who, detail=int(not args.draft))
        if not args.bones:
            configure(s, 96)
            actor.setup()
        make_ik(actor.rig)
        exercise(actor.rig)
        if args.bones:
            continue
        layout(s, actor)
        dest = args.folder.resolve() / (who + ".blend")
        dest.parent.mkdir(exist_ok=True, parents=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
        print("SAVED", who, dest.stat().st_size, flush=True)
        if args.check:
            check(dest, who)


if __name__ == "__main__":
    main()

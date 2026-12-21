"""Export an editable standing take with embedded guide motion, rigs and camera."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from five import (
    Actor,
    PLAYERS,
    COUNT,
    WIDE,
    FPS,
    Hair,
    blocking,
    bake,
    clear,
    camera,
    configure,
    exterior,
    followers,
    lighting,
    tick,
)
from performer import keys
from scene import unpack, pack, guide_file

MARKS = {1: "全身", 26: "轉身抬手", 41: "近景", 52: "馬尾先笑", 79: "短髮回應", 118: "收住笑意"}
TEST = [1, 12, 26, 38, 40, 41, 42, 52, 67, 79, 99, 107, 118, 125]


def retime():
    # Re-sample exactly at the original Blender subframes. Stretching the
    # key times instead can shift the nearest face selected at a sleeve fold.
    t = np.arange(1, COUNT + 1)
    sample = np.array([int(tick(f)) + float(np.float32(tick(f) - int(tick(f)))) for f in t], dtype="f")
    for action in bpy.data.actions:
        for f in action.fcurves:
            points = f.keyframe_points
            if not len(points):
                continue
            if any(k.interpolation != "LINEAR" for k in points):
                raise ValueError(f"Nonlinear input on {f.data_path}")
            values = [f.evaluate(float(q)) for q in sample]
            points.clear()
            points.add(COUNT)
            points.foreach_set("co", np.column_stack([t, values]).astype("f").ravel())
            for k in points:
                k.interpolation = "LINEAR"
            f.update()


def photograph(cam):
    tracks = {}
    for n in range(1, COUNT + 1):
        camera(cam, n)
        for ob, path, x in [
            (cam, "location", tuple(cam.location)),
            (cam, "rotation_euler", tuple(cam.rotation_euler)),
            (cam.data, "lens", cam.data.lens),
            (cam.data, "dof.focus_distance", cam.data.dof.focus_distance),
            (cam.data, "dof.aperture_fstop", cam.data.dof.aperture_fstop),
        ]:
            tracks.setdefault((ob, path), []).append(x)
    for (ob, path), values in tracks.items():
        if path == "rotation_euler":
            values = np.unwrap(values, axis=0)
        keys(ob, path, np.array(values), "Shots")
    for ob in (cam, cam.data):
        for f in ob.animation_data.action.fcurves:
            f.keyframe_points[WIDE - 1].interpolation = "CONSTANT"


def display(scene):
    scene.name = "Kanpai | Noren"
    scene.frame_start = 1
    scene.frame_end = COUNT
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.use_persistent_data = False
    scene.render.filepath = "//frames/Noren-"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_min_samples = 10
    scene.cycles.adaptive_threshold = 0.039
    scene.camera.name = "Wide to close | 40 to 41"
    for n, label in MARKS.items():
        scene.timeline_markers.new(label, frame=n)
    for ob in scene.objects:
        ob.select_set(False)
        if ob.type == "EMPTY":
            ob.empty_display_size = 0.008
    ctrl = bpy.data.objects["Expression Pony"]
    bpy.context.view_layer.objects.active = ctrl
    ctrl.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.camera = scene.camera
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_overlays = False
                view.shading.type = "SOLID"
                view.shading.color_type = "MATERIAL"
            if area.type == "PROPERTIES":
                area.spaces.active.context = "OBJECT"
    note = bpy.data.texts.new("暖簾下的笑聲")
    note.write("""乾杯クエスト  /  125 格，25 fps
攝影機在第 40 與 41 格之間切換焦距與位置。第 52、79 格是兩次笑容。
在大綱視圖選 Expression Pony 或 Expression Bob，自訂屬性有視線和表情。
選 Skeleton | Pony 或 Skeleton | Bob，切到姿勢模式後在視窗打開覆疊顯示。
髮束用內嵌的導引線播放。細絲逐格接觸、影片降噪與配樂在出片流程處理。
編輯大幅度動作後，請重新檢查手指和衣服。修改時另存新檔。
""")
    scene.frame_set(1)


def read_state(s, names):
    graph = bpy.context.evaluated_depsgraph_get()
    states = {}
    for who in PLAYERS:
        body = bpy.data.objects["Skeleton | " + who]
        states["bones" + who] = np.stack(
            [np.asarray(body.matrix_world @ b.matrix) for b in body.pose.bones]
        )
        ctrl = bpy.data.objects["Expression " + who]
        states["face" + who] = np.asarray(
            [ctrl[k] for k in sorted(ctrl.keys()) if isinstance(ctrl[k], (float, int))]
        )
    states["camera"] = np.r_[
        np.asarray(s.camera.matrix_world).ravel(),
        s.camera.data.lens,
        s.camera.data.dof.focus_distance,
        s.camera.data.dof.aperture_fstop,
    ]
    for name in names:
        obj = bpy.data.objects[name].evaluated_get(graph)
        if obj.type == "CURVES":
            data = obj.data.attributes["position"].data
            pts = np.empty((len(data), 3), "f")
            data.foreach_get("vector", pts.ravel())
        else:
            pts = np.empty((len(obj.data.vertices), 3), "f")
            obj.data.vertices.foreach_get("co", pts.ravel())
        states[name] = pts[::31].copy()
    return states


def verify(path, names, before, projection):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    assert scene.frame_end == COUNT and scene.render.fps == 25
    assert (scene.render.resolution_x, scene.render.resolution_y) == (1280, 720)
    assert len(scene.timeline_markers) == len(MARKS)
    assert not bpy.data.libraries
    deviation = {}
    for f, original in before.items():
        scene.frame_set(f)
        current = read_state(scene, names)
        for k, a in original.items():
            deviation[k] = max(deviation.get(k, 0), float(np.max(abs(current[k] - a))))
            np.testing.assert_allclose(current[k], a, rtol=0, atol=0.00003, err_msg=f"{f} {k}")
    print("SAMPLING", deviation, flush=True)
    track = json.loads(projection.read_text().split("=", 1)[1].strip()[:-1])
    peak = 0
    for f, row in enumerate(track["frames"], 1):
        scene.frame_set(f)
        for who, pose in zip(PLAYERS, row):
            rig = bpy.data.objects["Skeleton | " + who]
            for name, xy in zip(track["bones"], pose):
                bone = rig.pose.bones[name]
                points = []
                for p in [bone.head, bone.tail]:
                    v = world_to_camera_view(scene, scene.camera, rig.matrix_world @ p)
                    points.extend([1280 * v.x, 720 * (1 - v.y)])
                peak = max(peak, float(np.max(abs(np.array(points) - xy))))
    assert peak < 0.16, peak
    print("REOPEN", len(before), len(names), len(track["frames"]), peak, "px", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--guides", type=Path, default=HERE / "guides")
    p.add_argument("--solve", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    dest = args.output.resolve()
    if not bpy.app.background or dest.suffix != ".blend" or dest.exists():
        p.error("Use Blender in background and choose an unused .blend path")
    dest.parent.mkdir(parents=True, exist_ok=True)
    scene = clear()
    cam = configure(scene, 48, world=(0.147, 0.153, 0.22))
    names = []
    for name in PLAYERS:
        a = Actor(name, shot="five").setup()
        bake(a, blocking(a))
        if args.solve:
            hair = pack(args.guides, Hair(a, args.solve))
        else:
            hair = unpack(guide_file(args.guides, name), a)
        followers(hair)
        names.extend(
            [
                a.surfaces["Arm.L"].name,
                a.surfaces["Lantern.L" if name == "Bob" else "Bunched sleeve.L"].name,
                hair.lofts[0][0].name,
                hair.curves[0][0].name,
            ]
        )
    exterior()
    lighting(scene)
    display(scene)
    before = {}
    if args.check:
        for f in TEST:
            pos = tick(f)
            scene.frame_set(int(pos), subframe=pos - int(pos))
            camera(cam, f)
            bpy.context.view_layer.update()
            before[f] = read_state(scene, names)
    retime()
    photograph(cam)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print("STAGE", dest, dest.stat().st_size, flush=True)
    if args.check:
        verify(dest, names, before, HERE / "five_pose.js")


if __name__ == "__main__":
    main()

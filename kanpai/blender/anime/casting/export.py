"""Rebuild editable 25 fps Blender scenes from the same armatures and pattern caches.

Animation and hair guides are internal to the .blend. The high-density
strand contact pass and the film denoiser run in sequence.py at render time.
"""

import argparse, sys
from pathlib import Path
import bpy, numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from sequence import Company
from timeline import CUTS, DURATIONS
from lens import expose
from deform import cache, assign
from performer import keys
from location import before


def followers(h):
    """A one-index special case of the four-tap garment interpolator."""
    base = cache(h.tag + " | Hair guides", h.values)

    def bind(ob, ids):
        assign(ob, base, np.broadcast_to(ids[:, None], (len(ids), 4)), np.zeros((len(ids), 2)), 0)

    for ob, xyz, ids in h.lofts:
        bind(ob, ids)
    start = 0
    for ob, n in h.curves:
        ob.data.attributes["position"].data.foreach_set("vector", h.rest[start : start + n].ravel())
        ob.data.update_tag()
        bind(ob, h.ids[start : start + n])
        start += n
    assert start == len(h.rest)


def retime(factor):
    """The baked scene uses capture ticks. Keep every subframe when moving to the editorial clock."""
    for action in bpy.data.actions:
        for f in action.fcurves:
            n = len(f.keyframe_points)
            if not n:
                continue
            columns = {}
            for attr in ("co", "handle_left", "handle_right"):
                v = np.empty((n, 2), "f")
                f.keyframe_points.foreach_get(attr, v.ravel())
                v[:, 0] = 1.0 + factor * (v[:, 0] - 1.0)
                columns[attr] = v
            for attr, v in columns.items():
                f.keyframe_points.foreach_set(attr, v.ravel())
            f.update()


def camera_and_lights(stage, length):
    s, cam = stage.s, stage.cam
    lamps = [lamp for rim in stage.stage.rims for lamp, *_ in rim.boxes]
    props = {}

    def record(ob, key, v):
        props.setdefault((ob, key), []).append(v)

    cuts = CUTS[s.name]
    for j in range(1, stage.F + 1):
        frame = 1.0 + (j - 1.0) * length / stage.F
        expose(s, cam, stage.actors, j, frame)
        stage.stage.pose(j, frame)
        record(cam, "location", tuple(cam.location))
        record(cam, "rotation_quaternion", tuple(cam.rotation_quaternion))
        record(cam.data, "lens", cam.data.lens)
        record(cam.data, "clip_start", cam.data.clip_start)
        record(cam.data, "dof.focus_distance", cam.data.dof.focus_distance)
        record(cam.data, "dof.aperture_fstop", cam.data.dof.aperture_fstop)
        for o in lamps:
            record(o, "location", tuple(o.location))
            record(o, "rotation_euler", tuple(o.rotation_euler))
            record(o.data, "energy", o.data.energy)
    for (o, key), data in props.items():
        track = np.asarray(data)
        if key == "rotation_euler":
            track = np.unwrap(track, axis=0)
        if key == "rotation_quaternion":
            sign = np.where((track[1:] * track[:-1]).sum(1) < 0.0, -1.0, 1.0)
            track[1:] *= np.cumprod(sign)[:, None]
        keys(o, key, track, "Photography")
    # Hold the last frame of each outgoing angle. No interpolation across cuts.
    for o in (cam, cam.data):
        for f in o.animation_data.action.fcurves:
            for j in cuts[1:]:
                f.keyframe_points[j - 2].interpolation = "CONSTANT"
    for m in list(s.timeline_markers):
        if m.name.startswith("Take "):
            s.timeline_markers.remove(m)
        else:
            m.frame = round(1.0 + (m.frame - 1.0) * stage.F / length)
    for i, j in enumerate(cuts):
        s.timeline_markers.new("Take " + str(i + 1), frame=j)


def snapshot(s):
    g = bpy.context.evaluated_depsgraph_get()
    values = {}
    for o in s.objects:
        if o.type == "ARMATURE":
            values[o.name] = np.array([np.asarray(p.matrix) for p in o.pose.bones])
            values[o.name + "/world"] = np.asarray(o.matrix_world).copy()
        if o.name.startswith("Expression "):
            values[o.name] = np.array(
                [
                    o[k]
                    for k in (
                        "jaw",
                        "smile",
                        "blink",
                        "cheek",
                        "look_x",
                        "look_up",
                        "brows",
                        "round",
                        "wide",
                        "asym",
                        "press",
                    )
                ]
            )
    values["picture"] = np.asarray(s.camera.matrix_world).copy()
    values["lens"] = [
        s.camera.data.lens,
        s.camera.data.dof.focus_distance,
        s.camera.data.dof.aperture_fstop,
    ]
    for ob in s.objects:
        if ob.name.startswith(("Playback | ", "Face | orbital and oral rings")):
            obj = ob.evaluated_get(g)
            v = np.empty((len(obj.data.vertices), 3), "f")
            obj.data.vertices.foreach_get("co", v.ravel())
            values[ob.name] = v
    return values


def validate(s, expected):
    for j, frame in expected.items():
        s.frame_set(j)
        after = snapshot(s)
        err = {}
        for k, v in frame.items():
            err[k] = np.max(np.abs(after[k] - np.asarray(v)))
        worst = max(err, key=err.get)
        print("PLAYBACK", s.name, j, worst, float(err[worst]), flush=True)
        assert err[worst] < 0.00012, (s.name, j, worst, err[worst])
    g = bpy.context.evaluated_depsgraph_get()
    for ob in s.objects:
        if ob.type not in ("CURVES", "MESH"):
            continue
        for m in ob.modifiers:
            if m.type == "NODES" and m.name.startswith("Motion | "):
                assert not getattr(m, "error", ""), (ob.name, m.error)
                obj = ob.evaluated_get(g)
                assert len(obj.data.attributes["position"].data) > 0, ob.name


def write(stage, path, check=False, samples=16):
    s = stage.s
    duration = stage.F
    length = s.frame_end
    for h in stage.hair:
        followers(h)
    expected = {}
    if check:
        stops = [tick + 1 for tick in stage.actors["Lead"].take.closures]
        for j in sorted(set(CUTS[s.name] + [duration, duration // 2] + stops)):
            f = before(s, j)
            expose(s, stage.cam, stage.actors, j, f)
            stage.stage.pose(j, f)
            bpy.context.view_layer.update()
            expected[j] = snapshot(s)
    retime(duration / length)
    camera_and_lights(stage, length)
    s.frame_end = duration
    s["source_frames"] = length
    s["hair_playback"] = "Baked guides. Run sequence.py to refit per-strand collisions at render time."
    s.render.resolution_x = 1920
    s.render.resolution_y = 1080
    s.render.filepath = "//renders/" + s.name + "-"
    s.cycles.samples = samples
    s.render.use_persistent_data = False
    s.frame_set(1)
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type == "VIEW_3D":
                view = ar.spaces.active
                view.camera = s.camera
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_overlays = False
                view.shading.type = "SOLID"
                view.shading.color_type = "MATERIAL"
    path.parent.mkdir(exist_ok=True, parents=True)
    assert path.resolve() != (D.parent / "atelier" / "shots" / path.name).resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    if check:
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
        validate(bpy.context.scene, expected)
    print("EXPORTED", path, path.stat().st_size, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("shot", choices=DURATIONS)
    p.add_argument("folder", type=Path)
    p.add_argument("--check", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--spp", type=int, default=16)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    stage = Company(args.work.resolve(), args.shot, preview=args.preview)
    stage.close()
    path = args.folder.resolve() / (args.shot + ".blend")
    write(stage, path, check=args.check, samples=args.spp)


if __name__ == "__main__":
    main()

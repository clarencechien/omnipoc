"""Append the six portrait collections onto the existing four animated body rigs."""

import sys, math, json, subprocess, tempfile
from pathlib import Path
import bpy
from math import sin, pi, exp

D = Path(__file__).resolve().parent
A = D.parent
sys.path[:0] = [str(A / "turn"), str(A)]
import render_cast as turn
from render_cast import run

sys.path.insert(0, str(A / "sculpt"))
import facings
from voice import articulation, BOUNDS
from beats import timing
from take import output
from sets import soft


def performance(s, who, ctrl):
    a, b = BOUNDS[s.name]
    index = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"].index(who)
    lead = not index
    offset = [0, 0.02, 0.032, 0.012, 0.026, 0.04][index]
    # Bake on the source timebase. The resampling in expose() matches
    # the original cut, down to the change between Detail and Master.
    for f in range(1, s.frame_end + 1):
        t = (f - 1) * (b - a) / s.frame_end / 25.0
        phase = 2.04 * t + index * 1.77
        sings = lead or (s.name in ("11", "28d") and t < 2.36 and (s.name == "28d" or who != "Host"))
        jaw, stretch, purse, seal, up, down = (
            articulation(s.name, max(0, t - offset)) if sings else (0.0,) * 6
        )
        if not sings:
            jaw = (0.05 + 0.16 * (0.5 + 0.5 * sin(phase * 2))) if s.name != "19" else 0
        power = [1, 0.86, 0.61, 0.84, 0.82, 0.76][index]
        jaw = min(0.98, (jaw * 0.88 + up * 0.11 + down * 0.08) * power)
        if s.name == "30b":
            jaw *= 0.73
        if seal >= 0.94:
            jaw = 0.0
        times = {
            "11": [0.86, 2.38, 4.16],
            "19": [0.74, 2.58, 4.09],
            "28d": [0.98, 2.67, 4.91],
            "30b": [0.61, 2.18, 4.27],
        }[s.name]
        lid = max(exp(-(((t - u - 0.17 * index) / 0.063) ** 2)) for u in times)
        smile = 0.42 + 0.16 * sin(phase) - 0.31 * seal - 0.43 * purse
        if s.name == "30b":
            smile = 0.15 + 0.19 * math.cos(2 * t) - purse * 0.53
        side = 0.0 if lead else (0.29 if index in (1, 3) else -0.34)
        if s.name == "19" and not lead:
            side *= -0.9
        gaze = side + 0.145 * sin(phase) + 0.08 * math.tanh(8 * sin(phase * 0.81))
        if lead and s.name == "30b":
            gaze = 0.26 + 0.09 * sin(t * 1.5)
        values = {
            "blink": max(0.008, lid),
            "brows": 0.12 + 0.31 * sin(phase * 0.87) + 0.28 * jaw - 0.28 * lid,
            "smile": smile,
            "look_x": gaze,
            "look_up": 0.09 + 0.19 * math.cos(phase * 0.73),
            "jaw": jaw,
            "wide": stretch * 0.77,
            "round": purse * 0.89,
        }
        for k, v in values.items():
            ctrl[k] = float(v)
            ctrl.keyframe_insert('["' + k + '"]', frame=f)
    for fc in ctrl.animation_data.action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = "LINEAR"


def attach(s, who, models):
    h = (
        s.objects["Salaryman"]
        if who == "Lead"
        else next(o for o in s.objects[who + ".Head"].children if o.name.startswith("Portrait"))
    )
    # Keep the tracked empties, original tilt and body skinning. Remove
    # the obsolete head geometry from the working copy before appending.
    retired = list(h.children_recursive)
    bpy.data.batch_remove(ids=retired)
    label = "Portrait " + who
    library = models / who / (who + ".blend")
    if not library.is_file():
        library = D / "heads" / (who + ".blend")
    with bpy.data.libraries.load(str(library), link=False) as (src, dst):
        assert label in src.collections
        dst.collections = [label]
    collection = dst.collections[0]
    s.collection.children.link(collection)
    anchor = bpy.data.objects.new(who + " / cranium", None)
    s.collection.objects.link(anchor)
    anchor.parent = h
    base = {
        "Lead": (261, 224, 264),
        "Junior": (253, 220, 246),
        "Senior": (218, 221, 256),
        "Bob": (235, 211, 226),
        "Pony": (228, 213, 226),
        "Host": (236, 229, 250),
    }[who]
    units = 1 if who == "Lead" else 0.001
    anchor.scale = tuple(x * units for x in base)
    anchor.location = (0, units * 12, units * (0 if who == "Lead" else -9))
    for obj in collection.objects:
        if obj.parent is None:
            obj.parent = anchor
    ctrl = next(obj for obj in collection.objects if obj.get("portrait") == who)
    performance(s, who, ctrl)
    return ctrl


def stage(s, models):
    run.base(s, 1280, 3)
    s.objects["Detail"].data.dof.aperture_fstop = 7.5
    s.frame_set(1)
    cast = {}
    for rig in [q for q in s.objects if q.type == "ARMATURE"]:
        who = rig.name[4:]
        turn.tailor.orient(s, who)
        turn.costume(s, who)
        facings.finish(s, who, groom=False)
        run.gestures.hands(s, rig, who)
        cast[who] = attach(s, who, models)
        print("MOUNTED", s.name, who, flush=True)
    light_stage(s)
    s.frame_set(1)
    return cast


def light_stage(s):
    if s.name in ("28d", "11"):
        s.view_settings.exposure -= 0.28
        soft((-0.64, 1.38, 2.23), (0, 0.15, 1.61), 109, (1, 0.58, 0.27), 0.74)
        soft((0.32, -1.48, 1.854), (0, 0.12, 1.52), 33, (1, 0.77, 0.52), 1.44)
    elif s.name == "19":
        soft((1.82, -0.64, 2.23), (0.84, -1.45, 1.16), 92, (1, 0.56, 0.253), 0.86)


def expose(s, cast, work, frames):
    s.view_layers[0].cycles.denoising_store_passes = True
    s.use_nodes = True
    tree = s.node_tree
    main = next(n for n in tree.nodes if n.type == "R_LAYERS")
    sink = tree.nodes.new("CompositorNodeOutputFile")
    sink.format.file_format = "OPEN_EXR"
    sink.format.color_depth = "16"
    sink.file_slots.clear()
    for label in ["Albedo", "Normal"]:
        tree.links.new(main.outputs["Denoising " + label], sink.file_slots.new(label))
    cut = s.name
    start, count = timing(cut)
    a, b = BOUNDS[cut]
    cmd = ["python3", str(A / "cycles/filter_worker.py"), "1280", "720"]
    log = {}
    with tempfile.TemporaryDirectory() as name, subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as worker:
        tmp = Path(name)
        sink.base_path = name
        for j in frames or range(1, b - a + 1):
            f = 1 + round((j - 1) * s.frame_end / (b - a))
            s.frame_set(f)
            close = start <= j - 1 < start + count
            s.camera = s.objects["Detail" if close else "Master"]
            s.cycles.samples = 5 if frames else 3 if close else 2
            dest = (work / (cut + "-%03d.png" % j)) if frames else tmp / ("%04d.png" % j)
            log[j] = {
                "source": f,
                "camera": s.camera.name,
                "controls": {
                    who: {
                        k: round(c[k], 4)
                        for k in (
                            "jaw",
                            "round",
                            "wide",
                            "blink",
                            "smile",
                            "look_x",
                            "look_up",
                            "brows",
                        )
                    }
                    for who, c in cast.items()
                },
            }
            output(s, dest, worker, tmp)
            print("EXPOSED", cut, j, flush=True)
        if not frames:
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-framerate",
                    "25",
                    "-start_number",
                    "1",
                    "-i",
                    str(tmp / "%04d.png"),
                    "-c:v",
                    "libx264",
                    "-threads",
                    "3",
                    "-preset",
                    "fast",
                    "-crf",
                    "19" if s.get("silhouette_fit") else "16",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(work / (cut + ".mp4")),
                ],
                check=True,
            )
    if not frames:
        (work / (cut + ".json")).write_text(json.dumps(log))


def export(scene, work, shot):
    # Keep the body's original frame count. Mark the two camera crossings
    # on this timebase so the editable scene follows the same shot plan.
    scene.render.filepath = "//" + shot + "/"
    start, count = timing(shot)
    a, b = BOUNDS[shot]
    for marker in list(scene.timeline_markers):
        if marker.camera:
            scene.timeline_markers.remove(marker)
    active = None
    for j in range(b - a):
        camera = scene.objects["Detail" if start <= j < start + count else "Master"]
        if camera != active:
            f = 1 + round(j * scene.frame_end / (b - a))
            scene.timeline_markers.new(camera.name, frame=f).camera = camera
            if j == 0:
                scene.camera = camera
            active = camera
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(work / (shot + ".blend")), compress=True)


if __name__ == "__main__":
    root, shot, *test = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(root).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(A / "atelier/shots" / (shot + ".blend")), load_ui=False)
    scene = bpy.context.scene
    cast = stage(scene, work)
    if test == ["export"]:
        export(scene, work, shot)
    else:
        expose(scene, cast, work, list(map(int, test)))

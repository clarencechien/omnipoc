"""Native CPU Cycles photography of the 146-tick 28d song performance.

Run inside Blender with -- WORK CACHE OUTPUT. Bake the pressure corrections
first with izakaya_palm.py. A partial run writes a receipt next to every PNG.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gc
import hashlib
import json
from pathlib import Path
import resource
import sys
import time
from types import SimpleNamespace

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import bpy
import numpy as np

from actor import Actor
from art import dress
from character_studio import fabric
from izakaya_cloth import wardrobe
from izakaya_finish import polish
from izakaya_layers import jacket
from izakaya_hair import LivelyHead
from izakaya_lens import ALL, features, project_features, expose, mark, path
from izakaya_motion import take
from izakaya_palm import hands
from lens import lens
from location import load
from performer import bake, check
from shutter import configure as shutter
from studio import shoot
from wisp import Hair


def memory():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, 3)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def scene(options):
    s = load("28d")
    s.frame_end = 146
    s.render.use_simplify = True
    s.render.simplify_subdivision_render = 1
    s.render.use_persistent_data = True
    s.cycles.device = "CPU"
    s.cycles.samples = options.samples
    s.cycles.use_animated_seed = False
    s.cycles.use_adaptive_sampling = False
    s.render.resolution_x = options.width
    s.render.resolution_y = options.width * 9 // 16
    s.render.image_settings.compression = 45
    s.render.fps = 25
    return SimpleNamespace(old=set(s.objects), actors={}, F=146, s=s, expose=expose)


def casting(options, name):
    t = take(options.work, name)
    a = jacket(Actor(name, detail=1, shot="28d")).setup(head_type=LivelyHead)
    bake(a, t, world=True)
    hands(a, t, options.cache)
    polish(a)
    wardrobe(bpy.context.scene, a, options.cache)
    a.marks = features(t)
    a.coiffure = Hair(a, options.cache, passes=options.passes)
    return a


def build(options):
    start = time.monotonic()
    company = scene(options)
    # Keep the evaluation at the start of the take during dressing. No
    # short, cut-specific simulations whose state resets between cameras.
    company.on_camera = {}
    for name in ALL:
        original = set(company.s.objects)
        company.actors[name] = casting(options, name)
        company.on_camera[name] = [
            (ob, ob.visible_transmission)
            for ob in company.s.objects
            if ob not in original
            and ob.visible_camera
            and not ob.hide_render
            and ob.type in ("MESH", "CURVE", "CURVES", "SURFACE")
        ]
        gc.collect()
        print("DRESSED", name, round(time.monotonic() - start, 1), memory(), flush=True)
    light(company, options.shutter)
    print(
        "READY", round(time.monotonic() - start, 2), memory(), company.s.cycles.device, flush=True
    )
    return company


def light(company, angle):
    s = company.s
    fabric()
    s.frame_set(1)
    for actor in company.actors.values():
        check(s, actor, [1])
    company.cam = lens(s)
    company.stage = dress(s, company)
    from izakaya_room import returns

    returns()
    # Broaden the reflected paper light on the shadow side of the
    # hand. Keep skin highlights under the window on the moving glass.
    for portrait in company.stage.rims:
        for ob, arm, energy in portrait.boxes:
            if ob.name.startswith("Bounce |"):
                ob.data.color = (1.0, 0.819, 0.697)
                ob.data.energy = energy * 1.26
                ob.data.size *= 1.12
            elif ob.name.startswith("Shōji |"):
                ob.data.color = (1.0, 0.883, 0.728)
                ob.data.size *= 1.126
            elif ob.name.startswith("Warm edge |"):
                ob.data.color = (1.0, 0.557, 0.186)
                if portrait.actor.who == "Junior":
                    # The pale suit bounces light onto the short waves.
                    # Move the kicker round the skull for the profile.
                    ob.data.energy = energy * 0.435
                    ob.data.size *= 1.35
                    arm[:] = portrait.rot @ np.array((-0.271, 0.694, 0.295))
    shutter(company, angle)
    s.frame_set(1)


def pose_hair(actors, frame, jobs):
    # C++ reads one actor's own buffers only. Do not touch Blender from
    # another thread and join every worker before updating the meshes.
    order = sorted(actors.values(), key=lambda a: len(a.coiffure.radius), reverse=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        work = [(a, pool.submit(a.coiffure.prepare, frame)) for a in order]
    return {a.who: a.coiffure.pose(frame, result.result()) for a, result in work}


def render(company, frame, options, settings):
    s = company.s
    t0 = time.monotonic()
    dest = options.out / f"{frame:04}.png"
    view = mark(frame)
    s.frame_set(frame)
    # Photograph the two-shots with only the named players in the camera
    # and through the glass. All six remain in the lighting, shadow and
    # reflection passes. Reset both flags at the return to the wide shot.
    if getattr(company, "cast", None) != view[3]:
        for name, pieces in company.on_camera.items():
            show = name in view[3]
            for ob, through in pieces:
                ob.visible_camera = show
                ob.visible_transmission = show and through
        company.cast = view[3]
    rows = pose_hair(company.actors, frame, options.jobs)
    company.stage.pose(frame, frame)
    if not options.shutter:
        expose(s, company.cam, company.actors, frame, frame)
    bpy.context.view_layer.update()
    camera = company.cam
    eye, target, mm, stop = path(frame)
    if (
        np.linalg.norm(eye - np.array(camera.location)) > 1.0e-5
        or abs(camera.data.lens - mm) > 0.0001
    ):
        raise ValueError(f"Incorrect camera at {frame}")
    staged = time.monotonic()
    print("STAGED", frame, view[0], round(staged - t0, 2), memory(), flush=True)
    temp = dest.with_suffix(".part.png")
    shoot(s, temp, options.width, options.width * 9 // 16)
    temp.replace(dest)
    record = dict(
        frame=frame,
        view=view[0],
        camera_mm=round(mm, 3),
        focus=round(float(camera.data.dof.focus_distance), 5),
        projection={
            n: {
                k: v.round(5).tolist()
                for k, v in project_features(company.actors[n].marks, frame).items()
            }
            for n in view[3]
        },
        hairs=rows,
        settings=settings,
        sha256=sha(dest),
        ram_gib=memory(),
        simulation_s=round(staged - t0, 3),
        render_s=round(time.monotonic() - staged, 3),
    )
    temp = dest.with_suffix(".part.json")
    temp.write_text(json.dumps(record, allow_nan=False, indent=2) + "\n")
    temp.replace(dest.with_suffix(".json"))
    print(
        "RENDERED",
        frame,
        view[0],
        record["render_s"],
        record["ram_gib"],
        max(row["peak_after_um"] for row in rows.values()),
        flush=True,
    )


def sources():
    # The collision solvers and the base casting also affect the result.
    # Diagnostic scripts and edits to the guide must not invalidate frames.
    cast = M.parents[1]
    selection = [
        M / ("izakaya_" + name + ".py")
        for name in (
            "stage",
            "lens",
            "motion",
            "palm",
            "watch",
            "cloth",
            "hair",
            "layers",
            "room",
            "finish",
        )
    ]
    selection += [
        M / (name + ".py")
        for name in (
            "toast_acting",
            "toast_performance",
            "xr_acting",
            "sleeve_fit",
            "character_studio",
            "character",
            "refinement",
            "likeness",
            "tailoring",
        )
    ]
    selection += [
        cast / (name + ".py")
        for name in (
            "actor",
            "armscye",
            "art",
            "blocks",
            "bones",
            "contact",
            "face",
            "handpose",
            "joints",
            "lens",
            "needle",
            "shapes",
            "sizing",
            "studio",
            "deform",
            "drape",
            "glassware",
            "lighting",
            "location",
            "performer",
            "shutter",
            "slosh",
            "tavern",
            "suitroom",
            "scenery",
            "wisp",
        )
    ]
    selection.append(M.parent / "players.py")
    selection += [cast / (name + ".cpp") for name in ("cloth", "strand")]
    return {f.name: sha(f) for f in selection}


def task(opt):
    opt.out.mkdir(exist_ok=True, parents=True)
    settings = dict(
        blender=bpy.app.version_string,
        engine="CYCLES",
        device="CPU",
        shot="28d",
        samples=opt.samples,
        shutter=opt.shutter,
        width=opt.width,
        height=opt.width * 9 // 16,
        fps=25,
        passes=opt.passes,
        scripts=sources(),
        set_sha256=sha(M.parents[2] / "atelier" / "shots" / "28d.blend"),
        pads={name: sha(opt.cache / (name + "-pads.npz")) for name in ALL},
        motion={name: sha(opt.work / "motion" / ("28d-" + name + ".npz")) for name in ALL},
    )
    pending = []
    for i in sorted(set(opt.frames or range(1, 147))):
        dest = opt.out / f"{i:04}.png"
        log = dest.with_suffix(".json")
        if log.is_file() and dest.is_file() and not opt.redo:
            info = json.loads(log.read_text())
            if info.get("settings") != settings:
                raise ValueError(
                    f"Different render settings in {dest}. Choose a new output folder."
                )
            if info.get("frame") == i and info.get("sha256") == sha(dest):
                continue
        pending.append(i)
    if not pending:
        return
    if opt.review_first:
        # The solver caches cover the full animation. Render one frame
        # per camera before committing wall time to the intervening frames.
        anchors = (114, 52, 67, 90, 12, 146)
        pending = [i for i in anchors if i in pending] + [i for i in pending if i not in anchors]
    company = build(opt)
    grooms = {k: a.coiffure.summary for k, a in company.actors.items()}
    drapes = {k: a.costume for k, a in company.actors.items()}
    info = dict(settings=settings, grooms=grooms, cloth=drapes)
    (opt.out / "production.json").write_text(json.dumps(info, indent=2, allow_nan=False) + "\n")
    for i in pending:
        render(company, i, opt, settings)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("work", "cache", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--frames", nargs="+", type=int, choices=range(1, 147), metavar="FRAME")
    p.add_argument("--samples", type=int, default=48)
    p.add_argument("--review-first", action="store_true", help="Photograph all five angles early")
    p.add_argument("--passes", type=int, default=10)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--shutter", type=float, default=126.0)
    p.add_argument("--redo", action="store_true")
    options = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if (
        not 0 <= options.shutter <= 320
        or options.width % 16
        or min(options.jobs, options.width, options.samples, options.passes) < 1
    ):
        p.error("Invalid render parameters")
    task(options)

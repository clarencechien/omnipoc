"""Moving side inserts of the same 28d performance, one player on the set.

The full ensemble film is izakaya_stage. These are separate review angles,
with a focus pull on the metacarpals so that a foreshortened hand, the other
actors or the lyrics cannot hide a corkscrewing wrist. --before reproduces
the previous toast rig at matching source frames and camera offsets.
"""

import argparse
import gc
import json
import sys
import time
from pathlib import Path

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import bpy
import numpy as np

from actor import Actor
from character_studio import CharacterHead
from izakaya_stage import scene, light, casting, sha, memory, pose_hair, sources
from izakaya_lens import ALL, features
from izakaya_motion import wrist_angles
from joints import lowpass, smooth
from location import point_camera
from performer import bake
from sleeve_fit import fit
from studio import shoot
from toast_acting import ACCENT, acting


def before(work, name):
    t = acting(work, name)
    a = Actor(name, detail=1, shot="28d").setup(head_type=CharacterHead)
    fit(a, t)
    bake(a, t, world=True)
    a.marks = features(t)
    return a


def optics(actor, overhead=False):
    # Metres in the set. Dolly around the outside, looking across the
    # dorsum towards the handle. Keep the tangent of the forearm in frame.
    (tag,) = actor.take.props
    side = 1 if tag == ".L" else -1
    name = actor.who
    m = actor.marks
    w, h, c, e = (m[k] for k in ("wrist", "handle", "cup", "elbow"))
    track = lowpass(0.61 * w + 0.208 * h + 0.123 * c + 0.059 * e, 7)
    focus = lowpass(0.532 * w + 0.468 * h, 2)

    def interpolate(mark, t):
        u = np.clip(t - 1, 0, len(mark) - 1)
        i = min(int(u), len(mark) - 2)
        return mark[i] * (i + 1 - u) + mark[i + 1] * (u - i)

    def expose(s, cam, actors, j, frame):
        f = smooth((j - ACCENT[name] + 35) / 48)
        centre = interpolate(track, frame)
        lift = 0.013 + 0.015 * f
        centre[2] += lift
        angle = side * np.deg2rad(60.8 + 10.47 * f)
        pitch = np.deg2rad(11.16 - 4.07 * f)
        axis = np.array(
            [np.sin(angle) * np.cos(pitch), -np.cos(angle) * np.cos(pitch), np.sin(pitch)]
        )
        lens = 60.27 + 2.86 * f
        span = (0.603 - 0.074 * f) * (
            0.965 if name in ("Bob", "Pony") else 1.027 if name == "Host" else 1.0
        )
        view = centre + axis * (span * lens / 36.0)
        sharp = interpolate(focus, frame) + 0.019 * axis
        if overhead:
            # Sight down the thumb web, past the actor's cheek. This side
            # of the handle is normally hidden by the glass or fingers.
            post = interpolate(h, frame)
            centre = 0.47 * post + 0.35 * interpolate(c, frame) + 0.18 * interpolate(w, frame)
            centre[2] += 0.024
            centre[1] -= 0.017
            axis = np.array([side * 0.129, 0.668, 0.733])
            lens = 57.6
            span = 0.448 if name in ("Bob", "Pony") else 0.48
            view = centre + axis * (span * lens / 36.0)
            sharp = post + 0.037 * axis
        point_camera(cam, view, centre, lens, 11.5 if overhead else 9.32, sharp)

    return expose


def roll(options, name):
    folder = options.out / name
    folder.mkdir(exist_ok=True, parents=True)
    spec = dict(
        actor=name,
        camera="overhead" if options.overhead else "side",
        device="CPU",
        blender=bpy.app.version_string,
        engine="CYCLES",
        fps=25,
        width=options.width,
        height=options.width * 9 // 16,
        samples=options.samples,
        shutter=options.shutter,
        passes=options.passes,
        scripts={**sources(), "toast_detail.py": sha(Path(__file__))},
        motion=sha(options.work / "motion" / ("28d-" + name + ".npz")),
        set_sha256=sha(M.parents[2] / "atelier" / "shots" / "28d.blend"),
        version="before" if options.before else "after",
        hand=None if options.before else sha(options.cache / (name + "-pads.npz")),
    )
    pending = []
    defaults = (0,) if options.overhead else range(-32, 13)
    for offset in sorted(set(options.offsets or defaults)):
        frame = ACCENT[name] + offset
        if not 1 <= frame <= 146:
            raise ValueError((name, offset))
        dest = folder / f"{frame:04}.png"
        sidecar = dest.with_suffix(".json")
        if sidecar.exists() and dest.exists() and not options.redo:
            row = json.loads(sidecar.read_bytes())
            if row["settings"] != spec:
                raise ValueError(f"Existing footage differs in {folder}")
            if row["frame"] == frame and row["sha256"] == sha(dest):
                continue
        pending.append((frame, dest))
    if not pending:
        return
    start = time.monotonic()
    company = scene(options)
    s = company.s
    a = before(options.work, name) if options.before else casting(options, name)
    company.actors[name] = a
    company.expose = optics(a, options.overhead)
    light(company, options.shutter)
    (tag,) = a.take.props
    angles = wrist_angles(a.take, tag)
    print("ON SET", name, round(time.monotonic() - start, 2), memory(), flush=True)
    for frame, dest in pending:
        start = time.monotonic()
        s.frame_set(frame)
        hair = None if options.before else pose_hair(company.actors, frame, 1)[name]
        company.stage.pose(frame, frame)
        if not options.shutter:
            company.expose(s, company.cam, company.actors, frame, frame)
        bpy.context.view_layer.update()
        tmp = dest.with_suffix(".tmp.png")
        shoot(s, tmp, options.width, options.width * 9 // 16)
        tmp.replace(dest)
        cam = company.cam
        info = dict(
            settings=spec,
            frame=frame,
            sha256=sha(dest),
            hairs=hair,
            deviation=round(float(angles[0, frame - 1]), 4),
            filmback_mm=cam.data.sensor_width,
            lens_mm=cam.data.lens,
            focus_m=cam.data.dof.focus_distance,
            view=list(cam.location),
            seconds=round(time.monotonic() - start, 3),
            ram_gib=memory(),
        )
        sidecar = dest.with_suffix(".tmp.json")
        sidecar.write_text(json.dumps(info, indent=2, allow_nan=False) + "\n")
        sidecar.replace(dest.with_suffix(".json"))
        print("INSERT", name, frame, info["seconds"], info["deviation"], memory(), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("work", "cache", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("cast", nargs="*")
    p.add_argument("--before", action="store_true")
    p.add_argument("--overhead", action="store_true", help="Use the reverse angle on the thumb")
    p.add_argument("--offsets", nargs="+", type=int)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--passes", type=int, default=10)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--shutter", type=float, default=126.0)
    p.add_argument("--redo", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not 0 <= a.shutter <= 320 or a.width % 16 or min(a.samples, a.passes, a.width) < 1:
        p.error("Invalid settings")
    for name in a.cast or ALL:
        if name not in ALL:
            p.error(name)
        roll(a, name)
        gc.collect()

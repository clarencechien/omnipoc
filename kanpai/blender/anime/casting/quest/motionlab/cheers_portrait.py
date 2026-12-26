"""28d | Individual performance cameras. World space in metres.

These shots photograph the same 146-frame action, on the same set. The
lens follows the midpoint of the real eye and mug tracks. No image crop.
"""

from pathlib import Path
import json
import time

import numpy as np

from izakaya_lens import features
from izakaya_motion import wrist_angles
from joints import lowpass, smooth, unit
from toast_acting import ACCENT

ORDER = ("Bob", "Junior", "Pony", "Host", "Lead", "Senior")
# Windows overlap so that the same renders also make a continuous cut
# on the original song clock. Frame numbers include the first and last.
# Keep the recovery as the laugh subsides. Cutting Bob at 73 would
# lose her eyes just as she turns back towards her neighbour.
FIRST = dict(Junior=14, Bob=34, Pony=30, Host=44, Lead=50, Senior=62)
LENGTH = 45
INSERTS = (
    # Entrances on accents in the supplied recording. Stay with Lead
    # through Senior's blink, and return on the ensemble's original cut.
    ("Junior", 16, 30),
    ("Pony", 31, 44),
    ("Bob", 45, 59),
    ("Host", 60, 73),
    ("Lead", 74, 92),
    ("Senior", 93, 106),
)


def frames(name):
    return range(FIRST[name], FIRST[name] + LENGTH)


def offsets(name):
    first = FIRST[name] - ACCENT[name]
    return range(first, first + LENGTH)


# Camera azimuth, span, elevation, focal length and alternate angle.
# The primary angles alternate between the face and the working arm.
CAMERAS = {
    "Bob": (40, 1.031, 5.4, 61.0, -22),
    "Junior": (-31, 1.139, 4.9, 60.0, 25),
    "Pony": (30, 1.015, 5.3, 59.0, -40),
    "Host": (-41, 1.191, 5.4, 64.0, 36),
    "Lead": (28, 1.066, 5.1, 62.0, -39),
    "Senior": (18, 1.211, 4.8, 60.0, -36),
}


def sample(v, t):
    x = np.clip(t - 1, 0, len(v) - 1)
    a = min(int(x), len(v) - 2)
    return (a + 1 - x) * v[a] + (x - a) * v[a + 1]


def track(t, reverse=False):
    m = features(t)
    eye, handle, cup = (m[k] for k in ("eye", "handle", "cup"))
    az, span, elevation, focal, far = CAMERAS[t.who]
    # Centre a little above the midpoint between the fist and the eyes.
    # A broad filter damps the head bob without erasing the actor's gesture.
    centre = 0.56 * eye + 0.24 * handle + 0.20 * cup
    centre[:, 2] = 0.63 * eye[:, 2] + 0.37 * handle[:, 2] + 0.011
    centre = lowpass(centre, 90)
    focus = lowpass(0.63 * eye + 0.27 * handle + 0.10 * cup, 12)

    def pose(frame):
        phase = smooth((frame - ACCENT[t.who] + 34) / 52)
        direction = far if reverse else az
        if not reverse and t.who == "Pony":
            # Ease around the low glass as the guest catches the cue.
            direction -= 8.5 * smooth((52 - frame) / 21)
        if not reverse and t.who == "Senior":
            # Move back toward his eyes as he turns. Leave the initial
            # sightline clear of the glass when it is close to his chin.
            direction -= 11.5 * smooth((frame - 67) / 34)
        angle = np.deg2rad(direction + np.sign(direction) * 5.4 * (phase - 0.46))
        pitch = np.deg2rad(elevation + 2.0 * (phase - 0.5))
        at = sample(centre, frame)
        sharp = sample(focus, frame)
        opening = smooth((0.49 - phase) / 0.51)
        width = span * (1.295 - 0.265 * phase + 0.071 * opening)
        at[2] -= 0.041 - 0.024 * phase - 0.011 * opening
        # A hand can start or finish low even when the eyes are on
        # their mark. Leave breathing room for the two subtitle lines.
        if not reverse:
            if t.who == "Junior":
                low = smooth((50 - frame) / 21)
                width *= 1 + 0.116 * low
                at[2] -= 0.076 * low
            elif t.who == "Senior":
                low = smooth((frame - 70) / 23)
                width *= 1 + 0.144 * low
                at[2] -= 0.044 * low
            elif t.who == "Bob":
                low = smooth((62 - frame) / 24)
                width *= 1 + 0.101 * low
                at[2] -= 0.059 * low
            elif t.who == "Host":
                width *= 1.075
                at[2] -= 0.036
            elif t.who == "Pony":
                low = smooth((54 - frame) / 22)
                width *= 1 + 0.094 * low
                at[2] -= 0.016 * phase + 0.074 * low
            elif t.who == "Lead":
                width *= 1.036
                at[2] -= 0.019 * phase
        axis = np.array(
            [np.sin(angle) * np.cos(pitch), -np.cos(angle) * np.cos(pitch), np.sin(pitch)]
        )
        view = at + axis * width * focal / 36.0
        # Keep the entire action between eye and handle in the focus
        # interval. A larger stop on the side views accounts for the
        # closer fist. Let the racks and lanterns fall out of focus.
        stop = {
            "Bob": 4.45,
            "Junior": 6.4,
            "Pony": 6.04,
            "Host": 4.82,
            "Lead": 5.54,
            "Senior": 6.2,
        }[t.who]
        return view, at, focal, (7.4 if reverse else stop), sharp

    return pose


def project(pose, p):
    view, at, focal, stop, sharp = pose[:5]
    axis = unit(at - view)
    up = pose[5] if len(pose) == 6 else [0, 0, 1]
    right = unit(np.cross(axis, up))
    axes = np.stack([right, np.cross(axis, right)], 1)
    ray = p - view
    return 0.5 + (ray @ axes) * np.array([1, 16 / 9]) * (focal / (36 * (ray @ axis)))


def roll(opt, name, optics=None):
    """Bake once, then record a camera, hair, frame and source receipt per exposure."""
    import bpy
    import toast_detail as shots
    from location import point_camera

    folder = opt.out / name
    folder.mkdir(exist_ok=True, parents=True)
    spec = dict(
        actor=name,
        camera="reverse" if opt.overhead else "portrait",
        device="CPU",
        blender=bpy.app.version_string,
        engine="CYCLES",
        fps=25,
        width=opt.width,
        height=opt.width * 9 // 16,
        samples=opt.samples,
        shutter=opt.shutter,
        passes=opt.passes,
        scripts={**shots.sources(), "toast_detail.py": shots.sha(Path(shots.__file__))},
        motion=shots.sha(opt.work / "motion" / ("28d-" + name + ".npz")),
        set_sha256=shots.sha(
            Path(__file__).resolve().parents[3] / "atelier" / "shots" / "28d.blend"
        ),
        version="after",
        hand=shots.sha(opt.cache / (name + "-pads.npz")),
    )
    if optics is not None:
        spec["camera"] = optics.name
        spec["scripts"][optics.source.name] = shots.sha(optics.source)
    pending = []
    for offset in sorted(set(opt.offsets or offsets(name))):
        frame = ACCENT[name] + offset
        if not 1 <= frame <= 146:
            raise ValueError((name, offset))
        dest = folder / f"{frame:04}.png"
        report = dest.with_suffix(".json")
        if report.exists() and dest.exists() and not opt.redo:
            row = json.loads(report.read_bytes())
            if row["settings"] != spec:
                raise ValueError("Mixed footage in " + str(folder))
            if row["frame"] == frame and row["sha256"] == shots.sha(dest):
                continue
        pending.append((frame, dest))
    if not pending:
        return
    start = time.monotonic()
    company = shots.scene(opt)
    scene = company.s
    a = shots.casting(opt, name)
    company.actors[name] = a
    pose = track(a.take, opt.overhead) if optics is None else optics.track(a.take)
    place = point_camera if optics is None else optics.place

    def expose(s, cam, actors, j, frame):
        place(cam, *pose(frame))

    company.expose = expose
    shots.light(company, opt.shutter)
    (tag,) = a.take.props
    angles = wrist_angles(a.take, tag)
    print("ON SET", name, round(time.monotonic() - start, 2), shots.memory(), flush=True)
    for frame, dest in pending:
        tick = time.monotonic()
        scene.frame_set(frame)
        fibre = shots.pose_hair(company.actors, frame, 1)[name]
        company.stage.pose(frame, frame)
        if not opt.shutter:
            expose(scene, company.cam, company.actors, frame, frame)
        bpy.context.view_layer.update()
        cam = company.cam
        actual = pose(frame)
        if (
            not np.allclose(actual[0], cam.location, atol=1e-5)
            or abs(cam.data.lens - actual[2]) > 0.0001
        ):
            raise ValueError(("Lost lens", name, frame))
        tmp = dest.with_suffix(".part.png")
        shots.shoot(scene, tmp, opt.width, opt.width * 9 // 16)
        tmp.replace(dest)
        row = dict(
            settings=spec,
            frame=frame,
            sha256=shots.sha(dest),
            hairs=fibre,
            deviation=round(float(angles[0, frame - 1]), 4),
            filmback_mm=cam.data.sensor_width,
            lens_mm=cam.data.lens,
            focus_m=cam.data.dof.focus_distance,
            view=list(cam.location),
            projection={
                k: project(actual, p[frame - 1]).round(6).tolist() for k, p in a.marks.items()
            },
            seconds=round(time.monotonic() - tick, 3),
            ram_gib=shots.memory(),
        )
        if optics is not None:
            row.update(optics.audit(cam, actual))
        sidecar = dest.with_suffix(".tmp.json")
        sidecar.write_text(json.dumps(row, indent=2, allow_nan=False) + "\n")
        sidecar.replace(dest.with_suffix(".json"))
        print("INSERT", name, frame, row["seconds"], row["deviation"], shots.memory(), flush=True)

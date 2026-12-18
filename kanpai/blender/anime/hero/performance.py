"""Play the first toast at 25fps, with a short lead-in on the same audio track."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent)]
import argparse
from mathutils import Vector
from dataclasses import asdict
from build import make, studio, output, tavern
import bpy
import numpy as np
from math import pi
from anatomy import Pose, shell
from forms import S, ring_points
from details import lashes, oral
from hair import groom
from voice import articulation, transition
from timing import AUDIO_FILTER, COUNT, FPS, CUT, elapsed


def smooth(f, start, end):
    x = max(0, min(1, (f - start) / (end - start)))
    return x * x * (3 - 2 * x)


def arc(f, *rows):
    out = rows[0][1]
    for (t0, v0), (t1, v1) in zip(rows, rows[1:]):
        out += (v1 - v0) * smooth(f, t0, t1)
    return out


def acting(f):
    t = elapsed(f)
    breathe = arc(f, (1, 0), (7, 0.55), (11, 1), (17, 0.07), (30, 0))
    smile = arc(
        f,
        (1, 0.12),
        (8, 0.58),
        (11, 0.54),
        (18, 0.88),
        (27, 0.75),
        (43, 0.88),
        (53, 0.57),
        (67, 1),
        (72, 0.91),
    )
    snicker = arc(
        f,
        (1, 0.23),
        (5, 0.06),
        (22, 0.12),
        (31, 0.28),
        (44, 0.12),
        (55, 0.08),
        (66, 0.38),
        (72, 0.23),
    )
    blink = max(
        snicker, arc(f, (1, 0), (7, 0), (9, 1), (10, 1), (13, 0), (39, 0), (41, 1), (44, 0))
    )
    jaw, wide, purse, seal, lift, drop = articulation(CUT, max(t, 0))
    if t < 0:
        jaw = 0.09 * breathe + 0.26 * smooth(f, 10, 13)
        wide, purse, seal, lift = 0.21 * breathe, 0, 0, 0.13 * breathe
    if f >= 69:
        w = 1 - smooth(f, 69, 72)
        jaw *= w
        lift *= w
    p = Pose(
        smile=smile * (1 - 0.66 * purse - 0.32 * seal),
        jaw=jaw * 0.94,
        upper=lift * (1 - 0.28 * purse),
        wide=wide,
        purse=purse,
        blink=blink,
        skew=arc(f, (1, 0.14), (9, 1), (22, 0.68), (43, -0.33), (59, 0.43), (72, 0.85)),
        brow=arc(
            f,
            (1, -0.25),
            (7, 0.73),
            (13, 0.57),
            (21, 0.11),
            (36, 0.6),
            (44, -0.01),
            (55, 0.22),
            (62, 0.65),
            (72, 0.12),
        ),
        gaze=arc(
            f,
            (1, -0.08),
            (3, -0.08),
            (5, 0.27),
            (13, 0.09),
            (22, 0.07),
            (24, -0.18),
            (38, -0.05),
            (45, 0.19),
            (57, 0.12),
            (67, 0.05),
        ),
        up=arc(
            f,
            (1, -0.045),
            (4, -0.045),
            (6, 0.16),
            (18, 0.07),
            (31, 0.01),
            (41, 0.07),
            (48, 0.16),
            (57, 0.04),
            (65, 0.06),
        ),
    )
    turn = arc(
        f, (1, -13), (5, -13), (17, 15), (21, 16), (34, -7), (38, -8), (54, 20), (66, 29), (72, 24)
    )
    nod = arc(
        f,
        (1, 5),
        (4, 6),
        (11, -8),
        (16, -5),
        (21, 1),
        (28, -6),
        (36, -2),
        (41, 3),
        (53, -7),
        (57, -5),
        (66, -15),
        (72, -10),
    )
    tilt = arc(f, (1, -4), (13, -9), (23, -5), (34, 4), (42, 4), (54, -3), (65, -8), (72, -7))
    return p, np.radians([nod, tilt, turn])


def parts(p):
    pts, _, _, edges = shell(p)
    result = {"Face": pts, "Cavity": oral(edges[0], p)}
    for s, name in [(-1, "Lash"), (1, "Lash.001")]:
        arc = lashes(edges[s])
        result[name] = ring_points(
            arc, 0.14 + 1.1 * np.sin(np.linspace(0, pi, len(arc))), False, 7
        )
    return {k: v.reshape(-1, 3) for k, v in result.items()}


def animate(sc, h, actor=acting, cut=CUT, count=COUNT, start=-12):
    # Editable primary controls plus a residual corrective for the exact lid and lip
    # contacts at each pose. The lash and mouth rings use the same controls.
    neutral = Pose(smile=0, brow=0, skew=0, up=0)
    base = parts(neutral)
    channels = ["smile", "jaw", "upper", "purse", "wide", "blink", "skew", "brow"]
    deltas = {}
    targets = {name: sc.objects[name] for name in base}
    for name, ob in targets.items():
        ob.shape_key_add(name="Basis")
    for key in channels:
        test = parts(Pose(**{**asdict(neutral), key: 1.0}))
        deltas[key] = {n: test[n] - base[n] for n in base}
        for n, ob in targets.items():
            b = ob.shape_key_add(name=key, from_mix=False)
            b.slider_min = -1
            b.data.foreach_set("co", test[n].astype("f").ravel())
    sc.frame_start = 1
    sc.frame_end = count
    sc.render.fps = FPS
    sc.render.fps_base = 1
    prev = None
    for f in range(1, count + 1):
        p, turn = actor(f)
        t = (f - 1 + start) / FPS
        cue = "breath" if t < 0 else transition(cut, t)[3]
        if cue != prev:
            sc.timeline_markers.new(cue, frame=f)
        prev = cue
        sculpt = parts(p)
        for name, ob in targets.items():
            xyz = sculpt[name].copy()
            for key in channels:
                block = ob.data.shape_keys.key_blocks[key]
                val = getattr(p, key)
                block.value = val
                block.keyframe_insert("value", frame=f)
                xyz -= val * deltas[key][name]
            fix = ob.shape_key_add(name=f"Contact {f:02} {cue}", from_mix=False)
            fix.data.foreach_set("co", xyz.astype("f").ravel())
            for step in (-1, 0, 1):
                fix.value = float(step == 0)
                fix.keyframe_insert("value", frame=f + step)

        def key(ob, prop, value):
            setattr(ob, prop, value)
            ob.keyframe_insert(prop, frame=f)

        key(h, "rotation_euler", turn)
        chest = sc.objects["Breath"]
        key(chest, "rotation_euler", (0.0, turn[1] * 0.24, turn[2] * 0.32))
        lift = (
            4 * np.sin(0.15 * f)
            + 9 * smooth(f, 3, 15)
            - 9 * smooth(f, 20, 31)
            + 7 * smooth(f, 47, 64)
        )
        key(chest, "location", (0, 0, -26 + lift * 0.67))
        key(h, "location", (turn[1] * 101, -7 * np.sin(f * 0.143), lift))
        for s, suffix in [(-1, ""), (1, ".001")]:
            eye = sc.objects["Eye aim" + suffix]
            key(eye, "rotation_euler", (-p.up, 0, p.gaze - 0.058 * s))
            brow = sc.objects["Brow expression" + suffix]
            key(
                brow,
                "location",
                (s * p.skew, -3 - 0.8 * p.brow, 10 * p.brow + 4.1 * p.skew * s - 3.2 * p.blink),
            )
            key(brow, "rotation_euler", (0, s * 0.065 * p.brow, 0))
        key(sc.objects["Tongue"], "location", (0, 0, -9 * p.jaw))
        lag = actor(max(1, f - 3))[1] - turn
        key(sc.objects["Loose ends"], "rotation_euler", 0.15 * lag)
        key(sc.camera.data, "lens", 59 + 3.1 * smooth(f, 1, 59))
        key(sc.camera, "location", Vector((-36 + 72 * smooth(f, 1, 72), -1660, 26)) * S)
        key(
            sc.camera,
            "rotation_euler",
            (Vector((0, 0, -109)) * S - sc.camera.location).to_track_quat("-Z", "Y").to_euler(),
        )
    for n in targets:
        for fc in targets[n].data.shape_keys.animation_data.action.fcurves:
            for pt in fc.keyframe_points:
                pt.interpolation = "LINEAR"
    sc.frame_set(1)


def pack_track(sc, audio, audio_filter=AUDIO_FILTER):
    """Store just this take so timeline playback also has the sung consonants."""
    import subprocess, tempfile

    editor = sc.sequence_editor_create()
    for strip in list(editor.sequences):
        if strip.type == "SOUND" and strip.name == "Toast":
            editor.sequences.remove(strip)
    with tempfile.TemporaryDirectory() as td:
        clip = Path(td) / "kanpai-toast.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(audio),
                "-map",
                "0:a:0",
                "-af",
                audio_filter,
                "-ar",
                "48000",
                "-c:a",
                "pcm_s16le",
                str(clip),
            ],
            check=True,
        )
        strip = editor.sequences.new_sound("Toast", str(clip), 1, 1)
        assert strip.frame_final_duration == sc.frame_end, strip.frame_final_duration
        bpy.ops.file.pack_all()
        assert strip.sound.packed_file
        strip.sound.filepath = "//kanpai-toast.wav"
        sc.sync_mode = "AUDIO_SYNC"
        sc.use_audio_scrub = True


def save_take(sc, filename, size=(960, 1080)):
    sc.frame_set(15)
    sc.render.filepath = "//take/"
    sc.render.resolution_x = size[0]
    sc.render.resolution_y = size[1]
    sc.cycles.samples = 64
    face = sc.objects["Face"]
    bpy.context.view_layer.objects.active = face
    face.select_set(True)
    for area in bpy.data.screens["Layout"].areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 8
            space.overlay.show_overlays = False
            space.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(
        filepath=str(filename.resolve()), compress=True, relative_remap=False
    )


def run(args):
    if args.input:
        bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()), load_ui=False)
        sc = bpy.context.scene
    else:
        sc, root, h, mats = make(Pose(smile=0, brow=0, skew=0, up=0))
        groom(h, mats)
        studio(sc, args)
        tavern(sc)
        animate(sc, h)
    if args.refine:
        from beauty import refine

        if "Shirt stand" in sc.objects:
            raise ValueError("This take already includes the portrait detail pass")
        refine(sc)
        sc.frame_set(1)
    if args.audio:
        pack_track(sc, args.audio)
    if args.extract_audio:
        if not sc.sequence_editor or "Toast" not in sc.sequence_editor.sequences:
            raise ValueError("This take does not contain a packed audio clip")
        sound = sc.sequence_editor.sequences["Toast"].sound
        args.extract_audio.parent.mkdir(parents=True, exist_ok=True)
        args.extract_audio.write_bytes(sound.packed_file.data)
    if args.save:
        save_take(sc, args.save)
    if not args.out:
        return
    directory = args.out
    directory.mkdir(exist_ok=True, parents=True)
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * 1.125)
    sc.cycles.samples = args.samples
    for f in args.frames or range(1, COUNT + 1):
        sc.frame_set(f)
        args.out = directory / f"{f:04}.png"
        if not args.out.exists() or args.force:
            output(sc, args)
            print("Portrait frame", f, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--input", type=Path)
    p.add_argument("--audio", type=Path)
    p.add_argument("--refine", action="store_true")
    p.add_argument(
        "--extract-audio", type=Path, help="Write the packed WAV for standalone editing"
    )
    p.add_argument("--frames", type=int, nargs="+")
    p.add_argument("--oidn", action="store_true")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--force", action="store_true")
    run(p.parse_args(sys.argv[sys.argv.index("--") + 1 :]))

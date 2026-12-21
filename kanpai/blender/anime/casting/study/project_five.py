"""Project actual Blender pose-bone endpoints through both study cameras.

Blender is only needed for projection. The second entry point packs a
self-contained inspection player from the track and the released video.
"""

import argparse
import base64
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def project():
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    import numpy as np

    sys.path.insert(0, str(HERE))
    from five import (
        PLAYERS,
        Actor,
        bake,
        blocking,
        check,
        camera,
        tick,
        COUNT,
        N,
        WIDE,
        clear,
        configure,
    )

    scene = clear()
    cam = configure(scene)
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    actors = []
    for name in PLAYERS:
        # Same bind skeleton and F-curves as the GPU pass. No skin surfaces
        # are needed to evaluate the 51 bones on either armature.
        actor = Actor(name, shot="five")
        bake(actor, blocking(actor))
        check(scene, actor, [1, 19, 34, 49, 76, 101, N])
        actors.append(actor)
    names = list(actors[0].rig.pose.bones.keys())
    if len(names) != 51 or any(list(a.rig.pose.bones.keys()) != names for a in actors):
        raise ValueError("Unexpected bone order")

    def screen(world):
        p = world_to_camera_view(scene, cam, world)
        if not all(np.isfinite(p)) or p.z <= 0:
            raise ValueError("Projection behind camera")
        return [round(p.x * 1280, 1), round((1 - p.y) * 720, 1)]

    frames = []
    slip = {}
    for f in range(1, COUNT + 1):
        pos = tick(f)
        scene.frame_set(int(pos), subframe=pos - int(pos))
        camera(cam, f)
        bpy.context.view_layer.update()
        group = []
        for actor in actors:
            matrix = actor.rig.matrix_world
            pose = []
            for name in names:
                pb = actor.rig.pose.bones[name]
                pose.append(screen(matrix @ pb.head) + screen(matrix @ pb.tail))
                if name.startswith("Foot"):
                    slip.setdefault(actor.who + name, []).append(list(matrix @ pb.head))
            group.append(pose)
        frames.append(group)
    # Translational footprint across the sampled, interpolated take.
    mm = {
        k: round(1000 * float(np.max(np.linalg.norm(np.diff(v, axis=0), axis=1))), 5)
        for k, v in slip.items()
    }
    if max(mm.values()) > 0.5:
        raise ValueError(f"Foot sliding: {mm}")
    return dict(cast=list(PLAYERS), bones=names, wide=WIDE, frames=frames, ankle_step_mm=mm)


def validate(obj):
    """Validate the camera change, visible full bodies and connected joints."""
    import numpy as np

    sys.path.insert(0, str(HERE.parent))
    from bones import DATA

    names = obj["bones"]
    frames = np.array(obj["frames"], dtype=float)
    steps = obj["ankle_step_mm"]
    if (
        obj["cast"] != ["Bob", "Pony"]
        or obj["wide"] != 40
        or len(names) != 51
        or set(names) != set(DATA["bones"])
        or frames.shape != (125, 2, 51, 4)
        or not np.isfinite(frames).all()
    ):
        raise ValueError("Invalid projection")
    if set(steps) != {c + "Foot." + side for side in ("L", "R") for c in obj["cast"]} or any(
        not (0 <= s <= 0.5) for s in steps.values()
    ):
        raise ValueError("Invalid ankle travel")
    wide = frames[: obj["wide"]].reshape(-1, 2)
    if (wide < 0).any() or (wide > [1280, 720]).any():
        raise ValueError("Full body cropped")
    if abs(np.diff(frames, axis=0)).mean(axis=(1, 2, 3)).argmax() + 1 != obj["wide"]:
        raise ValueError("Incorrect camera cut")
    for side in (".L", ".R"):
        for chain in [
            ("Clavicle", "Arm", "Forearm", "Twist", "Wrist"),
            ("Thigh", "Shin", "Foot"),
            *(tuple(f"Finger.{d}.{j}" for j in range(1, 4)) for d in range(1, 6)),
        ]:
            for parent, child in zip(chain, chain[1:]):
                a = frames[:, :, names.index(parent + side), 2:]
                b = frames[:, :, names.index(child + side), :2]
                if np.max(abs(a - b)) > 0.11:
                    raise ValueError(f"Disconnected {child}{side}")


def bundle(template, track, movie):
    data = track.read_text(encoding="utf-8")
    obj = json.loads(data.removeprefix("window.kanpaiTake=").strip().removesuffix(";"))
    validate(obj)
    if data != "window.kanpaiTake=" + json.dumps(obj, separators=(",", ":")) + ";\n" or "<" in data:
        raise ValueError("Unexpected track format")
    if movie.read_bytes()[4:8] != b"ftyp":
        raise ValueError("Download the LFS movie before packaging")
    src = template.read_text(encoding="utf-8")
    link = '<script src="five_pose.js"></script>'
    media = 'src="five.mp4"'
    if src.count(link) != 1 or src.count(media) != 1:
        raise ValueError("Review template changed")
    encoded = base64.b64encode(movie.read_bytes()).decode("ascii")
    return src.replace(link, "<script>" + data + "</script>").replace(
        media, 'src="data:video/mp4;base64,' + encoded + '"'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--movie", type=Path, default=HERE / "five.mp4")
    parser.add_argument("--track", type=Path, default=HERE / "five_pose.js")
    parser.add_argument("--project", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    if args.project:
        track = project()
        validate(track)
        print("ANKLE MAX STEP mm", track["ankle_step_mm"])
        data = "window.kanpaiTake=" + json.dumps(track, separators=(",", ":")) + ";\n"
    else:
        data = bundle(HERE / "five_player.html", args.track, args.movie)
    with args.output.open("x", encoding="utf-8") as dest:
        dest.write(data)
    print(args.output.name, len(data.encode("utf-8")))


if __name__ == "__main__":
    main()

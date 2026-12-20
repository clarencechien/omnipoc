"""Read motion from the staging files. The beauty render does not load any old characters."""

from pathlib import Path
import sys, json
import bpy
import numpy as np

A = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(A / n) for n in ("stitch", "mocap", "physique")]
import perform, retarget, proportions


def sample(path, shot):
    bpy.ops.wm.open_mainfile(filepath=str(A / "atelier" / "shots" / (shot + ".blend")), load_ui=False)
    s = bpy.context.scene
    s["human_capture"] = s["silhouette_fit"] = s["sewn"] = True
    rigs = [r for r in s.objects if r.type == "ARMATURE"]
    prev = perform.prev
    prev.run.base(s, 1280, 3)
    s.frame_set(1)
    for r in rigs:
        who = r.name[4:]
        prev.turn.tailor.orient(s, who)
        prev.turn.costume(s, who)
        prev.run.gestures.hands(s, r, who)
    if shot == "19":
        import keyboard

        keyboard.position(s, rigs)
    proportions.position(s, rigs)
    stats = retarget.layer(s, rigs)
    tracks = perform.capture(s, rigs)
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for r, row in tracks.items():
            head = s.objects[r.name[4:] + ".Head"]
            row.setdefault("world", []).append(np.asarray(r.matrix_world).copy())
            row.setdefault("pivot", []).append(
                np.asarray(r.matrix_world.inverted() @ head.matrix_world)
            )
    for r, row in tracks.items():
        tag = shot + "-" + r.name[4:]
        np.savez_compressed(
            path / (tag + ".npz"), **{k: np.asarray(v, dtype="f") for k, v in row.items()}
        )
        print("TRACKS", tag, len(row["world"]), flush=True)
    (path / (shot + ".json")).write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    path, *shots = sys.argv[sys.argv.index("--") + 1 :]
    path = Path(path).resolve()
    path.mkdir(exist_ok=True, parents=True)
    for shot in shots or ["11", "19", "28d", "30b"]:
        sample(path, shot)

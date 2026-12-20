"""Rebuild the active shot from the existing head library and the original blocking."""

from pathlib import Path
import sys, json
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
A = HERE.parent
sys.path[:0] = [str(HERE), str(A / "company")]
import stage as prev

sys.path.insert(0, str(HERE))
import palms, tailoring


def capture(s, rigs):
    data = {r: {} for r in rigs}
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for r in rigs:
            row = data[r]

            def put(k, m):
                row.setdefault(k, []).append(np.array(m))

            who = r.name[4:]
            back = r.matrix_world.inverted()
            put("root", back @ s.objects[who + ".Spine"].matrix_world)
            for b in r.pose.bones:
                put(b.name, b.matrix)
            for side in [".R", ".L"]:
                if "Digit.5.1" + side in r.pose.bones:
                    glass = next(
                        o for o in s.objects[who + ".Hand" + side].children if o.name.startswith("Mug")
                    )
                    handle = next(o for o in glass.children if o.name.startswith("Handle"))
                    put("handle" + side, back @ handle.matrix_world)
    s.frame_set(1)
    for r, d in data.items():
        for k in d:
            d[k] = np.array(d[k])
    return data


def build(s, actors=None, motion=None):
    rigs = [r for r in s.objects if r.type == "ARMATURE" and (not actors or r.name[4:] in actors)]
    prev.run.base(s, 1280, 3)
    s.objects["Detail"].data.dof.aperture_fstop = 7.5
    s.frame_set(1)
    for r in rigs:
        who = r.name[4:]
        prev.turn.tailor.orient(s, who)
        prev.turn.costume(s, who)
        prev.run.gestures.hands(s, r, who)
    if s.name == "19":
        import keyboard

        keyboard.position(s, rigs)
    if s.get("silhouette_fit"):
        import proportions

        proportions.position(s, rigs)
    if motion is not None:
        motion(s, rigs)
    poses = capture(s, rigs)
    stats = {}
    for r in rigs:
        who = r.name[4:]
        print("FITTING", who, flush=True)
        stats[who] = {}
        palms.fit(s, r, poses[r], stats[who])
        tailoring.dress(s, r, poses[r], stats[who])
    cast = {}
    for who in stats:
        cast[who] = prev.attach(s, who, prev.D)
        if s.get("silhouette_fit"):
            anchor = s.objects[who + " / cranium"]
            anchor.scale.x *= 0.953 if who in ("Lead", "Junior", "Pony") else 0.978
    prev.light_stage(s)
    s.frame_set(1)
    return cast, stats


if __name__ == "__main__":
    work, shot, *args = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(A / "atelier/shots" / (shot + ".blend")), load_ui=False)
    scene = bpy.context.scene
    if "fitted" in args:
        scene["silhouette_fit"] = True
        args.remove("fitted")
    solo = "solo" in args
    if solo:
        args.remove("solo")
    if "previous" in args:
        args.remove("previous")
        cast, stats = prev.stage(scene, work), {}
    else:
        cast, stats = build(scene, ["Lead"] if solo else None)
    if stats:
        (work / (shot + ("-solo" if solo else "") + "-rig.json")).write_text(
            json.dumps(stats, indent=2) + "\n"
        )
    if "audit" in args or "audit-all" in args:
        import clearance

        full = "audit-all" in args
        args.remove("audit-all" if full else "audit")
        frames = sorted(set([1, 15, 32, 54, 64, 81, 105, min(scene.frame_end, 120), scene.frame_end]))
        if full:
            frames = range(1, scene.frame_end + 1)
        report = clearance.check(scene, cast, frames)
        (work / (shot + ("-solo" if solo else "") + "-contacts.json")).write_text(
            json.dumps(report, indent=2) + "\n"
        )
    if args == ["export"]:
        prev.export(scene, work, shot)
    elif args == ["library"]:
        from library import save

        save(scene, work, "Lead")
    elif args == ["test"]:
        pass
    elif args and args[0] == "study":
        import study

        study.draw(scene, work, args[1:])
    else:
        prev.expose(scene, cast, work, list(map(int, args)))

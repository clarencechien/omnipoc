"""Measure evaluated bones, bone attachments and mesh seams in the saved cuts."""

from pathlib import Path
import sys, json, math
import bpy, numpy as np
from mathutils import Vector

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "reel"), str(D.parent / "ensemble")]
from verify import check, coords, xyz
from beats import TAKES


def inspect(s, root):
    rigs = [o for o in s.objects if o.type == "ARMATURE"]
    tracks = {}
    poses = []
    active = []
    joins = {}
    for r in rigs:
        who = r.name[4:]
        coat = next(o for o in s.objects[who + ".Spine"].children if o.name.startswith("Tailoring"))
        sleeves = [o for o in r.children if o.name.startswith("Wool")]
        for o in r.children:
            if o.type == "MESH" and o.vertex_groups:
                assert any(
                    m.type == "ARMATURE" and m.object == r and m.show_viewport and m.show_render
                    for m in o.modifiers
                )
                active.append(o.name)
        assert len(sleeves) == 2
        joins[who] = (coat, sleeves)
        for suffix in (".L", ".R"):
            wrist = s.objects[who + ".Hand" + suffix]
            palm = next((o for o in wrist.children if o.name.startswith("Palm roll")), None)
            tracks[r, suffix] = (palm, [])
    assert len(active) == 8 * len(rigs)
    seam = 0
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for coat, sleeves in joins.values():
            p = xyz(coat, coords(coat, dg))
            for o in sleeves:
                edge = xyz(o, coords(o, dg)[:18])
                seam = max(seam, np.linalg.norm(edge - p[list(o["seam_indices"])], axis=-1).max())
        pose = {}
        for (r, k), (palm, seq) in tracks.items():
            q = [
                r.pose.bones[n + k]
                for n in ("Clavicle", "Sleeve", "Cuff", "Hand", "Thigh", "Shin", "Foot")
            ]
            clav, a, b, w, c, d, foot = q
            spine = r.pose.bones["Spine"]
            M = r.matrix_world

            def angle(u, v):
                return math.degrees(u.angle(v))

            axis = M.to_3x3() @ b.vector
            forward = foot.matrix.to_3x3() @ Vector((0, 0, -1))
            footpoint = M @ foot.head
            wrist = angle(axis, palm.matrix_world.to_3x3() @ Vector((0, 0, 1))) if palm else 0.0
            delta = max(
                (u.tail - v.head).length for u, v in [(clav, a), (a, b), (b, w), (c, d), (d, foot)]
            )
            seq.append(
                [
                    angle(a.vector, b.vector),
                    angle(c.vector, d.vector),
                    wrist,
                    angle(-spine.vector, a.vector),
                    angle(-spine.vector, c.vector),
                    angle(-d.vector, forward),
                    *[o.vector.length for o in (a, b, c, d)],
                    delta,
                    *footpoint,
                ]
            )
            pose[r.name[4:] + k] = [
                list(M @ x)
                for x in (
                    spine.head,
                    spine.tail,
                    r.pose.bones["Head"].head,
                    clav.head,
                    a.head,
                    b.head,
                    w.head,
                    c.head,
                    d.head,
                    foot.head,
                )
            ]
        cams = {
            cam.name: np.array(
                cam.calc_matrix_camera(dg, x=1280, y=720) @ cam.matrix_world.normalized().inverted()
            ).tolist()
            for cam in [s.objects["Master"], s.objects["Detail"]]
        }
        poses.append([pose, cams])
    (root / (s.name + "-poses.json")).write_text(json.dumps(poses, separators=(",", ":")))
    report = {}
    for (r, k), (palm, seq) in tracks.items():
        v = np.array(seq)
        assert np.isfinite(v).all()
        angles = {}
        for i, n in enumerate(["elbow", "knee", "palm_axis", "arm_elevation", "hip", "ankle_axis"]):
            if n == "palm_axis" and not palm:
                continue
            a = v[:, i]
            angles[n] = [round(float(j), 2) for j in [a.min(), a.max(), abs(np.diff(a)).max()]]
        xy = v[:, -3:-1]
        stance = v[:, -1] < v[:, -1].min() + 0.0002
        drift = np.linalg.norm(np.diff(xy, axis=0), axis=1)[stance[1:] & stance[:-1]]
        report[r.name[4:] + k] = dict(
            degrees=angles,
            length_range_mm=np.round(np.ptp(v[:, 6:10], axis=0) * 1000, 4).tolist(),
            join_mm=round(float(v[:, 10].max() * 1000), 5),
            stance_step_mm=round(float(drift.max(initial=0) * 1000), 4),
        )
    print("RIG", s.name, "all shoulder seams", round(seam * 1000, 5), "mm", flush=True)
    return dict(
        active_armature_modifiers=len(active),
        shoulder_seams_mm=round(float(seam * 1000), 5),
        sides=report,
    )


if __name__ == "__main__":
    root = Path(sys.argv[sys.argv.index("--") + 1])
    for cut in sys.argv[sys.argv.index("--") + 2 :] or TAKES:
        bpy.ops.wm.open_mainfile(
            filepath=str((root / "shots" / (cut + ".blend")).resolve()), load_ui=False
        )
        s = bpy.context.scene
        out = inspect(s, root)
        file = root / (cut + "-joints.json")
        file.write_text(json.dumps(out, indent=2))
        out["face"] = check(s)
        print("CHECKED", cut, out["face"], flush=True)
        file.write_text(json.dumps(out, indent=2))

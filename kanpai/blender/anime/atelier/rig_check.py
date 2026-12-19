"""Measure the saved rigs at every source frame, including the hand bones."""

import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / q) for q in ("native", "hero", "cycles", "ensemble", "reel")]
from stagecraft import points
import jaw


def inspect(s, output, *, weighted_digits=False):
    rigs = [o for o in s.objects if o.type == "ARMATURE"]
    bindings = {}
    joins = {}
    for r in rigs:
        who = r.name[4:]
        attachments = [
            o
            for o in r.children
            if o.type == "MESH"
            and not (weighted_digits and o.hide_render)
            and o.parent_type == "BONE"
            and o.parent_bone.startswith(("Digit.", "Palm."))
        ]
        bound = {o.parent_bone for o in attachments}
        bones = {b.name for b in r.data.bones if b.name.startswith(("Digit.", "Palm."))}
        active = [
            o
            for o in r.children
            if any(
                m.type == "ARMATURE" and m.object == r and m.show_viewport and m.show_render
                for m in o.modifiers
            )
        ]
        fingers = [o for o in active if o.name.startswith("Flex ")]
        if weighted_digits:
            # The free hand has one continuous skin per non-thumb finger.
            free = [side for side in (".R", ".L") if "Digit.5.1" + side not in r.pose.bones]
            assert len(fingers) == 4 * len(free)
            for obj in fingers:
                assert not obj.hide_render and len(obj.vertex_groups) == 3
                for vertex in obj.data.vertices:
                    assert abs(sum(g.weight for g in vertex.groups) - 1) < 1e-5
                bound.update(group.name for group in obj.vertex_groups)
        assert bones == bound, (r.name, bones - bound)
        assert len(active) == 8 + len(fingers)
        bindings[who] = dict(
            bones=len(r.data.bones),
            hand_bones=len(bones),
            hand_meshes=len(attachments),
            skinned=len(active),
        )
        coat = next(o for o in s.objects[who + ".Spine"].children if o.name.startswith("Tailoring"))
        joins[r] = (coat, [o for o in active if o.name.startswith("Wool")])
    poses = []
    metrics = {}
    tracks = {}

    def check(id, a, b):
        metrics[id] = max(metrics.get(id, 0.0), 1000 * (a - b).length)

    def world(o):
        ob = o.evaluated_get(dg)
        m = np.asarray(ob.matrix_world)
        return points(ob.data) @ m[:3, :3].T + m[:3, 3]

    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        pose = {}
        for r in rigs:
            b = r.pose.bones
            M = r.matrix_world
            coat, sleeves = joins[r]
            base = world(coat)
            for o in sleeves:
                d = base[list(o["seam_indices"])] - world(o)[:18]
                metrics["sleeve seam"] = max(
                    metrics.get("sleeve seam", 0), np.linalg.norm(d, axis=1).max() * 1000
                )
            check("neck base", M @ b["Spine"].tail, M @ b["Cervical"].head)
            check("neck tip", M @ b["Cervical"].tail, M @ b["Head"].head)
            for bone in b:
                if bone.name.startswith("Digit") and bone.parent.name.startswith("Digit"):
                    check("phalanges", M @ bone.parent.tail, M @ bone.head)
            for k in (".R", ".L"):
                clav, arm, fore, hand, palm, thigh, shin, foot = [
                    b[n + k]
                    for n in ("Clavicle", "Sleeve", "Cuff", "Hand", "Palm", "Thigh", "Shin", "Foot")
                ]
                for label, u, v in [
                    ("shoulder", clav, arm),
                    ("elbow", arm, fore),
                    ("wrist", fore, hand),
                    ("knee", thigh, shin),
                    ("ankle", shin, foot),
                ]:
                    check(label, M @ u.tail, M @ v.head)
                check("palm", M @ hand.head, M @ palm.head)

                def angle(a, b):
                    return math.degrees(a.vector.angle(b.vector))

                pose[r.name[4:] + k] = [
                    list(M @ p)
                    for p in (
                        b["Spine"].head,
                        b["Spine"].tail,
                        b["Head"].head,
                        clav.head,
                        arm.head,
                        fore.head,
                        hand.head,
                        thigh.head,
                        shin.head,
                        foot.head,
                        palm.tail,
                    )
                ]
                row = [angle(arm, fore), angle(thigh, shin)]
                if "Digit.1.2" + k in b:
                    row.append(angle(fore, palm))
                tracks.setdefault(r.name[4:] + k, []).append(row)
        cameras = {
            cam.name: np.asarray(
                cam.calc_matrix_camera(dg, x=1280, y=720) @ cam.matrix_world.normalized().inverted()
            ).tolist()
            for cam in [s.objects["Master"], s.objects["Detail"]]
        }
        poses.append([pose, cameras])
    (output / (s.name + "-poses.json")).write_text(json.dumps(poses, separators=(",", ":")))
    print(s.name, "MAX mm", metrics, flush=True)
    angles = {}
    for who, t in tracks.items():
        angles[who] = {}
        for tag, v in zip(["elbow", "knee", "free_palm_axis"], np.array(t).T):
            assert np.isfinite(v).all()
            angles[who][tag] = [
                round(float(x), 3) for x in (v.min(), v.max(), abs(np.diff(v)).max())
            ]
    return dict(
        source_frames=s.frame_end,
        actors=bindings,
        max_gap_mm={k: round(float(v), 6) for k, v in metrics.items()},
        degrees=angles,
    )


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(root)
    for cut in cuts:
        bpy.ops.wm.open_mainfile(filepath=str(D / "shots" / f"{cut}.blend"), load_ui=False)
        s = bpy.context.scene
        report = inspect(s, work)
        report["lead_jaw_contacts"] = jaw.audit(s)
        (D / (cut + "-audit.json")).write_text(json.dumps(report, indent=2) + "\n")
        assert max(report["max_gap_mm"].values()) < 0.05
        assert not report["lead_jaw_contacts"]

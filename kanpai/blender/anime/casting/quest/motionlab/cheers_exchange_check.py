"""Validate both optical axes on the baked rigs, then repeat the sleeve and room tests."""

from pathlib import Path
import sys, json
from unittest.mock import patch
import numpy as np
import bpy

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
from cheers_exchange import ExchangeHead, perform, sight, table
from cheers_motion import take
from actor import Actor
from mathutils.bvhtree import BVHTree
from inspect_face import borders, mesh_positions
from performer import bake
from cheers_faces import CloseHead
from studio import clear
from inspect_reaction import measure
from inspect_character import validate
from joints import point, unit


def aligned_trace(cache):
    """Restore the viewer's material correspondence once per assembled arm."""
    from cheers_clearance import HandTrace
    import cheers_hand_ids as keys
    from izakaya_palm import get_coords

    class Trace(HandTrace):
        def __init__(self, folder, name, pads):
            super().__init__(folder, name, pads)
            src = cache / (name + "-pads.npz")
            if table.stage.sha(src) != pads:
                raise ValueError("Pressure keys differ from the viewer bake")
            with np.load(src) as data:
                self.keys = data["coords"]
            if self.keys.shape != self.samples.shape[1:]:
                raise ValueError("Expected one material coordinate per skin point")
            self.info.update(
                material_script=table.stage.sha(M / "cheers_hand_ids.py"),
                material_frames=0,
                max_material_error=0.0,
            )

        def check(self, actor, graph, frame):
            arm = actor.surfaces["Arm" + self.side].evaluated_get(graph)
            live = get_coords(arm.data)
            if frame != self.info["material_frames"] + 1:
                raise ValueError("Nonconsecutive hand comparison")
            if frame == 1:
                # grip_capture.reference_layers independently checks that the
                # viewer has exactly the material order of this pressure file.
                order = keys.correspondence(self.keys, live)
                changed = int(np.count_nonzero(order != np.arange(len(order))))
                self.info["reindexed"] = changed
                if changed:
                    self.keys = self.keys[order]
                    self.samples = self.samples[:, order, :]
                print("ARM ORDER", self.name, changed, "of", len(order), flush=True)
            delta = keys.error(self.keys, live)
            self.info["max_material_error"] = max(self.info["max_material_error"], delta)
            self.info["material_frames"] += 1
            # Original cup-relative distance bound and all vertices intact.
            super().check(actor, graph, frame)
            if frame == 146:
                keys.check_receipt(self.info, table.stage.sha(M / "cheers_hand_ids.py"))

    return Trace


class EyeContact:
    """Read the visible lid surface independently of closure and corneal glints.

    Only the rim between the orbit and the aperture is exposed. The hidden
    folds continue behind that aperture and intentionally meet the eye.
    Both the fixed white and the animated iris are tested on each side.
    """

    def __init__(self, actor):
        self.skin, _, openings = borders(actor)
        g = bpy.context.evaluated_depsgraph_get()
        self.groups = {}
        self.hits = {}
        self.tests = 0
        for key in (".L", ".R"):
            shell = []
            for stem in ("Sclera", "Limbus | chestnut"):
                ob = bpy.data.objects[stem + key]
                evaluated = ob.evaluated_get(g)
                faces = [tuple(q.vertices) for q in evaluated.data.loop_triangles]
                if not faces or ob.data.shape_keys:
                    raise ValueError("Expected a rigid optical surface for " + ob.name)
                slot = stem.split()[0] + key
                shell.append((slot, ob, mesh_positions(evaluated), faces))
                self.hits[slot] = []
            self.groups[key] = (openings[key].band, shell)

    def sample(self, frame, g):
        skin = self.skin.evaluated_get(g)
        to_local = skin.matrix_world.inverted()
        vertices = mesh_positions(skin)
        for strip, parts in self.groups.values():
            lid = BVHTree.FromPolygons(
                vertices[strip.indices].tolist(), strip.grid, all_triangles=True
            )
            for slot, ob, xyz, faces in parts:
                m = np.asarray(to_local @ ob.evaluated_get(g).matrix_world)
                optic = BVHTree.FromPolygons(point(m, xyz).tolist(), faces, all_triangles=True)
                if lid.overlap(optic):
                    self.hits[slot].append(int(frame))
                self.tests += 1

    def report(self):
        return dict(tests=self.tests, frames=self.hits)


class Smile:
    """Check only the seventeen outer rings, through the vermilion edge.

    The interior mouth has intentional overlap where it closes behind the
    teeth. Limit the test to the lip surfaces between skin and aperture.
    """

    def __init__(self, actor):
        self.skin, mouth, _ = borders(actor)
        self.teeth = next(
            c for c in actor.anchor.children if c.name.startswith("Maxillary arcade")
        )
        n = mouth.slice.stop - mouth.slice.start
        self.rings = slice(mouth.slice.stop - 17 * n, mouth.slice.stop)
        ids = np.arange(17 * n).reshape(17, n)
        sides = np.roll(ids, -1, axis=1)
        self.grid = (
            np.stack([ids[:-1], sides[:-1], sides[1:], ids[1:]], axis=-1).reshape(-1, 4).tolist()
        )
        self.faces = []

    def overlap(self, g):
        face = self.skin.evaluated_get(g)
        tooth = self.teeth.evaluated_get(g)
        q = mesh_positions(face)[self.rings]
        p = point(
            np.asarray(face.matrix_world.inverted() @ tooth.matrix_world), mesh_positions(tooth)
        )
        if not self.faces:
            self.faces = [list(v.vertices) for v in tooth.data.polygons]
        if not self.faces or len(q) * 16 != len(self.grid) * 17:
            raise ValueError("Invalid dental or oral topology")
        outside = BVHTree.FromPolygons(q.tolist(), self.grid)
        arcade = BVHTree.FromPolygons(p.tolist(), self.faces)
        return len(outside.overlap(arcade))


def axes(scene, actor, t, partner, reference=None):
    """Independently read back the head, both eyeball centres and the
    smallest rings of the two irises. Use the evaluated transform after
    the skin, facial drivers, x/z rotations, shear and floor placement.
    """
    n = t.who
    own = sight.socket(t)
    other = sight.socket(partner)
    place = sight.world(n)
    face = other["eye"]
    glass = sight.glass(own, other)
    frames = np.arange(1, t.F + 1)
    report = reference or t.table_gaze["focus"]
    smile = None if reference else Smile(actor)
    optical = EyeContact(actor)
    dental_hits = []
    cue = t.table_gaze["cue"]
    open_frames = np.isin(frames, report["frames"])
    toast = (frames >= cue - 6) & (frames <= cue + 1)
    # Include every open-eyed frame in the three close two-shots.
    # The same interpolation schedule is used for both performances.
    _, blend, _ = sight.phases(n, frames + 1.0)
    target = face + (glass - face) * blend[:, None]
    filmed = sight.onscreen(n, t.controls, frames)
    if not filmed.any():
        raise ValueError("No open-eyed frames for " + n)
    points = {}
    values = {}
    drivers = {}
    for side, key in ((1, ".L"), (-1, ".R")):
        iris = bpy.data.objects["Limbus | chestnut" + key]
        axis = bpy.data.objects["Axes" + key]
        # Averaging the innermost closed ring cancels its tiny nonzero radius.
        center = np.mean([tuple(v.co) for v in iris.data.vertices[:76]], axis=0)
        code = key[-1].lower()
        if reference:
            ctrl = sight.original(t.controls, side)
        else:
            ctrl = np.stack((t.controls["aim_h_" + code], t.controls["aim_v_" + code]), axis=1)
        points[side] = (axis, iris, center)
        values[side] = []
        drivers[side] = sight.ray(own, ctrl, n, side)
    for f in frames:
        scene.frame_set(int(f))
        g = bpy.context.evaluated_depsgraph_get()
        optical.sample(f, g)
        if smile:
            count = smile.overlap(g)
            if count:
                dental_hits.append([int(f), count])
        for side, (axis, iris, center) in points.items():
            a = np.asarray(axis.evaluated_get(g).matrix_world)
            b = np.asarray(iris.evaluated_get(g).matrix_world)
            values[side].append([point(place, a[:3, 3]), point(place @ b, center)])
    exposed = []
    near = []
    visible = []
    max_error = []
    max_delta = []
    max_turn = []
    for s, x in values.items():
        start, eye = np.moveaxis(np.array(x), 1, 0)
        delta = eye - start
        rays = unit(delta)
        max_error.append(sight.miss(rays, drivers[s]).max())
        max_delta.append(np.linalg.norm(start - own["origins"][s], axis=1).max() * 1000)
        exposed.extend(sight.miss(rays, face - start)[open_frames])
        near.extend(sight.miss(rays, glass - start)[toast])
        visible.extend(sight.miss(rays, target - start)[filmed])
        max_turn.append(sight.miss(rays[1:], rays[:-1]).max())
    result = dict(
        contact=optical.report(),
        cut=dict(
            frames=frames[filmed].tolist(),
            rays=len(visible),
            mean_deg=round(float(np.mean(visible)), 4),
            peak_deg=round(float(np.max(visible)), 4),
        ),
        readback=2 * len(frames),
        open_eyes=len(exposed),
        rim_eyes=len(near),
        origin_max_mm=round(float(max(max_delta)), 6),
        solve_max_deg=round(float(max(max_error)), 6),
        world_step_max_deg=round(float(max(max_turn)), 4),
        partner_deg=round(float(np.mean(exposed)), 4),
        rim_deg=round(float(np.mean(near)), 4),
    )
    if smile:
        result.update(dental_tests=t.F, dental_hits=dental_hits)
    return result


def inspect(work, names=None, log=None):
    pp = sight.company(work, take)
    original = sight.base.company(work, take)
    other = {k: v for a, b in sight.PAIRS for k, v in ((a, b), (b, a))}
    results = {}
    for name in names or pp:
        t = pp[name]
        scene = clear()
        scene.frame_end = t.F
        before = Actor(name, detail=1, shot="28d").setup(parts=("face",), head_type=CloseHead)
        bake(before, original[name], world=False, props=False)
        old = axes(scene, before, original[name], original[other[name]], t.table_gaze["focus"])
        del before
        scene = clear()
        scene.frame_end = t.F
        a = Actor(name, detail=1, shot="28d").setup(parts=("face",), head_type=ExchangeHead)
        row = measure(scene, a, t, 1, t.F, world=False, full_check=True)
        check = axes(scene, a, t, pp[other[name]])
        results[name] = dict(attention=t.table_gaze, surface=row, axes=check, prior_axes=old)
        print(
            "IRIS",
            name,
            check["cut"],
            "contact",
            sum(map(len, check["contact"]["frames"].values())),
            "surface",
            row["min_open_pupil_clearance_mm"],
            len(row["lid_or_lip_issues"]),
            len(row["glasses"]),
            flush=True,
        )
        if log:
            Path(log).write_text(
                json.dumps(results, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
            )
    for n, entry in results.items():
        validate(n, entry["surface"])
        test = entry["axes"]
        gaze = entry["attention"]["focus"]
        old = entry["prior_axes"]
        for data in (old, test):
            if data["contact"]["tests"] != t.F * 4:
                raise ValueError("Missing lid surface checks for " + n)
        if any(test["contact"]["frames"].values()):
            raise ValueError(("Iris or sclera visible through the outer lid", n, test["contact"]))
        if (
            test["cut"]["frames"] != old["cut"]["frames"]
            or test["cut"]["peak_deg"] >= 10.0
            or test["cut"]["mean_deg"] >= old["cut"]["mean_deg"]
        ):
            raise ValueError(("Review the two-shot timing", n, old["cut"], test["cut"]))
        if (
            test["dental_tests"] != 146
            or test["dental_hits"]
            or old["readback"] != 292
            or old["open_eyes"] != test["open_eyes"]
            or old["solve_max_deg"] > 0.005
            or old["origin_max_mm"] > 0.002
            or abs(old["partner_deg"] - gaze["initial_deg"]) > 0.002
            or abs(old["rim_deg"] - gaze["initial_rim_deg"]) > 0.002
            or test["rim_deg"] >= old["rim_deg"]
        ):
            raise ValueError(("Check previous gaze and teeth", n, old, test, gaze))
        if (
            test["origin_max_mm"] > 0.002
            or test["solve_max_deg"] > 0.005
            or test["readback"] != 292
            or test["open_eyes"] != gaze["count"] * 2
            or not test["open_eyes"]
            or test["rim_eyes"] != 16
            or abs(test["partner_deg"] - gaze["final_deg"]) > 0.002
            or abs(test["rim_deg"] - gaze["rim_deg"]) > 0.002
            or test["partner_deg"] >= gaze["initial_deg"]
        ):
            raise ValueError(("Check baked eyes", n, test, gaze))
    return results


if __name__ == "__main__":
    start = sys.argv.index("--") + 1
    if sys.argv[start] == "eyes":
        work, report, *names = sys.argv[start + 1 :]
        inspect(Path(work), names, report)
    else:
        from cheers_cuff import verify
        from cheers_clearance import inspect as check_room
        import grip_exposure

        opt = table.options(__doc__, compare=True)
        if opt.frames or not opt.layers:
            raise ValueError("Expected the complete take and the hand buffers")
        opt.out.mkdir(parents=True, exist_ok=True)
        faces = inspect(opt.work, log=opt.out / "axes.json")
        with perform(), patch.object(grip_exposure, "take", table.stage.take):
            clothes = {}
            for n, face in faces.items():
                clothes[n] = verify(opt, face["surface"], n)
                print("SLEEVES OK", n, flush=True)
        with perform(), patch("cheers_clearance.HandTrace", aligned_trace(opt.cache)):
            check_room(table.stage.build(opt), opt, faces, clothes)

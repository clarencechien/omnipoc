"""Check evaluated meshes, finger contacts and acting curves in the four saved shots."""

import subprocess
import sys
from pathlib import Path
from itertools import combinations

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cast")]
from assemble import FPS, mv_bounds, retime
from verify import check, COUNTS
from timeline import cuts
from voice import BOUNDS, SCORE, VISEMES


def edited_indices(n, count):
    """Map edited frame indices back to the source using the actual FFmpeg filter."""
    assert n <= 256
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-s",
            "2x2",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-vf",
            retime({"frames": n}, count),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        input=bytes(i for i in range(n) for _ in range(4)),
    )
    ids = list(data[::4])
    assert len(ids) == count and ids == sorted(set(ids))
    return ids


def check_edit(scene, openings):
    """Pass numbered gray frames through the actual edit and check surviving lip seals."""
    name = scene.name
    first, last = BOUNDS[name]
    assert mv_bounds()[name] == (first, last), "Re-time the score for the new music edit"
    count = last - first
    n = scene.frame_end
    track = SCORE[name]
    assert all(v in VISEMES and 0 <= t < count / FPS for t, _, v in track)
    assert all(a[0] < b[0] for a, b in zip(track, track[1:]))
    assert len(scene.timeline_markers) == len(track)
    for t, word, vis in track:
        f = round(t * FPS * n / count) + 1
        assert any(m.frame == f and m.name == word + " / " + vis for m in scene.timeline_markers)
    ids = edited_indices(n, count)
    gaps = np.asarray(openings)[ids]
    seals = []
    for t, word, vis in track:
        if vis == "P":
            f = round(t * FPS)
            seal = min(gaps[max(0, f - 1) : f + 2])
            seals.append(seal)
            assert seal < 0.003, (name, t, word, seal)
    print(
        name,
        "MV frames",
        count,
        "bilabial closures",
        len(seals),
        "largest closest gap mm",
        round(1000 * max(seals, default=0), 3),
        flush=True,
    )


def owner(o):
    while o and o.type != "ARMATURE":
        o = o.parent
    return o.name if o else None


def lip_gap(face, dg):
    ring = face["lip_vertices"]
    verts = face.evaluated_get(dg).data.vertices
    return verts[len(verts) - 3 * ring // 4].co.z - verts[len(verts) - ring // 4].co.z


class CheckDynamics:
    """Check playback in a reopened file, including interpolated frames."""

    def __init__(self, scene, faces):
        self.guides = [o for o in scene.objects if "guide_limit" in o]
        self.blocks = [o.data.shape_keys.key_blocks for o in self.guides]
        self.limit = np.array([o["guide_limit"] for o in self.guides])
        self.bend = []
        self.scarves = [
            o
            for o in scene.objects
            if o.name.startswith("Cashmere") and len(o.data.vertices) == 133 and o.data.shape_keys
        ]
        self.samples = []
        assert len(self.scarves) == (2 if scene.name == "30b" else 0)
        assert len([o for o in scene.objects if "optics" in o]) == 2 * len(faces)
        assert (
            sum(bool(o.get("preview_only")) and not o.hide_render for o in scene.objects)
            == len(faces) * 12
        )
        assert set(owner(o) for o in self.guides) == set(owner(o) for o in faces)
        rigs = [o for o in scene.objects if o.type == "ARMATURE"]
        assert all(o["capsules"] == 17 for o in rigs)
        assert all(len(o.pose.bones) == 22 and o["cheek_tets"] == 216 for o in rigs)
        assert all(
            0 < o["cheek_min_volume_ratio"] <= o["cheek_max_volume_ratio"] < 1.55 for o in rigs
        )
        cages = [o for o in scene.objects if o.name.startswith("Malar tissue")]
        assert len(cages) == len(rigs) and all(o.hide_render for o in cages)
        assert any(o.get("filaments", 0) > 500 for o in scene.objects)
        assert all(o["retained_energy"] > 0.6 for o in scene.objects if "retained_energy" in o)
        print("Malar excursion mm", [round(o["cheek_excursion_mm"], 3) for o in rigs], flush=True)
        print(
            "Maximum residual cloth contact mm",
            max(o["cloth_peak"] for o in rigs) * 1000,
            flush=True,
        )
        assert max(o["cloth_peak"] for o in rigs) < 0.0003
        assert max(o["hair_peak"] for o in rigs) < 0.0001
        print(
            "Maximum residual hair sample mm", max(o["hair_peak"] for o in rigs) * 1000, flush=True
        )
        for o in scene.objects:
            if o.name.startswith("Grip joint"):
                assert o.animation_data and o.animation_data.action
        print(
            "Body projection hits",
            sum(o["cloth_contacts"] for o in rigs),
            "hair sample hits",
            sum(o["hair_contacts"] for o in rigs),
        )
        for key in ("body", "hair"):
            before = sum(o["before_" + key] for o in rigs)
            after = sum(o["after_" + key] for o in rigs)
            print(
                key,
                "summed penetration before, after, reduction",
                before,
                after,
                1 - after / before,
                flush=True,
            )
            assert 0 <= after < before
        self.scene = scene
        self.face = next(o for o in faces if owner(o) == "Rig.Lead")
        self.openings = []
        for face in faces:
            assert len(face.data.shape_keys.key_blocks) == 33
            assert "Vermilion" in face.data.attributes
        for o, ks in zip(self.guides, self.blocks):
            assert len(ks) == 7
            for block in list(ks)[1:]:
                # Each root ring stays attached even when the tip flexes.
                for j in range(10):
                    assert (block.data[j].co - ks[0].data[j].co).length < 1e-6

    def sample(self, dg):
        gap = lip_gap(self.face, dg)
        self.openings.append(gap)
        self.bend.append([[k[1].value, k[2].value, k[3].value] for k in self.blocks])
        if self.scarves:
            xyz = np.empty((2, 19, 7, 3), "f")
            for i, o in enumerate(self.scarves):
                o.evaluated_get(dg).data.vertices.foreach_get("co", xyz[i].ravel())
            self.samples.append(xyz)

    def report(self):
        print(
            "Lip opening mm",
            np.round(np.array([min(self.openings), max(self.openings)]) * 1000, 2),
        )
        assert min(self.openings) > -0.0002 and max(self.openings) > 0.013
        check_edit(self.scene, self.openings)
        for cue in self.scene.timeline_markers:
            if cue.name.endswith("/ P"):
                assert min(self.openings[max(0, cue.frame - 2) : cue.frame + 1]) < 0.003, (
                    cue.frame,
                    self.openings[cue.frame - 1],
                )
        bend = 0.1 * np.array(self.bend)
        ratio = np.linalg.norm(bend, axis=2) / self.limit
        excursion = np.linalg.norm(np.ptp(bend, axis=0), axis=1)
        print(
            "Hair guides",
            len(self.guides),
            "median tip range (mm)",
            round(float(np.median(excursion)) * 1000, 2),
            "largest limit ratio",
            round(float(ratio.max()), 3),
        )
        assert np.isfinite(bend).all() and np.median(excursion) > 0.0001
        assert ratio.max() < 1.06
        if self.samples:
            cloth = np.stack(self.samples)
            assert np.isfinite(cloth).all()
            tip = cloth[:, :, -1, 3]
            anchor = np.ptp(cloth[:, :, 0], axis=0).max()
            step = np.linalg.norm(np.diff(tip, axis=0), axis=-1).max()
            span = np.linalg.norm(np.diff(cloth, axis=2), axis=-1)
            normal = np.sort(span.mean(axis=(0, 2, 3)))
            print(
                "Scarf anchor drift (mm)",
                round(float(anchor) * 1000, 3),
                "largest step (mm)",
                round(float(step) * 1000, 2),
                "mean warp edges (mm)",
                np.round(normal * 1000, 2),
            )
            assert anchor < 0.0001 and 0.001 < step < 0.19
            assert np.allclose(normal, [0.0215, 0.0275], rtol=0.10)
            assert cloth[..., 1].min() >= 0.159
            assert span.min() > 0.011 and span.max() < 0.044


def check_shot(folder, c):
    name = c["cut"]
    # The existing test reopens the file and measures the clink, feet, projected
    # head centre, crossed hands, bone continuity and mug tilt in every frame.
    assert check(folder, c)
    s = bpy.context.scene
    garments = [
        o for o in s.objects if o.name.split(".")[0] in ("Wool", "Trouser") and o.modifiers
    ]
    assert len(garments) == COUNTS[name][0] * 4
    mugs = [o for o in s.objects if o.name.startswith("Mug")]
    typists = ["Rig.Lead", "Rig.Senior", "Rig.Junior"]
    tips = (
        [
            (o, owner(o))
            for o in s.objects
            if o.name.startswith("Digit")
            and o.parent.parent.name.startswith("Finger joint")
            and owner(o) in typists
        ]
        if name == "19"
        else []
    )
    if tips:
        assert len(tips) == 24
    faces = [o for o in s.objects if o.name.split(".")[0] == "Face"]
    assert len(faces) == COUNTS[name][0]
    coats = {owner(o): o for o in s.objects if o.name.startswith("Tailoring")}
    assert len(coats) == len(faces)
    seam = 0
    physics = CheckDynamics(s, faces)
    blink = [o for o in s.objects if o.name.startswith("Lid pivot")]
    assert len(blink) == len(faces) * 2
    shut = set()
    contacts = {k: set() for k in typists}
    near = float("inf")
    gap = 0
    clearance = 1
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        physics.sample(dg)
        for o in garments:
            m = o.evaluated_get(dg).data
            bone = o.vertex_groups[2].name
            xyz = np.empty((len(m.vertices), 3), "f")
            m.vertices.foreach_get("co", xyz.ravel())
            assert np.isfinite(xyz).all(), (o.name, f)
            if o.name.startswith("Wool"):
                # Measure every sewn pair after both meshes have been evaluated.
                coat = coats[o.parent.name].evaluated_get(dg)
                cloth = coat.data.vertices
                transform = o.matrix_world.inverted() @ coat.matrix_world
                edge = np.asarray([transform @ cloth[i].co for i in o["seam_indices"]])
                seam = max(seam, float(np.linalg.norm(xyz[:18] - edge, axis=1).max()))
            # Last ring ends just inside the wrist/ankle. Check it tracks the joint.
            dist = (o.parent.pose.bones[bone].head - Vector(xyz[-18:].mean(0))).length
            gap = max(gap, dist)
            assert dist < 0.018, (o.name, f, dist)
            if name in ("11", "19") and o.name.startswith("Wool"):
                M = np.array(o.matrix_world)
                x, y, z = (xyz @ M[:3, :3].T + M[:3, 3]).T
                mask = (
                    (abs(x) < 1.23) & (abs(y) < 0.55)
                    if name == "11"
                    else (abs(x) < 0.58) & (y > -2.175) & (y < 1.475)
                )
                if np.any(mask):
                    clearance = min(clearance, float(z[mask].min() - 0.721))
        shut.update(o.name for o in blink if o.scale.z < 0.04)
        for tip, who in tips:
            pos = tip.matrix_world @ Vector((0, 0, 0.5))
            if 0.758 < pos.z < 0.761 and 0.285 < abs(pos.x) < 0.445:
                contacts[who].add(f)
            assert pos.z > 0.757, (tip.name, f, pos.z)
        for a, b in combinations(mugs, 2):
            v = a.matrix_world.translation - b.matrix_world.translation
            if abs(v.z) < 0.19:
                near = min(near, v.xy.length)
    print(name, "largest armhole separation mm", round(1000 * seam, 6), flush=True)
    assert seam < 0.0001
    physics.report()
    print(name, "max cuff offset mm", round(gap * 1000, 2), "eyelids", len(shut), flush=True)
    assert len(shut) == len(blink)
    if name in ("11", "19"):
        print(name, "sleeve clearance over main table mm", round(1000 * clearance, 2), flush=True)
        assert clearance >= 0
    if mugs:
        print(name, "nearest mug centres mm", round(near * 1000, 2), flush=True)
    if name == "11":
        assert near >= 0.1279, "Mug walls cross"
    if name == "19":
        print(
            "Frames with a fingertip at key height",
            {k: len(v) for k, v in contacts.items()},
            flush=True,
        )
        assert all(len(v) >= 5 for v in contacts.values())


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    for c in cuts():
        if c["cut"] in COUNTS and (
            not sys.argv[sys.argv.index("--") + 2 :]
            or c["cut"] in sys.argv[sys.argv.index("--") + 2 :]
        ):
            check_shot(folder, c)

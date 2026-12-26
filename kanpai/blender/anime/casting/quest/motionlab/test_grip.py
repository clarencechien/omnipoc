"""Load transfer, pinning and editorial checks for the six 28d performances."""

from copy import deepcopy
import json
import os
from pathlib import Path
import unittest

import numpy as np

from grip_audit import check_forces, pose_series
from grip_contact import project_lines, QUAD
from grip_load import MU, PATCHES, constrained, frame, recruitment, system, wrench
from grip_motion import take
from grip_muscles import Fibres, shorten
from izakaya_lens import ALL
from izakaya_motion import take as previous
from toast_acting import ACCENT
from toast_replay import OFFSETS, ORDER

M = Path(__file__).resolve().parent
WORK = os.getenv("KANPAI_TAKE")
CACHE = os.getenv("KANPAI_GRIP_CACHE")
SAMPLES = np.array(
    [
        [-11.0, 0.0, 22],
        [-11.0, 0.0, -23],
        [0.0, 11.0, 22],
        [11.0, 0.0, 30],
        [10.0, -1.5, 9],
        [11.0, 0.0, -10],
        [10.0, 2.0, -28],
    ]
)


class GripMath(unittest.TestCase):
    def test_post_frame(self):
        for q in (SAMPLES, SAMPLES * [-1, 1, 1]):
            axes = frame(q)
            np.testing.assert_allclose(np.linalg.det(axes), 1, atol=1.0e-14)
            np.testing.assert_allclose(
                axes.transpose(0, 2, 1) @ axes, np.tile(np.eye(3), (7, 1, 1)), atol=1.0e-14
            )
            self.assertTrue(np.all((axes[:, :, 0] * q).sum(-1) < 0))
            self.assertEqual(np.linalg.matrix_rank(system(q)), 6)
            # Cross products in metres for the reference moment.
            v = np.arange(21).reshape(7, 3) * 0.17
            f = (axes @ v[..., None])[..., 0]
            target = system(q) @ v.ravel()
            np.testing.assert_allclose(target[:3], f.sum(0))
            np.testing.assert_allclose(target[3:] * 0.04, np.cross(q * 0.001, f).sum(0))

    def test_active_cone(self):
        a = system(SAMPLES)
        feasible = np.tile([13.0, 0.0, 1.0], 7)
        target = a @ feasible
        # Deliberately ask for slip and a negative normal.
        prefer = feasible.copy()
        prefer[3] = -9
        prefer[7] = 35
        f = constrained(prefer, np.ones(21), a, target, np.full(7, 4.0))
        np.testing.assert_allclose(a @ f, target, atol=1.0e-8)
        f = f.reshape(7, 3)
        self.assertGreaterEqual(f[:, 0].min(), 4 - 1.0e-8)
        shear = np.linalg.norm(f[:, 1:], axis=1)
        self.assertTrue(np.all(shear <= MU * f[:, 0] + 1.0e-8))
        self.assertGreater(np.max(shear / f[:, 0]), 0.55)

    def test_projection_checks_edges_not_just_vertices(self):
        radius = 10.0
        angle = np.deg2rad([-24, 0, 24])
        p = np.stack([np.cos(angle), np.sin(angle)], 1) * (radius + 0.1)
        links = np.array([[0, 1], [1, 2]])
        self.assertLess(np.linalg.norm(p[:2].mean(0)), radius)
        out = project_lines(p, links, radius)
        for a, b in links:
            u = np.linspace(0, 1, 401)[:, None]
            distance = np.linalg.norm((1 - u) * out[a] + u * out[b], axis=1)
            self.assertGreater(distance.min(), radius + 0.065)
        np.testing.assert_allclose(QUAD.sum(1), 1)
        np.testing.assert_allclose(QUAD.mean(0), 1 / 3)
        self.assertTrue((QUAD > 0).all())

    def test_ideal_bellies(self):
        shortening, radius, centre = shorten(np.linspace(0, 1, 60)[:, None])
        np.testing.assert_allclose(shortening * radius**2, 1, atol=1.0e-14)
        np.testing.assert_allclose(radius[0], 1)
        self.assertTrue(np.all(np.diff(centre, axis=0) < 0))
        self.assertTrue(np.all(np.diff(radius, axis=0) > 0))

    def test_camera_timing(self):
        self.assertEqual(set(ALL), set(ORDER))
        self.assertEqual(len(set(ORDER)), 6)
        self.assertEqual(len(OFFSETS), 45)
        for name in ALL:
            frames = [ACCENT[name] + o for o in OFFSETS]
            self.assertGreaterEqual(min(frames), 1)
            self.assertLessEqual(max(frames), 146)
            self.assertEqual(frames[32], ACCENT[name])


@unittest.skipUnless(WORK, "Needs original motion npz")
class Rig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cast = {n: take(Path(WORK), n) for n in ALL}

    def test_six_full_shot_reactions(self):
        traces = []
        for name, t in self.cast.items():
            (tag,) = t.props
            old = np.array(pose_series(previous(Path(WORK), name), tag))
            new = np.array(pose_series(t, tag))
            self.assertEqual(new.shape, (146, 7))
            self.assertTrue(np.isfinite(new).all())
            for j in [0, 1, 2, 6]:
                self.assertLess(np.abs(new[:, j]).max(), np.abs(old[:, j]).max(), (name, j))
            self.assertLess(np.max(abs(np.diff(new[:, 0]))), 0.54)
            self.assertGreater(np.ptp(new[:, 0]), 2)
            traces.append(new[:, 0])
        self.assertEqual(np.linalg.matrix_rank(traces), 6)

    def test_weight_changes_while_holding(self):
        for name, t in self.cast.items():
            w = wrench(t)
            f = t.grip
            self.assertGreater(w.mass, 0.53)
            np.testing.assert_allclose(f.vectors.sum(1), w.force, atol=1.0e-8)
            np.testing.assert_allclose(
                np.cross(f.contacts * 0.001, f.vectors).sum(1), w.moment, atol=1.0e-8
            )
            self.assertTrue((f.normal > 0).all())
            self.assertLessEqual(f.friction.max(), 1.00001)
            commands = recruitment(f)
            self.assertEqual(commands.shape, (t.F, len(PATCHES)))
            self.assertTrue((np.ptp(commands, axis=0) > 0.12).all(), name)
            muscles = Fibres(t, f)
            np.testing.assert_allclose(muscles.lam * muscles.expansion**2, 1, atol=1.0e-12)
            self.assertTrue((np.ptp(muscles.recruit, axis=0) > 0.1).all())

    @unittest.skipUnless(CACHE, "Needs evaluated Blender force records")
    def test_bakes_and_negative_controls(self):
        for name, t in self.cast.items():
            with np.load(Path(CACHE) / (name + "-load.npz")) as f:
                data = dict(f)
            result = check_forces(data, t)
            self.assertLess(min(result["area_force_correlation"]), 1.00001)
            for key in ("areas", "expansion", "vectors", "vertex_d2", "centers", "iterations"):
                corrupt = deepcopy(data)
                corrupt[key].flat[-1] += 500
                if key == "areas":
                    corrupt[key][:] = 12
                with self.assertRaises((AssertionError, ValueError), msg=(name, key)), np.errstate(
                    invalid="ignore"
                ):
                    check_forces(corrupt, t)


@unittest.skipUnless((M / "grip-tracks.json").exists(), "Needs the published 28d records")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry = json.loads((M / "grip-geometry.json").read_bytes())
        cls.tracks = json.loads((M / "grip-tracks.json").read_bytes())

    def test_three_shutter_samples(self):
        report = self.geometry
        self.assertEqual(report["exposure_samples"], 2628)
        self.assertEqual(set(report["actors"]), set(ORDER))
        exposures = report["shutter_samples"]
        self.assertEqual(set(exposures), {"open", "close"})
        for name in ORDER:
            info = report["actors"][name]
            self.assertEqual(info["offset"], 0)
            for phase, offset in (("open", -0.175), ("close", 0.175)):
                self.assertEqual(exposures[phase]["offset"], offset)
            for skin in [info["surface"]] + [p["surfaces"][name] for p in exposures.values()]:
                self.assertEqual(skin["samples"], 146)
                self.assertGreater(skin["minimum_radial_clearance_mm"], 0)
                self.assertLess(max(skin["peak_nearest_post_mm"]), 0.48)
                self.assertGreater(skin["distal_thumb_to_index_mm"][0], 0)
                self.assertLess(skin["distal_thumb_to_index_mm"][1], 1.0)
                for key, value in skin.items():
                    if key.endswith("intersections"):
                        self.assertFalse(value, (phase, name, key))

    def test_curve_summary(self):
        self.assertEqual(tuple(self.tracks["patches"]), PATCHES)
        self.assertEqual(self.tracks["frames"], 146)
        for name in ORDER:
            row = self.tracks["actors"][name]
            report = self.geometry["actors"][name]
            self.assertEqual(row["side"], report["side"])
            self.assertEqual(row["accent"], ACCENT[name])
            for key, cols in (
                ("normal_N", 7),
                ("area_mm2", 7),
                ("skin_mm", 4),
                ("muscles_pct", 4),
                ("current", 7),
                ("previous", 7),
            ):
                v = np.asarray(row[key])
                self.assertEqual(v.shape, (146, cols))
                self.assertTrue(np.isfinite(v).all())
                if key in ("current", "previous"):
                    ref = report["hands"]["grip"] if key == "current" else report["previous_grip"]
                    self.assertAlmostEqual(float(v[:, 0].max()), ref["peak_bend_deg"], places=3)
                    self.assertAlmostEqual(
                        float(np.abs(v[:, 1]).max()), ref["peak_twist_deg"], places=3
                    )
                else:
                    field = "shortening_percent" if key == "muscles_pct" else key
                    np.testing.assert_allclose(
                        [v.min(0), v.max(0)], report["load"][field], atol=0.0006
                    )
            f = np.array(row["normal_N"])
            areas = np.array(row["area_mm2"])
            self.assertTrue((f > 0).all())
            self.assertTrue((areas > 8).all())
            for x, y in zip(f.T, areas.T):
                self.assertGreater(np.corrcoef(x, y)[0, 1], 0.75)
            self.assertLess(report["load"]["peak_moment_residual_Nm"], 0.002)
            self.assertLess(report["load"]["peak_force_residual_N"], 0.00001)

    @unittest.skipUnless((M / "kanpai-grip-compare.json").exists(), "Needs the side edit")
    def test_cut_and_audio(self):
        from grip_compare import verify_motion
        from cut_motion import digest

        def meta(key):
            return json.loads((M / (key + ".json")).read_bytes())

        previous = meta("kanpai-izakaya-hands")
        current = meta("kanpai-grip-hands")
        verify_motion(self.tracks, previous, current)
        shot = [r["sha256"] for r in self.geometry["photography"]["frames"]]
        seen = set()
        for name in ORDER:
            source = current["sequence"][name]
            self.assertEqual(source["stage_frames"], [shot[ACCENT[name] + k - 1] for k in OFFSETS])
            self.assertEqual(len(source["side_frames"]), len(OFFSETS))
            seen.update(source["side_frames"])
        self.assertEqual(len(seen), len(ORDER) * len(OFFSETS))
        self.assertTrue(seen.isdisjoint(shot))
        compare = meta("kanpai-grip-compare")
        self.assertEqual(compare["source"], [previous["sha256"], current["sha256"]])
        self.assertEqual(compare["tracks"], digest(M / "grip-tracks.json"))
        self.assertEqual(compare["soundtrack"], current["soundtrack"])
        self.assertEqual(compare["frames"], 270)
        self.assertEqual(tuple(compare["order"]), ORDER)
        slow = meta("kanpai-grip-hands-half")
        self.assertFalse(slow["audio"])
        self.assertEqual(slow["source_sha256"], current["sha256"])
        self.assertEqual(slow["fps"], 12.5)
        self.assertEqual(slow["frames"], 270)
        original = meta("kanpai-grip-720p")
        subtitled = meta("kanpai-grip-lyrics")
        self.assertEqual(original["soundtrack"], subtitled["soundtrack"])
        self.assertEqual(original["frames"], 146)
        self.assertEqual(original["source_frames"], [4271, 4417])

    def test_render_provenance(self):
        from grip_audit import sha
        from izakaya_lens import mark

        shot = self.geometry["photography"]
        frames = shot["frames"]
        self.assertEqual(len(frames), 146)
        self.assertEqual(len({f["sha256"] for f in frames}), 146)
        for i, r in enumerate(frames, 1):
            self.assertEqual((r["frame"], r["view"]), (i, mark(i)[0]))
        spec = shot["settings"]
        for key, value in dict(
            samples=48,
            device="CPU",
            engine="CYCLES",
            width=1280,
            height=720,
            fps=25,
            shutter=126,
            passes=10,
        ).items():
            self.assertEqual(spec[key], value)
        for name in ALL:
            self.assertEqual(spec["pads"][name], self.geometry["actors"][name]["load"]["sha256"])
        for file, digest in spec["scripts"].items():
            if file.startswith("grip_"):
                self.assertEqual(sha(M / file), digest, file)

    def test_recut_chain(self):
        from grip_audit import sha

        def inventory(name, ext=".mp4"):
            path = M / (name + ext)
            row = json.loads(path.with_suffix(".json").read_text())
            if path.stat().st_size == row["bytes"]:
                self.assertEqual(sha(path), row["sha256"])
            else:
                self.assertLess(path.stat().st_size, 1024)
                lines = path.read_text().splitlines()
                self.assertIn("oid sha256:" + row["sha256"], lines)
                self.assertIn("size " + str(row["bytes"]), lines)
            return row

        inventory("kanpai-grip-review", ".zip")
        for suffix in ("hands", "hands-half", "compare", "study"):
            inventory("kanpai-grip-" + suffix)
        clean = inventory("kanpai-grip-720p")
        lyrics = inventory("kanpai-grip-lyrics")
        self.assertEqual(lyrics["soundtrack"], clean["soundtrack"])
        self.assertEqual(lyrics["lyrics"], ["ja", "zh-Hant"])
        self.assertEqual(lyrics["pixel_checks"]["all_frames"], 146)
        self.assertEqual(lyrics["pixel_checks"]["captioned_frames"], 145)
        for suffix in ("mv", "mv-hq"):
            before = inventory("kanpai-izakaya-" + suffix)
            new = inventory("kanpai-grip-" + suffix)
            for key in [
                "fps",
                "chapters",
                "frames",
                "soundtrack",
                "languages",
                "mode",
                "lyrics_sha256",
            ]:
                self.assertEqual(before[key], new[key])
            self.assertEqual(new["source_sha256"], before["sha256"])
            self.assertEqual(new["insert_sha256"], lyrics["sha256"])
            self.assertEqual(new["unmodified_frames"], 4794)
            self.assertEqual(new["replaced"], {"28d": [4271, 4417]})
            self.assertNotEqual(new["sha256"], before["sha256"])

    def check_surface(self, player, name):
        import base64
        from hashlib import sha256
        import zlib

        meta = player["meta"]
        packet = base64.b64decode(player["payload"], validate=True)
        self.assertEqual(sha256(packet).hexdigest(), meta["sha256"])
        self.assertEqual(len(packet), meta["compressed_bytes"])
        raw = zlib.decompress(packet)
        self.assertEqual(len(raw), meta["bytes"])
        cursor = 0

        def read(fmt, count):
            nonlocal cursor
            ar = np.frombuffer(raw, dtype=fmt, count=count, offset=cursor)
            cursor = (cursor + ar.nbytes + 3) & ~3
            return ar

        points = meta["vertex_count"]
        first = read("<f4", points * 4).reshape(points, 4)
        self.assertTrue(np.isfinite(first).all())
        self.assertLess(int(read("<u2", meta["face_count"] * 3).max()), points)
        self.assertEqual(set(read("u1", points)), set(range(8)))
        self.assertTrue(np.isfinite(read("<f4", meta["handle_count"] * 3)).all())
        self.assertLess(int(read("<u2", meta["handle_faces"] * 3).max()), meta["handle_count"])
        steps = read("<i2", 145 * points * 4).reshape(145, points, 4)
        layers = read("<i2", 146 * points * 7).reshape(146, points, 7)
        self.assertEqual(cursor, len(raw))

        # Decode the actual integer stream independently of the JS player.
        # Each frame's maximum fibre motion must reproduce the curve used
        # in the film. The two stored offsets are rounded independently.
        displacement = np.zeros((points, 7), dtype=np.int32)
        travel = np.zeros((points, 4), dtype=np.int32)
        peaks = []
        for frame, layer in enumerate(layers):
            displacement += layer
            if frame:
                travel += steps[frame - 1]
            self.assertLess(int(np.abs(displacement).max()), 32767)
            points_xy = first[:, :2] + travel[:, :2] / meta["scale"]
            self.assertGreater(
                float(np.linalg.norm(points_xy, axis=1).min()), meta["radius"] + 0.025
            )
            correction = displacement[:, 3:6] / meta["scale"]
            muscle = correction - displacement[:, :3] / meta["scale"]
            peaks.append([np.linalg.norm(group, axis=1).max() for group in (muscle, correction)])
        np.testing.assert_allclose(
            np.array(peaks)[:, 0],
            np.max(player["skin_mm"], axis=1),
            rtol=0,
            atol=0.0088,
            err_msg=name,
        )
        np.testing.assert_allclose(
            np.max(peaks, axis=0),
            meta["layers"]["peak_layer_mm"],
            rtol=0,
            atol=0.0088,
            err_msg=name,
        )

    def test_review_manifest(self):
        from grip_audit import sha
        from grip_inspector import PREVIOUS_REVIEW

        manifest = json.loads((M / "kanpai-grip-review.json").read_text())
        self.assertEqual(manifest["earlier_sha256"], PREVIOUS_REVIEW)
        self.assertEqual(manifest["renderer_sha256"], sha(M / "grip_raster.cjs"))
        self.assertEqual(manifest["sheet_sha256"], sha(M / "kanpai-grip-palms.jpg"))
        self.assertEqual(
            [manifest[k] for k in ("fps", "frames", "side_frames", "overhead_stills")],
            [25, 146, 270, 6],
        )
        for name in ORDER:
            entry = manifest["actors"][name]
            load = self.geometry["actors"][name]["load"]
            self.assertEqual(entry["signature"], load["signature"])
            self.assertEqual(entry["pads_sha256"], load["sha256"])
            self.assertEqual(entry["side"], self.tracks["actors"][name]["side"])
            self.assertEqual(entry["frames"], 146)
            self.assertLessEqual(entry["peak_error_mm"], 0.00434)
            self.assertLessEqual(entry["layers"]["peak_error_mm"], 0.00434)
            self.assertLess(entry["layers"]["max_recomposition_error_mm"], 0.001)
            self.assertLess(entry["layers"]["max_skin_trace_error_mm"], 0.0002)
        study = json.loads((M / "kanpai-grip-study.json").read_text())
        replay = json.loads((M / "kanpai-grip-hands.json").read_text())
        self.assertEqual(study["source_sha256"], replay["sha256"])
        self.assertEqual(study["review_sha256"], manifest["sha256"])
        self.assertEqual(study["tracks"], sha(M / "grip-tracks.json"))
        self.assertEqual(study["frames"], 270)
        self.assertEqual(study["support_samples"], 270 * 7)
        self.assertEqual(tuple(study["order"]), ORDER)
        self.assertFalse(study["audio"])
        self.assertEqual(study["fps"], 12.5)

    def test_review_payload(self):
        import base64
        import io
        from PIL import Image
        from grip_study import capture

        path = M / "kanpai-grip-review.zip"
        if path.stat().st_size < 1024:
            self.skipTest("Fetch the offline viewer with Git LFS to decode the skin")
        manifest = json.loads(path.with_suffix(".json").read_bytes())
        data = capture(path)
        self.assertEqual(data["frames"], 146)
        self.assertEqual(data["fps"], 25)
        older = data["earlier"]
        self.assertEqual(older["sha256"], manifest["earlier_sha256"])
        self.assertEqual(len(data["stage"]), 146)
        self.assertEqual(len(older["stage"]), 146)
        pictures = list(data["stage"]) + list(older["stage"])
        for name in ORDER:
            player = data["cast"][name]
            self.assertEqual(player["meta"], manifest["actors"][name])
            self.assertEqual(player["side_first"], ACCENT[name] + OFFSETS[0])
            self.assertEqual(len(player["photos"]), len(OFFSETS))
            self.assertEqual(len(older["side"][name]), len(OFFSETS))
            for k, v in self.tracks["actors"][name].items():
                self.assertEqual(player[k], v, (name, k))
            self.check_surface(player, name)
            pictures.extend(player["photos"] + older["side"][name])
            pictures.extend([player["top"], older["top"][name]])
        self.assertEqual(len(pictures), 2 * (146 + 270 + 6))
        self.assertEqual(len(set(pictures)), len(pictures))
        for preview in pictures:
            with Image.open(io.BytesIO(base64.b64decode(preview, validate=True))) as image:
                self.assertEqual((image.format, image.size), ("WEBP", (832, 468)))

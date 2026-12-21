"""Fast, headless regression tests. No Blender, network, or video encoder required."""

import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from bones import DATA, CHART, bones
import deliver
from deliver import sections, read_ledger, render_sources, take_inputs
import verify
from handpose import flat
from blocking import close_lips
from voice import SCORE
from key_fit import STOP, elevation, seat, linear
from joints import aim, triangle, length, dot, mul
from timeline import CUTS, DURATIONS, TOTAL, FPS
from tracking import CLIP
from study.duet import N, PLAYERS, Portrait, performance


class Release(unittest.TestCase):
    def test_synchronised_retakes(self):
        from study.retake import framing, VIEWS, N

        windows = [n for a, b, *_ in VIEWS for n in range(a, b + 1)]
        self.assertEqual(windows, list(range(1, N + 1)))
        self.assertTrue(set(CUTS["11"]).issubset({item[0] for item in VIEWS}))
        for a, b, x, y, width, _ in VIEWS:
            self.assertTrue(0 <= x < x + width <= 640)
            self.assertTrue(0 <= y < y + width <= 360)
            self.assertFalse((x | y | width) & 1)
            segment = f"trim=start_frame={a-1}:end_frame={b},"
            self.assertEqual(framing().count(segment), 2)

    def test_song_splices(self):
        from study.song import edit_list, LENGTH, CHAPTERS, BOUNDS

        edits = list(edit_list("board", "render"))
        self.assertEqual(len(edits), len(CHAPTERS))
        source, destination, take = [], [], []
        for name, offset, count, tick in edits:
            self.assertGreater(count, 0)
            destination.extend(range(tick, tick + count))
            if name == "board":
                self.assertEqual(offset, tick)
            else:
                source.extend(range(offset, offset + count))
                take.extend(range(tick, tick + count))
        self.assertEqual(destination, list(range(LENGTH)))
        self.assertEqual(source, list(range(TOTAL)))
        self.assertEqual(take, [n for start, end in BOUNDS.values() for n in range(start, end)])
        self.assertEqual(
            [s for _, _, _, s in edits], [0, 1422, 1538, 2469, 2585, 4271, 4417, 4707, 4852]
        )

    def test_projected_joints(self):
        from study.project_five import validate

        data = (D / "study" / "five_pose.js").read_text(encoding="utf-8")
        poses = json.loads(data.removeprefix("window.kanpaiTake=").strip().removesuffix(";"))
        validate(poses)
        coords = np.array(poses["frames"])[:40, 1, poses["bones"].index("Wrist.L"), 1]
        self.assertGreater(np.ptp(coords), 100)
        with self.assertRaises(ValueError):
            validate(dict(poses, wide=41))
        with self.assertRaises(ValueError):
            validate(dict(poses, frames=poses["frames"][1:]))
        with self.assertRaises(ValueError):
            validate(dict(poses, bones=poses["bones"][::-1]))
        finger = poses["frames"][48][1][poses["bones"].index("Finger.4.2.L")]
        finger[0] += 2
        with self.assertRaisesRegex(ValueError, "Disconnected"):
            validate(poses)
        finger[0] = float("nan")
        with self.assertRaises(ValueError):
            validate(poses)

    def test_stream_repair(self):
        import base64
        import hashlib
        import os
        import zipfile
        import io
        from types import SimpleNamespace
        from contextlib import ExitStack

        with ExitStack() as stack:
            stack.enter_context(mock.patch.dict(os.environ))
            stack.enter_context(mock.patch.dict(sys.modules, {"modal": SimpleNamespace()}))
            from study.modal_five import receive, package

            packed = package()
            self.assertEqual(packed, package())
            with zipfile.ZipFile(io.BytesIO(packed)) as source:
                self.assertIsNone(source.testzip())
                self.assertIn("contact.py", source.namelist())
                self.assertIn("study/five.py", source.namelist())
                for k in source.namelist():
                    self.assertIn(Path(k).suffix, (".py", ".cpp", ".npz"))
                    self.assertNotIn("..", Path(k).parts)
                    self.assertFalse(Path(k).is_absolute())

        def packet(i, block):
            sig = hashlib.sha256(block).hexdigest()[:24]
            return f"CHUNK {i} {sig} " + base64.b64encode(block).decode() + "\n"

        a, b, c = b"a" * 1440, b"b" * 1440, b"c" * 41
        lines = [
            packet(0, a),
            "CHUNK 1",
            packet(2, c),
            packet(1, b)[:-4] + "bad\n",
            "CHUNK 1 invalid ###\n",
            "CHECK 0 3 0\n",
            packet(1, b),
            packet(1, b),
            "CHECK 0 3 1\n",
            'REPORT {"delivered":"checksum"}\n',
        ]
        sb = SimpleNamespace(stdout=lines, stdin=mock.Mock())
        records = []
        data, sig = receive(sb, records.append)
        self.assertEqual(data, a + b + c)
        self.assertEqual(sig, "checksum")
        self.assertEqual([r["missing"] for r in records[:-1]], [1, 0])
        self.assertEqual(
            [json.loads(c.args[0]) for c in sb.stdin.write.call_args_list], [[0, 0, [1]], [0, 1, []]]
        )

    def test_local_render_estimate(self):
        from study.pace import FRAMES, compare

        times = dict(blender=1000, sample_frames={str(f): 8 for f in FRAMES})
        ref = dict(adaptive_max_spp=48, seconds=times)
        setup = dict(ready=True, elapsed=50, samples=48)
        frames = [
            dict(frame=f, seconds=t, pairs=123)
            for f, t in zip(FRAMES, (120, 60, 80, 90, 110))
        ]
        result = compare([setup, *frames], ref)
        self.assertEqual(result["local_estimated_seconds"], 50 + 120 + 39 * 70 + 85 * 100)
        self.assertEqual(result["sampled_warm_ratio"], 340 / 32)
        for bad in (
            [setup, *frames[:-1]],
            [setup, *frames[::-1]],
            [dict(setup, samples=4), *frames],
            [setup, *frames[:-1], dict(frames[-1], pairs=0)],
            [setup, *frames[:-1], dict(frames[-1], seconds=float("nan"))],
            [dict(device="GPU"), setup, *frames],
        ):
            with self.assertRaises(ValueError):
                compare(bad, ref)

    def test_study_log(self):
        from study.check_five import ledger
        from deliver import digest

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.mp4"
            src.write_bytes(b"picture")
            sig = digest(src)
            gpu = [
                {"app_id": "private", "samples": 48},
                {"payload": "bundle"},
                {"device": "L40S", "backend": "CUDA", "version": "4.3.2"},
                {"ready": True, "samples": 48, "elapsed": 45.2},
            ]
            gpu.extend(
                dict(actor=a, side=s, elbow_deg=[20, 90], wrist_deg=20, slip_mm=0)
                for a in PLAYERS
                for s in (".L", ".R")
            )
            for a in PLAYERS:
                h = dict(locks=100, strands=8000, points=200000, rest_after=0)
                gpu.append(dict(setup=f"GUIDES five-{a} 3.1 {json.dumps(h)}"))
            frames = [
                dict(frame=f, pairs=72830, residual=0, seconds=4 if f <= 40 else 5)
                for f in range(1, 126)
            ]
            end = [
                dict(job_s=650, render_s=640, sha256=sig, size=7),
                dict(delivered=sig),
                dict(stopped=True, wall_s=770),
            ]
            public = ledger(gpu + frames + end, src)
            self.assertNotIn("private", json.dumps(public))
            self.assertEqual(public["seconds"]["wide_excluding_first"], 4.0)
            self.assertEqual(public["seconds"]["close"], 5.0)
            self.assertEqual(public["seconds"]["sample_frames"]["52"], 5)
            self.assertEqual(public["strand_pairs"], 125 * 72830)
            for bad in (
                gpu + frames[:-1] + end,
                gpu + frames + frames[-1:] + end,
                gpu + frames + end[:-1],
                gpu + [dict(frames[0], pairs=0)] + frames[1:] + end,
                gpu + frames + [dict(end[0], size=77)] + end[1:],
            ):
                with self.assertRaises(ValueError):
                    ledger(bad, src)
            src.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                ledger(gpu + frames + end, src)


class Reaction(unittest.TestCase):
    def test_foreground_groom_updates(self):
        from threading import get_ident
        from study.render import exposures

        main = get_ident()
        updates, solves = [], []

        def set_time(f):
            self.assertEqual(get_ident(), main)
            updates.append(f)

        def solve(f):
            self.assertNotEqual(get_ident(), main)
            solves.append(f)
            return f

        def copy(f, value):
            self.assertEqual(get_ident(), main)
            self.assertEqual(f, updates[-1])
            self.assertEqual(value, None if len(updates) == 1 else f)
            return {"frame": f, "audit_pairs": 1}

        scene = mock.Mock(frame_set=set_time)
        hair = mock.Mock(prepare=solve, pose=copy)
        sequence = [1, 20, 56, 55, N]
        frames = [f for f, _, _ in exposures(scene, sequence, hair)]
        self.assertEqual(sequence, frames)
        self.assertEqual(sequence, updates)
        self.assertEqual(sequence[1:], solves)

    def test_eyes_lead_the_turn(self):
        laughs = []
        for who in PLAYERS:
            ctrl, rot = performance(who)
            self.assertEqual(N, 116)
            for key, v in ctrl.items():
                self.assertEqual(v.shape, (N,))
                self.assertTrue(np.isfinite(v).all())
                self.assertLessEqual(float(v.max()), 1.0)
                self.assertGreaterEqual(
                    float(v.min()), -1.0 if key in ("brows", "look_x", "look_up", "asym") else 0.0
                )
            self.assertLess(np.abs(np.diff(ctrl["jaw"])).max(), 0.17)
            glance = np.argmax(abs(ctrl["look_x"]) > 0.51)
            turn = np.argmax(abs(rot["Skull"][:, 1, 0]) > 0.2)
            self.assertTrue(0 < glance < turn)
            laughs.append(np.argmax(ctrl["jaw"]))
        self.assertGreater(laughs[0] - laughs[1], 12)

    def test_portrait_transforms(self):
        from types import SimpleNamespace
        from joints import point

        for who in PLAYERS:
            c = CHART[who]

            def xyz(p):
                return (np.asarray(p) - c.ground) * np.array([1.0, -1.0, -1.0]) * c.unit

            a = SimpleNamespace(who=who, parents={}, joints={}, xyz=xyz)

            def add(key, start, end, parent=None):
                a.parents[key] = parent
                a.joints[key] = [start, end]

            bones(who, add)
            t = Portrait(a)
            self.assertEqual(len(t.D), 51)
            for key, parent in t.parents.items():
                np.testing.assert_allclose(np.linalg.det(t.R[key]), 1.0, atol=1e-8)
                if parent:
                    np.testing.assert_allclose(
                        t.at(key), point(t.D[parent], t.rest[key][0]), atol=1.0e-8
                    )
            np.testing.assert_allclose(t.at("Skull", 1), point(t.D["Skull"], xyz(c.head)), atol=1e-8)


class Skeleton(unittest.TestCase):
    def test_symmetric_bind(self):
        self.assertEqual(set(CHART), {"Bob", "Pony", "Lead", "Junior", "Senior", "Host"})
        self.assertEqual(len(DATA["bones"]), 51)
        for name in CHART:
            endpoints = {}

            def add(key, p, q, parent=None):
                self.assertNotIn(key, endpoints)
                if parent:
                    self.assertIn(parent, endpoints)
                self.assertGreater(np.linalg.norm(q - p), 0.3)
                endpoints[key] = np.stack((p, q))
                if key.startswith("Finger.") and not parent.startswith("Wrist."):
                    np.testing.assert_allclose(p, endpoints[parent][1], atol=1.0e-5)

            bones(name, add)
            self.assertEqual(set(endpoints), set(DATA["bones"]))
            for k, v in endpoints.items():
                if k.endswith(".L"):
                    np.testing.assert_allclose(
                        v * [-1.0, 1.0, 1.0], endpoints[k[:-1] + "R"], atol=1.0e-5
                    )
            for s in (-1, 1):
                base, hand = flat(name, s)
                self.assertAlmostEqual(np.linalg.det(base), 1.0, places=6)
                self.assertEqual(hand.shape, (5, 4, 3))
                self.assertGreater(length(np.diff(hand, axis=1)).min(), 0.003)

    def test_human_capture(self):
        self.assertEqual(CLIP.shape, (2, 43, 5, 3, 4))
        self.assertTrue(np.isfinite(CLIP).all())
        np.testing.assert_allclose(length(CLIP), 1.0, atol=5.0e-5)
        self.assertTrue((np.ptp(CLIP, axis=1).max(axis=(2, 3)) > 0.005).all())

    def test_left_arm_lesson(self):
        from joints import unit

        page = (D / "study" / "arm.html").read_text(encoding="utf-8")
        tag = '<script type="application/json" id="centres">'
        data = json.loads(page.split(tag)[1].split("</script>")[0])
        self.assertEqual(set(data), set(CHART) | {"CMU", "Rigify"})

        # Independently interpolate the shoulder-relative source in mm.
        t = np.arange(46) * (120 / FPS)
        with np.load(D.parent / "mocap" / "centres.npz") as db:

            def point(name):
                a = db["22_13_Left" + name].astype(float)
                return 1000 * np.stack([np.interp(t, np.arange(len(a)), x) for x in a.T], axis=1)

            s, e, w = map(point, ("Arm", "ForeArm", "Hand"))
        np.testing.assert_allclose(data.pop("CMU"), np.stack([e - s, w - s], axis=1), atol=0.001)

        for who, samples in data.items():
            elbow, wrist = np.asarray(samples).transpose(1, 0, 2)
            a, b = length(elbow), length(wrist - elbow)
            self.assertLess(max(np.ptp(a), np.ptp(b)), 0.004, who)
            if who in CHART:
                c = CHART[who]
                scale = 1000 * c.unit
                np.testing.assert_allclose(a, length(c.elbow - c.shoulder) * scale, atol=0.003)
                np.testing.assert_allclose(b, length(c.wrist - c.elbow) * scale, atol=0.003)
            factor = ((a + b) / (length(e - s) + length(w - e)))[:, None]
            self.assertLess(length(wrist - (w - s) * factor).max(), 0.075, who)
            self.assertEqual(int(wrist[:, 2].argmax()) + 1, 25)
            src = unit(np.cross(w - s, e - s))
            self.assertGreater(dot(src, unit(np.cross(wrist, elbow))).min(), 0.999999, who)
            if who in ("Bob", "Lead"):
                gap_cm = length(elbow - (e - s) * factor) / 10
                self.assertEqual(round(gap_cm[24], 1), {"Bob": 7.6, "Lead": 10.6}[who])

    def test_skin_and_fitting(self):
        weights = DATA["weights"]
        self.assertTrue(np.all(weights >= 0))
        self.assertLess(DATA["ids"].max(), len(DATA["bones"]))
        self.assertEqual(DATA["ids"].shape, weights.shape)
        np.testing.assert_allclose(weights.sum(axis=1), 1, atol=2.0e-7)
        q = DATA["quads"]
        self.assertEqual(q.shape[1], 4)
        self.assertEqual(np.unique(q).size, len(weights))
        fit = json.loads((D / "data" / "relaxation.json").read_text())
        for name in CHART:
            self.assertEqual(DATA[name].shape, (len(weights), 3))
            self.assertTrue(np.isfinite(DATA[name]).all())
            self.assertLess(fit[name]["fit_error"][-1], fit[name]["bind_error"][-1])

    def test_twobone(self):
        q = np.column_stack([np.linspace(0.04, 1.46, 151), np.zeros((151, 2))])
        pole = np.array([0.0, -1.0, 0.0])
        a, b = 0.311, 0.262
        elbow, wrist = triangle(0.0 * q, q, a, b, pole)
        np.testing.assert_allclose(length(elbow), a, atol=1.0e-6)
        np.testing.assert_allclose(length(wrist - elbow), b, atol=1.0e-6)
        self.assertGreater(dot(elbow, pole).min(), 0.0)
        self.assertLess(length(wrist).max(), a + b)
        self.assertTrue((np.diff(wrist[:, 0]) >= -1.0e-9).all())

    def test_antipode(self):
        p = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
        direction = np.array([[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        rot = aim(p, direction)
        np.testing.assert_allclose(mul(rot, p), direction, atol=1.0e-12)
        np.testing.assert_allclose(np.linalg.det(rot), 1.0, atol=1.0e-12)


class Keyboard(unittest.TestCase):
    def test_support_under_motion(self):
        # An off-centre fingerprint hits a second switch mid-frame. The
        # first endpoint has already travelled to the lower stop.
        ticks = np.array([0.0, 0.62, 1.0, 1.86, 2.0])
        pads = (
            np.array(
                [[1.0, 1.0, 1.0], [0.0, -1.38, 3.0], [0.7, 0.3, 1.0], [0.7, 0.3, 1.0], [-1.0, 4.0, 9.0]]
            )
            * 1.0e-3
        )
        before = np.zeros((3, 3))
        before[0, 1] = -STOP
        after = seat(ticks, pads, np.zeros(3), before)
        self.assertGreaterEqual((pads - linear(after, ticks)).min(), 0.000198 - 1.0e-10)
        self.assertGreaterEqual(after.min(), -STOP)
        self.assertTrue((after <= before).all())
        np.testing.assert_array_equal(after[:, 2], 0.0)
        self.assertLess(after[1, 1], 0.0)
        self.assertLess(after[-1, 0], 0.0)

    def test_elevation(self):
        ticks = np.arange(49) * 0.125
        g = np.full((len(ticks), 50), 0.005)
        np.testing.assert_array_equal(elevation(ticks, g, 7), 0.0)
        g[15, 4] = -0.0051
        d = elevation(ticks, g, 7)
        self.assertGreaterEqual(d.min(), 0.0)
        self.assertGreater(d[1], 0.0)
        self.assertGreater(d[2], 0.0)
        self.assertLess(d[-1], d[2])
        self.assertGreaterEqual((g + linear(d[:, None], ticks)).min() + STOP, 0.000238 - 1.0e-10)


class Dialogue(unittest.TestCase):
    def test_off_grid_closure(self):
        expected = sum(sum(p == "P" for t, text, p in seq) for seq in SCORE.values())
        self.assertEqual(expected, 15)
        for shot, output in DURATIONS.items():
            for n in (output, output + 7, output + 21):
                times = np.arange(n) * output / (25.0 * n)
                raw = np.ones(n)
                curve, hits = close_lips(shot, 0.0, times, raw, np.ones(n))
                self.assertEqual(len(hits), sum(p == "P" for t, text, p in SCORE[shot]))
                for tick in hits:
                    self.assertAlmostEqual(np.interp(tick / 25.0, times, curve), 0.0, places=6)
                self.assertLessEqual(abs(np.diff(curve) / np.diff(times)).max(), 9.65001)
                self.assertTrue((curve >= 0.0).all() and (curve <= 1.0).all())

    def test_silent_listener(self):
        times = np.arange(118) / 25.0
        raw = np.full(118, 0.17)
        curve, hits = close_lips("19", 0.032, times, raw, np.zeros(118))
        self.assertFalse(hits)
        np.testing.assert_allclose(curve, raw)


class CuttingRoom(unittest.TestCase):
    def test_archived_portrait_positions(self):
        from PIL import Image
        from proofs import prior_photo

        sample = Image.new("L", (45, 60))
        for j in range(12):
            x, y = 15 * (j % 3), 15 * (j // 3)
            sample.paste(j, (x, y, x + 15, y + 15))
        for who, angled, straight in (("Bob", 3, 6), ("Pony", 4, 9)):
            for pose, cell in (("cast", angled), ("soft-0", straight)):
                crop = prior_photo(sample, who, pose)
                self.assertEqual(crop.size, (15, 15))
                self.assertEqual(crop.getextrema(), (cell, cell))
        with self.assertRaises(ValueError):
            prior_photo(sample.crop((0, 0, 45, 51)), "Bob", "cast")

    def test_sheet_preserves_previous_copy(self):
        from PIL import Image
        from proofs import save_sheet

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "current.jpg"
            old = Path(tmp) / "archive.jpg"
            save_sheet(Image.new("RGB", (16, 16), "red"), dest)
            old.hardlink_to(dest)
            before = old.read_bytes()
            save_sheet(Image.new("RGB", (24, 24), "green"), dest)
            self.assertEqual(before, old.read_bytes())
            with Image.open(dest) as photo:
                self.assertEqual(photo.size, (24, 24))

    def test_flat_panels(self):
        book = json.loads((D / "data" / "patterns.json").read_text())
        with np.load(D / "data" / "patterns.npz") as bank:
            self.assertEqual(set(book), set(bank.files))
            self.assertEqual(len(book), 96)
            for name, values in book.items():
                self.assertGreater(values["triangles"], 1)
                self.assertGreater(values["area_m2"], 0.0)
                pts = bank[name]
                self.assertEqual(pts.shape[-1], 2)
                self.assertTrue(np.isfinite(pts).all())
        self.assertEqual({k.split("-")[0] for k in book}, set(CHART) | {"Snow"})

    def test_side_lock_ledger(self):
        objects = ["skin"] + [
            f"{name}.{ix:03d}"
            for name in ("Pinna", "Lobe", "Tragus", "Gold ear stud", "Petal")
            for ix in range(10 if name == "Petal" else 2)
        ]
        records = {
            shot: dict(
                frames=n,
                objects=objects,
                locks={"Tendril left": 5, "Tendril near": 3, "Tendril cheek": 5},
                pairs=3 * n * len(objects),
                intersections=[],
            )
            for shot, n in (("study", 116), ("11", 116), ("19", 116), ("28d", 146))
        }
        verify.check_temples(records)
        for bad in (
            dict(pairs=6600),
            dict(objects=objects[:-1]),
            dict(intersections=[[51, "Tendril cheek", "skin", 1]]),
            dict(locks={}),
        ):
            with self.subTest(bad=bad), self.assertRaises(AssertionError):
                verify.check_temples(dict(records, study={**records["study"], **bad}))

    def test_lids_and_corneal_clearance(self):
        lids = dict(
            samples=40,
            intersections=[],
            shut=4,
            shut_pair_max_mm=0.000041,
            catchlight_samples=80,
            catchlight_hits=[],
        )

        def check(**values):
            verify.check_eyelids(
                "11-Pony", dict(frames=20, closed_samples=5, eyelids={**lids, **values})
            )

        check()
        for bad in (
            dict(shut=6),
            dict(shut_pair_max_mm=0.001),
            dict(samples=20),
            dict(catchlight_samples=79),
            dict(catchlight_hits=[[2, ".R", [1]]]),
            dict(intersections=[[20, ".L", 1, [38, 14]]]),
        ):
            with self.subTest(bad=bad), self.assertRaises(AssertionError):
                check(**bad)

    def test_lenses_and_rims(self):
        parts = sorted(["Bridge", "Wire rim", "Wire rim.001", "Lens", "Lens.001"])
        frames = DURATIONS["11"]
        optical = dict(parts=parts, samples=5 * frames, intersections=[])
        record = dict(frames=frames, glasses=optical)
        verify.check_glasses("11-Senior", record)
        with self.assertRaises(AssertionError):
            verify.check_glasses("11-Lead", record)
        for override in [
            dict(samples=0),
            dict(parts=parts[:-1]),
            dict(intersections=[[frames // 2, "Wire rim", 3]]),
        ]:
            with self.subTest(override=override), self.assertRaises(AssertionError):
                verify.check_glasses("11-Senior", dict(frames=frames, glasses={**optical, **override}))
        verify.check_glasses(
            "11-Bob", dict(frames=frames, glasses=dict(parts=[], samples=0, intersections=[]))
        )

    def test_reel(self):
        self.assertEqual(len(render_sources()), 64)
        self.assertEqual(TOTAL / FPS, 20.92)
        self.assertEqual(sum(map(len, CUTS.values())), 16)
        for shot, n in DURATIONS.items():
            self.assertEqual(CUTS[shot][0], 1)
            self.assertLessEqual(CUTS[shot][-1], n)
            self.assertEqual(CUTS[shot], sorted(set(CUTS[shot])))
            for chunk in (1, 19, 40, 55, 500):
                runs = list(sections(shot, chunk))
                self.assertLessEqual(max(map(len, runs)), chunk)
                self.assertEqual([i for part in runs for i in part], list(range(1, n + 1)))

    def test_revision_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shots = work / "atelier" / "shots"
            shots.mkdir(parents=True)
            (work / "motion").mkdir()
            with mock.patch.object(deliver, "D", work / "casting"):
                with self.assertRaises(FileNotFoundError):
                    take_inputs(work, "11")
                scene = shots / "11.blend"
                scene.write_bytes(b"layout")
                bob = work / "motion" / "11-Bob.npz"
                bob.write_bytes(b"old")
                original = take_inputs(work, "11")
                (work / "motion" / "19-Bob.npz").write_bytes(b"another shot")
                self.assertEqual(original, take_inputs(work, "11"))
                bob.write_bytes(b"new")
                self.assertNotEqual(original, take_inputs(work, "11"))
                bob.write_bytes(b"old")
                scene.write_bytes(b"moved stool")
                self.assertNotEqual(original, take_inputs(work, "11"))

    def test_changes_ignore_camera_cuts(self):
        z = np.zeros((TOTAL, 2, 2), "f")
        z[32:] = 200.0
        z[40:43] += 17.0
        report = verify.continuity(z)
        self.assertEqual(len(report), 16)
        self.assertEqual(report["11.1"]["max_luma_step"], 0.0)
        self.assertEqual(report["11.2"]["max_change_frame"], 41)
        self.assertEqual(report["11.2"]["max_luma_step"], 17.0)
        self.assertEqual(report["30b.3"]["frames"][1], TOTAL)

    def test_reel_order(self):
        frames = [f"{i:064x}" for i in range(TOTAL)]
        clips = {"A": frames[:21], "B": frames[21:], "master": frames}
        with mock.patch.object(verify, "frame_hashes", side_effect=clips.__getitem__):
            self.assertEqual(len(verify.check_order("master", ["A", "B"])), 64)
            with self.assertRaises(AssertionError):
                verify.check_order("master", ["B", "A"])
            with self.assertRaises(AssertionError):
                verify.check_order("master", ["B"])

    def test_interrupted_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            row = dict(
                row=dict(edit=4, shot="19", w=1920, spp=8, bytes=42, shutter=115.0),
                hair={},
                setup={"Lead": {}},
            )
            (d / "run-000.jsonl").write_text(json.dumps(row) + '\n{"row":')
            frame = d / "19-004.png"
            frame.write_bytes(bytes(23))

            def read(angle=115.0):
                return read_ledger(d, "19", range(1, 21), 1920, 8, angle)

            self.assertEqual(read()[0], {})
            frame.write_bytes(bytes(42))
            self.assertEqual(list(read()[0]), [4])
            with self.assertRaises(AssertionError):
                read(0.0)


if __name__ == "__main__":
    unittest.main()

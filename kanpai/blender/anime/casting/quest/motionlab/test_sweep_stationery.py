"""Release timing and checks of both rigid props."""

import copy, json
from pathlib import Path
from types import SimpleNamespace
import unittest
import numpy as np

import sweep_stationery_check as audit
import sweep_stationery as grip
import sweep_gait as gait
from joints import zr, rigid


def path(n):
    f = np.linspace(-0.2, 0.24, n)
    return rigid(zr(f), np.stack([f * 0.37, f * 0.12, -f], axis=1))


class PaperChecks(unittest.TestCase):
    def test_collar_backing_stays_inside_the_lapel(self):
        u = np.linspace(0.0, 1.0, 75)[None, :]
        t = np.linspace(0.0, 1.0, 23)[:, None]
        shift = grip.tuck(u, t)
        self.assertGreater(shift.max(), 0.00345)
        self.assertLessEqual(shift.max(), 0.0035)
        self.assertTrue(np.all(shift[t[:, 0] < 0.31] == 0.0))
        self.assertTrue(np.all(np.diff(shift, axis=0) >= 0.0))
        self.assertLess(shift[:, [0, -1]].max(), 1.0e-10)
        profile = grip.profile("17")
        self.assertEqual(profile.pop("collar_tuck_mm"), 3.5)
        with self.assertRaises(ValueError):
            grip.require_settings("17", [dict(stationery=profile)])
        self.assertNotIn("collar_tuck_mm", grip.profile("07"))

    def test_check_both_costumes_in_the_final_edit(self):
        import sweep_stock as dressed

        report = json.loads(Path(__file__).with_name("kanpai-sweep-stock.json").read_bytes())
        ready = {}
        for k in grip.VISIBLE:
            self.assertEqual(dressed.validate(k, report[k]), grip.VISIBLE[k])
            frames = [
                {"index": i, "stock": report[k][i - 1] if i <= grip.VISIBLE[k] else None}
                for i in range(1, dressed.LENGTH[k] + 1)
            ]
            ready[k] = dressed.summary(k, frames)
            with self.assertRaises(ValueError):
                dressed.summary(k, frames[:-1])
            for ix, col, failure in [(1, 2, -1), (3, 3, {"Coat": 7}), (30, 4, -2)]:
                bad = copy.deepcopy(frames)
                bad[ix - 1]["stock"][col] = failure
                with self.assertRaises(ValueError):
                    dressed.summary(k, bad)
            del frames[-1]["stock"]
            with self.assertRaises(ValueError):
                dressed.summary(k, frames)
        self.assertTrue(dressed.require(ready, report))
        drift = copy.deepcopy(ready)
        drift["17"]["stock"][31][4] += 10
        with self.assertRaises(ValueError):
            dressed.require(drift, report)
        with self.assertRaises(ValueError):
            dressed.require_frame("17", {"index": 42, "stock": report["17"][-1]})
        self.assertEqual(dressed.summary("12", [{"index": 1}]), {})

    def test_badge_camera_keeps_the_jaw_and_preserves_the_blink(self):
        import sweep_reaction as pose

        record = json.loads(Path(__file__).with_name("kanpai-sweep-reaction.json").read_bytes())
        settings = grip.profile("17")
        take = dict(settings=[dict(stationery=settings)])
        self.assertTrue(pose.require(take, record))
        settings["camera"] = pose.PREVIOUS_LENS
        with self.assertRaises(ValueError):
            pose.require(take, record)
        last, now, minimum = pose.check(record)
        self.assertGreater(last, 60)
        self.assertLess(now, 3)
        self.assertGreater(minimum, 70)
        for tick, j, value in [
            (30, 0, -1),
            (31, 1, [1000, 500]),
            (41, 1, [0, 0]),
            (42, 2, [510, 510]),
            (43, 2, [0, 3]),
        ]:
            doc = copy.deepcopy(record)
            doc["rows"][tick - 30][2][j] = value
            with self.assertRaises(ValueError):
                pose.check(doc)

    def test_grab_paper_before_release(self):
        base = path(109)
        source = base.copy()
        note, metal = grip.transfer(base, path(109))
        np.testing.assert_array_equal(base, source)
        np.testing.assert_array_equal(source[:55], note[:55])
        np.testing.assert_array_equal(source[82:], note[82:])
        np.testing.assert_array_equal(source[:, :3, :3], note[:, :3, :3])
        local = np.linalg.inv(note) @ metal
        np.testing.assert_allclose(
            local[48:, :3, 3], np.tile([0.121, 0.0, 0.041], (61, 1)), atol=1e-8
        )
        self.assertGreater(local[40, 2, 3], 0.088)
        np.testing.assert_allclose(
            (np.linalg.inv(base[66]) @ note[66])[:3, 3], [0.033, 0.036, 0.009]
        )

    def test_file_after_gait_and_keep_badge_rigid(self):
        world = path(117)
        a = SimpleNamespace(
            shot="17", world=world.copy(), badge=world.copy(), pass_path=grip.file_pass
        )
        old = a.pass_path(a.badge)
        delta = world[:, :3, 3] * 0.025
        gait.translate(a, delta)
        new = a.pass_path(a.badge)
        np.testing.assert_allclose(new[:, :3, 3] - old[:, :3, 3], delta, atol=1e-8)
        np.testing.assert_allclose(new[:34], a.badge[:34])
        rel = np.linalg.inv(a.badge) @ new
        np.testing.assert_allclose(rel[:, :3, :3], np.tile(np.eye(3), (117, 1, 1)), atol=1e-8)
        np.testing.assert_allclose(rel[40:, :3, 3], np.tile([0.0, 0.0, -0.027], (77, 1)), atol=1e-8)
        self.assertTrue(np.all(np.diff(rel[33:41, 2, 3]) < 0))
        self.assertLess(grip.REACTION[0], 35)
        self.assertGreater(grip.REACTION[1], 41)
        self.assertLess(grip.REACTION[1], 56)
        self.assertIsNone(grip.fit(SimpleNamespace(shot="17", who="Pony")))

    def test_full_measurements_and_final_exposure(self):
        def read(name):
            return json.loads(
                Path(__file__).with_name("kanpai-sweep-" + name + ".json").read_bytes()
            )

        rig = read("rig")
        doc = read("stationery")
        takes = {k: dict(settings=[dict(stationery=grip.profile(k))]) for k in grip.HOLD}
        self.assertTrue(audit.require(takes, doc, rig))
        for k, nb in [("17", 39), ("07", 68)]:
            self.assertEqual(audit.validate(k, doc[k])[0], nb)
            self.assertEqual(rig[k]["actors"]["Lead"]["stationery"], read("pinch")[k]["stationery"])
            for tick, col, bad in [
                (2, 0, 0),
                (10, 1, {"Nail Finger.1.3.R": 1}),
                (19, 2, [0.3, 6.1]),
                (5, 3, [0.9, 0.4, 0.2]),
            ]:
                pair = copy.deepcopy(doc[k])
                pair["current"]["rows"][tick - 1][col] = bad
                with self.assertRaises(ValueError):
                    audit.validate(k, pair)
            take = copy.deepcopy(takes)
            take[k]["settings"].append({})
            with self.assertRaises(ValueError):
                audit.require(take, doc, rig)
        pair = copy.deepcopy(doc["07"])
        pair["current"]["rows"][50][1] = {"joint": 6}
        with self.assertRaises(ValueError):
            audit.validate("07", pair)
        pair = copy.deepcopy(doc["07"])
        pair["current"]["rows"][55][3] = [0.9, 0.3, 0.2]
        with self.assertRaises(ValueError):
            audit.validate("07", pair)

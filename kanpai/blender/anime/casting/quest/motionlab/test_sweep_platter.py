"""The birthday take must keep the wardrobe on the service and reverse cameras."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json, unittest
import numpy as np
import sweep_platter as plate
import sweep_platter_check as gauge
from score import LENGTH


class Cake(unittest.TestCase):
    def test_camera_masking_is_separate_from_mesh_contacts(self):
        from copy import deepcopy
        import sweep_cake_depth as occlusion
        from sweep_compare import digest

        file = Path(__file__).with_name("kanpai-sweep-depth.json")
        proof = json.loads(file.read_bytes())
        self.assertEqual(proof["sheet_sha256"], digest(file.with_suffix(".jpg")))
        self.assertEqual(proof["critical"], occlusion.TICK)
        stats = occlusion.check(proof)
        self.assertEqual(stats[".R"]["hits"], 280)
        self.assertEqual(stats[".L"]["hits"], 298)
        self.assertEqual(stats[".R"]["tick"], 54)
        self.assertAlmostEqual(stats[".R"]["mm"], 15.26, places=2)
        bad = deepcopy(proof)
        bad["frames"].pop(2)
        with self.assertRaises(ValueError):
            occlusion.check(bad)
        for key, val in (
            ("separation_mm", float("nan")),
            ("separation_mm", -0.001),
            ("rays", [None] * 4),
            ("rays", [[1, 2]] * 5),
            ("rays", [[14, 489]] * 5),
        ):
            with self.subTest(key=key, value=val):
                bad = deepcopy(proof)
                bad["frames"][53][".L"][key] = val
                with self.assertRaises(ValueError):
                    occlusion.check(bad)
        bad = deepcopy(proof)
        bad["frames"][53][".R"]["rays"][4] = [1, 105.0]
        with self.assertRaises(ValueError):
            occlusion.check(bad)

    def test_both_cameras_required(self):
        self.assertEqual(plate.COUNT, LENGTH["10"])
        ticks = list(range(1, 219))
        rows = [dict(index=i, config=dict(platter=plate.profile())) for i in ticks]
        self.assertEqual(plate.ticks(rows), ticks)
        for bad in (rows[:61], rows[61:], rows[:40] + rows[41:], rows + rows[-1:]):
            with self.assertRaises(ValueError):
                plate.ticks(bad)
        for index in (0, 60, 61, 217):
            rows[index]["config"] = {}
            with self.assertRaises(ValueError):
                plate.ticks(rows)
            rows[index]["config"] = dict(platter=plate.profile())

    def test_wrist_release_precedes_each_impact(self):
        for who, stop in (("Junior", 32), ("Senior", 47)):
            ticks = np.arange(1, 219)
            degrees, amount = plate.turns(who, ticks)
            self.assertTrue(np.all(degrees[:18] > 50.0))
            self.assertGreater(degrees[stop - 2], 0)
            self.assertTrue(np.all(degrees[stop - 1 :] == 0))
            self.assertTrue(np.all((amount >= 0) & (amount <= 1)))
            self.assertLess(np.abs(np.diff(degrees)).max(), 10.0)
            self.assertTrue(np.all(np.diff(amount) <= 0))

    def test_setup_keeps_the_platter_in_focus(self):
        dof = SimpleNamespace(use_dof=True, aperture_fstop=4.171, focus_distance=1.44)
        cam = SimpleNamespace(data=SimpleNamespace(dof=dof, lens=62.84))
        plate.lens(cam, 21)
        self.assertEqual(
            (dof.aperture_fstop, dof.focus_distance, cam.data.lens), (6.6, 1.44, 62.84)
        )
        with self.assertRaises(ValueError):
            plate.lens(cam, 21)
        dof.aperture_fstop = 5.619
        for i in [62, 218]:
            plate.lens(cam, i)
            self.assertEqual(dof.aperture_fstop, 5.619)
        with self.assertRaises(ValueError):
            plate.lens(cam, 61)
        with self.assertRaises(ValueError):
            plate.lens(cam, 219)

    def test_elbow_falloff(self):
        for (who, tag), (normal, *_) in plate.FOLDS.items():
            p = 0.046 * np.array(normal)
            sample = np.array([p, -p, p + [0, 0, 0.106], p - [0, 0, 0.154], [0, 0, 0]])
            mask = plate.fold_mask(sample, who, tag)
            np.testing.assert_allclose(mask[:4], [1, 0, 0, 0])
            self.assertGreater(mask[-1], 0.0)
            self.assertLess(mask[-1], 0.5)

    def test_six_cuffs_and_watch(self):
        crew = {
            who: SimpleNamespace(
                fitted_cuffs=set(plate.HANDS),
                sleeve_deltas=dict.fromkeys(plate.HANDS),
                platter_folds=plate.folds_for(who),
                take=SimpleNamespace(
                    platter_palm=plate.TAGS.get(who), platter_arc=True, platter_wave=True
                ),
            )
            for who in plate.PEOPLE
        }
        with patch("sweep_watchseat.confirm") as watch:
            self.assertEqual(plate.confirm(crew), plate.profile())
            watch.assert_called_once_with(crew["Senior"])
            for who, actor in crew.items():
                for tag in plate.HANDS:
                    actor.fitted_cuffs.remove(tag)
                    with self.assertRaises(ValueError):
                        plate.confirm(crew)
                    actor.fitted_cuffs.add(tag)
            crew["Junior"].platter_folds = {}
            with self.assertRaises(ValueError):
                plate.confirm(crew)


class Study(unittest.TestCase):
    def setUp(self):
        def read(key):
            return json.loads(
                Path(__file__).with_name("kanpai-sweep-" + key + ".json").read_bytes()
            )

        self.data = read("platter")
        self.control = read("applause")
        self.take = dict(platter_ticks=gauge.TICKS, settings=[dict(platter=plate.profile())])

    def assert_rejected(self):
        with self.assertRaises(ValueError):
            gauge.require(self.take, self.data, self.control)

    def test_signed_take(self):
        notes = gauge.require(self.take, self.data, self.control)
        self.assertIn("後輩左手", notes)
        self.assertIn("前輩右手", notes)
        self.take["settings"].append({})
        self.assert_rejected()

    def test_inspect_both_sides_of_cut(self):
        self.take["platter_ticks"] = gauge.TICKS[:61]
        self.assert_rejected()

    def test_clap_height(self):
        self.data["cast"]["Junior"]["arms"]["nearest_mm"]["45"] += 0.001
        self.assert_rejected()

    def test_pointed_fingers(self):
        r = self.data["cast"]["Senior"]["insert"]
        r["new_px"][10] = r["start_px"][10]
        self.assert_rejected()

    def test_unseen_contact(self):
        self.data["cast"]["Junior"]["cuffs"][".L"]["crossings"].append(
            [7, "Barrel cuff", "lining", 9]
        )
        self.assert_rejected()

    def test_missing_watch_part(self):
        self.data["cast"]["Senior"]["cuffs"][".L"]["watch_tests"] -= 1
        self.assert_rejected()

    def test_reverse_keeps_both_cuffs(self):
        self.data["cast"]["Lead"]["cuffs"][".R"]["layer_tests"] -= 15
        self.assert_rejected()

    def test_low_elbow(self):
        e = self.data["cast"]["Senior"]["arc"]["elbow_41_mm"]
        e[1] = e[0]
        self.assert_rejected()

    def test_contact_on_final_frame(self):
        self.data["neighbours"]["hits"].append([218, "Lead.R", "Junior.L", "Arm", "Set sleeve", 1])
        self.assert_rejected()

    def test_missing_arc(self):
        self.data["cast"]["Senior"]["folds"].pop(".R")
        self.assert_rejected()

    def test_six_wrist_measurements(self):
        self.data["cast"]["Senior"]["insert"]["edge_mm"][1][1] = 100
        self.assert_rejected()

    def test_reply(self):
        self.data["cast"]["Lead"]["reply"]["wrist_mm"] = 0.2
        self.assert_rejected()

    def test_assembly(self):
        parts = [
            dict(part=k, profile=plate.profile(), result=v)
            for k, v in dict(self.data["cast"], neighbours=self.data["neighbours"]).items()
        ]
        self.assertEqual(gauge.assemble(parts), self.data)
        with self.assertRaises(ValueError):
            gauge.assemble(parts[:3])
        parts[0]["profile"]["through"] = 61
        with self.assertRaises(ValueError):
            gauge.assemble(parts)

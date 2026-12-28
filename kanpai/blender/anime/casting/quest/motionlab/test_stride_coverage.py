"""Reject incomplete or stale checks without opening Blender or a film."""

from copy import deepcopy
from itertools import combinations
import unittest

from check_stride_cut import OFFSET, PLAYERS, WEARERS, wardrobe, exposed


class Coverage(unittest.TestCase):
    def setUp(self):
        self.poses = {actor: actor + "-motion" for actor in PLAYERS}
        self.parts = {actor: ["Coat", "Shoes"] for actor in PLAYERS}
        tests = {}
        for name in WEARERS:
            changed = name == "Lead"
            tests[name] = dict(
                shot="30a",
                actor=name,
                pose=self.poses[name],
                frames=72,
                samples=216,
                checks_each=432,
                offsets=list(OFFSET),
                hits=dict(before=[[50, 0, "R", 12]] if changed else [], after=[]),
                intersects=dict(before=[50] if changed else [], after=[]),
            )
        self.dress = dict(
            checks=tests,
            actors=["Lead"],
            unchanged_pumps="Bob",
            neighbours=dict(
                shot="30a",
                meshes=self.parts,
                poses=self.poses,
                frame_numbers=list(range(1, 73)),
                offsets=list(OFFSET),
                samples=216,
                actor_pairs=10,
                checks=216 * 10 * 4,
                narrow_phase={f"{x}/{y}": 1 for x, y in combinations(PLAYERS, 2)},
                hits=[],
            ),
        )

    def test_keep_clear_ankles_and_pumps(self):
        wardrobe(self.dress, self.poses)
        # A candidate shape which would introduce collisions stays unused.
        p = self.dress["checks"]["Pony"]
        p["hits"]["after"] = [[32, 0, "L", 3]]
        p["intersects"]["after"] = [32]
        wardrobe(self.dress, self.poses)
        for chosen in ([], ["Lead", "Pony"], ["Lead", "Bob"]):
            with self.assertRaises(ValueError):
                wardrobe({**self.dress, "actors": chosen}, self.poses)

    def test_reject_wrong_cuff_timing_and_actors(self):
        for key, value in (
            ("actor", "Pony"),
            ("pose", "old"),
            ("samples", 72),
            ("offsets", [0]),
            ("hits", {"before": [[50, 0, "R", 1]] * 2, "after": []}),
            ("hits", {"before": [[50, 0.25, "R", 1]], "after": []}),
            ("intersects", {"before": [4], "after": []}),
        ):
            data = deepcopy(self.dress)
            data["checks"]["Lead"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                wardrobe(data, self.poses)
        d = self.dress["checks"]["Lead"]
        d["hits"]["after"] = [[32, 0, "L", 3]]
        d["intersects"]["after"] = [32]
        with self.assertRaisesRegex(ValueError, "ankle"):
            wardrobe(self.dress, self.poses)

    def test_farewell_uses_winter_coat_but_departure_motion(self):
        import json
        from pathlib import Path
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from stride_departure import read_costumes

        with TemporaryDirectory() as root:
            path = Path(root)
            (path / "cloth").mkdir()
            cast = {}
            for who in PLAYERS:
                wardrobe = "30b" if who == "Lead" else "30a"
                cast[who] = SimpleNamespace(
                    who=who, shot=wardrobe, take=SimpleNamespace(shot="30a")
                )
                (path / "cloth" / f"{wardrobe}-{who}.json").write_text(
                    json.dumps(dict(frames=72, layers=2, max_seam_mm=0, cut=wardrobe))
                )
            # A stale non-winter file must never quietly stand in for the coat.
            (path / "cloth/30a-Lead.json").write_text("{}")
            reports = read_costumes(path, cast)
            self.assertEqual(reports["Lead"]["cut"], "30b")
            self.assertEqual(reports["Senior"]["cut"], "30a")
            cast["Lead"].shot = "30a"
            with self.assertRaisesRegex(ValueError, "wardrobe"):
                read_costumes(path, cast)
            cast["Lead"].shot = "30b"
            cast["Lead"].take.shot = "30b"
            with self.assertRaisesRegex(ValueError, "performance"):
                read_costumes(path, cast)
            cast["Lead"].take.shot = "30a"
            (path / "cloth/30b-Lead.json").write_text(
                json.dumps(dict(frames=71, layers=2, max_seam_mm=0))
            )
            with self.assertRaisesRegex(ValueError, "Missing cloth"):
                read_costumes(path, cast)

    def test_missing_pair_or_garment(self):
        for key, value in (
            ("hits", [{"frame": 3}]),
            ("samples", 72),
            ("actor_pairs", 9),
            ("meshes", {**self.parts, "Senior": []}),
            ("meshes", {**self.parts, "Bob": ["A", "A"]}),
            ("narrow_phase", {}),
            ("checks", 3),
        ):
            data = deepcopy(self.dress)
            data["neighbours"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                wardrobe(data, self.poses)

    def test_exposure_coverage_and_height(self):
        for shot, n, poses in [("23", 116, {"Lead": "lead"}), ("30a", 72, self.poses)]:
            pairs = dict(same_actor=dict(checks=3 * n * len(poses), unseparated=0, minimum_mm=35))
            if len(poses) > 1:
                pairs["different_actors"] = dict(checks=8640, unseparated=0, minimum_mm=42)
            actors = {
                k: dict(
                    pose=v,
                    samples=3 * n,
                    penetration_samples=0,
                    flight_samples=0,
                    min_clearance_mm=0.4,
                    max_lower_sole_mm=1.9,
                )
                for k, v in poses.items()
            }
            record = dict(
                actors=actors,
                projected_sole_and_heel_separation=pairs,
                shot=shot,
                shutter_deg=126,
                offsets=list(OFFSET),
            )
            exposed(record, shot, poses, n)
            for key, val in (
                ("pose", "old"),
                ("samples", 3 * n - 1),
                ("min_clearance_mm", -0.01),
                ("max_lower_sole_mm", 3.1),
            ):
                bad = deepcopy(record)
                bad["actors"]["Lead"][key] = val
                with self.subTest(key=key), self.assertRaises(ValueError):
                    exposed(bad, shot, poses, n)
            pairs["same_actor"]["checks"] -= 1
            with self.assertRaises(ValueError):
                exposed(record, shot, poses, n)


if __name__ == "__main__":
    unittest.main()

"""Check both hands, the turn on the stool and the measured tabletop."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np

import sweep_greeting as greeting
import sweep_greeters as inspection
import sweep_place as place
from bones import side
from score import LENGTH


class Setting(unittest.TestCase):
    def test_all_spans_must_see_the_same_cork_and_boards(self):
        for k in place.GLASSES:
            cfg = {"setting": place.profile(k)}
            place.require_settings(k, [cfg, cfg])
            for field in ("top_mm", "underside_mm", "coasters", "stand", "glass_mm", "boards"):
                bad = copy.deepcopy(cfg)
                bad["setting"][field] += 1
                with self.assertRaises(ValueError):
                    place.require_settings(k, [cfg, bad])
        place.require_settings("27", [])
        with self.assertRaises(ValueError):
            place.require_settings("26", [])

    def test_cork_check_tracks_the_departing_server_and_the_bar(self):
        def tick(k, i, who):
            return dict(index=i, clearances={n: dict(cork=True) for n in who})

        party = ["Lead", "Junior", "Senior"]
        serve = tick("10", 61, party + ["Host"])
        place.require_frame("10", serve)
        with self.assertRaises(ValueError):
            place.require_frame("10", tick("10", 61, party))
        place.require_frame("10", tick("10", 62, party))
        welcome = tick("03", 20, ["Junior", "Senior", "Pony", "Bob"])
        welcome["clearances"]["Host"] = dict(mm=3)
        place.require_frame("03", welcome)
        welcome["clearances"]["Junior"]["touch"] = [["Arm.R | cork", None, 4, 0, 5]]
        with self.assertRaises(ValueError):
            place.require_frame("03", welcome)

    def test_measure_each_circular_contact_face_in_world_space(self):
        a = np.arange(84) * np.pi * 2 / 84
        x, y, h = 0.041, -0.232, 0.728
        face = np.column_stack([x + 0.068 * np.cos(a), y + 0.068 * np.sin(a), a * 0])
        pts = np.concatenate([face + [0, 0, z] for z in (0.720, h)])
        place.check_disc(pts, x, y, 0.069, h, "reserved")
        for delta in ([0, 0, 0.001], [0.0001, 0, 0]):
            with self.assertRaises(ValueError):
                place.check_disc(pts + delta, x, y, 0.069, h, "gap")
        with self.assertRaises(ValueError):
            place.check_disc(pts[:84], x, y, 0.069, h, "no top")

    def test_top_is_the_guard_not_the_underlying_board(self):
        top = place.PUB_TABLE.top
        place.check(top + 1e-7, 0.720, "mesh")
        with self.assertRaises(ValueError):
            place.check(top + 0.001, 0.720, "veneer")


class Greeting(unittest.TestCase):
    def test_release_the_free_hand_only(self):
        for who, sign in greeting.CAST.items():
            n = LENGTH["03"]
            w = np.zeros((n, 3))
            arm = SimpleNamespace(
                shot="03",
                who=who,
                F=n,
                props={},
                seated=True,
                at=lambda _: w,
                R={"Forearm" + side(-sign): w.copy()},
            )
            calls = []

            def solve(s, dest, **opts):
                calls.append((s, dest, opts))

            arm.solve_arm = solve
            greeting.act(arm)
            ((s, dest, opts),) = calls
            self.assertEqual(s, sign)
            self.assertEqual(arm.greeting, (greeting.REVISION, side(sign)))
            self.assertTrue(opts["open_hand"])
            self.assertEqual(dest.shape, (n, 3))
            self.assertLess(np.linalg.norm(np.diff(dest, axis=0), axis=1).max(), 0.006)
            if who == "Pony":
                self.assertLess(opts["roll"][-1], 0)
                self.assertGreater(opts["roll"][0], 0)
            if who == "Junior":
                self.assertLess(dest[73, 1], -0.045)
            with self.assertRaises(ValueError):
                greeting.act(arm)
        greeting.act(SimpleNamespace(shot="03", who="Host"))
        greeting.act(SimpleNamespace(shot="26", who="Junior"))

    def test_wave_cannot_be_replaced_by_a_second_reach(self):
        n = LENGTH["03"]
        wave = np.zeros((n, 3))
        t = SimpleNamespace(
            who="Bob",
            F=n,
            shot="03",
            props={},
            seated=True,
            at=lambda _: np.zeros_like(wave),
            R={"Wrist.R": wave},
        )

        def move(*args, **kwargs):
            wave[18, 0] = 0.000001

        t.solve_arm = move
        with self.assertRaisesRegex(ValueError, "wave changed"):
            greeting.act(t)

    def test_resumption_needs_the_same_seats_and_drinks(self):
        setting = dict(greeting=greeting.profile())
        greeting.require_settings("03", [setting])
        other = copy.deepcopy(setting)
        other["greeting"]["mugs"][1][2] = 0.54
        with self.assertRaises(ValueError):
            greeting.require_settings("03", [setting, other])

    def test_contact_checks_include_both_arms_and_the_turn(self):
        proof = json.loads(Path(__file__).with_name("kanpai-sweep-greeters.json").read_bytes())
        shots = {"03": dict(settings=[dict(greeting=greeting.profile())])}
        self.assertEqual(proof["totals"]["before"], [*range(1, 21), 102])
        inspection.require(shots, proof)
        for edit in (
            lambda g: g["Pony"]["ticks"].pop(),
            lambda g: g["Pony"]["layers"][".R"][4].__setitem__(1, 3),
            lambda g: g["Bob"]["fingers"].__setitem__("wrist_mm", 0.1),
            lambda g: g["Junior"]["facing"][59].__setitem__(3, 1),
            lambda g: g["Pony"]["distances"][60].__setitem__(1, 15),
            lambda g: g["Bob"]["distances"][1].__setitem__(3, None),
            lambda g: g["Junior"].__setitem__("events", [[19, "Arm.R", "glass", 1]]),
            lambda g: g["Senior"].__setitem__("glass_pairs", 0),
        ):
            bad = copy.deepcopy(proof)
            edit(bad["cast"])
            with self.assertRaises(ValueError):
                inspection.require(shots, bad)

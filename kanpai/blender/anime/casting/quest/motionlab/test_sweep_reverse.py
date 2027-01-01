"""Primary rays can clip a foreground finger while leaving the arm out of frame."""

import unittest
from types import SimpleNamespace
from score import LENGTH
from sweep_reverse import FRONT, BACK, TICKS, REVISION, Reverse, ticks


class Piece:
    def __init__(self):
        self.type = "MESH"
        self.visible_camera = True
        self.visible_glossy = True
        self.visible_shadow = True


def guest():
    arm = {"Arm" + tag: Piece() for tag in (".L", ".R")}
    fingers = {f"Nail {i}": Piece() for i in range(10)}
    body = Piece()
    body.visible_camera = False
    surfaces = {**arm, **fingers, "body": body}
    return SimpleNamespace(
        rig=SimpleNamespace(children_recursive=list(surfaces.values())), surfaces=surfaces
    )


class Lens(unittest.TestCase):
    def test_independent_pickups_both_cuts_and_restoration(self):
        actors = {k: guest() for k in FRONT + BACK}
        camera = Reverse(actors)
        for i in (79, 104, 116, 256, 40, 41, 42, 108, 109, 41, 1):
            self.assertEqual(camera.show(i), REVISION if i in TICKS else None)
            for who, actor in actors.items():
                for name, ob in actor.surfaces.items():
                    self.assertEqual(
                        ob.visible_camera, name != "body" and (who in BACK or i not in TICKS)
                    )
                    self.assertTrue(ob.visible_glossy and ob.visible_shadow)

    def test_reject_old_reverse_or_invisible_guest_in_the_wide(self):
        rows = [
            dict(index=i, reverse=REVISION if i in TICKS else None)
            for i in range(1, 1 + LENGTH["27"])
        ]
        self.assertEqual(ticks("27", rows), list(TICKS))
        for i in (40, 41, 42, 108, 109):
            trial = rows.copy()
            trial[i - 1] = dict(index=i, reverse=None if i in TICKS else REVISION)
            with self.assertRaises(ValueError):
                ticks("27", trial)
        for trial in (rows[:107], rows[46:], rows[:60] + rows[59:]):
            with self.assertRaises(ValueError):
                ticks("27", trial)
        self.assertEqual(ticks("26", [dict(index=41)]), [])

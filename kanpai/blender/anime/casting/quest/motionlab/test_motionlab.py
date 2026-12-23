"""Offline tests. KANPAI_TAKE enables the tests that need local work files."""

import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from motion_guide import B, CAST, Mapping, source
from apply_take import load, save, source_digest
from balance import second, transpose_second
from rgb_check import camera, neutral_ids, positions, recover, sampling
from rgb_motion import framing
from tailoring import cap_delta, round_rings
from cut_motion import SPP, lyrics_for_edit, music
from score import LENGTH, BOUNDS
from soma_bridge import SOMA_NAMES, decode, encode, fk, pin, skeleton
from joints import T


class Contract(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(872)
        self.rest = rng.normal(size=(30, 3))
        self.rot = Rotation.random(240, random_state=rng).as_matrix().reshape(8, 30, 3, 3)
        self.root = rng.normal(size=(8, 3))
        self.pos = fk(self.rest, self.root, self.rot)

    def test_onnx_features_round_trip(self):
        for tokens in (6, 11, 16):
            feed, origin, yaw = encode(self.pos, self.rot, tokens)
            self.assertEqual(feed["local_poses"].shape, (1, 8, 267))
            mask = feed["allowed_pred_num_tokens"]
            self.assertEqual(mask.dtype, np.int32)
            self.assertEqual(mask.sum(), 1)
            self.assertEqual(mask.argmax(), tokens - 6)
            np.testing.assert_array_equal(
                feed["has_local_root_values"][0], [1, 1, 1, 0, 1, 1, 1, 0]
            )
            features = np.zeros((8, 366))
            features[:, :5] = feed["global_root_values"][0]
            features[:, 5:272] = feed["local_poses"][0]
            features[:, -4:] = [-0.2, 0.0, 0.5, 1.01]
            p, r, contacts = decode(features, origin, yaw)
            np.testing.assert_allclose(p, self.root, atol=5e-7)
            np.testing.assert_allclose(r, self.rot, atol=5e-7)
            np.testing.assert_array_equal(contacts[0], [0.0, 0.0, 0.5, 1.0])

    def test_refuse_invalid_inputs(self):
        for tokens in (5, 17):
            with self.assertRaises(ValueError):
                encode(self.pos, self.rot, tokens)
        for invalid in (np.zeros((9, 365)), np.zeros((9, 366)), np.full((9, 366), np.nan)):
            with self.assertRaises(ValueError):
                decode(invalid, np.zeros(3), np.eye(3))

    def test_end_constraints(self):
        root = np.repeat(self.root[[3]], 18, axis=0)
        rotation = np.repeat(self.rot[[3]], 18, axis=0)
        pin(root, rotation, self.root[[2, 4]], self.rot[[2, 4]])
        np.testing.assert_allclose(root[[0, -1]], self.root[[2, 4]], atol=1e-10)
        np.testing.assert_allclose(rotation[[0, -1]], self.rot[[2, 4]], atol=1e-9)
        np.testing.assert_allclose(rotation[9], self.rot[3], atol=1e-9)

    def test_smoothness_gradient(self):
        x, y = self.root, self.root[2:]
        self.assertAlmostEqual(np.vdot(second(x), y), np.vdot(x, transpose_second(y)))

    def test_clocks_and_crops(self):
        for n, count, fixed in [(116, 139, False), (50, 60, True)]:
            _, boxes, k = framing(count, fixed)
            index = sampling(n, count)
            self.assertEqual(len(index), n)
            self.assertEqual(k[0, 2], 512 if fixed else 320)
            original_frame = np.floor((np.arange(count) + 0.5) * 25 / 30).astype(int)
            np.testing.assert_array_equal(boxes[index][original_frame], boxes)
            self.assertEqual(index[:5].tolist(), [0, 1, 2, 4, 5])
        with self.assertRaises(ValueError):
            framing(139, True)

    def test_sewn_cuff_and_shoulder(self):
        frames = 5
        rows = np.rint(np.linspace(0, 80, 26)) / 80
        cols = (np.rint(np.linspace(0, 68, 27)) % 68) / 68
        theta = 2 * np.pi * cols[None, :]
        radius = 0.05 + 0.024 * np.exp(-0.5 * ((rows[:, None] - 0.15) / 0.048) ** 2)
        template = np.stack(
            (
                radius * np.cos(theta),
                radius * np.sin(theta),
                -0.5 * rows[:, None] + np.zeros_like(theta),
            ),
            axis=-1,
        )
        origin = np.zeros((frames, 3))
        elbow = np.tile([0.0, 0.0, -0.25], (frames, 1))
        posed = np.broadcast_to(template, (frames, *template.shape))
        correction = cap_delta(posed, origin, elbow, rows, cols)
        np.testing.assert_allclose(correction[:, [0, -1]], 0.0, atol=1.0e-12)
        np.testing.assert_allclose(correction[:, :, 0], correction[:, :, -1], atol=1.0e-12)
        before = np.linalg.norm(posed[0, 4, 19, :2])
        after = np.linalg.norm((posed + correction)[0, 4, 19, :2])
        self.assertLess(after, before - 0.003)
        # A rotated or translated actor needs the same fitting in local space.
        mat = Rotation.from_euler("zy", [0.47, 1.3]).as_matrix()
        delta = cap_delta(posed @ mat + 0.9, origin + 0.9, elbow @ mat + 0.9, rows, cols)
        np.testing.assert_allclose(correction @ mat, delta, atol=2.0e-10)
        with self.assertRaises(ValueError):
            round_rings(posed[:, :, :-1], cols[:-1], 1.0)

    def test_lyrics_and_sound_at_edit(self):
        from burn_lyrics import typeset

        def stamp(frame):
            c = frame * 4
            return f"00:{c//6000:02}:{c//100%60:02},{(c%100)*10:03}"

        start, end = BOUNDS["23"]
        start27, _ = BOUNDS["27"]
        _, end30 = BOUNDS["30a"]
        sources = [
            (start - 1, start + 10),
            (end - 5, end + 8),
            (end + 10, end + 25),
            (start27 - 9, start27 + 3),
            (end30 - 7, end30 + 12),
        ]
        rows = [(stamp(a) + " --> " + stamp(b), "乾杯", "乾杯") for a, b in sources]
        _, windows = typeset(lyrics_for_edit(SPP, rows))
        total = sum(LENGTH[s] for s in SPP)
        self.assertEqual(windows, [(0, 10), (111, 116), (116, 119), (total - 7, total)])
        self.assertEqual(total, 478)
        self.assertIn("asplit=3", music(SPP))
        self.assertIn("concat=n=3", music(SPP))


@unittest.skipUnless(os.environ.get("KANPAI_TAKE"), "requires a populated work directory")
class Actor(unittest.TestCase):
    def setUp(self):
        self.work = Path(os.environ["KANPAI_TAKE"])
        self.t = source(self.work, "23", "Lead")

    def test_native77_camera_to_actor(self):
        # Construct exact camera-space rotations from the known 3D take.
        # This checks the coordinate convention independently of the estimator.
        t = self.t
        mapping = Mapping(t, skeleton(self.work / "joints.npy"))
        ids, parents = neutral_ids(self.work)
        _, r = mapping.guide()
        for fixed in (False, True):
            cv = camera(t, fixed)[0]
            world = cv @ t.world[0, :3, :3] @ B.T @ r
            native = np.zeros((t.F, 77, 3, 3))
            for j, name in enumerate(ids):
                if name in SOMA_NAMES:
                    native[:, j] = world[:, SOMA_NAMES.index(name)]
                else:
                    native[:, j] = native[:, parents[j]]
            local = native.copy()
            local[:, 1:] = T(native[:, parents[1:]]) @ native[:, 1:]
            axis = Rotation.from_matrix(local.reshape(-1, 3, 3)).as_rotvec().reshape(t.F, 77, 3)
            motion = dict(global_orient=axis[:, 0], body_pose=axis[:, 1:])
            reconstructed, _ = recover(self.work, t, fixed, motion, np.arange(t.F))
            # The 77-joint track has no separate forearm twist bone. Sharing
            # the elbow rotation across this nearly collinear split changes
            # only the wrist, by at most five micrometres in this take.
            delta = np.linalg.norm(reconstructed - positions(t), axis=-1)
            self.assertLess(delta[:, 4:6].max(), 5e-6)
            self.assertLess(np.delete(delta, (4, 5), axis=1).max(), 1e-10)

    def test_cached_motion_guard(self):
        t = self.t
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            save(t, folder, source_digest(t))
            before = positions(t)
            np.testing.assert_allclose(positions(load(t, folder)), before, atol=1e-7)
            t.world[0, 0, 3] += 0.001
            with self.assertRaisesRegex(ValueError, "Stale performance"):
                load(t, folder)

    def test_all_bakes(self):
        for shot, roles in CAST.items():
            for who in roles:
                for base in (self.work, self.work / "control"):
                    t = load(source(self.work, shot, who), base)
                    self.assertEqual(t.F, 116 if shot == "23" else 72)
                    self.assertTrue(np.isfinite(positions(t)).all())
                    for key, parent in t.parents.items():
                        if parent:
                            np.testing.assert_allclose(t.joint(key), t.at(key), atol=1e-6)


if __name__ == "__main__":
    unittest.main()

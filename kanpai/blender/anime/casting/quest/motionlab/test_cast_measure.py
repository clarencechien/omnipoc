"""Validate the six charts and both supported GLB joint naming conventions."""

from pathlib import Path
import tempfile
import unittest

import numpy as np

from cast_measure import ALIASES, CHART, PEOPLE, reference, sheet, skeleton, spans, transform
from bones import bones


def example(name, scale=1.0):
    xyz, _ = reference(name)
    nodes = [
        dict(
            name="root",
            translation=[-1.0, 3.0, 1.0],
            rotation=[0.5, 0.5, 0.5, 0.5],
            scale=[scale] * 3,
            children=[],
        )
    ]
    for code, p in xyz.items():
        part, side = code.split(".")
        nodes[0]["children"].append(len(nodes))
        nodes.append(dict(name=ALIASES[part] + "_" + side.lower(), translation=p.tolist()))
    return dict(nodes=nodes, skins=[dict(joints=nodes[0]["children"][:])])


class Measure(unittest.TestCase):
    def test_chart_matches_bones(self):
        self.assertEqual(set(PEOPLE), set(CHART))
        for name, c in CHART.items():
            ref, _ = reference(name)
            armature = {}
            bones(
                name,
                lambda key, a, b, parent=None: armature.update(
                    {key: (a - c.ground) * [1, -1, -1] * c.unit}
                ),
            )
            for k, v in ref.items():
                np.testing.assert_allclose(v, armature[k], atol=1e-8)

    def test_rotated_and_scaled_root(self):
        for name in PEOPLE:
            target = spans(reference(name)[0])
            got = spans(skeleton(example(name, 1.125)))
            self.assertEqual(len(got), 10)
            for k, r in target.items():
                self.assertAlmostEqual(got[k], r * 1.125)
        m = np.eye(4)
        m[:3, 3] = [1, 2, 3]
        np.testing.assert_allclose(transform(dict(matrix=m.T.ravel().tolist())), m)

    def test_missing_ambiguous_or_cyclic(self):
        src = example("Pony")
        with self.assertRaises(ValueError):
            skeleton({**src, "skins": []})
        src["nodes"][1]["children"] = [0]
        with self.assertRaises(ValueError):
            skeleton(src)
        src = example("Lead")
        src["nodes"].append(dict(name="upperarm_l"))
        src["skins"][0]["joints"].append(len(src["nodes"]) - 1)
        with self.assertRaises(ValueError):
            skeleton(src)

    def test_committed_chart(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "export.csv"
            sheet(p)
            self.assertEqual(
                p.read_bytes(), Path(__file__).with_name("kanpai-cast-measures.csv").read_bytes()
            )


if __name__ == "__main__":
    unittest.main()

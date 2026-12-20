"""Small offline checks without Blender. Run with KANPAI_CLOTH set by make.sh."""

from types import SimpleNamespace
from pathlib import Path
import numpy as np
import fabric, tracking
from recording import extract


def run():
    scene = SimpleNamespace(frame_end=48, name="28d", render=SimpleNamespace(fps=25, fps_base=1))
    theta = np.arange(28)[None, None] * np.pi / 14
    y = np.linspace(0, 0.6, 10)[None, :, None] + np.zeros_like(theta)
    t = np.linspace(0, 1, scene.frame_end)[:, None, None]
    n = np.stack([np.cos(theta) + 0 * y + 0 * t, np.sin(theta) + 0 * y + 0 * t, 0 * y + 0 * t], axis=-1)
    block = 0.17 * n
    block[..., 2] = y
    block[..., 1] += 0.012 * np.sin(4 * np.pi * t)

    def bake():
        # Start the lining outside the jacket to exercise collision projections.
        lining = block + 0.008 * n
        jacket = block + 0.003 * n
        stats = {}
        fabric.drape(scene, "Lead", "body", block.copy(), n, lining, jacket, stats)
        assert np.min(((lining - block) * n).sum(-1)) > 0.001799
        assert np.min(((jacket - lining) * n).sum(-1)) > 0.002599
        row = stats["fabric"]["body"]
        assert row["panels"] == 8 and row["stitched_pairs"] == 80
        assert row["contact_projections"] > 0 and row["rms_mm"] > 0
        assert np.std((jacket - block)[:, 1, :, 1], axis=0).mean() > 1e-6
        return jacket

    assert np.array_equal(bake(), bake())
    for hand in [".L", ".R"]:
        for grip, typing in [(True, False), (False, True), (False, False)]:
            q = tracking.channels(scene, "Bob", hand, grip, typing)
            assert q.shape == (48, 5, 3, 2) and np.ptp(q[..., 0], axis=0).min() > 0.0001
            base = np.zeros((48, 4, 3))
            base[:, :, 1] = [0, 29, 47, 61]
            for i in range(5):
                curve = tracking.curves(base, q, i, 1, grip, typing)
                if not grip:
                    assert (
                        np.max(np.abs(np.linalg.norm(np.diff(curve, axis=1), axis=-1) - [29, 18, 14]))
                        < 1e-6
                    )
    print("Reproducible two-layer drape, separation and bilateral joint tracks verified")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        assert np.array_equal(extract(Path(sys.argv[1]).read_bytes()).astype("f"), tracking.CLIP)
    run()

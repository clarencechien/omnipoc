"""Bring the pads of the free hand to the actual height of the lacquered table."""

from pathlib import Path
import sys
import numpy as np

TARGET = Path(__file__).with_name("data") / "table.npz"
TABLE = 0.725


def fit(work):
    import bpy
    from inspect_hands import Triangles, Take, Actor, clear, bake
    from deform import world
    from joints import bell

    data = {}
    for who in ("Bob", "Pony", "Senior", "Junior", "Lead"):
        scene = clear()
        scene.name = "11"
        t = Take(work / "motion", "11", who, fit_keys=False)
        a = Actor(who, shot="11").setup(["skin"])
        scene.frame_end = t.F
        bake(a, t, False, False)
        side = next(key for key in t.hands if key not in t.props)
        shape = Triangles()
        arm = a.surfaces["Arm" + side]
        samples = []
        for i in range(t.F):
            scene.frame_set(1 + i)
            v = shape.read(arm, bpy.context.evaluated_depsgraph_get())
            # Evaluate the hand, not the sliced end of the inner sleeve.
            ok = v[:, 1] < t.tips[side][i, 1] - 0.036
            samples.append(v[ok, 2].min())
        tip = np.asarray(samples)
        lift = bell(t.u - 0.438 - t.index * 0.031, 0.154)
        apex = [0.009, 0.016, 0.014, 0.023, 0.012][t.index]
        target = TABLE + 0.00127 + apex * lift
        # Keep wrist acceleration continuous, with unilateral support.
        wrist = t.tips[side][:, 2]
        ref = wrist + target - tip
        L = np.diff(np.eye(t.F), n=2, axis=0)
        H = np.eye(t.F) + 2.33 * (L.T @ L)
        z = prev = ref
        for j in range(64):
            x = np.maximum(z - (H @ z - ref) / 39.0, ref - 0.0004)
            z = x + (x - prev) * j / (j + 3.0)
            prev = x
        move = x - wrist
        data[who] = move.astype("f")
        print(
            "TABLE",
            who,
            side,
            np.round([tip.min(), tip.max(), move.min(), move.max(), x.min(), x.max()], 4),
            flush=True,
        )
    np.savez_compressed(TARGET, **data)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    fit(Path(sys.argv[sys.argv.index("--") + 1]).resolve())

"""Constrain simulated lining to clearance envelopes in each cross-section."""

from pathlib import Path
import sys
import bpy
import numpy as np

D = Path(__file__).resolve().parent


def constrain(outer, inside, width, minimum):
    # Each cross-section uses one shared skin matrix. The displacement
    # between adjacent materials is expressed in the outer panel's basis.
    p = outer.reshape(-1, width, 3)
    q = inside.reshape(p.shape)
    center = p.mean(1, keepdims=True)
    axis = p - center
    radius = np.linalg.norm(axis, axis=2, keepdims=True).clip(0.00001)
    direction = axis / radius
    delta = q - p
    depth = -(delta * direction).sum(2, keepdims=True)
    shear = delta + direction * depth
    # Limit tangential slip as folds tighten. Do not reverse narrow caps.
    shear *= np.minimum(1, 0.002 / np.linalg.norm(shear, axis=2, keepdims=True).clip(1e-8))
    gap = np.minimum(radius * 0.34, np.maximum(depth, minimum))
    result = p + shear - gap * direction
    for a, b in [(0, 1), (-1, -2)]:
        result[a] += 0.22 * (center[b] - center[a])
    return result.reshape(outer.shape)


def fit(s):
    if "lining_clearance" in s:
        return
    for inner in s.objects:
        if "under" not in inner:
            continue
        shell = s.objects[inner["under"]]
        width = 28 if shell.name.startswith("Tailoring") else 18
        p = np.empty((len(shell.data.vertices), 3), "f")
        q = np.empty_like(p)
        for a, b in zip(
            shell.data.shape_keys.key_blocks, inner.data.shape_keys.key_blocks, strict=True
        ):
            a.data.foreach_get("co", p.ravel())
            b.data.foreach_get("co", q.ravel())
            b.data.foreach_set(
                "co",
                constrain(
                    p, q, width, 0.016 if shell.name.startswith("Trouser") else 0.013
                ).ravel(),
            )
        inner.data.update()
    s["lining_clearance"] = True


if __name__ == "__main__":
    root = Path(sys.argv[sys.argv.index("--") + 1])
    bpy.context.preferences.filepaths.save_version = 0
    (root / "shots").mkdir(exist_ok=True, parents=True)
    for cut in sys.argv[sys.argv.index("--") + 2 :] or ["30b", "11", "19", "28d"]:
        bpy.ops.wm.open_mainfile(filepath=str(D / "shots" / f"{cut}.blend"), load_ui=False)
        fit(bpy.context.scene)
        bpy.ops.wm.save_as_mainfile(
            filepath=str((root / "shots" / f"{cut}.blend").resolve()), compress=True
        )
        print("LINED", cut, flush=True)

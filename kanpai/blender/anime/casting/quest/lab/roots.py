"""Retarget a traced cloud to the native hairstyle's moving cross sections."""

from pathlib import Path
import json
import numpy as np

LOCKS = ("Coiffure", "Face framing", "Cheek curls", "Tendril near", "Ponytail")


def bind(folder):
    """Associate traces with a lock using shape, direction and arc length."""
    from scipy.spatial import cKDTree

    with np.load(folder / "body.npz", allow_pickle=False) as src:
        locks = src["hair"].reshape(-1, 10, 6, 3).astype(float)
    info = json.loads((folder / "traced.json").read_bytes())
    source = np.fromfile(folder / "traced.bin", "<f4").reshape(
        info["strandCount"], info["pointsPerStrand"], 3
    )
    if not np.isfinite(source).all():
        raise ValueError("Nonfinite groom")
    # Equal arc length on the traced side. The target lock runs from root
    # to tip in the order used by the hair solver.
    steps = np.linalg.norm(np.diff(source, axis=1), axis=2).cumsum(1)
    curves = []
    for curve, arc in zip(source, steps):
        if arc[-1] < 0.019 or arc[-1] > 0.37:
            continue
        along = np.r_[0.0, arc]
        ticks = np.linspace(0.0, arc[-1], 10)
        curves.append(np.array([np.interp(ticks, along, c) for c in curve.T]).T)
    if not curves:
        raise ValueError("No usable guides")
    curves = np.stack(curves)
    core = locks.mean(2)
    # Many traces describe a visible portion of a longer lock. Match a
    # contiguous part of its length without reversing the growth direction.
    windows = np.stack([np.linspace(a, b, 10) for a in range(8) for b in range(a + 2, 10)])
    left = np.floor(windows).astype(int).clip(0, 8)
    mix = (windows - left)[None, :, :, None]
    spans = core[:, left] * (1 - mix) + core[:, left + 1] * mix
    samples = spans.reshape(-1, 10, 3)
    distance, idx = cKDTree(samples.reshape(-1, 30)).query(curves.reshape(-1, 30))
    cost = distance / np.sqrt(10)
    axis = samples[idx, -1] - samples[idx, 0]
    aligned = np.sum(axis * (curves[:, -1] - curves[:, 0]), axis=1) > 0.0
    chosen, angles, lifts = [], [], []
    # Prefer the best independent candidates per guide. Project radial
    # phase onto that guide, never place a raw estimated scalp in the shot.
    winner, part = np.divmod(idx, len(windows))
    for i, patch in enumerate(locks):
        options = np.flatnonzero((winner == i) & (cost < 0.020) & aligned)
        if not len(options):
            continue
        q = patch - core[i, :, None, :]
        # Each sampled cross section has six points. Recover its ellipse.
        e0 = (q[:, 0] - q[:, 3]) * 0.5
        e1 = (q[:, 1] - q[:, 5]) / np.sqrt(3.0)
        axes = np.stack((e0, e1), axis=2)
        phases = []
        for j in options[np.argsort(cost[options])]:
            w = part[j]
            a = left[w]
            b = mix[0, w, :, None]
            inv = np.linalg.pinv(axes[a] * (1 - b) + axes[a + 1] * b, rcond=1e-4)
            coeff = np.einsum("ijk,ik->ij", inv, curves[j] - samples[idx[j]])
            theta = np.unwrap(np.arctan2(coeff[:, 1], coeff[:, 0]))
            theta[:2] = theta[2]
            theta[-2:] = theta[-3]
            for _ in range(3):
                theta[1:-1] = (theta[:-2] + 2 * theta[1:-1] + theta[2:]) * 0.25
            middle = theta[5]
            if any(abs(np.sin(0.5 * (middle - t))) < 0.16 for t in phases):
                continue
            phases.append(middle)
            chosen.append(i)
            angles.append(
                np.interp(
                    np.arange(10), windows[w], middle + 0.53 * np.tanh((theta - middle) * 1.25)
                )
            )
            lift = np.clip(np.linalg.norm(coeff, axis=1) - 1.0, 0.0, 1.0)
            lifts.append(np.interp(np.arange(10), windows[w], lift, left=0.0, right=0.0))
            if len(phases) == 6:
                break
    if not chosen:
        raise ValueError(f"No compatible traces for {folder.name}")
    np.savez(
        folder / "links.npz",
        lock_id=np.asarray(chosen),
        angle=np.stack(angles),
        lift=np.stack(lifts),
        locks=len(locks),
    )
    result = dict(
        traced=len(source),
        length_pass=len(curves),
        bound=len(chosen),
        active_locks=len(set(chosen)),
        input_locks=len(locks),
    )
    (folder / "bindings.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def attach(actor, folder):
    """Add regular Blender hair curves to the original collision solver."""
    from groom3 import hcurves, filament, DYE, col

    h = actor.head
    links = dict(np.load(folder / "links.npz", allow_pickle=False))
    sampled = np.linspace(0.0, 1.0, 10)
    offset = 0
    added = 0
    color = col(DYE[actor.who][1])
    mat = filament(color, actor.who)
    for tag, obj, shapes, tracks in h.grooms:
        if tag not in LOCKS:
            continue
        xyz = np.empty((len(obj.data.vertices), 3), "f")
        obj.data.vertices.foreach_get("co", xyz.ravel())
        paths, widths, ids = [], [], []
        k = 0
        for i, (n, m) in enumerate(shapes):
            section = xyz[k : k + n * m].reshape(n, m, 3).astype(float)
            k += n * m
            along = np.linspace(0.0, 1.0, n)
            center = section.mean(1)
            for j in np.flatnonzero(links["lock_id"] == i + offset):
                parameter = np.interp(along, sampled, links["angle"][j]) * m / (2 * np.pi)
                slot = np.floor(parameter).astype(int)
                frac = (parameter - slot)[:, None]
                a, b, c, d = [section[np.arange(n), (slot + t) % m] for t in (-1, 0, 1, 2)]
                x = b + 0.5 * frac * (
                    c - a + frac * (2 * a - 5 * b + 4 * c - d + frac * (3 * (b - c) + d - a))
                )
                normal = (x - center) / np.maximum(
                    1e-6, np.linalg.norm(x - center, axis=1)[:, None]
                )
                clear = np.interp(along, sampled, links["lift"][j])
                height = 0.00009 + (0.00018 + 0.00072 * clear) * np.sin(along * np.pi) ** 0.82
                height[:2] -= [0.00048, 0.00015]
                x += normal * height[:, None]
                paths.append(x / h.axes)
                widths.append((0.000052 - 0.000045 * along**2.8) / h.scale)
                ids.append(i)
        offset += len(shapes)
        if paths:
            strands = hcurves(h, paths, widths, mat, obj.parent, "Mesh2Hair | " + tag)
            tracks.append((strands, ids, [len(p) for p in paths]))
            added += len(paths)
    if offset != int(links["locks"]) or added != len(links["angle"]):
        raise ValueError("Hair shell layout differs from the sampled character")
    return added


if __name__ == "__main__":
    import sys

    for directory in sys.argv[1:]:
        path = Path(directory)
        print(path.name, bind(path), flush=True)

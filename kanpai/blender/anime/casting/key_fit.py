"""Fit finger pulp to the 50 individual keys on each of the five laptops."""

from pathlib import Path
import sys
import numpy as np

TARGET = Path(__file__).with_name("data") / "keys.npz"


def switches(v, margin=0.0):
    close = v[(v[:, 1] < -0.454) & (v[:, 1] > -0.611) & (abs(v[:, 0]) < 0.148)]
    col = np.rint((0.1315 - close[:, 0]) / 0.029).astype(int).clip(0, 9)
    row = np.rint((-0.469 - close[:, 1]) / 0.032).astype(int).clip(0, 4)
    uv = abs(close[:, :2] - np.column_stack((0.131 - 0.029 * col, -0.469 - 0.032 * row)))
    # Cover the bevel conservatively. A broad-phase grid avoids 50 BVHs.
    cap = (uv[:, 0] < 0.01317 + margin) & (uv[:, 1] < 0.01067 + margin)
    minimum = np.full(50, 0.2)
    np.minimum.at(minimum, (col + row * 10)[cap], close[cap, 2] - 0.759)
    return minimum


def fit(work):
    import bpy
    from inspect_hands import Triangles, Take, Actor, clear, bake

    dest = {}
    for who in ("Lead", "Bob", "Senior", "Junior", "Pony"):
        s = clear()
        s.name = "19"
        t = Take(work / "motion", "19", who, fit_keys=False)
        a = Actor(who, shot="19").setup(["skin"])
        s.frame_end = t.F
        bake(a, t, False)
        for key in (".R", ".L"):
            if t.stats[key]["kind"] != "typing":
                continue
            h = t.hands[key]
            mesh = Triangles()
            ob = a.surfaces["Arm" + key]
            samples = []
            for i in range(1, t.F + 1):
                s.frame_set(i)
                samples.append(switches(mesh.read(ob, bpy.context.evaluated_depsgraph_get())))
            g = np.asarray(samples)
            actually_over = g.min(1)
            assert np.all(abs(actually_over) < 0.069)
            # No key travel until the pad bears weight. At most one stroke
            # in three frames, stagger both hands and vary the lift-off.
            t0 = np.arange(t.F) / t.F
            peak = np.max(np.stack(list(h.taps.values())), axis=0)
            pulse = 0.5 + 0.5 * np.cos(
                2
                * np.pi
                * (13.91 * t0 + 0.647 * int(key == ".R") + 0.131 * t.index + 0.14 * np.sin(21.0 * t0))
            )
            rise = 0.0072 - 0.0051 * peak - 0.0039 * pulse
            # Dampen wrist accelerations subject to the bottom stops.
            # This is a convex bound-constrained quadratic, in metres.
            base = t.tips[key][:, 2]
            x0 = base - actually_over
            goal = x0 + rise - 0.0021
            bottom = x0 - 0.00156
            L = np.diff(np.eye(t.F), n=2, axis=0)
            H = np.eye(t.F) + 2.91 * (L.T @ L)
            z = prev = goal.copy()
            for k in range(96):
                x = np.maximum(z - (H @ z - goal) / 48, bottom)
                z = x + (x - prev) * k / (k + 3.0)
                prev = x
            move = x - base
            surface = g + move[:, None]
            travel = np.minimum(surface - 0.00036, 0.0)
            # Lower the exact neighbouring key as well if a pad bridges it.
            assert np.all(travel > -0.00201)
            dest[who + key] = np.column_stack((move, travel)).astype("f")
            print(
                "PADS",
                who,
                key,
                "strokes",
                int(np.sum(np.any(travel < 0, 1))),
                "bounds",
                np.round([np.min(move), np.max(move), np.min(travel)], 5),
                flush=True,
            )
    return dest


def sample_pads(work, who, table, substeps=8):
    """Read subdivided pads at both clocks and in between the source frames."""
    import bpy
    from inspect_hands import Triangles, Take, Actor, clear, bake

    s = clear()
    s.name = "19"
    t = Take(work / "motion", "19", who, key_sheet=table)
    a = Actor(who, shot="19").setup(["skin"])
    s.frame_end = t.F
    bake(a, t, False)
    hands = {side: Triangles() for side in (".R", ".L") if t.stats[side]["kind"] == "typing"}
    film = np.arange(t.output) * t.F / t.output
    ticks = np.unique(np.r_[np.arange((t.F - 1) * substeps + 1) / substeps, film])
    book = {who + k: [] for k in hands}
    for f in ticks:
        s.frame_set(int(f) + 1, subframe=float(f - int(f)))
        graph = bpy.context.evaluated_depsgraph_get()
        for k, m in hands.items():
            v = m.read(a.surfaces["Arm" + k], graph)
            book[who + k].append(switches(v, margin=0.00032))
    return ticks, {k: np.stack(v) for k, v in book.items()}


def linear(track, ticks):
    i = np.floor(ticks).astype(int)
    t = (ticks - i)[:, None]
    return track[i] * (1.0 - t) + track[np.minimum(i + 1, len(track) - 1)] * t


STOP = 0.001997


def elevation(ticks, g, frames):
    """Lift the wrist only where the required key stroke would bottom out.

    Both enclosing endpoints bound the interpolated pose. A small second
    derivative penalty damps the transition back to the captured stroke.
    """
    need = np.maximum(0.0, 0.000238 - STOP - g.min(axis=1))
    i = np.floor(ticks).astype(int)
    lo = np.zeros(frames)
    np.maximum.at(lo, i, need)
    np.maximum.at(lo, np.ceil(ticks).astype(int), need)
    if not lo.any():
        return lo
    second = np.diff(np.eye(frames), n=2, axis=0)
    H = np.eye(frames) + 1.76 * (second.T @ second)
    prev = z = lo.copy()
    for j in range(91):
        x = np.maximum(z - H @ z / 30.0, lo)
        z = x + (x - prev) * j / (j + 3.0)
        prev = x
    return x


def seat(ticks, g, offset, travel):
    """Solve the two endpoint depths of each linearly keyed switch.

    Projections only deepen a key. All earlier lower bounds on clearance
    therefore remain valid, including when a finger sweeps over a corner.
    """
    gap = g + linear(offset[:, None], ticks)
    dst = travel.astype(float).copy()
    assert np.min(gap) > -STOP
    clearance = 0.000198
    for i, j in np.argwhere(gap - linear(dst, ticks) < clearance):
        u = ticks[i]
        k = int(u)
        f = u - k
        ids = [k] if f == 0.0 else [k, k + 1]
        w = np.array([1.0]) if len(ids) == 1 else np.array([1.0 - f, f])
        z = dst[ids, j]
        bound = gap[i, j] - clearance
        for _ in range(2):
            delta = w @ z - bound
            if delta <= 1.0e-12:
                break
            active = w * (z > -STOP + 1.0e-12)
            assert active @ active > 1.0e-14
            z = np.maximum(-STOP, z - delta * active / (active @ active))
        dst[ids, j] = z
    assert np.min(gap - linear(dst, ticks)) > clearance - 0.0000001
    return dst


def refine(work, source=None, *, check=False, substeps=8, settle=False):
    import json

    if source is None:
        with np.load(TARGET) as old:
            source = {name: old[name] for name in old}
    new = {}
    results = {}
    for who in ("Lead", "Senior", "Bob", "Pony", "Junior"):
        ticks, book = sample_pads(work, who, source, substeps)
        for key, g in book.items():
            old = source[key]
            # Re-evaluate the posed fingers after the wrist lift.
            # Even sub-millimetre lateral changes can bring a vertex over
            # a different key. This final projection moves switches only.
            d = np.zeros(len(old)) if settle else elevation(ticks, g, len(old))
            if check:
                new[key] = old
            else:
                keys = seat(ticks, g, d, old[:, 1:])
                new[key] = np.column_stack((old[:, 0] + d, keys)).astype("f")
            stats = dict(
                ticks=len(ticks),
                max_depth_mm=round(float(-1000 * new[key][:, 1:].min()), 5),
                bottom_margin_mm=round(float((g.min() + STOP) * 1000), 5),
            )
            if not check:
                stats["lift_mm"] = round(float(max(d) * 1000), 5)
            results[key] = stats
        depths = sum(new[k][:, 1:] for k in book)
        assert depths.min() >= -STOP - 0.000001, (who, depths.min())
        for key, g in book.items():
            gap = g - linear(depths, ticks)
            if not check:
                gap += linear((new[key][:, :1] - source[key][:, :1]), ticks)
            results[key]["clearance_mm"] = round(float(gap.min() * 1000), 5)
            print("SUBFRAMES", key, results[key], flush=True)
            assert gap.min() > 0.0, (key, gap.min())
    if check:
        (work / "keyclearance.json").write_text(json.dumps(results, indent=2) + "\n")
    else:
        tmp = TARGET.with_name("keys.new.npz")
        np.savez_compressed(tmp, **new)
        tmp.replace(TARGET)
    return results


def place(t, laptop):
    with np.load(TARGET) as table:
        depths = sum(
            table[t.who + side][:, 1:] for side in [".L", ".R"] if t.stats[side]["kind"] == "typing"
        )
    for ob in laptop.children:
        if not ob.name.startswith("Keycap"):
            continue
        col = round((ob.location.x + 0.131) / 0.029)
        row = round((ob.location.y + 0.060) / 0.032)
        seq = depths[:, col + row * 10]
        if not seq.any():
            continue
        for i, dz in enumerate(seq):
            ob.location.z = 0.037 + float(dz)
            ob.keyframe_insert(data_path="location", index=2, frame=i + 1, group="Key travel")
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    folder, *options = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(folder).resolve()
    audit = "--check" in options
    if audit:
        refine(work, check=True)
    else:
        if "--settle" not in options:
            seed = None if "--refine" in options else fit(work)
            refine(work, seed)
        refine(work, settle=True)

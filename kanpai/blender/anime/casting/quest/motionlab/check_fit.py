"""Reproduce a check of both sleeve profiles and the fabric charts in Blender."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

FRAMES = [2, 101, 121, 124, 127, 129, 131, 134, 144, 162, 172, 185, 188, 209, 220, 238, 268, 289]
SIDES = (".R", ".L")
COLUMNS = {"outside": 51, "back": 0, "rear_quarter": 58}


def measure(work, fit, frames=FRAMES):
    import bpy
    from motion_guide import Q
    from actor import Actor
    from performer import bake
    from drape import costume
    from studio import clear
    from joints import point
    import celebrate
    import tailoring

    t = celebrate.birthday(work, "27")
    if fit:
        t.fit_sleeve = tailoring.fit_sleeve
        t.finish_hem = tailoring.relax_lining
    scene = clear()
    scene.frame_end = t.F
    a = Actor(t.who, detail=0.69, shot=t.shot).setup(["skin", "clothes"])
    a.proxy.hide_set(False)
    bake(a, t, props=False)
    rec = {"frames": np.asarray(frames)}
    for side in SIDES:
        for k in ("Arm", "Forearm"):
            rec[k + side] = t.world_at(k + side)[rec["frames"] - 1]
    for name in ("rig", "draped"):
        if name == "draped":
            costume(scene, a, work)
        objects = {k: a.surfaces["Set sleeve" + k] for k in SIDES}
        for ob in objects.values():
            for mod in ob.modifiers:
                if mod.type in ("SUBSURF", "SOLIDIFY"):
                    mod.show_viewport = False
        tracks = {k: [] for k in SIDES}
        for i in frames:
            scene.frame_set(i)
            graph = bpy.context.evaluated_depsgraph_get()
            for k, ob in objects.items():
                ev = ob.evaluated_get(graph)
                verts = ev.data.vertices
                v = np.empty(len(verts) * 3, dtype=np.float32)
                verts.foreach_get("co", v)
                tracks[k].append(point(np.asarray(ev.matrix_world), v.reshape(-1, 3)))
        for k, track in tracks.items():
            rec[name + ".Set sleeve" + k] = np.asarray(track, dtype="f")
    return rec


def profile(x, key, side):
    mesh = x[key + ".Set sleeve" + side].reshape(len(x["frames"]), 81, 68, 3)
    origin = x["Arm" + side]
    axis = x["Forearm" + side] - origin
    axis = axis / np.linalg.norm(axis, axis=1, keepdims=True)
    delta = mesh - origin[:, None, None]
    radial = delta - (delta * axis[:, None, None]).sum(3, keepdims=True) * axis[:, None, None]
    peak = 1000 * np.linalg.norm(radial[:, 5:21], axis=-1).max(1)
    return mesh, {
        name: np.round(peak[:, j].astype(float), 4).tolist() for name, j in COLUMNS.items()
    }


def report(a, b, *, revised=False):
    frames = list(range(1, 291)) if revised else FRAMES
    sections = {}
    for side in SIDES:
        if any(
            not np.allclose(a[k], b[k], atol=1.0e-6, rtol=0)
            for k in ["Arm" + side, "Forearm" + side, "rig.Set sleeve" + side, "frames"]
        ):
            raise ValueError("A/B requires identical poses and skinning")
        if list(a["frames"]) != frames:
            raise ValueError("Wrong sample")
        _, rig = profile(a, "rig", side)
        p, stock = profile(a, "draped", side)
        q, fit = profile(b, "draped", side)
        shift = 1000 * np.linalg.norm(p - q, axis=-1)
        dist = float(shift[:, 0, :].max())
        if dist > 0.01 or not np.isfinite(shift).all():
            raise ValueError("Armhole moved or invalid cloth")
        values = dict(skinned=rig, simulation=stock, tailored=fit)
        means = {
            n: {k: round(float(np.mean(v)), 3) for k, v in r.items()} for n, r in values.items()
        }
        sections[side[-1]] = dict(
            seam_max_change_mm=round(dist, 5), mean_peak_mm=means, peak_mm=values
        )
    return dict(
        shot="27",
        actor="Lead",
        pose="revised applause" if revised else "original",
        frames=frames,
        method="Distance from upper-arm axis on simulated surface before solidify and subdivision",
        rows_inclusive=[5, 20],
        columns=COLUMNS,
        sleeves=sections,
    )


def charts(work):
    from motion_guide import CAST
    from studio import clear
    from actor import Actor
    import textiles

    sections = {}
    for who in CAST["30a"]:
        clear()
        a = Actor(who, detail=0.69, shot="27").setup(["skin", "clothes"])
        panels = textiles.apply(a, work / "textiles")
        if len(panels) < 3:
            raise ValueError(who)
        for name, meta in panels.items():
            d = a.surfaces[name].data
            flat = np.empty(len(d.loops) * 2, dtype="f")
            d.uv_layers[textiles.UV].data.foreach_get("uv", flat)
            q = flat.reshape(-1, 4, 2)

            def area(a, b, c):
                v, w = b - a, c - a
                return v[:, 0] * w[:, 1] - w[:, 0] * v[:, 1]

            x = area(q[:, 0], q[:, 1], q[:, 3])
            y = area(q[:, 2], q[:, 3], q[:, 1])
            bad = (np.abs(x) < 1.0e-10) | (np.abs(y) < 1.0e-10) | (x * y < 0)
            if not np.isfinite(q).all() or bad.any():
                raise ValueError((who, name, int(bad.sum())))
            meta["degenerate_or_folded_quads"] = int(bad.sum())
            meta["max_axis_step_tiles"] = round(float(np.max(np.abs(q - np.roll(q, 1, axis=1)))), 5)
        sections[who] = panels
    return sections


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--applause", action="store_true", help="Compare both sleeves on all 290 new poses"
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.applause:
        import applause

        applause.install()
        frames = list(range(1, 291))
        data = report(
            measure(args.work, False, frames), measure(args.work, True, frames), revised=True
        )
    else:
        data = report(measure(args.work, False), measure(args.work, True))
        data["charts"] = charts(args.work)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print("FITTING", data["sleeves"]["R"]["mean_peak_mm"], flush=True)

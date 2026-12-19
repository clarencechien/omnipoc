"""Fit the portrait sculpt to the full figure. All facial features move in head space."""

from pathlib import Path
import sys
from math import pi
import numpy as np
import bpy
from dynamics3d import bake, unit, world, local, solve, family

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "hero"), str(D.parent / "ensemble")]
from build import palette
from forms import mesh, obj, patch, tube, material, ring_points
from details import features, lashes, oral
from anatomy import shell, Pose
from hair import groom
from voice import BOUNDS, articulation
from beats import TAKES


def curves(o, n):
    p = np.empty((len(o.data.points), 3), "f")
    o.data.attributes["position"].data.foreach_get("vector", p.ravel())
    return p.reshape(-1, n, 3)


def coordinates(m):
    v = np.empty((len(m.vertices), 3), "f")
    m.vertices.foreach_get("co", v.ravel())
    return v


def keys(o, name, seq, count):
    # Small temporal basis fitted to the evaluated surface; retain weights on
    # every source frame. This avoids storing a full vertex array per key.
    a = seq.astype("f").reshape(len(seq), -1)
    mean = a.mean(axis=0)
    d = a - mean
    basis = np.linalg.eigh(d @ d.T)[1][:, -count:]
    cols = basis.T @ d
    peak = np.abs(basis).max(axis=0)
    err = np.max(np.abs(d - basis @ cols))
    o.data.vertices.foreach_set("co", mean)
    o.data.update()
    o.shape_key_add(name="Rest")
    for j, row in enumerate(cols):
        k = o.shape_key_add(name=f"{name} {j+1:02}", from_mix=False)
        k.data.foreach_set("co", mean + row * peak[j])
        k.slider_min = -1
        for i, val in enumerate(basis[:, j] / peak[j]):
            k.value = float(val)
            k.keyframe_insert("value", frame=i + 1)
    o["max_component_error"] = float(err)
    print(o.name, name, seq.shape, round(float(err), 6), flush=True)


def ribbons(parent, name, paths, width, mat, dynamic=False):
    # Oriented tapered locks. Normals and anisotropy follow the real curves.
    n, r, _ = paths.shape
    tangent = unit(np.gradient(paths, axis=1))
    outward = unit(paths - paths.mean(axis=(0, 1)) * [0, 0, 0.35])
    if name == "Brows":
        outward = np.broadcast_to([0.0, -1.0, 0.0], paths.shape)
    side = unit(np.cross(tangent, outward))
    normal = unit(np.cross(side, tangent))
    t = np.linspace(0, 1, r)[None, :, None]
    w = width * (0.34 + 0.66 * np.sin(t * pi) ** 0.55) * (1 - 0.92 * t**6)
    sides = [-side * w, normal * w * 0.55, side * w]
    coords = np.stack([paths + q for q in sides], axis=2)
    ids = np.arange(n * r * 3).reshape(n, r, 3)
    faces = np.stack((ids[:, :-1, :-1], ids[:, 1:, :-1], ids[:, 1:, 1:], ids[:, :-1, 1:]), axis=3)
    ob = mesh(name, parent, coords, faces.reshape(-1, 4).tolist(), mat)
    ob["look"] = 28 if dynamic else 31
    if dynamic:
        attr = ob.data.attributes.new("Comb", "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", np.repeat(tangent, 3, axis=1).astype("f").ravel())
        seed = np.random.default_rng(313).uniform(size=(n, 1, 1))
        info = np.empty_like(coords)
        info[:, :, :, 0] = seed
        info[:, :, :, 1] = [-1, 0, 1]
        info[:, :, :, 2] = t
        ob.data.attributes.new("Groove", "FLOAT_VECTOR", "POINT").data.foreach_set(
            "vector", info.astype("f").ravel()
        )
    return ob, coords


def strands(sc, parent, paths, mat, lib, who, fast):
    n, r, _ = paths.shape
    if fast:
        seq = paths[None]
        stats = [0] * 5
    else:
        matrices = []
        for f in range(1, sc.frame_end + 1):
            sc.frame_set(f)
            matrices.append(np.array(parent.matrix_world))
        m = np.asarray(matrices)
        goal = world(paths.reshape(1, -1, 3), m)
        weights = np.tile(np.clip(np.linspace(0, 1, r) * 1.3, 0, 1) ** 1.55, n)
        links = [
            (i, i + d, k)
            for i in range(r * n)
            for d, k in ((1, 0.92), (2, 0.51), (3, 0.21))
            if i % r + d < r
        ]
        new, stats = solve(lib, goal, weights, links, -5.5 if sc.name == "30b" else 0, stride=r)
        seq = local(new, m).reshape(len(m), n, r, 3)
    width = (5.2 if sc.name == "30b" else 4.55) if who == "Lead" else 0.00155
    ob, base = ribbons(parent, "Combed " + who, paths, width, mat, True)
    if not fast:
        # Project only the guide offsets. Expand the basis to the ribbon after fitting.
        delta = (seq - paths).astype("f").reshape(len(seq), -1)
        mean = delta.mean(axis=0)
        delta -= mean
        basis = np.linalg.eigh(delta @ delta.T)[1][:, -12:]
        cols = basis.T @ delta
        rest = base + mean.reshape(n, r, 1, 3)
        ob.data.vertices.foreach_set("co", rest.astype("f").ravel())
        ob.data.update()
        ob.shape_key_add(name="Rest")
        for j, row in enumerate(cols):
            k = ob.shape_key_add(name=f"Hair {j+1:02}", from_mix=False)
            amp = np.abs(basis[:, j]).max()
            k.data.foreach_set("co", (rest + row.reshape(n, r, 1, 3) * amp).astype("f").ravel())
            k.slider_min = -1
            for f, v in enumerate(basis[:, j] / amp):
                k.value = float(v)
                k.keyframe_insert("value", frame=f + 1)
        err = (delta - basis @ cols).reshape(len(m), -1, 3) @ m[:, :3, :3].transpose(0, 2, 1)
        ob["rms_mm"] = float(1000 * np.sqrt(np.mean(np.sum(err**2, axis=2))))
    ob["contacts"] = int(stats[0])
    ob["strands"] = n
    print(who, "hair", n, stats, flush=True)
    return dict(
        strands=n, contacts=int(stats[0]), max_displacement=stats[4], rms_mm=ob.get("rms_mm", 0)
    )


def performance(cut, i, count):
    # Expose the same sung consonants at the 25fps edit points.
    a, b = BOUNDS[cut]
    f = round(i * (b - a) / count)
    t = f / 25
    q = (i + 1) / count
    jaw, wide, purse, seal, lift, _ = articulation(cut, t)

    def pulse(mid, r):
        return np.exp(-(((q - mid) / r) ** 2))

    if cut == "19":
        smile = 0.22 + 0.55 * pulse(0.64, 0.23) + 0.36 * pulse(0.96, 0.12)
        up = -0.14 + 0.23 * pulse(0.63, 0.18)
        gaze = -0.27 * pulse(0.55, 0.22) + 0.11 * pulse(0.86, 0.16)
        blink = max(pulse(0.115, 0.019), pulse(0.45, 0.019), pulse(0.817, 0.018))
        if f == 60:
            jaw, wide, purse, seal, lift = 0, 0, 0.1, 1, 0
    elif cut == "11":
        smile = 0.64 + 0.32 * pulse(0.19, 0.09) + 0.34 * pulse(0.63, 0.23)
        gaze = -0.16 * np.cos(11 * q)
        up = 0.035 + 0.053 * np.sin(15 * q)
        blink = max(pulse(0.069, 0.018), pulse(0.46, 0.016), pulse(0.86, 0.02))
    elif cut == "28d":
        smile = 0.79 + 0.21 * pulse(0.64, 0.19)
        gaze = -0.07 + 0.16 * pulse(0.38, 0.2)
        up = 0.072
        blink = max(pulse(0.19, 0.015), pulse(0.62, 0.047), pulse(0.87, 0.016))
    else:
        jaw *= 0.76
        smile = 0.35 + 0.4 * pulse(0.75, 0.3)
        gaze = 0.09 - 0.2 * pulse(0.61, 0.08)
        up = 0.13 * pulse(0.68, 0.18)
        blink = max(pulse(0.23, 0.018), pulse(0.59, 0.015), pulse(0.84, 0.02))
    return Pose(
        smile=smile * (1 - 0.53 * purse - 0.3 * seal),
        jaw=0.96 * jaw,
        upper=lift * (1 - 0.36 * purse),
        wide=wide,
        purse=purse,
        blink=1 if blink > 0.91 else blink,
        skew=0.56 * np.cos(10 * q),
        brow=0.33 + 0.35 * np.sin(q * 12) + 0.32 * smile,
        gaze=gaze,
        up=up,
    )


def lead(sc, lib, fast):
    h = sc.objects["Lead.Head"]
    for o in reversed(h.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)
    parent = obj("Salaryman", None, h)
    parent.location = (0, -0.014, 0.003 if sc.name != "30b" else 0.015)
    parent.scale = (0.000777, 0.000793, 0.000794)
    mats = palette()
    p = Pose()
    verts, faces, tags, seams = shell(p, True)
    skin = mesh("New sculpt", parent, verts, faces, material("Complexion", (0.88, 0.48, 0.295)))
    skin["look"] = 27
    skin.data.attributes.new("Groove", "FLOAT_VECTOR", "POINT").data.foreach_set(
        "vector", tags.astype("f").ravel()
    )
    mouth = patch("Throat", parent, oral(seams[0], p), mats["Mouth"], 0, False)
    eyes, brows, tongue = features(parent, mats)
    lashes_obs = []
    for side in (-1, 1):
        line = lashes(seams[side])
        lashes_obs.append(
            tube(
                "Lash",
                parent,
                line,
                0.23 + 1.42 * np.sin(np.linspace(0, pi, len(line))),
                mats["Brow"],
                False,
                7,
                0,
            )
        )
    groom(parent, mats)
    paths = []
    for o in list(parent.children_recursive):
        tag = family(o)
        if o.type == "CURVES":
            if tag == "Eyebrow":
                points = curves(o, 7)[::3].copy()
                points[:, :, 2] += 9 - abs(points[:, :, 0]) * 0.135
                ribbons(o.parent, "Brows", points, 1.37, mats["Brow"])
            elif tag in ("Groom", "Loose ends", "Comb highlights"):
                paths.append(curves(o, 22)[:: (22 if tag == "Groom" else 13), ::2].copy())
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "MESH":
            o.modifiers.clear()
            if tag == "Hair undercoat":
                o.scale = (1.03, 1.045, 1.018)
            if tag == "Lens":
                o.hide_render = True
            if tag == "New sculpt":
                continue
            o["look"] = {
                "Globe": 29,
                "Eye light": 30,
                "Incisor": 24,
                "Tongue": 24,
                "Throat": 24,
                "Acetate": 22,
                "Hinge": 22,
                "Keyhole": 22,
                "Temple": 22,
                "Auricle": 2,
                "Tragus": 2,
                "Ear": 2,
                "Hair undercoat": 3,
            }.get(tag, 31)
    result = strands(
        sc,
        parent,
        np.concatenate(paths),
        material("Espresso", (0.027, 0.012, 0.008)),
        lib,
        "Lead",
        fast,
    )
    shapes = [[], [], [], []]
    for i in range(sc.frame_end):
        p = performance(sc.name, i, sc.frame_end)
        geom, _, _, edges = shell(p)
        shapes[0].append(geom)
        shapes[1].append(oral(edges[0], p))
        for j, s in enumerate((-1, 1)):
            line = lashes(edges[s])
            shapes[2 + j].append(
                ring_points(line, 0.23 + 1.42 * np.sin(np.linspace(0, pi, len(line))), False, 7)
            )
            eye = eyes[j]
            eye.rotation_euler = (-p.up, 0, p.gaze - 0.058 * s)
            eye.keyframe_insert("rotation_euler", frame=i + 1)
            b = brows[j]
            b.location = (s * p.skew, -4, 10 * p.brow + 4 * p.skew * s - 3 * p.blink)
            b.rotation_euler.y = s * 0.07 * p.brow
            for prop in ("location", "rotation_euler"):
                b.keyframe_insert(prop, frame=i + 1)
        tongue.location.z = -9 * p.jaw
        tongue.keyframe_insert("location", frame=i + 1)
    keys(skin, "Expression", np.asarray(shapes[0]), 24)
    for ob, seq in zip([mouth] + lashes_obs, shapes[1:]):
        bake(ob, np.asarray(seq), "Act")
    sc.frame_set(1)
    return result

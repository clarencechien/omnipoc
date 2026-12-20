"""Fit MakeHuman's CC0 topology to the six drawing-space bind poses.

Runs under system Python. Only its small, deterministic output is needed by
Blender. See SOURCES.md for the original assets, IDs and the libigl dependency.
"""

import argparse, hashlib, json
from pathlib import Path
import urllib.request
import numpy as np
import igl
from scipy.sparse.linalg import spsolve
from sizing import CHART

HERE = Path(__file__).resolve().parent
REVISION = "a8bc2d54ff0ac92e78ff71431b1023eda42bf482"
SOURCES = {
    "3dobjs/base.obj": "d26635e9326e3cca30778fd7b9c00062b03cce09",
    "rigs/default.mhskel": "b02cbecae00143856410d7561adf006d83bf9b3e",
    "rigs/default_weights.mhw": "66185806afacf87749be8e5cf6dbf66496b2a6b0",
}


def source(folder, download=False):
    folder.mkdir(exist_ok=True, parents=True)
    files = []
    for path, oid in SOURCES.items():
        local = folder / Path(path).name
        if not local.exists() and download:
            url = (
                f"https://raw.githubusercontent.com/makehumancommunity/makehuman/{REVISION}/makehuman/data/"
                + path
            )
            with urllib.request.urlopen(url, timeout=30) as request:
                buf = request.read()
        else:
            buf = local.read_bytes()
        prefix = f"blob {len(buf)}".encode() + b"\x00"
        if hashlib.sha1(prefix + buf).hexdigest() != oid:
            raise ValueError(f"Unexpected content in {local}. Expected Git object {oid}.")
        if not local.exists():
            local.write_bytes(buf)
        files.append(buf)
    obj, skel, weights = files
    v = []
    faces = []
    use = False
    for line in obj.decode().splitlines():
        if line.startswith("v "):
            v.append([float(x) for x in line.split()[1:]])
        if line.startswith("g "):
            use = line.strip() == "g body"
        if use and line.startswith("f "):
            faces.append([int(x.split("/")[0]) - 1 for x in line.split()[1:]])
    skel = json.loads(skel)
    weights = json.loads(weights)["weights"]
    v = np.array(v)
    joints = {k: v[ids].mean(0) for k, ids in skel["joints"].items()}
    bones = {k: np.array([joints[b["head"]], joints[b["tail"]]]) for k, b in skel["bones"].items()}
    f = np.array(faces, dtype=np.int64)
    v = v[: f.max() + 1].copy()
    assert f.shape == (13378, 4) and v.shape == (13380, 3)
    w = {}
    for name, links in weights.items():
        ids, a = np.asarray(links).T
        use = ids < len(v)
        if not use.any():
            continue
        w[name] = np.zeros(len(v))
        w[name][ids[use].astype(int)] = a[use]
    total = sum(w.values())
    assert np.all(total > 0)
    return v, f, {k: x / total for k, x in w.items()}, bones


def unit(q):
    return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-10)


def frame(direction, guide):
    z = unit(direction)
    y = unit(np.cross(z, guide))
    return np.column_stack((np.cross(y, z), y, z))


def smooth(q):
    x = np.clip(q, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def lerp(keys, x):
    return np.stack([np.interp(x, np.array(keys)[:, 0], p) for p in np.array(keys).T[1:]], -1)


def move(q, p, a, b, g, m, t, rad):
    ori = frame(b - a, g)
    dst = frame(t - m, p)
    local = (q - a) @ ori
    local[..., 2] *= np.linalg.norm(t - m) / np.linalg.norm(b - a)
    local[..., :2] *= rad
    return local @ dst.T + m


# Kept independent of the Blender process so only approved data passes into the rig.
def rigweights(weights):
    groups = {}

    def add(n, v):
        groups[n] = groups.get(n, 0) + v

    for k, w in weights.items():
        lab = k.split(".")[0]
        tag = k[len(lab) :]
        if lab.startswith("finger"):
            finger, joint = map(int, lab[6:].split("-"))
            add(f"Finger.{finger}.{joint}" + tag, w)
        elif lab.startswith(("metacarpal", "wrist")):
            add("Wrist" + tag, w)
        elif lab.startswith(("foot", "toe")):
            add("Foot" + tag, w)
        elif lab.startswith("upperleg"):
            add("Thigh" + tag, w)
        elif lab.startswith("lowerleg"):
            add("Shin" + tag, w)
        elif lab.startswith("upperarm"):
            add("Arm" + tag, w)
        elif lab.startswith("lowerarm"):
            add(("Forearm" if lab.endswith("1") else "Twist") + tag, w)
        elif lab.startswith(("clavicle", "shoulder")):
            add("Clavicle" + tag, w)
        elif lab.startswith(("pelvis", "root")):
            add("Pelvis", w)
        elif lab.startswith(("breast", "spine0")):
            add("Lumbar" if lab in ("spine05", "spine04", "spine03") else "Chest", w)
        elif lab.startswith("neck"):
            add("Neck", w)
        else:
            add("Skull", w)
    return groups


def standing(who, c, src, w, b):
    # Source is right, up, towards the camera. Drawing space is right,
    # towards the camera, down. Neither space is left handed.
    q = src[:, [0, 2, 1]] * [1.0, 1.0, -1.0]
    x, d, r = q.T
    hips = c.pelvis
    # Measure source trunk between the pelvis and the cervical markers,
    # easing across the chest, belt line and seat.
    block = lerp(
        [
            (-8.58, *c.head[1:]),
            (-6.89, *c.pivot[1:]),
            (-5.89, *c.nape[1:]),
            (-4.15, *c.chest[1:]),
            (-2.273, *c.waist[1:]),
            (-0.49, *hips[1:]),
            (1.43, hips[1], hips[2] + (hips[2] - c.waist[2])),
        ],
        r,
    )
    slender = who in ("Bob", "Pony")
    heavy = who in ("Senior", "Host")
    chest_radius = dict(Bob=61, Pony=57, Lead=83, Junior=83, Senior=132, Host=113)[who]
    belt_radius = dict(Bob=51, Pony=50, Lead=73, Junior=73, Senior=132, Host=103)[who]
    hip_radius = dict(Bob=72, Pony=74, Lead=87, Junior=87, Senior=127, Host=104)[who]
    width = lerp(
        [
            (-7.0, 0.9 * c.neck),
            (-5.89, c.neck),
            (-5.38, c.shoulder[0] * 0.86),
            (-4.17, chest_radius),
            (-2.27, belt_radius),
            (-0.48, hip_radius),
            (1.1, hip_radius * 0.95),
        ],
        r,
    )[:, 0]
    # Rescale horizontal sections; limb vertices will be replaced with
    # their own bone-local maps before the relaxation pass.
    scale = lerp(
        [
            (-7, 1.1),
            (-5.89, 0.56),
            (-5.25, 1.68),
            (-4.17, 1.365),
            (-2.27, 1.153),
            (-0.49, 1.556),
            (1.1, 1.401),
        ],
        r,
    )[:, 0]
    body = np.column_stack(
        (x * width / scale, (d - 0.12) * width / scale * 0.9 + block[:, 0], block[:, 1])
    )
    out = np.zeros_like(q)
    fingers = {}
    group = rigweights(w)

    def apply(name, result):
        out[:] += group[name][:, None] * result

    for name in ("Neck", "Lumbar", "Chest", "Pelvis", "Skull"):
        apply(name, body)
    allrad = c.arm
    for s, tag in [(1, ".L"), (-1, ".R")]:
        flip = np.array([s, 1, 1])
        shoulder, elbow, wrist, hip, knee, ankle = [
            flip * p for p in [c.shoulder, c.elbow, c.wrist, c.hip, c.knee, c.ankle]
        ]

        def head(k):
            return b[k + tag][0]

        sh = head("upperarm01")
        el = head("lowerarm01")
        wr = head("wrist")
        hp = head("upperleg01")
        kn = head("lowerleg01")
        an = head("foot")
        # Keep the neutral curl in the five chains, preserving the
        # opposable thumb in front of the palm, not on the ulnar edge.
        origin = frame(head("finger3-1") - wr, head("finger2-1") - head("finger5-1"))
        grasp = frame(
            np.array([(0.239 if slender else 0.168) * s, 0.046, 1]),
            np.array([(0.069 if slender else -0.242 if heavy else -0.156) * s, 1, 0]),
        )
        width = 0.964 if slender else 1.341 if heavy else 1.08
        size = c.palm / 1.774
        scale = np.array([width, 1.02 if slender else width * 0.96, 1.0]) * size
        local = (src - wr) @ origin
        # Extend the palmar arch through the metacarpals. Progressively
        # relax the fan of fingers toward the middle digit, with each
        # knuckle and distal pad following a different arc.
        centre = local.copy()
        centre[:, 0] += 0.028 * smooth((local[:, 2] - 0.24) / 0.71)
        centre[:, 1] += 0.036 * s * smooth((local[:, 2] - 0.5) / 0.42)
        palm_skin = centre * scale
        targets = [
            [
                (0.231, 0.146, 0.334),
                (0.365, 0.266, 0.565),
                (0.418, 0.425, 0.916),
                (0.431, 0.526, 1.164),
            ],
            [(0.267, 0.043, 0.951), (0.26, 0.081, 1.196), (0.245, 0.189, 1.422), (0.232, 0.359, 1.644)],
            [(0.028, 0.021, 0.96), (0.023, 0.069, 1.295), (0.012, 0.196, 1.55), (-0.014, 0.399, 1.764)],
            [
                (-0.173, 0.025, 0.918),
                (-0.192, 0.082, 1.192),
                (-0.203, 0.232, 1.427),
                (-0.215, 0.418, 1.65),
            ],
            [
                (-0.355, 0.081, 0.833),
                (-0.38, 0.166, 1.078),
                (-0.387, 0.286, 1.259),
                (-0.396, 0.412, 1.427),
            ],
        ]
        for finger, path in enumerate(targets, 1):
            new = np.array(path) * [1, s, 1]
            if not slender:
                new[:, 1] += s * (0.04 if finger == 1 else 0.086) * np.array([0, 0.174, 0.562, 1.0])
            for j in range(1, 4):
                key = f"Finger.{finger}.{j}" + tag
                p = group[key]
                m = (b[f"finger{finger}-{j}" + tag] - wr) @ origin
                dst = new[j - 1 : j + 1]
                fingers[key] = (dst * scale) @ grasp.T + wrist
                # Radial fullness on the existing nail beds, tips and
                # knuckles, without changing the centreline length.
                sign = np.array([0.77, 0.51 * s, 0]) if finger == 1 else np.array([1.0, 0.0, 0.0])
                ratio = (1.069 if j > 1 else 1.023) * (1 if not heavy else 1.026)
                q1 = move(local, sign, *m, sign, *dst, ratio)
                palm_skin += (q1 - centre) * scale * p[:, None]
        palm_skin = palm_skin @ grasp.T + wrist
        apply("Wrist" + tag, palm_skin)
        for finger in range(1, 6):
            for j in range(1, 4):
                apply(f"Finger.{finger}.{j}" + tag, palm_skin)
        along = ((src - el) @ unit(wr - el)) / np.linalg.norm(wr - el)
        taper = lerp(
            [
                (0, allrad[1] / 0.375),
                (0.249, allrad[2] / 0.378),
                (0.66, allrad[2] * 0.806 / 0.285),
                (1, allrad[3] / 0.223),
            ],
            along,
        )
        forearm = move(src, grasp[:, 0], el, wr, origin[:, 0], elbow, wrist, taper)
        t = smooth((along - 0.766) / 0.238)[:, None]
        # An anatomical palm has an offset between carpal bones and skin.
        forearm = forearm * (1 - t) + palm_skin * t
        apply("Forearm" + tag, forearm)
        apply("Twist" + tag, forearm)
        upper = move(src, [0, 1, 0], sh, el, [0.0, 0.0, 1.0], shoulder, elbow, allrad[0] / 0.456)
        apply("Arm" + tag, upper)
        attach = body.copy()
        t = smooth((s * x - 1.01) / 0.71)[:, None]
        attach = attach * (1 - t) + upper * t
        apply("Clavicle" + tag, attach)
        thigh = move(src, [0.0, 1.0, 0.0], hp, kn, [0, 0, 1.0], hip, knee, c.calf[0] / 0.695)
        apply("Thigh" + tag, thigh)
        along = (src - kn) @ unit(an - kn) / np.linalg.norm(an - kn)
        calf = move(
            src,
            [0, 1.0, 0.0],
            kn,
            an,
            [0.0, 0.0, 1.0],
            knee,
            ankle,
            lerp(
                [
                    (0, c.calf[0] / 0.473),
                    (0.251, c.calf[1] / 0.473),
                    (0.6, c.calf[1] * 0.812 / 0.367),
                    (1, c.calf[2] / 0.279),
                ],
                along,
            ),
        )
        apply("Shin" + tag, calf)
        foot = (src - an)[:, [0, 2, 1]] * [
            c.calf[2] / 0.291,
            c.palm / 1.891,
            -(c.floor - c.ankle[2]) / 0.773,
        ] + ankle
        apply("Foot" + tag, foot)
    return out, fingers


def solve(src, quads, w):
    faces = np.vstack((quads[:, [0, 1, 2]], quads[:, [2, 3, 0]])).astype(np.int64)
    group = rigweights(w)
    tags = list(group)
    W = np.stack(list(group.values()), -1)
    laplacian = igl.cotmatrix(src, faces)
    mass = igl.massmatrix(src, faces, igl.MASSMATRIX_TYPE_VORONOI)
    # Diffuse only along the actual topology; no cross-talk between digits.
    soft = np.maximum(0, spsolve((mass - 0.0017 * laplacian).tocsc(), mass @ W))
    soft = soft / soft.sum(1, keepdims=True)
    soft = soft * 0.67 + 0.33 * W
    joint = np.zeros(len(src))
    for tag in (".L", ".R"):
        w_arm = group["Arm" + tag] + group["Clavicle" + tag]
        w_lower = group["Forearm" + tag] + group["Twist" + tag]
        w_upper = group["Thigh" + tag]
        w_calf = group["Shin" + tag]
        w_hand = group["Wrist" + tag]
        w_thumb = group["Finger.1.1" + tag] + group["Finger.1.2" + tag]
        for a, b in [
            (w_arm, w_lower),
            (w_upper, w_calf),
            (w_lower, w_hand),
            (w_thumb, w_hand),
            (group["Finger.1.1" + tag], group["Finger.1.2" + tag]),
            (w_arm, group["Chest"]),
            (w_upper, group["Pelvis"]),
        ]:
            joint += np.minimum(a, b)
    influence = np.clip(spsolve((mass - 0.016 * laplacian).tocsc(), mass @ joint) * 11, 0, 1)
    fixed = np.flatnonzero(influence < 0.313).astype(np.int32)
    data = igl.ARAPData()
    data.max_iter = 11
    igl.arap_precomputation(src, faces, 3, fixed, data)
    return W, soft, tags, faces, fixed, data, influence


def run(folder, dest, download=False):
    v, f, w, b = source(folder, download)
    W, weights, tags, F, fixed, data, influence = solve(v, f, w)
    stats = {}

    def packed(weights):
        idx = np.argsort(-weights, axis=1, kind="stable")[:, :6]
        amp = np.take_along_axis(weights, idx, axis=1)
        amp[amp < 0.0009] = 0
        amp /= amp.sum(1, keepdims=True)
        return idx.astype("u1"), amp.astype("f")

    ids, mags = packed(weights)
    fields = dict(bones=np.array(tags), ids=ids, weights=mags, quads=f.astype("u2"))
    edges = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
    edges = edges[influence[edges].max(1) > 0.352]

    def length(v):
        return np.linalg.norm(v[edges[:, 0]] - v[edges[:, 1]], axis=1)

    def error(v1):
        val = np.abs(np.log(np.maximum(length(v1) / length(v), 1e-9)))
        return np.round([np.mean(val), np.quantile(val, 0.95), np.max(val)], 5).tolist()

    for who, block in CHART.items():
        p, bones = standing(who, block, v, w, b)
        unit = (block.floor - block.crown) / 16.66
        seed = p / unit
        relaxed = igl.arap_solve(seed[fixed], data, seed)
        assert np.isfinite(relaxed).all()
        blend = (0.931 * smooth((influence - 0.313) / 0.412))[:, None]
        # ARAP regularizes edges but has no notion of the intended sketch.
        # Bound drift near an anchor to the local shell thickness.
        delta = (relaxed - seed) * blend
        norm = np.linalg.norm(delta, axis=1, keepdims=True)
        limit = 0.095
        fit = seed + delta * (limit / np.maximum(norm, 1e-10)) * np.tanh(norm / limit)
        if who in ("Senior", "Host"):
            for sign, label in [(1, ".L"), (-1, ".R")]:
                hand = W[:, tags.index("Wrist" + label)]
                mask = hand + W[:, tags.index("Twist" + label)] + W[:, tags.index("Forearm" + label)]
                use = np.where(mask > 0.05)[0]
                e = block.elbow * [sign, 1, 1]
                axis = block.wrist * [sign, 1, 1] - e
                q = fit[use] * unit
                t = (q - e) @ axis / (axis @ axis)
                residual = q - e - t[:, None] * axis
                # Replace the sharp taper of the default wrist with a
                # continuous cross section into the wider metacarpal heads.
                stations = [
                    (0.33, block.arm[2]),
                    (0.55, 37.0 if who == "Host" else 28.0),
                    (0.71, 31.2 if who == "Host" else 25.1),
                    (0.86, 26.3 if who == "Host" else 23.8),
                    (0.97, block.arm[3]),
                    (1.077, block.arm[3] * 1.025),
                    (1.16, 23.8),
                    (1.27, 28.1),
                ]
                offsets = []
                for f, r in stations:
                    active = residual[abs(t - f) < 0.077]
                    offsets.append([f, *((active.max(0) + active.min(0)) * 0.5)])
                corrected = residual - lerp(offsets, t)
                R = np.linalg.norm(corrected, axis=1)
                goal = lerp(stations, t)[:, 0]
                change = corrected * ((0.34 + 0.66 * goal / np.maximum(R, 5))[:, None]) - residual
                a = (
                    smooth((t - (0.043 if who == "Host" else 0.401)) / 0.376)
                    * smooth((1.25 - t) / 0.201)
                    * mask[use]
                )
                fit[use] += change * a[:, None] / unit
        if who == "Bob":
            # The back of the calf sits behind the tibia. Aim the centre
            # of each existing ring, preserving the ankle and Achilles shape.
            for sign, label in [(1, ".L"), (-1, ".R")]:
                leg = W[:, tags.index("Shin" + label)] + W[:, tags.index("Foot" + label)]
                v1 = fit * unit
                x, d, r = v1.T
                z = lerp(
                    [
                        (721, 32, 0, 1.0, 1.0),
                        (755, 32, -2, 0.979, 0.97),
                        (786, 30.0, -7.5, 0.896, 0.909),
                        (812, 29.0, -7, 0.826, 0.82),
                        (845, 26, -6, 0.874, 0.818),
                        (874, 24, -4, 0.936, 0.876),
                        (893, 23, -5, 0.962, 0.933),
                        (922, 21, -3, 0.903, 0.94),
                        (951, 21, 4, 0.884, 1),
                    ],
                    r,
                )
                centre = lerp(
                    [
                        (722, 32, 0),
                        (755, 33, -2),
                        (782, 35, -16),
                        (813, 35, -19),
                        (845, 32, -16),
                        (875, 30, -11),
                        (893, 25, -7),
                        (922, 22, -2),
                        (951, 22, 4),
                    ],
                    r,
                )
                goal = (v1[:, :2] - centre * [sign, 1]) * z[:, 2:] + z[:, :2] * [sign, 1]
                t = smooth((r - 725) / 54) * smooth((952 - r) / 30) * leg
                fit[:, :2] += (goal - v1[:, :2]) * t[:, None] / unit
            # Change the inclination of the foot to meet the heel. Bring
            # the instep in under the vamp, without cutting the ankle mesh.
            pt = fit * unit
            x, d, vv = pt.T
            lo, hi, ymin, ymax = lerp(
                [
                    (891, -25, 16, -25, 16),
                    (918, -27.6, 23.8, -26, 19.81),
                    (930, -29.6, 30, -28, 21.47),
                    (942, -31.2, 44.7, -30, 27.8),
                    (950, -31.2, 56.7, -30.2, 34.28),
                    (958, -33, 65.9, -29.74, 41.19),
                    (966, -34.5, 77.5, -28.5, 44.4),
                    (974, -34.5, 86.7, -28, 48.29),
                    (987, -32.6, 87.6, -26, 63.48),
                    (1001, -31, 87, -24, 75),
                ],
                vv,
            ).T
            k = smooth((vv - 900) / 22)
            off = k * (ymin + (d - lo) * (ymax - ymin) / (hi - lo) - d)
            pt[:, 1] += off
            pt[:, 2] -= k * (vv - 909) * (0.414 - 0.284 * smooth((d + 13) / 72))
            side = np.where(W[:, tags.index("Foot.L")] > W[:, tags.index("Foot.R")], 1.0, -1.0)
            side = np.where(vv > 935, side, np.sign(x))
            pt[:, 0] += k * side * (2.1 - 0.241 * (x * side - 21.3))
            insole = smooth((pt[:, 1] - 4.2) / 41.8) * k
            pt[:, 2] += insole * (18.45 - 13.81 * smooth((pt[:, 2] - 962) / 24.0))
            pt[:, 0] += side * (1.45 - 0.292 * (pt[:, 0] * side - 23.6)) * insole
            fit = pt / unit
        print(who, len(v) - len(fixed), error(seed), error(fit), flush=True)
        for name, chain in bones.items():
            if name.endswith(".R"):
                np.testing.assert_allclose(
                    bones[name[:-1] + "L"] * [-1.0, 1.0, 1.0], chain, atol=1.0e-6
                )
        fingers = np.stack(list(bones.values()))
        fields["joints"] = np.array(list(bones))
        fields[who + "_fingers"] = fingers.astype("f")
        fields[who] = (fit * unit).astype("f")
        stats[who] = dict(
            arap_vertices=len(v) - len(fixed),
            joint_edges=len(edges),
            bind_error=error(seed),
            fit_error=error(fit),
        )
    dest.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(dest / "fit.npz", **fields)
    (dest / "relaxation.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--output", type=Path, default=HERE / "data")
    p.add_argument("--download", action="store_true")
    args = p.parse_args()
    run(args.input, args.output, args.download)

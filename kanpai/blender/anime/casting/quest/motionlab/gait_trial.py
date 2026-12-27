"""Same shoes, same path. Evaluate a gait-motion walk on the 23 Lead only.

Run after the project's layered walk pass and the separate upstream example export.
No upstream module goes on sys.path. In particular, Quest already has a gait.py.
"""

from pathlib import Path
from copy import deepcopy
import argparse
import json
import hashlib
import csv

import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from scipy.interpolate import PchipInterpolator
from motion_guide import source, B
from apply_take import load
from plant import gaps, floor, anchor_xy, solve
from joints import aim, mul, unit, xr

UPSTREAM = "https://github.com/na-bey/gait-motion/tree/2f1475b6e930bafd5151a8ceb9dda7fef9072965"
SIDES = (".L", ".R")
N = 60  # Lead advances through six stance changes before braking
FPS = 25


def cycle(folder):
    path = folder / "walk.bvh"
    tree, motion = path.read_text().split("MOTION\n")
    names = [s.split()[1] for s in tree.splitlines() if s.strip().startswith(("ROOT ", "JOINT "))]
    lines = motion.splitlines()
    if (
        names[0] != "hips"
        or len(names) != 27
        or len(set(names)) != 27
        or tree.count("Zrotation Yrotation Xrotation") != 27
        or not np.isclose(float(lines[1].split()[-1]), 1 / 30)
    ):
        raise ValueError("Expected 27 joints at 30 fps in ZYX order")
    data = np.loadtxt(lines[2:])
    if data.shape != (32, 84) or not np.all(np.isfinite(data)) or np.ptp(data[:, 2]) > 1e-6:
        raise ValueError("Expected a 32-frame in-place cycle")
    with (folder / "walk.csv").open() as f:
        rows = list(csv.DictReader(f))
    if [int(r["frame0"]) for r in rows] != list(range(32)):
        raise ValueError("Wrong CSV timing")
    g = (
        np.array([[float(row[d + "_lowest_cm"]) for d in ("left", "right")] for row in rows])
        * 0.01
    )
    with (folder / "mix.csv").open() as f:
        mix = list(csv.DictReader(f))
    if len(mix) != 396:
        raise ValueError("Wrong transition")
    start = [
        next(i for i, r in enumerate(mix) if float(r[key]) > 0)
        for key in ("upper_run", "lower_run")
    ]
    return names, data, g, start


def reorient(src, phase):
    names, data, g, _ = src
    t = np.arange(33)
    # Match the shot's frame times on a closed cycle, without dropping frames.
    u = 32 * np.mod(phase, 1.0)

    def at(name):
        j = 3 + 3 * names.index(name)
        channels = np.vstack([data[:, j : j + 3], data[0, j : j + 3]])
        r = Slerp(t, Rotation.from_euler("ZYX", channels, degrees=True))(u).as_matrix()
        return B.T @ r @ B

    hips = at("hips")
    result = {}
    for i, s in enumerate(SIDES):
        thigh = hips @ at("thigh" + s)
        shin = thigh @ at("shin" + s)
        foot = shin @ at("foot" + s)
        height = PchipInterpolator(t, np.r_[g[:, i], g[0, i]])(u)
        result[s] = (thigh, shin, foot, height)
    return result


def support(t, soles):
    c = gaps(t, soles)[:, :N] < 0.003
    pairs = []
    for i, mask in enumerate(c):
        for j in np.flatnonzero(np.diff(np.r_[False, mask].astype(int)) == 1):
            pairs.append((int(j), i))
    pairs.sort()
    if (
        [i for f, i in pairs] != [0, 1, 0, 1, 0, 1, 0]
        or pairs[0][0] != 0
        or pairs[-1][0] != N - 1
    ):
        raise ValueError("Recheck the landing marks before using another shot")
    return np.array([f for f, i in pairs])


def transfer(t, soles, source_cycle, phase, lock):
    """Keep the original route and upper-body rotations. Retarget only leg swing."""
    result = deepcopy(t)
    root = t.at("Pelvis")
    target = {}
    orient = {}
    poles = {}
    local_path = mul(t.world[:, :3, :3].transpose(0, 2, 1), t.world[:, :3, 3])
    # Reconstruct relative ankle targets on Lead's femur and tibia, preserving
    # the inter-hip distance and yaw on the film's blocking. Keep shoe geometry.
    leg = reorient(source_cycle, phase)
    for side, s in zip((1, -1), SIDES):
        thigh, shin, foot, height = leg[s]
        lengths = [t.L(b + s) for b in ("Thigh", "Shin")]
        hip = t.at("Thigh" + s)
        v = hip[:N] - lengths[0] * thigh[:, :, 2] - lengths[1] * shin[:, :, 2]
        vertex = soles[t.who + s]
        free = height >= 0.003
        v[:, 2] = (
            floor(t)[:N] - (foot[:, 2] @ vertex.T).min(1) + 0.00075 + np.where(free, height, 0)
        )
        if lock:
            v[:, :2] = (
                anchor_xy(v[:, :2] + local_path[:N, :2], foot, vertex, ~free) - local_path[:N, :2]
            )
        target[s] = np.concatenate([v, t.at("Foot" + s)[N:]])
        orient[s] = np.concatenate([foot, t.R["Foot" + s][N:]])
        poles[s] = np.broadcast_to(np.array([side * 0.086, -1.0, 0]), root.shape)
    # Only the first N frames are evaluated. After the Nth frame this proposal
    # has no braking or pickup transition. Do not publish it as an acting take.
    solve(result, root.copy(), t.R["Pelvis"], target, orient, poles, polish=False)
    delta = result.at("Pelvis") - root
    # The other joints keep their absolute actor-space orientations.
    for k in t.parents:
        if k != "Pelvis" and not k.startswith(("Thigh", "Shin", "Foot")):
            result.place(k, t.R[k])
    result.case[:, :3, 3] += mul(t.world[:, :3, :3], delta)
    return result


def norms(x):
    return np.linalg.norm(x, axis=-1)


def timing_only(t, soles, src, u):
    """Prolong a trailing support only on the first frame of a weight transfer."""
    R = t.world[:, :3, :3]
    path = mul(R.transpose(0, 2, 1), t.world[:, :3, 3])
    candidate = deepcopy(t)
    alt = reorient(src, u)
    plant = gaps(t, soles) < 0.003
    baseline = gaps(t, soles)
    targets = {}
    poles = {}
    ori = {}
    for i, s in enumerate(SIDES):
        name = "Foot" + s
        v = t.at(name).copy()
        r = t.R[name].copy()
        contact = plant[i].copy()
        receive = plant[1 - i, :N] & ~np.r_[True, plant[1 - i, : N - 1]]
        release = ~plant[i, :N] & np.r_[False, plant[i, : N - 1]]
        shared = (alt[s][3] < 0.003) & (alt[SIDES[1 - i]][3] < 0.003)
        allow = receive & release & shared
        if not np.all(baseline[i, :N][allow] < 0.015):
            raise ValueError("Would pull a very high toe down")
        contact[:N] |= allow
        pivot = soles[t.who + s]
        ids = np.where(allow)[0]
        weights = np.zeros(t.F)
        # Lead's rigid shoe needs a little more heel rise than the flexible
        # 27-joint source. Ease into the turn and keep the tibia off full extension.
        for k in ids:
            weights[k - 2 : k + 2] = [0.05, 0.36, 1, 0.19]
        r = r @ xr(np.deg2rad(2.65) * weights)
        xy0 = v[:, :2].copy()
        v[:, :2] = anchor_xy(v[:, :2] + path[:, :2], r, pivot, contact) - path[:, :2]
        # Let the local pivot correction decay over the next four swing frames.
        weight = np.ones(t.F)
        for k in ids:
            until = k + 1
            while until < len(weight) and not contact[until]:
                until += 1
            if until - k < 5:
                raise ValueError("Swing interval too short")
            weight[k + 1 : until] = 0
            weight[k + 1 : k + 5] = [0.75, 0.43, 0.20, 0.06]
        v[:, :2] = xy0 + weight[:, None] * (v[:, :2] - xy0)
        heights = baseline[i].copy()
        heights[ids] = 0.00075
        v[:, 2] = floor(t) - (r[:, 2] @ pivot.T).min(1) + heights
        targets[s] = v
        ori[s] = r
        poles[s] = t.at("Shin" + s) - t.at("Thigh" + s)
    solve(candidate, t.at("Pelvis").copy(), t.R["Pelvis"], targets, ori, poles, polish=False)
    if norms(candidate.at("Pelvis") - t.at("Pelvis")).max() > 1.0e-7:
        raise ValueError("Upper body would slip")
    # Apply only swing, not a new axial twist. Keep the original bind axes
    # whenever an ankle stays on its original mark.
    for s in SIDES:
        hip, knee, ankle = ("Thigh" + s, "Shin" + s, "Foot" + s)
        for a, b in [(hip, knee), (knee, ankle)]:
            old = t.at(b) - t.at(a)
            new = candidate.at(b) - candidate.at(a)
            candidate.place(a, aim(old, new) @ t.R[a])
        candidate.place(ankle, ori[s])
        if norms(candidate.at(ankle) - targets[s]).max() > 1e-6:
            raise ValueError("Unstable swing axis")
    for n in t.parents:
        if not np.allclose(t.R[n][64:], candidate.R[n][64:], rtol=0, atol=1e-6):
            raise ValueError(("Changed the final approach", n))
    if (
        max(
            norms(candidate.world_at(n) - t.world_at(n)).max()
            for n in ("Wrist.L", "Wrist.R", "Chest", "Skull")
        )
        > 1.0e-7
    ):
        raise ValueError("Shifting the performance")
    return candidate


def metrics(t, soles, reference):
    clearance = gaps(t, soles)[:, :N]
    contact = clearance < 0.003
    slip = []
    angles = []
    flexion = []
    acc = []
    feet = []
    knees = []
    for j, s in enumerate(SIDES):
        pos = t.world_at("Foot" + s)[:N]
        r = t.world[:N, :3, :3] @ t.R["Foot" + s][:N]
        verts = soles[t.who + s]
        k = np.argmin(r[:, 2] @ verts.T, axis=1)
        pivot = verts[k[:-1]]
        delta = np.diff(pos, axis=0) + mul(np.diff(r, axis=0), pivot)
        stay = contact[j, 1:] & contact[j, :-1]
        slip.extend((norms(delta[stay, :2]) * 1e3).tolist())
        m = t.R["Shin" + s][:N]
        change = Rotation.from_matrix(m[1:] @ m[:-1].transpose(0, 2, 1)).magnitude()
        angles.extend(np.rad2deg(change))
        delta_rot = np.rad2deg(
            Rotation.from_matrix(m[1:] @ m[:-1].transpose(0, 2, 1)).as_rotvec()
        )
        acc.extend(norms(np.diff(delta_rot, axis=0)))
        feet.extend(1000 * norms(pos - reference.world_at("Foot" + s)[:N]))
        knees.extend(
            1000 * norms(t.world_at("Shin" + s)[:N] - reference.world_at("Shin" + s)[:N])
        )
        v = t.at("Shin" + s) - t.at("Thigh" + s)
        w = t.at("Foot" + s) - t.at("Shin" + s)
        flexion.extend(np.degrees(np.arccos(np.clip((unit(v) * unit(w)).sum(-1), -1.0, 1.0)))[:N])
    y = t.world_at("Pelvis")[:N, 2]
    case = t.case[:N, :3, 3] - t.world_at("Wrist.R")[:N]
    ref = reference.case[:N, :3, 3] - reference.world_at("Wrist.R")[:N]
    if np.min(clearance) < -1e-6 or norms(case - ref).max() > 1e-6:
        raise ValueError("Floor or handle contact broken")
    return dict(
        contacts=int(contact.sum()),
        double=int((contact.sum(0) == 2).sum()),
        flight=int((contact.sum(0) == 0).sum()),
        pairs=len(slip),
        sole_shift_mm=dict(
            zip(
                ("median", "p95", "max"),
                [round(v, 4) for v in np.percentile(slip, [50, 95, 100])],
            )
        ),
        shin_deg_per_frame_peak=round(max(angles), 3),
        shin_accel_p95=round(np.percentile(acc, 95), 3),
        max_ankle_shift_mm=round(max(feet), 2),
        max_knee_shift_mm=round(max(knees), 2),
        shared_frames=(np.flatnonzero(contact.sum(0) == 2) + 1).tolist(),
        knee_deg_range=np.round([min(flexion), max(flexion)], 3).tolist(),
        drop_mm=round(1000 * max(reference.world_at("Pelvis")[:N, 2] - y), 2),
        clearance_min_mm=round(clearance.min() * 1000, 3),
        hip_span_mm=round(1000 * np.ptp(y), 2),
    )


def experiment(work, examples):
    t = load(source(work, "23", "Lead"), work / "layers")
    with np.load(work / "soles.npz") as z:
        soles = {t.who + s: z[t.who + s] for s in SIDES}
    g = cycle(examples)
    marks = support(t, soles)
    default = np.arange(N) * 30 / (FPS * 32)
    matched = np.interp(np.arange(N), marks, np.arange(len(marks)) * 0.5)
    versions = {"film": t}
    for label, timing, lock in [
        ("default", default, False),
        ("timed", matched, False),
        ("anchored", matched, True),
    ]:
        versions[label] = transfer(t, soles, g, timing, lock)
    versions["handover"] = timing_only(t, soles, g, matched)
    reports = {k: metrics(v, soles, t) for k, v in versions.items()}
    if reports["handover"]["shared_frames"] != (marks[1:] + 1).tolist():
        raise ValueError("Unexpected support timing")
    for name in ("film", "anchored", "handover"):
        if reports[name]["sole_shift_mm"]["max"] >= 0.01:
            raise ValueError("Check the moving ground pivot for " + name)
    return (
        dict(
            source=UPSTREAM,
            source_zero_based_mix_onset=g[3],
            shot="23",
            frames=[1, N],
            fps=25,
            landing_frames=(marks + 1).tolist(),
            cadence=round(60 * (len(marks) - 1) * FPS / (N - 1), 2),
            gait_cadence=60 * 30 / 16,
            route_m=round(float(t.world[N - 1, 0, 3] - t.world[0, 0, 3]), 4),
            metrics=reports,
            inputs={
                f: hashlib.sha256(p.read_bytes()).hexdigest()
                for f, p in {
                    "walk.bvh": examples / "walk.bvh",
                    "walk.csv": examples / "walk.csv",
                    "mix.csv": examples / "mix.csv",
                    "soles.npz": work / "soles.npz",
                    "23-Lead.npz": work / "layers/bakes/23-Lead.npz",
                }.items()
            },
        ),
        versions,
        soles,
    )


def render_viewer(report, versions, soles, dest):
    from rig_view import encode

    probes = {}
    for name, t in versions.items():
        view = encode(t, soles)
        view = {k: v[:N] for k, v in view.items()}
        pivots = []
        for s in SIDES:
            shoe = t.R["Foot" + s][:N]
            v = soles[t.who + s]
            ids = np.argmin(shoe[:, 2] @ v.T, axis=1)
            p = t.at("Foot" + s)[:N] + mul(shoe, v[ids])
            pivots.append(np.stack([-p[:, 1], p[:, 0], p[:, 2]], axis=-1))
        view["pivots"] = np.rint(1000 * np.stack(pivots, axis=1)).astype(int).tolist()
        probes[name] = view
    lead = versions["film"]
    travel = 1000 * norms(lead.world[:N, :2, 3] - lead.world[0, :2, 3])
    data = dict(
        travel=travel.round().astype(int).tolist(), takes=probes, metrics=report["metrics"]
    )
    tpl = Path(__file__).with_suffix(".template").read_text()
    dest.write_text(
        tpl.replace("__POSE_DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False))
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("work", "examples", "dest"):
        p.add_argument(k, type=Path)
    o = p.parse_args()
    report, versions, soles = experiment(o.work, o.examples)
    o.dest.mkdir(exist_ok=True, parents=True)
    (o.dest / "gait-23.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    render_viewer(report, versions, soles, o.dest / "kanpai-gait-23.html")
    print("23 Lead support preview", o.dest)

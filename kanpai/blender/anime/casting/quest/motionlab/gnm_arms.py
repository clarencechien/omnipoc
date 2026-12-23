"""Check character proportions and forearm twist against GNM Body v4.

Record just the two arms at the eleven authored beats in Blender, then run the
official Google NumPy model outside Blender. No generated skin or model weights
are needed by the production rig.
"""

from pathlib import Path
import argparse
import hashlib
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]

CODE = "69a73d4e70c0daacdb2af9e71cc8e52260868781"
WEIGHTS = "8d61589a34a9d2edbaf29a36bf280421f3aab632"
DIGEST = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
KEYS = ("shoulder_span", "upper_arm", "forearm")


def norm(x):
    return np.linalg.norm(x, axis=-1)


def record(work):
    from motion_guide import Q
    import applause
    from joints import twist
    import celebrate

    applause.install()
    take = celebrate.birthday(work, "27")
    i = np.asarray(take.impacts) - 1
    take.audit()
    result = dict(shot=take.shot, who=take.who, impacts=list(take.impacts), arms={})
    for tag in [".R", ".L"]:
        p, e, w = (take.world_at(name + tag)[i] for name in ["Arm", "Forearm", "Wrist"])
        # solve_arm distributes 29% to the forearm and 88% to its distal part.
        # Read the relative rotation in local actor coordinates.
        axis = take.at("Wrist" + tag) - take.at("Forearm" + tag)
        relative = twist(take.R["Forearm" + tag], take.R["Twist" + tag], axis)[i]
        result["arms"][tag[-1]] = {
            "shoulder_elbow_wrist_m": np.stack([p, e, w], axis=1).round(8).tolist(),
            "applied_roll_deg": np.rad2deg(relative / (0.88 - 0.29)).round(4).tolist(),
        }
    return result


def dimensions(model):
    from sizing import CHART

    v = model()
    height = float(np.ptp(v[:, 1]))
    p = {str(k): v.astype(float) for k, v in zip(model.joint_names, model.template_joint_positions)}
    lengths = np.array(
        [norm(p["right_arm"] - p["left_arm"])]
        + [
            np.mean([norm(p[s + a] - p[s + b]) for s in ("left_", "right_")])
            for a, b in [("arm", "elbow"), ("elbow", "hand")]
        ]
    )
    profiles = {}
    for who, c in CHART.items():
        a = c.unit * np.array(
            [2 * c.shoulder[0], norm(c.elbow - c.shoulder), norm(c.wrist - c.elbow)]
        )
        g = lengths * (c.height / height)
        profiles[who] = dict(
            height_m=c.height,
            cast_mm=(a * 1000).round(2).tolist(),
            template_at_cast_height_mm=(g * 1000).round(2).tolist(),
            difference_pct=((a / g - 1) * 100).round(2).tolist(),
        )
    return height, lengths, profiles


def substitute(observations, height, lengths, profiles):
    who = observations["who"]
    profile = profiles[who]
    scaled = lengths[1:] * (profile["height_m"] / height)
    tracks = {}
    for side, info in observations["arms"].items():
        points = np.array(info["shoulder_elbow_wrist_m"])
        bones = np.diff(points, axis=1)
        actual = norm(bones)
        if not np.allclose(actual * 1000, profile["cast_mm"][1:], atol=0.03, rtol=0):
            raise ValueError("Mismatched world scale or bone lengths")
        # Keep the cast's own joint centres and directions. Only replace the
        # two arm lengths. Do not retarget, alter wrist roll or apply IK.
        predicted = points[:, 0] + ((scaled / actual)[..., None] * bones).sum(1)
        tracks[side] = (points[:, 2], predicted)
    distances = np.array([norm(r - l) for r, l in zip(tracks["R"], tracks["L"])]) * 1000
    delta = np.concatenate([norm(b - a) for a, b in tracks.values()]) * 1000
    return dict(
        shot=observations["shot"],
        who=who,
        frames=observations["impacts"],
        original_wrist_spacing_mm=distances[0].round(2).tolist(),
        swapped_wrist_spacing_mm=distances[1].round(2).tolist(),
        mean_abs_spacing_change_mm=round(float(np.abs(np.diff(distances, axis=0)).mean()), 2),
        mean_single_wrist_shift_mm=round(float(delta.mean()), 2),
        peak_single_wrist_shift_mm=round(float(delta.max()), 2),
    )


def save(filename, result):
    filename.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__" and "--" in sys.argv:
    parser = argparse.ArgumentParser(description="Record the arm measurements in Blender")
    parser.add_argument("work", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    save(args.work / "beat-arms.json", record(args.work))


def section(points, faces, center, axis, radius=0.085, *, contour=False):
    """Area of a closed triangle-plane section in square metres.

    Limit the cut to the local arm to exclude other limbs. Stitch edges by
    source vertex IDs. Reject open chains, multiple loops and zero areas.
    """
    axis = np.asarray(axis, dtype=float)
    axis = axis / norm(axis)
    local = points - center
    offset = local @ axis
    side = offset[faces] > 0
    cut = faces[np.any(side, axis=1) & ~np.all(side, axis=1)]
    cut = cut[(norm(local[cut]).min(axis=1) < radius)]
    crossing = {}
    adjacent = {}
    for tri in cut:
        ends = []
        for j in range(3):
            a, b = sorted((tri[j], tri[(j + 1) % 3]))
            if (offset[a] > 0) == (offset[b] > 0):
                continue
            key = (a, b)
            if key not in crossing:
                t = offset[a] / (offset[a] - offset[b])
                crossing[key] = local[a] + t * (local[b] - local[a])
            ends.append(key)
        a, b = ends
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)
    if not adjacent or any(len(links) != 2 for links in adjacent.values()):
        raise ValueError("Open or missing section")
    start = next(iter(adjacent))
    path = [start]
    while True:
        a, b = adjacent[path[-1]]
        successor = b if len(path) > 1 and a == path[-2] else a
        if successor == start:
            break
        if successor in path:
            raise ValueError("Branch in contour")
        path.append(successor)
    if len(path) != len(adjacent):
        raise ValueError("Extra components")
    xy = np.array([crossing[k] for k in path])
    area = float(abs(np.cross(xy, np.roll(xy, -1, axis=0)).sum(0) @ axis) * 0.5)
    if not (area > 1e-10 and np.isfinite(area) and norm(xy).max() < radius):
        raise ValueError("Invalid contour")
    if contour:
        direction = np.eye(3)[np.argmin(np.abs(axis))]
        v = np.cross(axis, direction)
        v = v / norm(v)
        u = np.cross(v, axis)
        return area, xy @ np.stack([u, v], axis=1)
    return area


def twist_test(m, observations):
    plain = m.without_helper_joints()
    samples = np.arange(10, 101, 5, dtype=float) / 100
    tests = {}
    for key, side in [("L", "left"), ("R", "right")]:
        a = list(m.joint_names).index(side + "_elbow")
        b = list(m.joint_names).index(side + "_hand")
        p, q = m.template_joint_positions[[a, b]].astype(float)
        axis = (q - p) / norm(q - p)
        centers = p + samples[:, None] * (q - p)
        angles = observations["arms"][key]["applied_roll_deg"]
        extreme = int(np.argmax(np.abs(angles)))
        values = [0.0, angles[extreme], float(np.copysign(90.0, angles[extreme]))]
        rotation = np.zeros((len(values), m.num_joints, 3), np.float32)
        rotation[:, b, :] = np.deg2rad(values)[:, None] * (
            m.bone_aligned_template_joint_orientations[b].T @ axis
        )
        if not np.allclose(
            m.bone_aligned_to_world_aligned_rotations(rotation)[:, b],
            np.deg2rad(values)[:, None] * axis,
            atol=1e-5,
        ):
            raise ValueError("Wrong axis convention")
        groups = {}
        for name, model in [("collapsed", plain), ("distributed", m)]:
            surface = model(rotations=rotation)
            # Cull triangles outside the union of the measurement spheres.
            mid = 0.5 * (q + p)
            close = norm(surface - mid).min(0) < (0.5 * norm(q - p) + 0.085)
            faces = model.triangles[close[model.triangles].any(1)]
            areas = np.array([[section(v, faces, c, axis) for c in centers] for v in surface])
            groups[name] = areas
        if not np.allclose(groups["collapsed"][0], groups["distributed"][0], atol=1e-8, rtol=1e-5):
            raise ValueError("Neutral sections disagree")
        tests[key] = dict(
            fractions_from_elbow=samples.tolist(),
            peak_frame=observations["impacts"][extreme],
            beats_roll_deg=angles,
            test_roll_deg=values,
            neutral_mm2=(groups["collapsed"][0] * 1e6).round(2).tolist(),
            retained_area_pct={k: (100 * v / v[0]).round(2).tolist() for k, v in groups.items()},
        )
    return tests


def run(body_path, work):
    from gnm.shape import gnm_numpy

    with body_path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError("Expected the Google GNM v4.0 body archive")
    m = gnm_numpy.GNM.from_custom_file(str(body_path))
    if m.num_joints != 64 or m.deformation_rig is None or len(m.deformation_rig.joint_names) != 88:
        raise ValueError("Expected 64 controls and 88 deformation joints")
    obs = json.loads((work / "beat-arms.json").read_text())
    height, base, profiles = dimensions(m)
    return dict(
        source={
            "google/GNM": CODE,
            "google/gnm-v4": WEIGHTS,
            "v4_0/gnm_body.npz": DIGEST,
            "license": "Apache-2.0",
        },
        order=list(KEYS),
        template_height_m=round(height, 5),
        template_mm=(base * 1000).round(2).tolist(),
        characters=profiles,
        substitute_arm_lengths_only=substitute(obs, height, base, profiles),
        isolated_template_forearm_roll=twist_test(m, obs),
    )


if __name__ == "__main__" and "--" not in sys.argv:
    parser = argparse.ArgumentParser(
        description="Measure GNM Body v4 proportions and isolated twists"
    )
    parser.add_argument("work", type=Path)
    parser.add_argument("body", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = run(args.body, args.work)
    save(args.output, result)
    print("Arm lengths only", result["substitute_arm_lengths_only"])
    for k, arm in result["isolated_template_forearm_roll"].items():
        for name, series in arm["retained_area_pct"].items():
            print(
                k,
                name,
                "min",
                np.min(series, axis=1),
                "mean",
                np.mean(series, axis=1).round(2),
                "at wrist",
                np.array(series)[:, -1],
            )

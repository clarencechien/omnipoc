"""Numerical checks for 28d. Run with Python after the Blender surface probes."""

import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

import izakaya_audit as audit
from grip_load import MU, GLASS_KG, DENSITY, PATCHES, wrench, frame
from grip_motion import take, ACCENT
from grip_muscles import MUSCLES
from izakaya_lens import ALL
from izakaya_motion import take as previous, wrist_angles
from joints import T, length, mul, aim, twist
from toast_audit import sample


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_forces(data, t):
    """Test the final contact centres, independently of the last fitting step."""
    w = wrench(t)
    if (
        list(data["patches"]) != list(PATCHES)
        or list(data["labels"]) != list(MUSCLES)
        or not np.isclose(w.mass, float(data["mass"]))
    ):
        raise ValueError("Wrong grip model")
    shapes = dict(
        normal=(7,),
        vectors=(7, 3),
        contacts=(7, 3),
        centers=(7, 3),
        target=(3,),
        torque=(3,),
        areas=(7,),
        pressure_drive=(7,),
        contraction=(4,),
        lam=(4,),
        expansion=(4,),
        skin=(4,),
        push=(7,),
        opposition_bulge=(),
    )
    for key, shape in shapes.items():
        array = data["area_drive" if key == "pressure_drive" else key]
        if array.shape != (t.F, *shape) or not np.isfinite(array).all():
            raise ValueError((t.who, key, "invalid samples"))
    iterations = np.asarray(data["iterations"])
    if (
        iterations.ndim != 1
        or not iterations.size
        or not np.isfinite(iterations).all()
        or np.any(iterations < 0)
        or not np.isfinite(data["radius"])
        or data["radius"] <= 0
    ):
        raise ValueError((t.who, "invalid patch radius or force fit"))
    np.testing.assert_allclose(w.force, data["target"], rtol=0, atol=1.0e-7)
    np.testing.assert_allclose(w.moment, data["torque"], rtol=0, atol=1.0e-7)
    np.testing.assert_allclose(data["lam"] * data["expansion"] ** 2, 1.0, rtol=0, atol=1.0e-10)
    # Use the measured patch locations after the final deformation,
    # including tangential slip, to compute the residual about the post.
    v = data["vectors"]
    centers = data["centers"]
    fit = data["contacts"]
    local = mul(T(frame(fit)), v)
    f = data["normal"]
    np.testing.assert_allclose(f, local[..., 0], atol=1.0e-7)
    np.testing.assert_allclose(length(centers[..., :2]), float(data["radius"]), atol=1.0e-6)
    slip = length(local[..., 1:]) / (MU * f)
    residual = length(v.sum(1) - w.force)
    torque = length(np.cross(centers * 0.001, v).sum(1) - w.moment)
    area = data["areas"]
    correlation = np.array([np.corrcoef(x, y)[0, 1] for x, y in zip(f.T, area.T)])
    if (
        np.min(f) <= 0
        or np.ptp(f, axis=0).min() < 0.5
        or np.min(area) < 8
        or np.ptp(area, axis=0).min() < 1
        or not np.isfinite(correlation).all()
        or np.min(correlation) < 0.75
        or slip.max() > 1.00001
        or residual.max() > 1.0e-5
        or torque.max() > 0.002
        or length(fit - centers).max() > 0.08
        or data["iterations"][-1] > 0.035
    ):
        raise ValueError((t.who, "invalid contact or force balance"))
    if (
        np.min(data["lam"]) < 0.80
        or np.max(data["lam"]) > 1.0
        or np.min(np.ptp(data["contraction"], axis=0)) < 0.16
        or np.min(np.ptp(data["skin"][:, [0, 2]], axis=0)) < 0.07
    ):
        raise ValueError((t.who, "missing muscle motion"))
    for key, limit in [
        ("skin_step", 0.20),
        ("skin_d2", 0.07),
        ("vertex_step", 0.35),
        ("vertex_d2", 0.12),
    ]:
        shape = (t.F - (1 if key.endswith("step") else 2),)
        v = data[key]
        if v.shape != shape or not np.isfinite(v).all() or not 0 < np.max(v) < limit:
            raise ValueError((t.who, key, "discontinuous vertex motion"))

    def limits(q):
        return np.round([q.min(0), q.max(0)], 4).tolist()

    return dict(
        kg=round(w.mass, 5),
        radius_mm=round(float(data["radius"]), 4),
        normal_N=limits(f),
        area_mm2=limits(area),
        area_force_correlation=correlation.round(4).tolist(),
        skin_mm=limits(data["skin"]),
        post_correction_mm=limits(data["push"]),
        shortening_percent=limits((1 - data["lam"]) * 100),
        peak_friction_fraction=round(float(slip.max()), 6),
        peak_force_residual_N=float(residual.max()),
        peak_moment_residual_Nm=round(float(np.max(torque)), 8),
        fit_mm=round(float(length(fit - centers).max()), 6),
        fit_N=data["iterations"].tolist(),
        peak_correction_step_mm=round(float(data["skin_step"].max()), 5),
        peak_correction_second_difference_mm=round(float(data["skin_d2"].max()), 5),
        peak_surface_step_mm=round(float(data["vertex_step"].max()), 5),
        peak_surface_second_difference_mm=round(float(data["vertex_d2"].max()), 5),
        peak_thumb_recovery_mm=round(float(data["opposition_bulge"].max()), 5),
    )


def pose_series(t, tag):
    fore = t.at("Wrist" + tag) - t.at("Forearm" + tag)
    hand = t.R["Wrist" + tag]
    tail = "Twist" + tag
    aligned = aim(mul(hand, t.bone(tail)), fore) @ hand
    residual = np.rad2deg(np.unwrap(twist(t.R[tail], aligned, fore)))
    m = sample(t, tag)
    return (
        np.column_stack(
            (
                wrist_angles(t, tag)[0],
                residual,
                m["shoulder_rise_mm"],
                m["shoulder_advance_mm"],
                m["elbow_flex_deg"],
                m["cup_tilt_deg"],
                m["rim_acceleration_m_s2"],
            )
        )
        .round(4)
        .tolist()
    )


def tracks(work, cache, name):
    t = take(work, name)
    old = previous(work, name)
    (tag,) = t.props
    path = cache / (name + "-pads.npz")
    with np.load(cache / (name + "-load.npz")) as z:
        data = {k: z[k] for k in z.files}
    with np.load(path) as p:
        if (
            str(data["signature"]) != str(p["signature"])
            or len(p["offsets"]) != t.F
            or not np.array_equal(data["contacts"], p["contacts"])
        ):
            raise ValueError("Load and skin keys differ")
    info = check_forces(data, t)
    info.update(signature=str(data["signature"]), sha256=sha(path))
    stream = dict(
        accent=ACCENT[name],
        side=tag,
        current=pose_series(t, tag),
        previous=pose_series(old, tag),
        normal_N=data["normal"].round(3).tolist(),
        area_mm2=data["areas"].round(3).tolist(),
        post_mm=data["centers"].round(3).tolist(),
        contact_N=data["vectors"].round(3).tolist(),
        muscles_pct=((1 - data["lam"]) * 100).round(3).tolist(),
        skin_mm=data["skin"].round(4).tolist(),
    )
    return info, stream


def shutters(folder, entries):
    checks = {}
    for phase, offset in (("open", -0.175), ("close", 0.175)):
        boxes = {}
        reports = {}
        for name in ALL:
            source = folder / (name + "-" + phase + ".json")
            row = json.loads(source.read_bytes())
            parent = entries[name]
            audit.validate(row, parent["face"])
            for key in (
                "actor",
                "side",
                "cloth",
                "revised",
                "previous",
                "matrix_error",
                "signature",
                "shutter",
                "skin_mm",
                "muscle_collider_peak_mm",
            ):
                if row[key] != parent[key]:
                    raise ValueError(("Mixed shutter sample", phase, name, key))
            if row["shutter"] != 126.0 or row["offset"] != offset:
                raise ValueError((phase, "wrong shutter"))
            boxes[name] = np.load(source.with_suffix(".npy")).reshape(146, 3, 2, 3)
            reports[name] = row["surface"]
        checks[phase] = dict(
            offset=offset,
            surfaces=reports,
            cups=audit.spacing(boxes, False),
            cups_vs_arms=audit.spacing(boxes, True),
        )
    return checks


def inspect(work, cache, production=None):
    with patch.object(audit, "take", take):
        result = audit.geometry(work, cache)
    dataset = dict(
        fps=25,
        frames=146,
        patches=PATCHES,
        muscles=MUSCLES,
        actors={},
        pose=(
            "bend_deg",
            "twist_deg",
            "rise_mm",
            "advance_mm",
            "elbow_deg",
            "tilt_deg",
            "acceleration_m_s2",
        ),
    )
    result.update(
        patches=PATCHES,
        muscles=MUSCLES,
        friction=MU,
        glass_kg=GLASS_KG,
        liquid_kg_m3=DENSITY,
        model="Inverse dynamics of an equivalent filled cylinder. Seven compliant patches, near-contact area sampled between 0.15 and 0.52 mm from the post. Estimated animation loads, not measured grip forces.",
        tissue="Peak pre-contact skin displacement per region, measured on the subdivided cage. Longitudinal contraction and transverse expansion conserve idealized belly volume, not whole-hand volume.",
        areas_of_skin=("forearm", "wrist", "palm", "fingers"),
        reference="kanpai-izakaya-720p.mp4 is the previous version. The original field refers to the earlier toast blocking.",
        exposure_samples=3 * 146 * len(ALL),
    )
    for name, entry in result["actors"].items():
        load, stream = tracks(work, cache, name)
        t = previous(work, name)
        side = entry["side"]
        entry["previous_grip"] = audit.movement(t, side)
        for key in ("peak_bend_deg", "peak_twist_deg", "peak_bend_step_deg"):
            if entry["hands"]["grip"][key] >= entry["previous_grip"][key]:
                raise ValueError((name, key, "unexpected wrist response"))
        if (
            entry["signature"] != load["signature"]
            or entry["offset"] != 0
            or entry["revised"]["peak_rim_acceleration_m_s2"]
            >= entry["previous"]["peak_rim_acceleration_m_s2"]
            or entry["revised"]["peak_shoulder_rise_mm"]
            >= entry["previous"]["peak_shoulder_rise_mm"]
            or entry["revised"]["peak_wrist_in_handle_space_mm"] > 0.001
            or entry["muscle_collider_peak_mm"] <= 0
        ):
            raise ValueError((name, "stage motion or cache"))
        entry["load"] = load
        dataset["actors"][name] = stream
    result["shutter_samples"] = shutters(cache / "validation", result["actors"])
    if production is not None:
        result["photography"] = audit.photography(production)
        spec = result["photography"]["settings"]
        if (
            spec["pads"] != {n: v["load"]["sha256"] for n, v in result["actors"].items()}
            or spec["shutter"] != 126.0
            or spec["samples"] != 48
            or spec["passes"] != 10
        ):
            raise ValueError("Different cache or render settings")
        for name, digest in spec["scripts"].items():
            if name.startswith("grip_") and sha(Path(__file__).with_name(name)) != digest:
                raise ValueError(("Source differs from film", name))
    return result, dataset


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "cache", "report", "tracks"):
        p.add_argument(key, type=Path)
    p.add_argument("--photography", type=Path)
    args = p.parse_args()
    report, dataset = inspect(args.work, args.cache, args.photography)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    args.tracks.write_text(json.dumps(dataset, separators=(",", ":"), allow_nan=False) + "\n")
    print("Checked", report["exposure_samples"], "actor/exposure samples")

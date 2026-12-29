"""A 30a lower-body study on Lead alone. It leaves the released walk intact.

Solve left/right hip heights jointly with a contact-timed load response.
The shoe targets, soles, stride times, global line and upper-body rotations
are inherited from the production take. All new bakes go to a study folder.
"""

import argparse
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares

from apply_take import archive, load, save, source_digest
from motion_guide import source
from joints import aim, around, mul, unit, zr, angle
from plant import gaps, solve
from stride_group import COUNT, SHOT, SIDES, THRESHOLD, metrics
from stride_rhythm import observe

M = Path(__file__).resolve().parent


def contacts(mask):
    """Interpolate gait phase between actual shoe contacts (one unit per step)."""
    if mask.shape != (2, COUNT) or not mask.any(axis=0).all():
        raise ValueError("Expected an unbroken walk")
    pairs = []
    for j in range(len(SIDES)):
        for k in np.flatnonzero(np.diff(mask[j].astype("i")) > 0) + 1:
            pairs.append((k, 1 if j == 0 else -1))
    pairs.sort()
    if len(pairs) < 2:
        raise ValueError("Need alternating support")
    starts, sign = np.array(pairs).T
    if np.any(np.diff(sign) == 0) or np.any(np.diff(starts) < 2):
        raise ValueError("Missed step")
    stride = np.median(np.diff(starts))
    times = np.arange(COUNT)
    phase = np.interp(times, starts, np.arange(len(starts)))
    # A trimmed take can start or end more than one nominal step from a contact.
    phase += np.minimum(0, times - starts[0]) / stride
    phase += np.maximum(0, times - starts[-1]) / stride
    return starts, sign[0], phase


def loading(t, k, sgn, u):
    """Fit the two hip sockets in mm, then convert to a root and pelvic roll.

    The two unknowns per frame let the swinging hip dip as the other leg takes
    the weight. The angle and pitch penalties use the sagittal projection as
    a proxy. Audit the actual 3D shank and both shoe transforms after IK.
    """
    tilt, depth, delay, brake = 4.1, 7.15, 0.015, 1.6
    lean, price, open_deg = 0.03, 1.2, 8.5
    drive, hold, bar, ease, limit_deg = 13.0, 0.055, 2.4, 1.07, 10.75
    F = t.F
    old = t.at("Pelvis").copy()
    old[:, 1] += drive * 0.001 * np.sin(2.0 * np.pi * (u - hold))
    I = np.eye(F)
    D1, D2, D3 = (np.diff(I, n, axis=0) for n in [1, 2, 3])
    # Mean height and half-difference of the two sockets.
    A0 = np.concatenate([I / 2, I / 2], axis=1)
    A1 = np.concatenate([I / 2, -I / 2], axis=1)
    original = t.R["Pelvis"]
    yaw = np.unwrap(np.arctan2(original[:, 1, 0], original[:, 0, 0]))
    small = gaussian_filter1d(yaw, 6.0, mode="nearest")
    heading = -sgn * np.deg2rad(open_deg) * np.cos(np.pi * u) + 0.3 * small
    u0 = zr(heading - yaw) @ original
    L = 1000 * (t.rest["Thigh.L"][0] - t.rest["Pelvis"][0])[0]
    g = 1000 * t.world_at("Pelvis")[:, 2]
    legs = []
    limits = []
    for j, s in enumerate(SIDES):
        a, b = "Thigh" + s, "Shin" + s
        A, B = t.L(a) * 1000, t.L(b) * 1000
        hip = old + mul(u0, t.rest[a][0] - t.rest["Pelvis"][0])
        rel = 1000 * (hip - t.at("Foot" + s))
        height = rel[:, 2]
        sq = np.sum(rel[:, :2] ** 2, axis=1) - A * A - B * B
        den = 2 * A * B
        reach = den * np.cos(np.deg2rad(limit_deg)) - sq
        if min(reach) <= 0:
            raise ValueError("Step exceeds usable leg length")
        limit = np.sqrt(reach) - height
        legs.append((height, sq, den, A, B, -rel[:, 1]))
        limits.append(limit)
    limit = np.concatenate(limits)
    height = (0.63 * g + 0.37 * (g + np.minimum(*limits)))[k]
    bias = 0.46 * height + 0.54 * np.median(height)
    # Periodic reference at nominal 12-frame spacing, retimed by contacts.
    shape = CubicSpline(
        np.arange(13) / 12, [0, -4.5, -4, 3, 14, 24, 31, 33, 32, 28, 18, 8, 0], bc_type="periodic"
    )
    target = np.interp(u, np.arange(len(k)), bias) + shape((u - delay) % 1) - g
    roll = L * np.deg2rad(tilt) * sgn * np.sin(np.pi * (u + lean))
    fit = np.vstack(
        [
            A0,
            0.9 * D2 @ A0,
            1.15 * ease * D3 @ A0,
            price * A1,
            2.5 * D1 @ A1,
            3.8 * ease * D2 @ A1,
            2.0 * ease * D3 @ A1,
        ]
    )
    dst = np.r_[
        target,
        -0.9 * D2 @ g,
        -1.15 * ease * D3 @ g,
        price * roll,
        np.zeros((F - 1) + (F - 2) + (F - 3)),
    ]
    for offset, gain in [(1, 0.77), (2, 1.0)]:
        ix = k[k < F - offset]
        delta = I[ix] - I[ix + offset]
        fit = np.vstack([fit, 5.0 * delta @ A0])
        dst = np.r_[dst, 5.0 * (gain * depth - delta @ g)]

    # Analytic derivative of knee flexion and lower-leg pitch with respect to socket height.
    def data(x):
        vals = [fit @ x - dst]
        deriv = [fit]
        for j, (height, sq, den, A, B, fore) in enumerate(legs):
            h = height + x[j * F : (j + 1) * F]
            cosine = (sq + h * h) / den
            theta = np.rad2deg(np.arccos(cosine))
            dt = -np.rad2deg(2 * h / (den * np.sqrt(1 - cosine**2)))
            C = brake * np.vstack([D1 * 0.22, D2 * 0.62, D3 * 0.47])
            res = [C @ theta]
            jac = [C * dt]
            a2 = sq + A * A + B * B + h * h
            ca = (a2 + B * B - A * A) / (2 * B * np.sqrt(a2))
            psi = np.degrees(np.arctan2(fore, h) + np.arccos(ca))
            da = -fore / (fore * fore + h * h) - (a2 - B * B + A * A) * h / (
                2 * B * a2**1.5 * np.sqrt(1 - ca * ca)
            )
            C = brake * np.vstack([D2 * 3.7, D3 * 1.8])
            res.append(C @ psi)
            jac.append(C * np.degrees(da))
            for en, threshold, penalty in [(D1, 6.9, 1.2), (D2, 2.25, 1.7), (D3, 1.7, 0.85)]:
                d = en @ psi
                cap = np.maximum(0.0, np.abs(d) - threshold)
                res.append(penalty * bar * cap**2)
                jac.append((penalty * bar * 2.0 * np.sign(d) * cap)[:, None] * en * np.degrees(da))
            idx = k[((sgn if j == 0 else -sgn) * (-1) ** np.arange(len(k))) > 0]
            for m, goal, w in [(0, 14.5, 2.1), (2, 24.0, 1.9), (4, 21.0, 1.45), (6, 15.7, 1.5)]:
                a = idx + m
                a = a[a < F]
                res.append(w * (theta[a] - goal))
                jac.append(w * I[a] * dt)
            vals.append(np.concatenate(res))
            deriv.append(np.pad(np.vstack(jac), ((0, 0), (j * F, (1 - j) * F))))
        return np.concatenate(vals), np.vstack(deriv)

    initial = np.minimum(limit - 0.02, np.r_[target + roll, target - roll])
    result = least_squares(
        lambda x: data(x)[0],
        initial,
        jac=lambda x: data(x)[1],
        bounds=(np.full(2 * F, -57.0), limit),
        ftol=2e-6,
        xtol=1e-6,
    )
    if not result.success:
        raise ValueError(result.message)
    root = old.copy()
    root[:, 2] += (A0 @ result.x) * 0.001
    # Solve for an actual pelvic rotation that raises one socket and lowers
    # the other. The transverse axis is almost horizontal in this take.
    r = (A1 @ result.x) / L
    theta = np.arcsin(u0[:, 2, 0]) - np.arcsin(u0[:, 2, 0] + r)
    axis = unit(np.cross([0.0, 0.0, 1.0], u0[:, :, 0]))
    return around(axis, theta) @ u0, root


def study(t, soles):
    if (t.shot, t.who, t.F) != (SHOT, "Lead", COUNT):
        raise ValueError("Expected 30a Lead")
    k, sgn, u = contacts(gaps(t, soles) < THRESHOLD)
    trial = deepcopy(t)
    rr, new = loading(t, k, sgn, u)
    toes = {s: t.at("Foot" + s) for s in SIDES}
    rot = {s: t.R["Foot" + s] for s in SIDES}
    poles = {s: t.at("Shin" + s) - t.at("Thigh" + s) for s in SIDES}
    solve(trial, new, rr, toes, rot, poles, polish=False)
    for n in t.parents:
        if n == "Pelvis" or n.startswith(("Shin", "Thigh", "Foot")):
            continue
        trial.place(n, t.R[n])
    for s in SIDES:
        a, b, d = [part + s for part in ("Thigh", "Shin", "Foot")]
        for h, e in [(a, b), (b, d)]:
            turn = aim(t.at(e) - t.at(h), trial.at(e) - trial.at(h))
            trial.place(h, turn @ t.R[h])
        trial.place(d, t.R[d])
        np.testing.assert_allclose(trial.world_at(d), t.world_at(d), atol=1e-8, rtol=0)
        np.testing.assert_array_equal(trial.R[d], t.R[d])
    trial.audit()
    return trial


def knee(t, tag):
    a, b, c = (t.at(x + tag) for x in ("Thigh", "Shin", "Foot"))
    return np.rad2deg(angle(b - a, c - b))


def review(t, soles, row):
    m = metrics(t, soles)
    pose = source_digest(t)
    response = observe(t, soles, dict(pose=pose, after=m, landings=row["landings"]))
    z = t.world_at("Pelvis")[:, 2] * 1e3
    return dict(
        pose=pose,
        metrics=m,
        response=response,
        knee_deg={s: knee(t, s).round(2).tolist() for s in SIDES},
        height_mm=z.round(3).tolist(),
        peak_vertical_second_difference_mm=round(float(max(abs(np.diff(z, n=2)))), 3),
    )


def run(work, sole_path, out):
    if out.resolve() == work.resolve():
        raise ValueError("Keep the study separate")
    row = json.loads((M / "stride-30a.json").read_text())["production"]["checks"]["group"][
        "actors"
    ]["Lead"]
    t = load(source(work, SHOT, "Lead"), work)
    if source_digest(t) != row["pose"]:
        raise ValueError("Rebuild the released 30a walk")
    if archive(t, out).exists() or (out / "load.json").exists():
        raise FileExistsError(out)
    with np.load(sole_path, allow_pickle=False) as sole:
        soles = dict(sole)
    before = review(t, soles, row)
    trial = study(t, soles)
    after = review(trial, soles, row)
    if before["metrics"] != row["after"] or source_digest(t) != row["pose"]:
        raise ValueError("Unexpected source performance")
    for field in ("double", "flight", "sole_shift_mm"):
        if before["metrics"][field] != after["metrics"][field]:
            raise ValueError("Changed shoe contacts")
    save(trial, out, before["pose"])
    note = dict(shot=SHOT, actor="Lead", fps=25, frames=COUNT, before=before, after=after)
    (out / "load.json").write_text(json.dumps(note, allow_nan=False, indent=2) + "\n")
    return note


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("work", "sole_path", "out"):
        p.add_argument(k, type=Path)
    run(**vars(p.parse_args()))

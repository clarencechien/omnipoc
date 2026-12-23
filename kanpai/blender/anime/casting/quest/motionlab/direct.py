"""Choose plausible in-betweens, then re-impose marks, grips and eyelines."""

import argparse
import json
from pathlib import Path
import time

import numpy as np
from motion_guide import CAST, Mapping, NAMES, source
from soma_bridge import Predictor, FP16, REST, NEUTRAL, REVISION, skeleton
from apply_take import save, source_digest
from joints import T, mul, angle, rotvec, length, lowpass, xr, yr, zr, aim, unit, vec, partial
from players import cross, sweep
from plant import filtered, mix_delta, gaps, step_in, legs

PLANS = {
    "23": (
        (10, 10, 10, 10),
        (11, 9, 11, 9),
        (10, 11, 11, 8),
        (9, 11, 12, 8),
        (11, 11, 10, 8),
        (9, 10, 11, 10),
        (12, 9, 11, 8),
        (10, 9, 12, 9),
    ),
    "30a": ((11, 12), (12, 11), (9, 8, 8), (8, 9, 8), (8, 8, 9), (9, 9, 7), (10, 7, 8), (7, 9, 9)),
}


def candidates(mapping, soles, model):
    """Judge predictions against the artist's timing, before IK."""
    t = mapping.t
    support = 1.0 - sweep(gaps(t, soles).T, 0.002, 0.025)
    choices = []
    for plan in PLANS[t.shot]:
        root, angles, c, log = mapping.predict(model, plan)
        e = abs(c.reshape(t.F, 2, 2).max(2) - support)
        # Align the generated steps with the existing set. A missed or an
        # extra footfall is much more serious than a change in arm swing.
        diff = length(root - t.at("Pelvis"))
        wrist = np.stack(
            [length(rotvec(angles[:, j] @ T(t.R[NAMES[j]]))) for j in (11, 12, 17, 18)]
        )
        speed = np.rad2deg(length(rotvec(angles[1:] @ T(angles[:-1]))))
        score = (
            np.mean(e)
            + 2 * np.mean(diff)
            + 0.12 * np.max(diff)
            + 0.1 * np.mean(wrist)
            + 0.003 * np.quantile(speed[:, :20], 0.98)
        )
        meta = dict(
            tokens=plan,
            cost=round(float(score), 5),
            mean_contact_disagreement=round(float(e.mean()), 4),
            mean_pelvis_offset_mm=round(float(diff.mean() * 1000), 3),
        )
        choices.append((score, meta, root, angles, c, log))
    choices.sort(key=lambda x: x[0])
    _, _, root, angles, c, log = choices[0]
    return root, angles, c, log, [x[1] for x in choices]


def torso(t, original, angles, directed):
    for k, i, gain, cap in (
        ("Lumbar", 1, 0.78, 15),
        ("Chest", 3, 0.82, 17),
        ("Neck", 4, 0.51, 10),
        ("Skull", 6, 0.25, 9),
    ):
        r = mix_delta(original[k], angles[:, i], gain, cap)
        # Subtle weight of the case and a short settling breath. Keep the
        # performed eye direction, blink, lyrics and mouth controls.
        if directed and t.shot == "23":
            f = np.arange(t.F)
            lift = sweep(f, 77, 95) - sweep(f, 97, 114)
            tilt = {"Lumbar": 0.019, "Chest": 0.039, "Neck": 0.021, "Skull": 0.0}[k]
            r = yr(-tilt * (1 - 0.39 * lift)) @ xr(-tilt * lift) @ r
        t.place(k, filtered(r, 2))


def hang_case(t, palm, offset):
    """Damped pendulum driven by the wrist. Rotate hand and bag together.

    For a rectangular case the pivot-to-COM distance is shorter than the
    effective pendulum length. Damping and attenuation represent the grip.
    The rigid handle frame remains unchanged relative to the fingers.
    """
    wrist = t.joint("Wrist.R")
    at = wrist + mul(palm, offset[:, :3, 3] - t.rest["Wrist.R"][0])
    path = mul(t.world[0, :3, :3].T, t.world[:, :3, 3] - t.world[0, :3, 3])
    grip = lowpass(at + path, 3)
    accel = np.gradient(np.gradient(grip, axis=0), axis=0) * 25.0**2
    accel = lowpass(accel[:, :2], 3)
    lever = 0.228 + (0.412**2 + 0.296**2) / (12 * 0.228)
    omega = np.sqrt(9.81 / lever)
    vel = np.zeros(2)
    tilt = np.array([0.0, -0.046])
    lean = []
    for a in accel:
        for _ in range(4):
            vel += (0.29 * a / lever - omega**2 * tilt - 1.08 * omega * vel) / 100
            tilt += vel / 100
        lean.append(tilt.copy())
    lean = np.tanh(np.array(lean) / [0.071, 0.186]) * [0.071, 0.186]
    upright = unit(vec(0.019 + lean[:, 0], lean[:, 1], 1.0))
    now = mul(palm, offset[:, :3, 2])
    return aim(now, upright) @ palm


def arms(t, original, angles, case_offset, directed):
    for s, tag, j in [(1, ".L", 10), (-1, ".R", 16)]:
        clav, upper, fore, twist, wrist = [
            k + tag for k in ("Clavicle", "Arm", "Forearm", "Twist", "Wrist")
        ]
        wave = t.who == "Bob" and s == 1
        carrying = t.shot == "23" and s == -1
        scale = 0.24 if wave else 0.63 if carrying else 1.0
        # The shoulder girdle is animated independently of the arm. Map the
        # predicted palm's rotation relative to the forearm, leaving the
        # measured phalanges alone.
        for k, i, gain, cap in (
            (clav, j, 0.65, 16),
            (upper, j + 1, 0.84, 28),
            (fore, j + 2, 0.82, 28),
        ):
            r = mix_delta(original[k], angles[:, i], scale * gain, cap)
            t.place(k, filtered(r, 2))
        if not carrying and not wave:
            # A relaxed elbow opens as the last foot comes in. Do not
            # disturb the left-hand wave or the loaded side of the gait.
            relax = 0.18
            if directed and t.shot == "23":
                relax += 0.43 * sweep(np.arange(t.F), 68, 97)
            high = t.at(fore) - t.at(upper)
            ray = mul(t.R[fore], t.bone(fore))
            t.place(fore, partial(aim(ray, high), relax) @ t.R[fore])
        forearm_delta = t.R[fore] @ T(original[fore])
        t.place(twist, forearm_delta @ original[twist])
        palm = forearm_delta @ original[wrist]
        if not wave and not carrying:
            palm = mix_delta(palm, angles[:, j + 3], 0.46, 19)
        if carrying and directed:
            # The case tugs the arm toward extension at the end of the
            # walk. Keep the grip frame rigid. The handle can still pivot
            # about its own long axis without disconnecting the fingers.
            f = np.arange(t.F)
            settle = sweep(f, 53, 92)
            lag = 0.047 * np.sin((f - 69) * 0.298) * sweep(f, 61, 78) * (1 - sweep(f, 79, 114))
            r = xr(lag - 0.138 * settle)
            t.place(upper, r @ t.R[upper])
            loose = xr(0.16 * settle + 0.64 * lag)
            t.place(fore, loose @ t.R[fore])
            t.place(twist, loose @ t.R[twist])
            palm = loose @ palm
        if carrying:
            palm = hang_case(t, palm, case_offset)
        low = t.joint(wrist) - t.at(fore)
        ray = mul(palm, t.bone(wrist))
        weight = np.maximum(0.0, 1 - np.deg2rad(34.0) / np.maximum(angle(ray, low), 1.0e-6))
        palm = partial(aim(ray, low), weight) @ palm
        t.place(wrist, palm)
        change = palm @ T(original[wrist])
        for k in t.parents:
            if k.startswith("Finger.") and k.endswith(tag):
                t.place(k, change @ original[k])
        if carrying:
            t.case = t.world @ t.D[wrist] @ case_offset
        elbow = np.rad2deg(angle(t.at(fore) - t.at(upper), low))
        t.solve_log[tag] = dict(
            elbow_deg=np.round([elbow.min(), elbow.max()], 2).tolist(),
            peak_wrist_deg=round(float(np.rad2deg(angle(mul(palm, t.bone(wrist)), low)).max()), 2),
        )


def gait_weight(t, root, angles, gain):
    """Let the neural upper body act independently of the support pass."""
    if not 0.0 <= gain <= 1.0:
        raise ValueError("Leg influence must be in [0,1]")
    base = t.at("Pelvis")
    local = angles.copy()
    for j in (0, 22, 23, 24, 26, 27, 28):
        r = t.R[NAMES[j]]
        local[:, j] = partial(angles[:, j] @ T(r), gain) @ r
    return base + gain * (root - base), local


def run_one(work, shot, who, model, rest, soles, directed, leg_gain):
    start = time.monotonic()
    t = source(work, shot, who)
    digest = source_digest(t)
    case_offset = None
    if shot == "23":
        case_offset = np.linalg.inv(t.world @ t.D["Wrist.R"]) @ t.case
        if directed:
            step_in(t, soles)
    mapping = Mapping(t, rest)
    root, angles, c, log, options = candidates(mapping, soles, model)
    original = t.R.copy()
    lower, lr = gait_weight(t, root, angles, leg_gain)
    legs(t, mapping, soles, lower, lr, c)
    torso(t, original, angles, directed)
    arms(t, original, angles, case_offset, directed)
    t.audit()
    save(t, work, digest)
    meta = dict(
        shot=shot,
        who=who,
        frames=t.F,
        directed_step=directed and shot == "23",
        source=digest,
        leg_gain=leg_gain,
        candidates=options,
        selected=log,
        diagnostics=t.diagnostics,
        seconds=round(time.monotonic() - start, 3),
    )
    if case_offset is not None:
        local = np.linalg.inv(t.world @ t.D["Wrist.R"]) @ t.case
        meta["max_grip_change_mm"] = round(
            float(length(local[:, :3, 3] - case_offset[:, :3, 3]).max() * 1e3), 7
        )
    print("TAKE", shot, who, options[0], t.solve_log, flush=True)
    return meta


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("--models", type=Path)
    p.add_argument("--shots", nargs="+", default=list(CAST), choices=list(CAST))
    p.add_argument("--original-marks", action="store_true")
    p.add_argument("--leg-gain", type=float, default=0.20)
    a = p.parse_args()
    models = a.models or a.work
    rest = skeleton(models / "joints.npy")
    start = time.monotonic()
    model = Predictor(models / "step.onnx", models / "neutral.npz")
    print("MODEL", model.version, round(time.monotonic() - start, 3), flush=True)
    with np.load(a.work / "soles.npz") as source_soles:
        soles = dict(source_soles)
    for shot in a.shots:
        report = dict(
            revision=REVISION,
            onnx_sha256=FP16,
            joints_sha256=REST,
            bind_sha256=NEUTRAL,
            runtime=model.version,
            provider="CPUExecutionProvider",
            actors={},
        )
        for who in CAST[shot]:
            report["actors"][who] = run_one(
                a.work, shot, who, model, rest, soles, not a.original_marks, a.leg_gain
            )
        (a.work / ("take-" + shot + ".json")).write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n"
        )


if __name__ == "__main__":
    main()

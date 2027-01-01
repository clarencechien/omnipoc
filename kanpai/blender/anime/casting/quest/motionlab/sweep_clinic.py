"""Keep the pointing thumb clear and fan both hands in the reaction in 15."""

from pathlib import Path
import numpy as np
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
REVISION = "explain and recoil v3"
INSERT = (46, 73)
FSTOP = 5.6


def phrase(ticks, s):
    """Right hand starts first. The pinky releases last on each side."""
    n = np.asarray(ticks, dtype=float)
    if s not in (-1, 1):
        raise ValueError("Use the character's left or right")

    def ramp(start, end):
        x = np.clip((n - start) / (end - start), 0.0, 1.0)
        return x * x * (3.0 - 2.0 * x)

    if s == 1:
        n = n - 2.4
    energy = ramp(48, 58) * (1.0 - ramp(63, 80))
    tail = ramp(63, 83) * (1.0 - ramp(91, 115))
    fan = (-4.35, -1.0, 2.8, 6.1) if s < 0 else (-6.4, -1.8, 3.7, 9.8)
    bend = (2.0, 7.0, 18.5, 30.0) if s < 0 else (-1.0, 3.0, 12.0, 22.0)
    return energy[:, None] * fan, energy[:, None] * bend + tail[:, None] * (
        8.0 + 3.7 * np.arange(4)
    )


def roll_hand(t, side, a, b):
    """Rotate the palm with the two forearm sections. Keep the angle of flexion.

    The direction of the forearm and that of the hand differ at a bent
    wrist. Split the axial turn between them to avoid tipping the fingers
    into the cheek. Transfer the twist to the lower arm in wrist space.
    """
    from joints import around, unit, dot, angle

    wrist = "Wrist" + side
    u = t.at(wrist)
    axis = unit(u - t.at("Forearm" + side))
    forward = unit(t.at(wrist, 1) - u)
    before = angle(axis, forward)
    turn = around(axis, a) @ around(forward, b)
    twist = a + 2.0 * np.arctan2(dot(forward, axis) * np.sin(b * 0.5), np.cos(b * 0.5))
    for name, fraction in (("Forearm", 0.20), ("Twist", 0.82)):
        key = name + side
        t.place(key, around(axis, twist * fraction) @ t.R[key])
    t.place(wrist, turn @ t.R[wrist])
    for d in range(1, 6):
        for j in range(1, 4):
            key = f"Finger.{d}.{j}" + side
            t.place(key, turn @ t.R[key])
    after = angle(axis, t.at(wrist, 1) - t.at(wrist))
    if np.max(np.abs(before - after)) > 1.0e-6:
        raise ValueError("Wrist flexion changed during axial roll")
    return float(np.max(np.abs(np.degrees(twist))))


def explanation(ticks):
    """The doctor opens his palm twice, then lets the outer fingers settle."""
    from players import pulse

    n = np.asarray(ticks, dtype=float)
    q = n[:, None] - 0.83 * np.arange(4)
    give = pulse(q, -5.0, 17.0, 34.0, 52.0)
    answer = pulse(q, 45.0, 72.0, 83.0, 109.0)
    lift = 0.62 * give + answer
    rest = np.array([1.0, 4.0, 8.0, 16.0])
    bend = rest + lift * np.array([-10.0, -5.0, 3.0, 12.0])
    spread = (0.3 + 0.70 * lift) * [-7.4, -2.6, 3.2, 8.4]
    turn = 10.0 + 11.0 * pulse(n, -2.0, 21.0, 29.0, 54.0) + 20.0 * pulse(n, 49.0, 74.0, 82.0, 110.0)
    return turn, spread, bend


def explain(t):
    """Work in the doctor's empty hand before pinning the paper and solving shoulders."""
    from joints import around, length
    import sweep_gesture as g

    if (t.shot, t.who) != ("15", "Senior") or ".R" in t.props or hasattr(t, "explanation"):
        raise ValueError("Leave the hand holding the report in place")
    tag = ".R"
    n = np.arange(1, t.F + 1)
    before = g.tips(t, tag)
    wrist = t.at("Wrist" + tag)
    steady = g.tips(t, ".L")
    row, inside, _ = g.coordinates(t, tag)
    turn, spread, bend = explanation(n)
    for d, chain in enumerate(g.side_keys(tag)):
        fan = around(inside, -np.radians(spread[:, d]))
        for j, key in enumerate(chain):
            loading = np.interp(n - 0.42 * j, n, bend[:, d])
            flex = around(row, np.radians(loading * (0.28, 0.74, 1.0)[j]))
            t.place(key, fan @ flex @ t.R[key])
    roll = roll_hand(t, tag, np.radians(-0.31 * turn), np.radians(-0.69 * turn))
    drift = length(t.at("Wrist" + tag) - wrist)
    if np.max(drift) > 1e-7 or np.max(length(steady - g.tips(t, ".L"))) > 1e-7:
        raise ValueError("Check the doctor's other hand")
    travel = g.tips(t, tag) - before
    t.explanation = dict(
        roll_deg=round(roll, 4),
        wrist_drift_mm=round(float(1000 * np.max(drift)), 6),
        tip_shift_mm=np.round(1000 * length(travel).max(axis=0), 3).tolist(),
        step_mm=round(float(1000 * length(np.diff(travel, axis=0)).max()), 4),
    )
    return t.explanation


def respond(t):
    from players import pulse
    from gestures import pointing_pose
    from joints import T, around, length
    import sweep_gesture as g

    if (t.shot, t.who) != ("15", "Lead") or t.props or hasattr(t, "consultation"):
        raise ValueError("Use the two empty hands in the consultation")
    tag = ".R"
    # Use the relaxed pointing grip from the till. Recover only the
    # wrist-local finger rotations, holding the wrist target. Then turn the forearm with the hand.
    original = {s: g.tips(t, s) for s in (".L", ".R")}
    held = {s: t.at("Wrist" + s) for s in original}
    pose = pointing_pose(t, -1, pulse(t.u, 0.064, 0.271, 0.377, 0.59), relaxed=True)
    turn = t.R["Wrist.R"] @ T(pose["Wrist.R"])
    for digit in range(1, 6):
        for j in (1, 2, 3):
            k = f"Finger.{digit}.{j}" + tag
            t.place(k, turn @ pose[k])

    n = np.arange(1, t.F + 1)
    changes = {}
    for side, sign in [(".R", -1), (".L", 1)]:
        row, inside, _ = g.coordinates(t, side)
        fan, bend = phrase(n, sign)
        for d, chain in enumerate(g.side_keys(side)):
            out = around(inside, sign * np.radians(fan[:, d]))
            for j, key in enumerate(chain):
                f = n - 0.51 * d - 0.32 * j
                loading = np.interp(f, n, bend[:, d])
                r = around(row, -sign * np.radians(loading * (0.33, 0.78, 1.0)[j]))
                t.place(key, out @ r @ t.R[key])
        timing = pulse(n - (0.0 if sign < 0 else 2.4), 43.0, 60.0, 64.0, 87.0)
        yaw, spin = (12.0, -58.0) if sign < 0 else (-18.0, -20.0)
        twist = roll_hand(t, side, np.radians(yaw * timing), np.radians(spin * timing))
        travel = g.tips(t, side) - original[side]
        changes[side] = dict(
            roll_deg=round(twist, 4),
            wrist_drift_mm=round(float(1000 * length(t.at("Wrist" + side) - held[side]).max()), 6),
            tip_shift_mm=np.round(1000 * length(travel).max(axis=0), 3).tolist(),
            step_mm=round(float(1000 * length(np.diff(travel, axis=0)).max()), 4),
        )
    t.consultation = dict(revision=REVISION, arms=changes)
    return t.consultation


def closer(distance, fingers):
    """Move the sharp plane partway from the skull to both sets of knuckles."""
    front = distance - float(np.mean(fingers))
    return float(distance - np.clip(front * 0.295, 0.0, 0.098))


def build(work):
    from clinic import Clinic
    from sweep_scope import Scope

    scope = Scope()
    stage = Clinic("15", work, instrument=scope)
    from sweep_probe import cast_of
    from sweep_seam import Tape

    stage.seam = Tape(cast_of(stage)["Senior"])
    stage.scope = scope
    if stage.drivers[1][0] != scope.root or scope.root["fitting"] != settings()["instrument"]:
        raise ValueError("Check the doctor's stethoscope")
    install(stage)
    return stage


def install(stage):
    from sweep_probe import cast_of
    from mathutils import Vector

    t = cast_of(stage)["Lead"].take
    if t.consultation["revision"] != REVISION or hasattr(stage, "reaction"):
        raise ValueError("Check the clinic hands")
    palms = [t.world_at("Finger.3.1" + tag, 0) for tag in (".R", ".L")]
    original = stage.goto

    def pose(i, u):
        original(i, u)
        stage.scope.pose(i)
        stage.seam.pose(i)
        from sweep_sight import STATION, TICKS, aim

        if i in TICKS:
            aim(stage.cam, STATION)
        if INSERT[0] <= i <= INSERT[1]:
            cam = stage.cam
            view = cam.rotation_quaternion @ Vector((0.0, 0.0, -1.0))
            depths = [(Vector(path[i - 1]) - cam.location).dot(view) for path in palms]
            lens = cam.data.dof
            lens.aperture_fstop = FSTOP
            lens.focus_distance = closer(lens.focus_distance, depths)
        stage.reaction_tick = i

    stage.goto = pose
    stage.reaction = settings()


def settings():
    from sweep_scope import REVISION as scope

    from sweep_sight import STATION

    from sweep_seam import REVISION as allowance

    return dict(
        revision=REVISION,
        insert=list(INSERT),
        fstop=FSTOP,
        instrument=scope,
        camera=STATION,
        binding=allowance,
    )


def inspect(work):
    """Use the same subdivided skin as the pinches and high fives.

    Replay the original pose on the same full arm mesh, without changing
    the jacket, the recorded shoulder solution, or the doctor's grip.
    """
    from unittest.mock import patch
    import sweep_stage
    from sweep_audit import takes
    from sweep_fives import as_hands

    def take(who):
        t = next(t for t in takes(work, "15") if t.who == who)
        sweep_stage.prepare(t, work)
        return t

    with patch("sweep_clinic.respond", lambda t: None):
        first = take("Lead")
    lead = take("Lead")
    doctor = take("Senior")
    # Each wrist, elbow, collarbone and the head must still follow their
    # marked path, even at the mid-shot cut to the report.
    names = ["Skull"] + [name + tag for name in ("Clavicle", "Arm") for tag in (".R", ".L")]
    if not all(np.allclose(first.D[k], lead.D[k], atol=1.0e-8, rtol=0.0) for k in names):
        raise ValueError("The reaction moved an arm or the head")
    from joints import angle

    for side in (".R", ".L"):

        def bend(t):
            wrist = t.at("Wrist" + side)
            return angle(wrist - t.at("Forearm" + side), t.at("Wrist" + side, 1) - wrist)

        for name in ("Forearm", "Wrist"):
            if not np.allclose(first.at(name + side), lead.at(name + side), atol=1.0e-7, rtol=0.0):
                raise ValueError("The axial turn shifted the elbow or wrist")
        if not np.allclose(bend(first), bend(lead), atol=1.0e-6, rtol=0.0):
            raise ValueError("The axial turn changed wrist flexion")
    return dict(
        shot="15",
        gesture=lead.consultation,
        explanation=doctor.explanation,
        original=as_hands(first),
        revised={t.who: as_hands(t) for t in (lead, doctor)},
    )


def check(doc):
    from score import LENGTH

    n = LENGTH["15"]
    base = doc["original"]
    if (
        doc["shot"] != "15"
        or base["frames"] != n
        or [(i, side) for i, side, amount in base["intersections"] if amount > 0]
        != [(i, "Arm.R") for i in range(25, 52)]
    ):
        raise ValueError("Check initial pointing contact")
    if set(doc["revised"]) != {"Lead", "Senior"} or any(
        a["frames"] != n or a["intersections"] != [] for a in doc["revised"].values()
    ):
        raise ValueError("Check both actors for finger self-contact")
    meta = doc["gesture"]
    if meta["revision"] != REVISION or set(meta["arms"]) != {".R", ".L"}:
        raise ValueError("Missing hand pose")
    for tag, stats in meta["arms"].items():
        shifts = stats["tip_shift_mm"]
        if not (
            0 <= stats["wrist_drift_mm"] <= 0.001
            and 0 < stats["step_mm"] < 10.0
            and 30.0 < stats["roll_deg"] < 45.0
            and len(shifts) == 5
            and all(0 <= d < 70.0 for d in shifts)
            and shifts[0] > 30.0
            and shifts[-1] > 10.0
        ):
            raise ValueError("Check finger timing and wrist target")
    free = doc["explanation"]
    if not (
        0.0 <= free["wrist_drift_mm"] <= 0.001
        and 17.0 < free["roll_deg"] < 35.0
        and 0.0 < free["step_mm"] < 5.0
        and len(free["tip_shift_mm"]) == 5
        and all(3.0 < v < 66.0 for v in free["tip_shift_mm"])
    ):
        raise ValueError("Check the free hand below the chart")
    return n * 4


COAT_TICKS = (1, 8, 16, 24, 74, 81, 89, 97, 104, 116)


def coat_record(rows):
    """Compare a shirt adjustment at the same timing, projection and pose.

    For each fit retain an extra pass without the jaw, to distinguish
    shirt visible through an armhole from cloth behind the chin.
    """
    from sweep_shirt import LAB_REVISION

    return dict(
        projection=[1280, 720],
        shot="15",
        actor="Senior",
        revision=LAB_REVISION,
        rows=[
            dict(
                tick=i,
                retracted_without_jaw=rows[str(i)][0],
                retracted=rows[str(i)][1],
                initial_without_jaw=rows[str(i)][2],
                initial=rows[str(i)][3],
            )
            for i in COAT_TICKS
        ],
    )


def coat_study(work):
    import bpy
    import sweep_stage
    from sweep_probe import cast_of
    import sweep_collar as lens
    from sequence import compact_pages
    from sweep_render import build

    compact_pages(14)
    stage = build(work, "15")
    try:
        doctor = cast_of(stage)["Senior"]
        keys = [
            ob.data.shape_keys.key_blocks["Tuck"]
            for ob in doctor.rig.children
            if ob.type == "MESH" and ob.name.startswith(("Shirt front.", "Lining | Shirt front."))
        ]
        if len(keys) != 4:
            raise ValueError("Expected the left and right shirt fronts and both linings")
        # Reproduce the earlier, fixed-camera fitting. The extra return was
        # added later and has its own test with the revised two-shot.
        stage.seam.tape.hide_render = True
        fn, people = lens.prepare(work, stage, "15")
        full = people["Senior"]
        torso = [part for part in full if not part[1].name.startswith("Face | orbital")]
        if len(torso) + 1 != len(full):
            raise ValueError("Inspect the jaw and coat together")
        readings = {}
        from sweep_sight import FIRST, aim

        for i in COAT_TICKS:
            stage.goto(i, (i - 1) / 115.0)
            # Do not change the camera used to diagnose the original blue patch.
            aim(stage.cam, FIRST)
            evidence = readings[str(i)] = []
            for level in [1.0, 0.0]:
                for key in keys:
                    key.value = level
                bpy.context.view_layer.update()
                for parts in (torso, full):
                    cells = lens.read((fn, {"Senior": parts}), stage.s, "15", i)
                    evidence.append(cells["Senior"])
        return coat_record(readings)
    finally:
        stage.close()


def check_coat(report):
    from sweep_shirt import LAB_REVISION

    if (
        report["projection"] != [1280, 720]
        or report["shot"] != "15"
        or report["actor"] != "Senior"
        or report["revision"] != LAB_REVISION
        or [r["tick"] for r in report["rows"]] != list(COAT_TICKS)
    ):
        raise ValueError("Missing comparison poses")
    for row in report["rows"]:
        old, fit = row["initial"], row["retracted"]
        free, blocked = row["initial_without_jaw"], row["retracted_without_jaw"]
        if not (
            0 < old["neck"] == fit["neck"] < free["neck"] == blocked["neck"]
            and 0 < old["shirt_at_armhole"] <= free["shirt_at_armhole"]
            and fit["shirt_at_armhole"] == fit["lower_neck"] == 0
            and 0 <= blocked["shirt_at_armhole"] < free["shirt_at_armhole"]
        ):
            raise ValueError(("Check chart and chin", row["tick"]))
    return len(report["rows"])


def require(take, doc, rig):
    total = check(doc)
    if (
        take["count"] * 4 != total
        or not take["settings"]
        or any(p.get("reaction") != settings() for p in take["settings"])
        or rig["15"]["actors"]["Lead"].get("reaction") != doc["gesture"]
        or rig["15"]["actors"]["Senior"].get("explanation") != doc["explanation"]
    ):
        raise ValueError("Use the tested hand animation in the consultation")
    return (
        f"第 [15 鏡](kanpai-sweep-clinic.json)主角聽到檢查結果，原本右手指著報告時有 27 格手指交疊。"
        f"調整拇指和中指後，主角和醫師的兩隻手合計查了 {total} 次，沒有測到掌指網格自交。"
    )


if __name__ == "__main__":
    import argparse, json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--coat", action="store_true", help="Project both shirt layers with and without the jaw"
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.coat:
        r = coat_study(args.work)
        print("COAT", check_coat(r), flush=True)
    else:
        r = inspect(args.work)
        print("CLINIC", check(r), r["gesture"], flush=True)
    with args.output.open("x") as fp:
        json.dump(r, fp, indent=2, allow_nan=False)
        fp.write("\n")

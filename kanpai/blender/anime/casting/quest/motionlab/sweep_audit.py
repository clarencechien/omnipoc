"""Rehearse the actual takes in the Quest and Casting clocks, without meshes."""

import argparse
from collections import defaultdict
from pathlib import Path
import json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage as stage
from joints import angle, length, mul, T, point
from score import LENGTH, CASTING, IDS, BOUNDS
from blocking import Take, CAST
from sweep_gait import shoe, floor, pivots, SIDES

# Editions that already have their independent full-resolution performances.
PRIOR = {"23", "28d", "30a"}
EXTERIORS = {"01", "14", "29b", "30c"}
SHOTS = [k for k in IDS if k not in PRIOR | EXTERIORS]


def takes(work, k):
    from rehearse import cast

    if k in CASTING:
        for who in CAST:
            if (work / "motion" / f"{k}-{who}.npz").exists():
                yield Take(work / "motion", k, who)
    else:
        yield from cast(work, k)


def tipkeys(s):
    return ["Wrist" + s] + [f"Finger.{d}.{j}" + s for d in range(1, 6) for j in range(1, 4)]


def grip(t):
    return {
        s: np.stack([point(np.linalg.inv(prop), t.at(k, 1)) for k in tipkeys(s)], 1)
        for s, prop in t.props.items()
    }


# Props animated directly in world space are absent from take.props.
# A stable local wrist is insufficient when a step translates the pelvis.
WORLD_PROPS = {
    ("06", "Lead"): ("stack",),
    ("07", "Lead"): ("card",),
    ("15", "Senior"): ("report", "scope"),
    ("16", "Lead"): ("triangle",),
    ("17", "Lead"): ("badge",),
    ("18", "Lead"): ("pot",),
    ("18", "Junior"): ("stack",),
    ("25", "Lead"): ("pot",),
    ("28b", "Lead"): ("watch",),
    ("29a", "Host"): ("receipt",),
}


def anchors(prop, side):
    # The index PIP and DIP are free in the two pinch solves. Keep their
    # fingertip, both wrist markers and all four other fingers constrained.
    free = {"Finger.2.1.R", "Finger.2.2.R"} if prop in ("badge", "card") else set()
    return [joint for joint in tipkeys(side) if joint not in free]


def hand_paths(t):
    """Both wrist markers, all pads, and the remaining authored joints."""
    result = {}
    for name in WORLD_PROPS.get((t.shot, t.who), ()):
        prop = getattr(t, name)
        if prop.shape != (t.F, 4, 4) or not np.isfinite(prop).all():
            raise ValueError((t.shot, t.who, name, "Incomplete prop"))
        local = np.linalg.inv(prop) @ t.world
        for side in SIDES:
            points = [t.at("Wrist" + side)] + [t.at(k, 1) for k in anchors(name, side)]
            paths = np.stack([point(local, p) for p in points], axis=1)
            if name == "badge":
                # The badge is hidden by frame 42. The same hand then
                # grips the left sleeve, and the offered hand relaxes.
                paths = paths[:42]
            result[name, side] = paths
    return result


def motion_error(before, after):
    """Detect a change to the authored grasp, including its intentional releases."""
    if before.keys() != after.keys():
        raise ValueError("Check the prop and cast list")
    records = {}
    for (name, side), old in before.items():
        new = after[name, side]
        if (
            old.shape != new.shape
            or old.shape[1:] != (1 + len(anchors(name, side)), 3)
            or not len(old)
        ):
            raise ValueError((name, side, "Incomplete hand path"))
        mm = 1000.0 * length(old - new)
        if not np.isfinite(mm).all() or mm.max() > 0.001:
            frame, marker = np.unravel_index(mm.argmax(), mm.shape)
            raise ValueError(
                (
                    name,
                    side,
                    int(frame) + 1,
                    int(marker),
                    "Relative hand motion",
                    float(mm[frame, marker]),
                )
            )
        records.setdefault(name, {})[side] = round(float(mm.max()), 6)
    return records


def watch_offset(initial, final):
    """The free hand is intentionally re-posed after solving the shoulders.

    Both hands must follow the original watch space up to that solve.
    Keep testing the watch arm through the final pose as well. Report
    the free gesture separately, with both rest windows and no dropped pad.
    """
    name, free = "watch", ".R"
    raw = initial[name, free]
    if raw.shape != (116, 17, 3) or final[name, free].shape != raw.shape:
        raise ValueError("Track all 17 markers through the cue")
    wrist = motion_error({(name, ".L"): initial[name, ".L"]}, {(name, ".L"): final[name, ".L"]})
    delta = 1000.0 * length(final[name, free] - raw)
    peak_at = np.unravel_index(delta.argmax(), delta.shape)
    peak = float(delta.max())
    rest = float(np.max(np.r_[delta[:27], delta[107:]]))
    if not np.isfinite(delta).all() or rest > 0.001 or not 120.0 < peak < 325.0:
        raise ValueError(("Unexpected motion outside the pointing cue", rest, peak))
    return dict(
        hand=free,
        ticks=len(raw),
        markers=raw.shape[1],
        max_repose_mm=round(peak, 3),
        marker=int(peak_at[1]),
        tick=int(peak_at[0]) + 1,
        rest_mm=round(rest, 6),
        watch_drift_mm=wrist[name][".L"],
    )


def joins(t):
    maxima = {}
    for name, parent in t.parents.items():
        r = t.R[name]
        if (
            not np.isfinite(r).all()
            or np.max(abs(T(r) @ r - np.eye(3))) > 1.0e-5
            or np.min(np.linalg.det(r)) < 0.99998
        ):
            raise ValueError((t.shot, t.who, name, "orientation"))
        if parent:
            d = length(t.at(name) - t.joint(name))
            maxima[name] = float(d.max() * 1000)
    err = max(maxima.values())
    if err > 0.001:
        raise ValueError((t.shot, t.who, max(maxima, key=maxima.get), err))
    return round(err, 7)


def arm(t, s):
    r = T(t.R["Chest"])
    sh, e, w, tip = [
        t.at(k + s, j) for k, j in [("Arm", 0), ("Forearm", 0), ("Wrist", 0), ("Wrist", 1)]
    ]
    q = mul(r, e - sh)
    elev = np.degrees(angle(q, [0, 0, -1]))
    wrist = np.degrees(angle(w - e, tip - w))
    flex = np.degrees(angle(e - sh, w - e))
    i = int(np.argmax(elev))
    # A reachable wrist does not imply a continuous elbow pole. Compare
    # neighbouring orientations in chest space, including roll about a limb.
    changes = {}
    for name in ("Arm", "Forearm", "Wrist"):
        rotation = r @ t.R[name + s]
        delta = rotation[1:] @ T(rotation[:-1])
        rate = np.degrees(np.arccos(np.clip((np.trace(delta, axis1=1, axis2=2) - 1) * 0.5, -1, 1)))
        j = int(rate.argmax())
        changes[name] = [round(float(rate[j]), 3), j + 2]
    wobble = length(np.diff(q, n=2, axis=0)) * 1e3
    return dict(
        peak_step_deg_at_tick=changes,
        elbow_step_change_mm=[round(float(wobble.max()), 3), int(wobble.argmax()) + 2],
        lift_deg=round(float(elev.max()), 2),
        lift_tick=i + 1,
        wrist_deg=round(float(wrist.max()), 2),
        elbow_deg=round(float(flex.max()), 2),
        elbow_forward_mm_at_lift=round(float(-q[i, 1] * 1000), 2),
    )


def supports(t, work):
    with np.load(work / "soles.npz") as src:
        steps = {}
        for tag in SIDES:
            a, R = shoe(t, tag)
            p = src[t.who + tag]
            z = (a[:, 2] - floor(t, a, R, p)) * 1000
            contact = z < 2.0
            anchors = pivots(t, a, R, p)[:-1]
            slip = 1.0e3 * length((np.diff(a, axis=0) + mul(np.diff(R, axis=0), anchors))[:, :2])
            down = contact[:-1] & contact[1:]
            thigh, shin, ankle = [t.at(k + tag) for k in ("Thigh", "Shin", "Foot")]
            flex = np.degrees(angle(shin - thigh, ankle - shin))
            start = np.flatnonzero(np.diff(contact.astype(int)) > 0) + 1
            land = [int(i) for i in start if i + 2 < t.F]
            changes = flex[np.array(land, dtype=int) + 2] - flex[land]
            steps[tag] = dict(
                lowest_mm=round(float(z.min()), 3),
                max_contact_slip_mm=round(float(slip[down].max(initial=0)), 3),
                knee_flexion_deg=[round(float(flex.min()), 2), round(float(flex.max()), 2)],
                knee_change_two_frames_after_contact_deg=changes.round(2).tolist(),
                landing_ticks=[i + 1 for i in land],
                grounded_ticks=int(contact.sum()),
            )
    return steps


def applause_edge(elbow, before, after, rear):
    """Keep the lift above the rear corner without moving the first clap.

    Positive y is away from the centre of the table. Wrist separation is
    a world-space vector so a shared chair translation cancels out.
    """
    ticks = (40, 41)
    space = (elbow[np.array(ticks) - 1, 1] - rear) * 1000
    slip = float(length((after - before)[47:]).max()) * 1000
    if space.min() < 40.0 or slip > 0.001:
        raise ValueError(("Senior", "10", "elbow or clap", space, slip))
    return dict(
        ticks=list(ticks),
        elbow_centre_past_edge_mm=space.round(4).tolist(),
        max_wrist_vector_error_from_tick_48_mm=round(slip, 6),
    )


def applause_above(elbow, before, after, top, arc):
    """The elbow now passes over the table. Check Z from the upper face.

    Both wrists must recover their relative vector on frame 49, four
    ticks before the first clap. Dressed surface tests cover the move.
    """
    ticks = (40, 41)
    rise = (elbow[np.array(ticks) - 1, 2] - top) * 1000
    slip = float(length((after - before)[48:]).max()) * 1000
    if (
        arc["return_tick"] != 49
        or not np.isfinite([*rise, slip]).all()
        or rise.min() < 90.0
        or abs(rise[1] - arc["elbow_41_mm"][1]) > 0.001
        or slip > 0.001
    ):
        raise ValueError(("Senior", "10", "lift over table or return", rise, slip))
    return dict(
        ticks=list(ticks),
        elbow_above_table_mm=rise.round(4).tolist(),
        max_wrist_vector_error_from_tick_49_mm=round(slip, 6),
    )


def impact_bounds(nearest, expected=16):
    """One smallest vertex-to-surface distance per distinct clap in shot 10."""
    groups = []
    previous = 0
    for tick, gap in sorted((int(k), value) for k, value in nearest.items()):
        if tick <= previous or gap is None or not np.isfinite(gap) or gap <= 0:
            raise ValueError(("Unresolved hand separation", tick, gap))
        if not groups or tick > previous + 1:
            groups.append([])
        groups[-1].append((tick, gap))
        previous = tick
    closest = [min(g, key=lambda r: r[1]) for g in groups]
    if len(closest) != expected or any(v > 3.0 for i, v in closest):
        raise ValueError(("Review claps", closest))
    return closest


def clap_envelope(shoulder_shot, name, chest_rotation, chest_center, elbow):
    """Score the elbow centre against a fitted torso, not actual cloth."""
    key = shoulder_shot, name
    start, peak, *_, radius_mm = stage.motion.APPLAUSE[key]
    tick = np.arange(len(elbow)) + 1
    active = tick >= peak
    if key == ("27", "Lead"):
        active &= tick <= 241
    if not active.any():
        raise ValueError(("No full clap", key))
    local = mul(T(chest_rotation), elbow - chest_center)
    score = stage.motion.chest_radius(local) * 1000 - radius_mm
    j = int(np.where(active, score, np.inf).argmin())
    return [round(float(score[j]), 3), j + 1]


def strike_tracks(t, tag):
    """Save the wrist and every finger segment in world space for the full edit."""
    return {
        key: np.stack([point(t.world, t.at(key, endpoint)) for endpoint in (0, 1)], 1)
        for key in tipkeys(tag)
    }


def strike_path(before, after, tag, *, ticks=None):
    expected = (LENGTH["20"], 2, 3)
    mask = np.ones(expected[0], dtype=bool)
    if ticks is not None:
        if not ticks or not 1 <= min(ticks) <= max(ticks) <= expected[0]:
            raise ValueError("Invalid contact interval")
        mask[:] = False
        mask[np.asarray(ticks) - 1] = True
    names = set(tipkeys(tag))
    if set(before) != names or set(after) != names:
        raise ValueError("Incomplete striking hand")
    maximum = 0.0
    for name in names:
        a, b = before[name], after[name]
        if a.shape != expected or b.shape != expected:
            raise ValueError((name, "Incomplete strike coverage"))
        error = float(np.max(length(a[mask] - b[mask]))) * 1000
        if not np.isfinite(error) or error > 1.0e-4:
            raise ValueError((name, "Strike drift in mm", error))
        maximum = max(maximum, error)
    return round(maximum, 6)


def wall_projection():
    """Use the actual office camera including sensor size and viewing direction."""
    import bpy, launch
    from location import camera, point_camera

    scene = bpy.context.scene
    cam = point_camera(camera(scene, "Check high fives"), *launch.WALL_LENS)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    eye = cam.evaluated_get(graph)
    return np.asarray(eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted())


def projected_xy(matrix, positions):
    """Pixels in the original 1280 by 720 picture before any crop."""
    clip = positions @ matrix[:, :3].T + matrix[:, 3]
    if not np.isfinite(clip).all() or (clip[..., 3] <= 0).any():
        raise ValueError("Joint is behind the camera")
    return [640, 360] + clip[..., :2] * [640, -360] / clip[..., 3:4]


def strike_blocking(previous, current, work, projection):
    """Compare the first office print and the new staging during contact."""
    from unittest.mock import patch
    from bones import side
    import sweep_gait

    tag = side(current.sign)
    ticks = [98, 99, 100] if current.who in ("Bob", "Junior") else [105, 106]
    with patch.object(sweep_gait, "BOARD_MARKS", {}), patch.object(
        stage.motion, "strike_elbow", lambda t, s, sh, el, w: el
    ):
        stage.prepare(previous, work)
    drift = strike_path(strike_tracks(previous, tag), strike_tracks(current, tag), tag, ticks=ticks)

    def read(t):
        sh, el, wr = [
            projected_xy(projection, point(t.world, t.at(k + tag))[np.asarray(ticks) - 1])
            for k in ("Arm", "Forearm", "Wrist")
        ]
        return dict(
            upper_px=length(el - sh).round(2).tolist(), forearm_px=length(wr - el).round(2).tolist()
        )

    before, after = read(previous), read(current)
    if min(after["upper_px"]) < 30 or min(after["upper_px"]) <= min(before["upper_px"]):
        raise ValueError((current.who, "Recheck shoulder and elbow in the wide shot"))
    return dict(ticks=ticks, contact_endpoint_drift_mm=drift, before=before, after=after)


def strike_report(previous, current, work):
    """Run the same board, palm and foot solves without the extra elbow swivel."""
    from unittest.mock import patch
    from bones import side

    tag = side(current.sign)
    if previous.who != current.who or previous.sign != current.sign:
        raise ValueError("Wrong strike partner")
    with patch.object(stage.motion, "strike_elbow", lambda t, s, sh, el, w: el):
        stage.prepare(previous, work)
    error = strike_path(strike_tracks(previous, tag), strike_tracks(current, tag), tag)
    delta = point(current.world, current.at("Forearm" + tag)) - point(
        previous.world, previous.at("Forearm" + tag)
    )
    mm = length(delta) * 1000.0
    if np.max(mm[:73]) > 1.0e-4 or np.max(mm) < 1.0:
        raise ValueError((current.who, "Check elbow timing"))
    i = int(mm.argmax())
    return dict(
        side=tag,
        frames=current.F,
        bones=len(tipkeys(tag)),
        max_bone_endpoint_drift_mm=error,
        elbow_shift_mm_at_tick=[round(float(mm[i]), 3), i + 1],
        wrist_before_deg=arm(previous, tag)["wrist_deg"],
        wrist_after_deg=arm(current, tag)["wrist_deg"],
    )


def check(t, work):
    import sweep_prop_grip

    k = t.shot
    # Log the authored finger adjustment separately. Anchor every marker
    # of that grip, even those fingers, during the shoulder solve.
    import sweep_stationery

    note = sweep_stationery.fit(t)
    regrip = sweep_prop_grip.fit(t)
    old = grip(t)
    carried = hand_paths(t)
    original = {s: arm(t, s) for s in SIDES}
    hands = {s: point(t.world, t.at("Wrist" + s)) for s in SIDES}
    prop = {s: t.world @ p for s, p in t.props.items()}
    applause = (k, t.who) in stage.motion.APPLAUSE
    if applause:

        def envelope(s):
            return clap_envelope(k, t.who, t.R["Chest"], t.at("Chest"), t.at("Forearm" + s))

        envelope_before = {s: envelope(s) for s in SIDES}
        fingers = {
            name: point(t.world, t.at(name, 1)) for name in t.parents if name.startswith("Finger.")
        }
    legs = stage.table.surface(t)
    import sweep_gait as g

    test_feet = (k in g.WALK and t.who == ("Junior" if k == "18" else "Lead")) or (
        k in ("20", "21") and t.who != "Host"
    )
    if test_feet:
        before = supports(t, work)
    dial_base = {}
    if (k, t.who) == ("28b", "Lead"):
        stage.prepare(t, work, before_dial=lambda pose: dial_base.update(hand_paths(pose)))
        if not dial_base or not hasattr(t, "dial_cue"):
            raise ValueError("Missing the second watch cue")
    else:
        stage.prepare(t, work)
    if hasattr(t, "audit"):
        t.audit()
    result = dict(
        ticks=t.F,
        bones=len(t.parents),
        max_joint_gap_mm=joins(t),
        original=original,
        arms={s: arm(t, s) for s in SIDES},
    )
    if note:
        result["stationery"] = note
    if regrip:
        result["prop_fitting"] = regrip
    if hasattr(t, "wave_thumb"):
        result["wave_thumb"] = t.wave_thumb
    if hasattr(t, "dial_cue"):
        result["dial_cue"] = t.dial_cue
    if k == "21":
        result["free_hand"] = t.finger_release
    if k == "15" and t.who == "Lead":
        result["reaction"] = t.consultation
    if k == "15" and t.who == "Senior":
        result["explanation"] = t.explanation
    if carried:
        final = hand_paths(t)
        if dial_base:
            result["dial_offset"] = watch_offset(dial_base, final)
        result["world_prop_drift_mm"] = motion_error(carried, dial_base or final)
        if k in ("17", "07") and t.who == "Lead":
            item = "badge" if k == "17" else "card"
            result[item] = dict(
                checked_through=len(carried[item, ".R"]),
                markers=carried[item, ".R"].shape[1],
                free_joints=["Finger.2.1.R", "Finger.2.2.R"],
                index_tip_constrained=True,
            )
    for s, control in t.shoulders.items():
        result["arms"][s]["max_collar_shift_mm"] = round(
            float(length(control.displacement).max() * 1000), 2
        )
    if test_feet:
        result["feet"] = dict(before=before, after=supports(t, work), planned=t.footwork)
        if hasattr(t, "transfers"):
            result["feet"]["load"] = t.transfers
    if hasattr(t, "seating"):
        result["chair"] = t.seating
    if legs:
        b, d = legs
        result["support_surface"] = dict(
            axis=b.axis, edge=b.high if d == 1 else b.low, height=b.top
        )
    if old:
        after = grip(t)
        result["prop_space_bone_error_mm"] = {
            s: round(float(1e3 * length(after[s] - old[s]).max()), 6) for s in old
        }
        if max(result["prop_space_bone_error_mm"].values()) > 0.001:
            raise ValueError(("handle changed", k, t.who))
    if hasattr(t, "service"):
        entry = result["tray"] = dict(t.service)
        miss = max(float(length(point(t.world, t.at("Wrist" + s)) - hands[s]).max()) for s in SIDES)
        if miss > 1.0e-6:
            raise ValueError("Lost the platter while carrying")
        entry["wrist_shift_mm"] = round(miss * 1.0e3, 6)
    if k == "10" and t.who == "Senior":
        arms = (
            point(t.world, t.at("Forearm.L")),
            hands[".L"] - hands[".R"],
            point(t.world, t.at("Wrist.L")) - point(t.world, t.at("Wrist.R")),
        )
        table = stage.table.PUB_TABLE
        if hasattr(t, "platter_arc"):
            result["applause"] = applause_above(*arms, table.top, t.platter_arc)
        else:
            result["applause"] = applause_edge(*arms, table.high)
    if applause:
        # A shared shift changes the world position of both wrists. Check
        # the complete hand pair in one wrist frame, including the other
        # hand's fingertips and all intermediate joints.
        first = {
            ("10", "Senior"): 49 if hasattr(t, "platter_arc") else 48,
            ("10", "Junior"): 32,
        }.get((k, t.who), 1)
        if k == "26":
            import sweep_waiting as waiting

            result["waiting"] = waiting.review(t, hands, fingers)
            # Senior's parked left elbow carries that hand on its own
            # arc until frame 200. Both guests hit after the handover.
            first = 200 if t.who == "Senior" else waiting.RETURN[t.who]
            if first >= result["waiting"]["first_clap_tick"]:
                raise ValueError("Compare both hands before the first clap")
        envelope_after = {s: envelope(s) for s in SIDES}
        if any(row[0] < 50 for row in envelope_after.values()):
            raise ValueError(("Elbow inside coat", k, t.who, envelope_after))
        shift = point(t.world, t.at("Wrist.R")) - hands[".R"]
        expected = {s: shift for s in SIDES}
        trim = stage.motion.first_clap_trim(t)
        if trim is not None:
            delta = -2 * mul(t.world[:, :3, :3], trim)
            expected[".L"] = shift + delta
            actual = point(t.world, t.at("Wrist.L")) - hands[".L"]
            if length(actual - expected[".L"]).max() > 1e-6:
                raise ValueError("Asymmetric clap correction")
            result["clap_trim"] = {
                "ticks": (np.flatnonzero(length(delta) > 0) + 1).tolist(),
                "pair_change_mm": round(float(1000 * length(delta).max()), 3),
            }
        drift = max(
            float(
                length(
                    (point(t.world, t.at(key, 1)) - before - expected[key[-2:]])[first - 1 :]
                ).max()
            )
            for key, before in fingers.items()
        )
        if drift > 1e-6 or len(fingers) != 30:
            raise ValueError(("applause finger contact", t.who, drift))
        result.setdefault("applause", {}).update(
            finger_keys=len(fingers),
            from_tick=first,
            max_relative_error_mm=round(1000 * drift, 6),
            full_lift_elbow_margin_mm_at_tick={"before": envelope_before, "after": envelope_after},
        )
    if hasattr(t, "counter"):
        result["counter_lift_deg"] = t.counter
        result["counter_elbow_deg"] = t.counter_elbow_deg
    if k in ("11", "28a") and t.who != "Host":
        drift = max(
            float(length(point(t.world, t.at("Wrist" + s)) - hands[s]).max()) for s in SIDES
        )
        changed = max([0.0] + [float(np.max(np.abs(prop[s] - t.world @ t.props[s]))) for s in old])
        if max(drift, changed) > 1.0e-6:
            raise ValueError((k, t.who, "clink shift"))
        result["clink_wrist_shift_mm"] = round(1.0e3 * drift, 6)
    return result


def run(work, shots):
    from rehearse import sightlines
    import applause, finale

    scenes = {}
    old_lens = finale.jump_lens
    for k in shots:
        import celebrate
        from unittest.mock import patch

        with patch.object(
            celebrate, "applaud", applause.applaud if k == "27" else applause.STOCK
        ), patch.object(finale, "applaud", applause.applaud if k == "27" else applause.STOCK):
            actors = {t.who: t for t in takes(work, k)}
        scene = scenes[k] = dict(bounds=list(BOUNDS[k]), frames=LENGTH[k])
        if k == "21":
            base = defaultdict(dict)
            sightlines(actors, base)
            scene["original_projection"] = base
        scene["actors"] = {}
        with stage.fitting(k):
            for n, t in actors.items():
                scene["actors"][n] = check(t, work)
                print("CHECK", k, n, flush=True)
        if k == "20":
            lens = wall_projection()
            for previous in takes(work, k):
                name = previous.who
                if name != "Lead":
                    scene["actors"][name]["staging"] = strike_blocking(
                        previous, actors[name], work, lens
                    )
            for previous in takes(work, k):
                name = previous.who
                if name != "Lead":
                    scene["actors"][name]["strike"] = strike_report(previous, actors[name], work)
        if k == "21":
            new = defaultdict(dict)
            try:
                finale.jump_lens = stage.lift_rail(old_lens)
                sightlines(actors, new)
            finally:
                finale.jump_lens = old_lens
            scene["new_projection"] = new
    return scenes


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("work", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("shots", nargs="*")
    args = a.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    doc = run(args.work, args.shots or SHOTS)
    args.output.write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n")

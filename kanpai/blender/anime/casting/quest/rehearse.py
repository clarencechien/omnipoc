"""Check the animated skeleton and prop paths without staging meshes or paying for a GPU.

blender -b --factory-startup --python-exit-code 1 -P rehearse.py -- WORK REPORT [SHOT ...]
"""

import argparse
from collections import defaultdict
import contextlib
import io
import json
from pathlib import Path
import sys
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from score import LENGTH, CASTING, FPS
from joints import angle, length, T, point, unit
from handpose import STEIN_RADIUS, post_size
import celebrate as c
import clinic, commute, counter, dining, doorway, finale, gait, gestures, vanity, workday, workplace

TOAST = ("Lead", "Junior", "Senior", "Bob", "Pony", "Host")
COVERED = set(LENGTH) - set(CASTING) - {"01", "14", "29b", "30c"}


def cast(w, shot):
    plans = {
        "02": doorway.arrival,
        "04": workplace.overtime,
        "05": counter.tap_action,
        "06": gait.steady,
        "07": gestures.delegate,
        "08": counter.midnight,
        "16": commute.morning,
        "22": commute.last_train,
        "23": commute.riverwalk,
        "24": vanity.silver,
        "25": counter.decant,
    }
    if shot in plans:
        yield plans[shot](w)
    elif shot == "03":
        for name in dining.RECIPES[shot]:
            yield dining.welcome(w, shot, name)
    elif shot == "15":
        for name in ("Lead", "Senior"):
            yield clinic.consultation(w, name)
    elif shot == "17":
        yield workday.lead_in(w)
        for name in ("Junior", "Pony"):
            yield workday.partner(w, name)
    elif shot == "18":
        yield workday.coffee(w)
        yield workday.hurry(w)
    elif shot == "20":
        yield from workday.team(w)
    elif shot in ("21", "28a", "29a", "30a"):
        for name in TOAST:
            if shot == "30a" and name == "Host":
                continue
            if shot == "29a" and name == "Senior":
                continue
            yield {
                "21": finale.jump,
                "28a": finale.reprise,
                "29a": finale.till,
                "30a": gait.homeward,
            }[shot](w, name)
    else:
        if shot == "09":
            yield c.captain(w)
        elif shot in ("10", "26", "27"):
            yield c.birthday(w, shot)
        elif shot in ("12", "28b"):
            yield c.encore(w, shot)
        elif shot in ("13", "28c"):
            yield c.sip(w, shot)
        else:
            raise ValueError(shot)
        for name in ("Junior", "Senior") + (("Bob", "Pony") if shot == "27" else ()):
            yield c.neighbours(w, shot, name)
        if shot == "10":
            yield c.delivery(w)


def extremum(a):
    n = int(np.argmax(a))
    return {"peak": round(float(a[n]), 4), "frame": n + 1}


def check(t, shot):
    if t.shot != shot or t.F != LENGTH[shot]:
        raise ValueError((shot, t.who, t.shot, t.F))
    t.audit()
    result = t.diagnostics.copy()
    wrists = {}
    for side in (".L", ".R"):
        w = t.at("Wrist" + side)
        arm = w - t.at("Forearm" + side)
        palm = t.at("Wrist" + side, 1) - w
        wrists[side] = extremum(np.rad2deg(angle(arm, palm)))
    result["wrist_degrees"] = wrists
    # Compare adjacent frames in world space, including body turns.
    tip = [t.world_at(f"Finger.{digit}.3" + s, 1) for digit in range(1, 6) for s in (".L", ".R")]
    dist = length(np.diff(np.stack(tip, 1), axis=0)).max(axis=1)
    result["finger_speed_mps"] = extremum(np.r_[0.0, dist * 25])
    result["head_speed_mps"] = extremum(
        np.r_[0.0, length(np.diff(t.world_at("Skull", 1), axis=0)) * 25]
    )
    for k, m in {"root": t.world, **t.props}.items():
        if m.shape != (t.F, 4, 4) or not np.isfinite(m).all():
            raise ValueError((shot, t.who, k, "matrix"))
        r = m[:, :3, :3]
        if np.max(abs(T(r) @ r - np.eye(3))) > 1e-5 or np.min(np.linalg.det(r)) < 0.99999:
            raise ValueError((shot, t.who, k, "scale or reflection"))
    for key, v in t.controls.items():
        if len(v) != t.F or not np.isfinite(v).all():
            raise ValueError((shot, t.who, key, "facial channel"))
    if hasattr(t, "clap_gap"):
        result["clap_probe_min_mm"] = round(float(t.clap_gap.min() * 1000), 3)
    if hasattr(t, "hit_error"):
        i = int(np.argmax(t.hit))
        result["palm_probe_to_plane_mm"] = round(float(t.hit_error[i] * 1000), 3)
    return result


def sightlines(takes, report):
    """Look for likely occlusion of the rear two faces by foreground drinks.

    This is a screen-space guide. Foam, fingers, flyaway hair and squinting
    change the final outline. Always check the rendered blocking too.
    """
    lead = takes["Lead"]
    camera = [
        finale.jump_lens(j + 1, u, h)
        for j, (u, h) in enumerate(zip(lead.u, lead.world_at("Skull", 1)))
    ]
    origin, target, focal = [np.asarray([row[q] for row in camera]) for q in (1, 2, 3)]
    direction = unit(target - origin)
    right = unit(np.cross(direction, [0.0, 0.0, 1.0]))
    up = unit(np.cross(right, direction))
    # Only the two wide angles show both rows of actors.
    indices = np.r_[0:97, 142 : lead.F]

    def project(xyz):
        v = xyz - origin
        scale = (1280 / 36.0) * focal / np.sum(v * direction, axis=1)
        return np.stack([scale * np.sum(v * axis, axis=1) for axis in (right, up)], axis=1)[indices]

    for rear, front in [("Junior", "Bob"), ("Senior", "Pony")]:
        t = takes[front]
        ((side, m),) = t.props.items()
        offset = (STEIN_RADIUS + post_size(front)[2]) * (0.001 if side == ".R" else -0.001)
        cup = project(point(t.world @ m, [offset, 0.0, 0.0]))
        face = project(takes[rear].world_at("Skull", 1) + [0.0, 0.0, 0.011])
        d = length((cup - face) / [63.0, 70.0])
        report[rear]["foreground_cup"] = {
            "held_by": front,
            "frames_checked": len(indices),
            "min_normalized_distance": round(float(d.min()), 3),
            "closest_at": int(indices[d.argmin()]) + 1,
            "check_frames": (indices[d < 1.0] + 1).tolist(),
        }


def window_turn(takes):
    """Project the nose direction at the other actor's X in the final second.

    A positive depth runs past the neighbour toward the window. This is a
    staging check on the head rotation, independent of the animated pupils.
    """
    lead = takes["Lead"]
    front = -(lead.world[:, :3, :3] @ lead.R["Skull"])[:, :, 1]
    a = lead.world_at("Skull", 1)
    b = takes["Senior"].world_at("Skull", 1)
    section = slice(-FPS, None)
    ray = front[section]
    if np.any(ray[:, 0] <= 0):
        raise ValueError("Window lies on the other side of this turn")
    distance = (b[section, 0] - a[section, 0]) / ray[:, 0]
    depth = a[section, 1] + distance * ray[:, 1] - b[section, 1]
    return dict(
        frames_checked=len(depth),
        min_depth_past_senior_mm=round(float(depth.min() * 1000), 1),
        end_yaw_degrees=round(float(np.rad2deg(np.arctan2(ray[-1, 0], -ray[-1, 1]))), 2),
    )


def rehearse(w, dest, shots):
    report = defaultdict(dict)
    for shot in shots:
        with contextlib.redirect_stdout(io.StringIO()):
            takes = {}
            for t in cast(w, shot):
                if t.who in report[shot]:
                    raise ValueError(("duplicate actor", shot, t.who))
                report[shot][t.who] = check(t, shot)
                takes[t.who] = t
            if shot == "21":
                sightlines(takes, report[shot])
            if shot == "28c":
                report[shot]["Lead"]["window_turn"] = window_turn(takes)
            if shot == "30a":
                t = takes["Bob"]
                # The wooden step extends 575 mm out from the shoji at X=2.70 m.
                foot_x = max(
                    t.world_at("Foot" + side, q)[:, 0].max()
                    for q in (0, 1)
                    for side in (".L", ".R")
                )
                report[shot]["Bob"]["minimum_foot_joint_to_step_mm"] = round(
                    float(2.125 - foot_x) * 1000, 1
                )
        for name, r in report[shot].items():
            if r.get("foreground_cup", {}).get("check_frames"):
                print("REVIEW", shot, name, "cup", r["foreground_cup"], flush=True)
            if "window_turn" in r and r["window_turn"]["min_depth_past_senior_mm"] < 180:
                print("REVIEW", shot, name, "turn", r["window_turn"], flush=True)
            if r.get("minimum_foot_joint_to_step_mm", 200.0) < 100.0:
                print("REVIEW", shot, name, "foot joint near step", flush=True)
            turn = max(r["peaks"].values(), key=lambda x: x["degrees"])
            wrist = max(r["wrist_degrees"].values(), key=lambda x: x["peak"])
            if turn["degrees"] > 19 or wrist["peak"] > 40:
                print(
                    "REVIEW",
                    shot,
                    name,
                    "turn",
                    turn["bone"],
                    turn["degrees"],
                    turn["ending_at"],
                    "wrist",
                    wrist,
                    flush=True,
                )
        print("REHEARSED", shot, len(report[shot]), flush=True)
    dest.write_text(json.dumps(report, indent=2, allow_nan=False, sort_keys=True) + "\n")
    print(
        "CHECKED",
        len(report),
        "shots",
        sum(len(v) for v in report.values()),
        "performances",
        sum(LENGTH[k] * len(v) for k, v in report.items()),
        "character frames",
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("work", type=Path)
    a.add_argument("report", type=Path)
    a.add_argument("shots", nargs="*")
    args = a.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    rehearse(args.work, args.report, args.shots or sorted(COVERED))

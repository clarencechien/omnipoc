"""Check which face controls and finger bones each option really changes."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from audition import OPTIONS, components, layer, welcome
from curves import timeline


def measure(take, f, tag):
    # Rig-space bone endpoints, not the distance between rendered skin surfaces.
    thumb = take.at("Finger.1.3" + tag, 1)[f - 1]
    index = take.at("Finger.2.3" + tag, 1)[f - 1]
    result = dict(thumb_to_index_mm=round(float(np.linalg.norm(thumb - index)) * 1000, 3))
    for k in ("blink", "cheek", "smile", "jaw"):
        result[k] = round(float(take.controls[k][f - 1]), 4)
    return result


def verify(work, study, who, f, curves=None):
    take = welcome(work, "03", who)
    tag = ".R" if who == "Bob" else ".L"
    channels = {
        "humanoit": {"blink", "cheek", "wide", "look_x", "look_up"},
        "laugh": {"smile", "cheek", "jaw", "brows"},
    }
    allowed = {k for k in take.R if k.startswith("Finger.") and k.endswith(tag)}
    if len(allowed) != 15:
        raise ValueError("Expected 15 finger joints")
    observed = {}
    cases = {"base": components(True, None)}
    cases.update({k: components(False, k) for k in OPTIONS})
    cases.update(takes=components(False, None))
    for label, enabled in cases.items():
        probe = deepcopy(take)
        layer(probe, study, enabled)
        bones = {k for k in take.R if not np.allclose(probe.R[k], take.R[k])}
        changes = {k for k in take.controls if not np.allclose(probe.controls[k], take.controls[k])}
        permitted = set().union(*(channels.get(k, set()) for k in enabled))
        if (
            bones != (allowed if "handcraft" in enabled else set())
            or not changes <= permitted
            or any((k in enabled) != (key in changes) for k, key in [
                ("humanoit", "blink"), ("laugh", "jaw"), ("laugh", "smile")
            ])
            or not np.array_equal(take.world, probe.world)
            or any(not np.array_equal(probe.D[k], take.D[k]) for k in probe.D if k not in allowed)
        ):
            raise ValueError((who, label, bones, changes))
        observed[label] = dict(
            face_channels=sorted(changes), finger_joints=len(bones), at_peak=measure(probe, f, tag)
        )
        if curves is not None and label in ("base", "takes"):
            # Keep the whole action for tests, then only export the visible take.
            curves[label] = [measure(probe, i, tag) for i in range(1, probe.F + 1)]
            if curves[label][f - 1] != observed[label]["at_peak"]:
                raise ValueError("Peak does not match curve")
    return dict(frames=take.F, peak=f, side=tag, variants=observed)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("study", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--motion", type=Path, help="Write A/B curves at the actual edit points")
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    curves, rows = {}, {}
    for name, f in (("Bob", 36), ("Pony", 61)):
        curves[name] = {}
        rows[name] = verify(opt.work, opt.study, name, f, curves[name] if opt.motion else None)
    if opt.motion:
        if opt.dest.resolve() == opt.motion.resolve():
            raise ValueError("Choose two different paths")
        opt.motion.write_text(json.dumps(timeline(curves), indent=2, allow_nan=False) + "\n")
    opt.dest.write_text(json.dumps(rows, indent=2) + "\n")
    for name, record in rows.items():
        print(name, {k: record["variants"][k]["at_peak"] for k in ("base", "takes")})

"""Join the 12 evaluated sleeve fits to the exact shot and prop clocks.

Feed this the two-camera rehearsal results from sweep_sections --edit-clock
and the skeleton report. This is separate from the final film ray checks.
"""

import argparse
import gzip
import json
from pathlib import Path

from score import LENGTH
from sweep_sections import RAYS, STATIONS, require_fit, source_time, summary

SHOTS = ("11", "28a")
GRIPS = {"Lead": ".R", "Junior": ".L", "Senior": ".R", "Bob": ".R", "Pony": ".L"}
CAST = (*GRIPS, "Host")


def check_clock(item, keys):
    shot = item["shot"]
    frames = LENGTH[shot]
    if (
        item["samples"] != keys
        or item["frames"] != frames
        or len(item["results"]) != frames
        or item["original_fit"]
    ):
        raise ValueError((shot, item["actor"], "Incomplete or wrong fitting"))
    for tick, row in enumerate(item["results"], 1):
        if row["tick"] != tick or row["source_time"] != round(source_time(tick, keys, frames), 6):
            raise ValueError((shot, item["actor"], "Wrong edit clock", tick))


def check_hand(who, rig):
    if rig["max_joint_gap_mm"] > 0.01:
        raise ValueError((who, "Disconnected bone"))
    if who == "Host":
        if "clink_wrist_shift_mm" in rig or "counter_lift_deg" not in rig:
            raise ValueError("The bartender keeps both hands at the counter")
        return {"counter_lift_deg": rig["counter_lift_deg"]}
    tag = GRIPS[who]
    wrist = rig["clink_wrist_shift_mm"]
    drift = rig["prop_space_bone_error_mm"]
    if set(drift) != {tag} or max(abs(wrist), abs(drift[tag])) > 0.001:
        raise ValueError((who, "Changed cup hand or grip"))
    return dict(side=tag, wrist_shift_mm=wrist, prop_space_bone_error_mm=drift[tag])


def publish(rigs, scans):
    result = {k: {} for k in SHOTS}
    paired = possible = frames = 0
    for item in scans:
        k, who = item["shot"], item["actor"]
        if k not in result or who not in CAST or who in result[k]:
            raise ValueError((k, who, "Unexpected or repeated scan"))
        rig = rigs[k]["actors"][who]
        check_clock(item, rig["ticks"])
        hand = check_hand(who, rig)
        arms = summary(item["results"])
        require_fit(arms, item["frames"])
        frames += item["frames"]
        for record in arms.values():
            for layer in ("outer", "lining"):
                paired += record[layer]["paired"]
                possible += record[layer]["rays"]
        result[k][who] = dict(frames=item["frames"], keys=rig["ticks"], hand=hand, sections=arms)
    for k in SHOTS:
        if set(result[k]) != set(CAST):
            raise ValueError((k, "Missing", sorted(set(CAST) - set(result[k]))))
    return {
        "clock": "25 fps. One-based output frames at the fractional source time.",
        "positions": STATIONS,
        "rays_per_position": RAYS,
        "actor_frames": frames,
        "layer_rays": possible,
        "paired": paired,
        "open_directions": possible - paired,
        "shots": result,
    }


def read(path):
    read_file = gzip.open if path.suffix == ".gz" else open
    with read_file(path, "rt", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rig", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("scans", type=Path, nargs="+")
    args = parser.parse_args()
    data = publish(read(args.rig), map(read, args.scans))
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
    print(data["actor_frames"], "actor frames", data["paired"], "of", data["layer_rays"])

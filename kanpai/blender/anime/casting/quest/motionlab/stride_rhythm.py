"""Read heel, forefoot, knee and pelvis timing on the released 30a bakes.

Run with the same output directory as stride_group.py and the production
sole archive. No keyframes are modified.
"""

import argparse
from contextlib import redirect_stdout
import sys
import json
from pathlib import Path

import numpy as np

from apply_take import load, source_digest
from joints import angle
from motion_guide import source
from plant import gaps
from stride_group import COUNT, PLAYERS, SHOT, SIDES, THRESHOLD, metrics

M = Path(__file__).resolve().parent


def edge_difference(rotation, points):
    """Front low point minus rear low point, in mm. A translation cancels."""
    a, b = np.quantile(points[:, 1], [0.17, 0.83])
    height = 1000 * (rotation[:, 2] @ points.T)
    front = points[:, 1] < a
    back = points[:, 1] > b
    if not front.any() or not back.any():
        raise ValueError("Sole needs a distinct toe and heel")
    return height[:, front].min(1) - height[:, back].min(1)


def observe(t, soles, receipt):
    if t.F != COUNT or source_digest(t) != receipt["pose"]:
        raise ValueError(f"Expected the released 30a performance for {t.who}")
    grounded = gaps(t, soles) < THRESHOLD
    measured = metrics(t, soles)
    if measured != receipt["after"]:
        raise ValueError("Shoe contacts changed")
    pelvis = t.world_at("Pelvis")
    lateral = t.world[0, :3, :3] @ np.array([1.0, 0.0, 0.0])
    events = []
    for i, tag in enumerate(SIDES):
        foot = "Foot" + tag
        diff = edge_difference(t.R[foot], soles[t.who + tag])
        thigh, knee, ankle = [t.at(k + tag) for k in ("Thigh", "Shin", "Foot")]
        bend = np.degrees(angle(knee - thigh, ankle - knee))
        for k in np.flatnonzero(grounded[i, 1:] & ~grounded[i, :-1]) + 1:
            # Keep partial steps for contact timing, omit them from the
            # four-frame load response at the right edge of the shot.
            window = slice(k, k + 5)
            valid = k + 4 < t.F and grounded[i, window].all()
            events.append(
                dict(
                    frame=int(k) + 1,
                    foot=tag,
                    local_low_offset=(
                        int(pelvis[k - 3 : k + 5, 2].argmin()) - 3 if valid and k >= 3 else None
                    ),
                    toe_minus_heel_mm=round(float(diff[k]), 2),
                    knee_deg=round(float(bend[k]), 2),
                    next_four_flex_deg=(
                        round(float(bend[window].max() - bend[k]), 2) if valid else None
                    ),
                    next_four_drop_mm=(
                        round(float(1000 * (pelvis[k, 2] - pelvis[window, 2].min())), 2)
                        if valid
                        else None
                    ),
                )
            )
    events.sort(key=lambda item: item["frame"])
    frames = [item["frame"] for item in events]
    if frames != receipt["landings"]:
        raise ValueError(f"Expected the same landing schedule for {t.who}")
    return dict(
        sha256=receipt["pose"],
        intervals=np.diff(frames).tolist(),
        contact_shift_mm=measured["sole_shift_mm"],
        double_support=len(measured["double"]),
        pelvis_z_range_mm=round(1000 * float(np.ptp(pelvis[:, 2])), 2),
        pelvis_side_range_mm=round(1000 * float(np.ptp(pelvis @ lateral)), 2),
        landings=events,
    )


def report(door, archive):
    group = json.loads((M / "stride-30a.json").read_bytes())["production"]["checks"]["group"]
    with np.load(archive, allow_pickle=False) as soles:
        rows = {
            n: observe(load(source(door, SHOT, n), door), soles, group["actors"][n])
            for n in PLAYERS
        }
    times = [v for data in rows.values() for v in data["intervals"]]
    samples = [
        e for row in rows.values() for e in row["landings"] if e["next_four_drop_mm"] is not None
    ]
    return dict(
        shot=SHOT,
        fps=25,
        frames=COUNT,
        threshold_mm=THRESHOLD * 1000,
        complete_landings=len(samples),
        no_extra_drop=sum(e["next_four_drop_mm"] == 0 for e in samples),
        less_than_one_degree=sum(e["next_four_flex_deg"] < 1 for e in samples),
        interval_count=len(times),
        twelve_or_thirteen=sum(t in (12, 13) for t in times),
        cast=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("door", type=Path)
    parser.add_argument("archive", type=Path)
    with redirect_stdout(sys.stderr):
        result = report(**vars(parser.parse_args()))
    print(json.dumps(result, allow_nan=False, indent=2))

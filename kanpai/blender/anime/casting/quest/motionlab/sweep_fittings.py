"""Account for both sleeves in every performance at the cut clock.

This ledger describes rehearsal geometry. The film check in sweep_coverage
uses the actual camera, frame and scene. An inward fold at a section cannot
be dismissed on the basis of a clean view from the front.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

from score import LENGTH
from sweep_audit import SHOTS
from sweep_clink import check_clock, read
from sweep_sections import RAYS, STATIONS, require_fit, summary


def assess(scan, keys, *, diagnostic=False):
    check_clock(scan, keys)
    shot, who = scan["shot"], scan["actor"]
    # At the end of the tray insert the cook leaves. Tests against him
    # after the insert would inflate the coverage of the actual film.
    n = 61 if (shot, who) == ("10", "Host") else LENGTH[shot]
    arms = summary(scan["results"][:n])
    sections = n * len(STATIONS)
    totals = Counter(actor_frames=n, sides=2, sections=2 * sections)
    issues = {}
    for side, arm in arms.items():
        totals["extra_view_frames"] += len(arm["exposure"])
        if arm["exposure"]:
            issues[side + " views"] = arm["exposure"]
        for name in ("outer", "lining"):
            layer = arm[name]
            measured = layer["paired"]
            missing = layer["skin_missing"]
            # A direction missing both surfaces is counted once as absent
            # skin. An open armhole can be measured only from valid skin.
            open_rays = layer["rays"] - measured - missing
            if (
                layer["rays"] != sections * RAYS
                or not 0 <= open_rays <= layer["fabric_missing"] <= open_rays + missing
                or layer["least_paired"] < 1
                or (missing and not diagnostic)
                or layer["closest_mm_tick_station"] is None
            ):
                raise ValueError((shot, who, side, name, "Incomplete skin or fabric sample"))
            if missing:
                issues[side + " " + name + " missing skin"] = missing
            totals.update(
                layer_rays=layer["rays"],
                paired=measured,
                open_directions=open_rays,
                missing_skin=missing,
            )
            totals["inward_rays"] += layer["cloth_before_skin"]
            if layer["review"]:
                issues[side + " " + name] = {
                    "frames": layer["review"],
                    "closest_mm_tick_station": layer["closest_mm_tick_station"],
                    "inward_rays": layer["cloth_before_skin"],
                }
    if not issues:
        require_fit(arms, n)
    detail = dict(frames=n, keys=keys, paired=totals["paired"], review=issues)
    if (shot, who) == ("21", "Bob"):
        from sweep_sections import lantern_review

        if flags := lantern_review(scan["results"][:n]):
            issues["lantern"] = flags
        detail["upper_left_layers"] = 2 * n
    return detail, totals


def publish(rigs, scans, shots=SHOTS, *, strict=False, diagnostic=False):
    if strict and diagnostic:
        raise ValueError("Choose strict or diagnostic output")
    if not shots or len(set(shots)) != len(shots) or not set(shots) <= set(SHOTS):
        raise ValueError("Invalid shot list")
    ordered = {shot: {} for shot in shots}
    totals = Counter()
    for scan in scans:
        k, who = scan["shot"], scan["actor"]
        if k not in ordered or who not in rigs[k]["actors"] or who in ordered[k]:
            raise ValueError((k, who, "Unexpected or repeated scan"))
        detail, counts = assess(scan, rigs[k]["actors"][who]["ticks"], diagnostic=diagnostic)
        ordered[k][who] = detail
        totals.update(counts)
    review = []
    for k in shots:
        names = rigs[k]["actors"]
        if not names or set(ordered[k]) != set(names):
            raise ValueError((k, "Missing performance", sorted(set(names) - set(ordered[k]))))
        ordered[k] = {who: ordered[k][who] for who in names}
        review.extend([k, who] for who, v in ordered[k].items() if v["review"])
    if strict and review:
        raise ValueError(("Review these fittings", review))
    return dict(
        clock="One-based edit ticks, 25 fps. 10 Host enters the test only on 1–61.",
        mode="diagnostic" if diagnostic else "strict" if strict else "review",
        stations=STATIONS,
        directions=RAYS,
        counts=dict(totals),
        performances=totals["sides"] // 2,
        review=review,
        shots=ordered,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rig", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("scans", type=Path, nargs="+")
    parser.add_argument("--shots", nargs="+", default=SHOTS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--strict", action="store_true")
    mode.add_argument(
        "--diagnostic",
        action="store_true",
        help="Include and flag missing skin samples for investigation. Does not certify a fit.",
    )
    args = parser.parse_args()
    data = publish(
        read(args.rig),
        map(read, args.scans),
        args.shots,
        strict=args.strict,
        diagnostic=args.diagnostic,
    )
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
    print(data["counts"], "inspect", data["review"])

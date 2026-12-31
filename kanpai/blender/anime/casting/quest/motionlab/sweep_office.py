"""Fit the outside of the card and badge cuffs after the white shirt.

The two openings are eccentric. Use the closest approach at each side
of the wrist, then carry the jacket's lining, folded hem and buttons with it.
Pass a work directory and a new report path to Blender to retest both fits.
"""

from pathlib import Path
import json, sys
import numpy as np

REVISION = "office jacket v1"
# 17 sectors, each covering four consecutive columns of the turned hem.
# Rows are jacket-to-shirt and jacket-to-arm clearance, in mm. The base
# trial already includes the independently fitted white shirt.
# fmt: off
TRIAL = (1,10,20,30,38,42,45,48,51,53,56,59,61,63,65,66,69,72,74,76,78,81,84,89,99,105)
CLEARANCE={
    "17": (
        [8.896, 6.68, 3.169, 1.145, 1.097, 2.219, 4.125, 7.612, 13.273, 17.695, 18.01, 17.022, 14.157, 11.034, 10.604, 11.22, 10.631],
        [14.702, 12.585, 8.593, 5.617, 5.552, 6.635, 8.594, 13.243, 18.18, 23.954, 24.866, 23.809, 20.798, 17.394, 16.455, 16.657, 16.264],
    ),
    "07": (
        [6.432, 5.455, 2.775, 0.88, 0.826, 2.521, 4.679, 8.579, 14.547, 19.019, 18.81, 18.261, 15.681, 12.611, 11.945, 11.331, 8.281],
        [12.004, 10.985, 7.891, 5.247, 5.171, 7.086, 9.793, 14.479, 20.955, 25.338, 26.435, 26.508, 22.868, 19.241, 18.188, 17.136, 14.004],
    ),
}
# fmt: on


def trim(clearances):
    from sweep_wrist import periodic

    data = np.asarray(clearances, dtype=float)
    if data.shape != (2, 17) or not np.isfinite(data).all() or np.any(data <= 0):
        raise ValueError("Need both clearances around the hem")
    room = np.minimum(data[0] - 3.6, data[1] - 9.3)
    return periodic(np.clip(0.86 * room, 0.0, 10.5))


def scan(work):
    from score import LENGTH
    from sweep_barrel import sectors
    from sweep_barrel_check import measure, summarize

    report = {
        "revision": REVISION,
        "side": ".R",
        "columns": 68,
        "note": "Minimum, median, maximum mm. Base has the adjusted shirt. 15 pairs of surfaces tested per pose and fit. Trials calibrate the pattern, checks cover every frame.",
        "shots": {},
    }
    for k in CLEARANCE:
        ticks = range(1, LENGTH[k] + 1)
        trial = (*TRIAL, LENGTH[k])
        record = report["shots"][k] = {"pattern_ticks": list(trial)}
        for fit, mode in (("shirt_only", "stock"), ("both", "both")):
            take = measure(work, k, "Lead", ticks, mode)
            record[fit] = summarize(take, ticks)
            if fit == "shirt_only":
                rows = [r for r in take["readings"] if r["tick"] in trial]
                reference = [sectors([r[field] for r in rows]) for field in ("lip", "under")]
                if not np.allclose(CLEARANCE[k], reference, atol=0.03, rtol=0):
                    raise ValueError((k, "Recheck the original jacket opening"))
            print("JACKET", k, fit, record[fit], flush=True)
    validate(report)
    return report


def validate(report):
    from score import LENGTH

    if (
        report["revision"] != REVISION
        or report["side"] != ".R"
        or report["columns"] != 68
        or set(report["shots"]) != set(CLEARANCE)
    ):
        raise ValueError("Need both right jacket sleeves")
    for k, record in report["shots"].items():
        if record["pattern_ticks"] != [*TRIAL, LENGTH[k]]:
            raise ValueError((k, "Wrong jacket calibration ticks"))
        old, new = record["shirt_only"], record["both"]
        for fit in (old, new):
            if (
                fit["ticks"] != [1, LENGTH[k]]
                or fit["checked"] != LENGTH[k]
                or fit["upper_contact_ticks"]
                or fit["closest_upper_contact_mm"] is not None
            ):
                raise ValueError((k, "Incomplete jacket check or surface intersection"))
            for key in ("shirt_mm", "edge_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm"):
                p = fit[key]
                if np.shape(p) != (3,) or not np.isfinite(p).all() or not 0 < p[0] <= p[1] <= p[2]:
                    raise ValueError((k, key, "Invalid sleeve distances"))
        for key in ("shirt_mm", "edge_mm"):
            if not np.allclose(old[key], new[key], rtol=0, atol=0.01):
                raise ValueError((k, "The shirt moved"))
        for key in ("jacket_to_shirt_mm", "jacket_to_arm_mm"):
            a, b = old[key], new[key]
            if b[0] < a[0] - 0.05 or b[1] >= a[1] or b[2] >= a[2]:
                raise ValueError((k, key, "Protect the tight side of the opening"))


def require(takes, report):
    from score import LENGTH

    validate(report)
    for shot in CLEARANCE:
        take = takes[shot]
        ticks = take.get("office_ticks", [])
        through = LENGTH[shot] if shot == "07" else 75
        if (
            ticks != list(range(1, len(ticks) + 1))
            or not through <= len(ticks) <= LENGTH[shot]
            or {s["right_jacket"] for s in take["settings"] if s.get("right_jacket")} != {REVISION}
        ):
            raise ValueError((shot, "Missing the fitted work jacket in close-up"))
    return "第 07 鏡遞卡和第 17 鏡捲袖的近景，另查了[外套和白袖口之間的空隙](kanpai-sweep-office.json)。"


if __name__ == "__main__":
    import argparse

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sweep_stage

    CLI = argparse.ArgumentParser(description=__doc__)
    CLI.add_argument("work", type=Path)
    CLI.add_argument("out", type=Path)
    args = CLI.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = scan(args.work)
    with args.out.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")

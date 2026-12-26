"""Match the six reverse photographs to their same-tick portrait frames."""

import argparse
from pathlib import Path

import numpy as np

from cheers_edit import PREFIX, camera_check, receipt, receipts
from cheers_portrait import ORDER, frames, ACCENT
from cut_motion import note, run

# Eyes open on both sides of the table. The same offset falls inside
# all six camera windows, including the first frame of Senior's portrait.
OFFSET = -4


def paired(primary, reverse, name, group):
    tick = ACCENT[name] + OFFSET
    if tick not in frames(name) or group["frame"] != tick:
        raise ValueError((name, tick, "Different time"))
    left, a = receipt(primary, name, tick)
    right, b = receipt(reverse, name, tick)
    camera_check(a["settings"], group["settings"], name)
    camera_check(b["settings"], group["settings"], name, camera="reverse")
    if {**a["settings"], "camera": "reverse"} != b["settings"]:
        raise ValueError((name, "The two camera exposures differ"))
    if a["sha256"] == b["sha256"] or not a["hairs"] == b["hairs"] == group["hairs"][name]:
        raise ValueError((name, "Duplicate image or different hair pose"))
    if a["deviation"] != b["deviation"] or np.linalg.norm(np.subtract(a["view"], b["view"])) < 0.4:
        raise ValueError((name, "Mismatched wrist or missing reverse view"))
    for row in (a, b):
        for k in ("eye", "mouth", "handle", "wrist", "top", "base"):
            if not all(0 < u < 1 for u in row["projection"][k]):
                raise ValueError((name, tick, k, "Clipped camera mark"))
    return (
        left,
        right,
        dict(
            frame=tick,
            portrait=a["sha256"],
            reverse=b["sha256"],
            ensemble=group["sha256"],
            cameras={
                label: dict(
                    position_m=row["view"],
                    lens_mm=row["lens_mm"],
                    filmback_mm=row["filmback_mm"],
                    focus_m=row["focus_m"],
                    projection=row["projection"],
                )
                for label, row in (("portrait", a), ("reverse", b))
            },
            wrist_deg=a["deviation"],
            reverse_seconds=b["seconds"],
        ),
    )


def sheet(stage, primary, reverse, out):
    group = receipts(stage)
    inputs = []
    graph = []
    rows = {}
    for name in ORDER:
        tick = ACCENT[name] + OFFSET
        a, b, rows[name] = paired(primary, reverse, name, group[tick - 1])
        for file in (a, b):
            i = len(graph)
            inputs += ["-threads", "1", "-i", str(file)]
            graph.append(f"[{i}:v]scale=960:540:flags=lanczos[p{i}]")
    labels = "".join(f"[p{k}]" for k in range(len(graph)))
    graph.append(labels + f"xstack=inputs={len(graph)}:grid=2x{len(ORDER)}[out]")
    out.mkdir(exist_ok=True, parents=True)
    path = out / (PREFIX + "angles.jpg")
    run(
        [
            *inputs,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[out]",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-threads",
            "1",
            str(path),
        ]
    )
    note(
        path,
        dimensions=[1920, 540 * len(ORDER)],
        offset=OFFSET,
        rows=rows,
        columns=["portrait", "reverse"],
        order=ORDER,
        device="CPU",
        seconds=round(sum(r["reverse_seconds"] for r in rows.values()), 3),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("stage", "portraits", "reverse", "out"):
        p.add_argument(k, type=Path)
    opt = p.parse_args()
    sheet(opt.stage, opt.portraits, opt.reverse, opt.out)

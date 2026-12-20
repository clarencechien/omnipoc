"""Check Blender's evaluated camera at opening, centre and closing on the entire edit."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import clear
from performer import Take
from lens import lens, expose
from shutter import configure
from sizing import CHART
from timeline import DURATIONS, CUTS

# The widest supported shutter spans the worst case at a camera change.
ANGLE = 320.0


def read(cam):
    data = cam.data
    # Compare rotation matrices to account for the two signs of a unit quaternion.
    return np.r_[
        cam.location[:],
        np.array(cam.rotation_quaternion.to_matrix()).ravel(),
        data.clip_start,
        data.lens,
        data.dof.focus_distance,
        data.dof.aperture_fstop,
    ]


def inspect(work, shot, length):
    s = clear()
    actors = {}
    for path in sorted((work / "motion").glob(shot + "-*.npz")):
        who = path.stem.split("-")[1]
        q = CHART[who]
        actors[who] = SimpleNamespace(
            take=Take(work / "motion", shot, who),
            senior=who == "Senior",
            head=SimpleNamespace(scale=q.zoom * q.unit),
        )
    s.name = shot
    s.frame_end = frames = actors["Lead"].take.F
    cam = lens(s)
    stage = SimpleNamespace(s=s, F=length, cam=cam, actors=actors)
    configure(stage, ANGLE)
    error = []
    for j in range(1, length + 1):
        for sample in (j - ANGLE / 720, j, j + ANGLE / 720):
            tick = 1 + (sample - 1) * frames / length
            s.frame_set(int(tick), subframe=tick - int(tick))
            actual = read(cam)
            # Independently evaluate the composition in editor time. Interpolation
            # across a hard cut would change transform, focal length or focus.
            expose(s, cam, actors, sample, tick)
            error.append(np.abs(actual - read(cam)))
    e = np.array(error)
    worst = e.max(axis=0)
    assert e[1::3].max() < 2.0e-5, (shot, "centre", e[1::3].max())
    assert worst[:3].max() < 0.0002 and worst[3:12].max() < 0.00001, (shot, worst)
    assert worst[12:].max() < 0.0002, (shot, worst)
    return dict(
        angles=CUTS[shot],
        shutter_deg=ANGLE,
        samples=len(e),
        max_position_axis_mm=round(float(worst[:3].max()) * 1000, 6),
        max_focus_mm=round(float(worst[14]) * 1000, 6),
        max_rotation_element_error=round(float(worst[3:12].max()), 9),
        max_focal_length_mm=round(float(worst[13]), 7),
    )


def main():
    work = Path(sys.argv[sys.argv.index("--") + 1])
    report = {s: inspect(work, s, n) for s, n in DURATIONS.items()}
    (work / "camera.json").write_text(json.dumps(report, indent=2) + "\n")
    print("EXPOSURES", report)


if __name__ == "__main__":
    main()

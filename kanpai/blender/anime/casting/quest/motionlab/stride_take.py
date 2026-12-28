"""Apply the tested gait-motion hand-offs to the released performance of shot 23."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from apply_take import archive, load, save, source_digest
from gait_trial import N, SIDES, UPSTREAM, cycle, metrics, norms, source, support, timing_only
from plant import gaps
from stride_camera import footprint

SHOT = "23"
COUNT = 116
LANDINGS = [11, 21, 31, 40, 50, 60]
RELEASE = "9a151e7bdc272e2b3a9094f5966c43f8eee8dfa01bfa92e5ab70fd7dd8d73bd4"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(t, ref, soles):
    if t.F != COUNT or ref.F != COUNT or source_digest(ref) != RELEASE:
        raise ValueError("Use the hybrid shot 23 from the release, not the layered rehearsal")
    if not np.array_equal(t.case, ref.case) or not np.array_equal(t.world, ref.world):
        raise ValueError("Moved briefcase or root path")
    for name in t.parents:
        legs = name.startswith(("Thigh.", "Shin.", "Foot."))
        at = 64 if legs else 0
        for x, y in [(t.R[name], ref.R[name]), (t.world_at(name), ref.world_at(name))]:
            if not np.allclose(x[at:], y[at:], rtol=0, atol=1.0e-7):
                raise ValueError(f"Unintended motion at {name}")
    before = metrics(ref, soles, ref)
    after = metrics(t, soles, ref)
    distances = gaps(t, soles)
    if (
        after["shared_frames"] != LANDINGS
        or after["sole_shift_mm"]["max"] > 0.01
        or np.max(np.min(distances, axis=0)) > 0.003
        or np.min(distances) < 0
        or after["shin_deg_per_frame_peak"] > before["shin_deg_per_frame_peak"] + 0.01
        or max(after["max_knee_shift_mm"], after["max_ankle_shift_mm"]) > 21
    ):
        raise ValueError(("Stride outside tested envelope", after))
    return dict(
        before=before,
        after=after,
        unchanged_from=65,
        max_upper_joint_change_mm=round(
            float(
                1000
                * max(
                    norms(t.world_at(n) - ref.world_at(n)).max()
                    for n in t.parents
                    if not n.startswith(("Thigh.", "Shin.", "Foot."))
                )
            ),
            6,
        ),
        landing_clearances_mm=np.round(distances[:, np.array(LANDINGS) - 1].T * 1000, 4).tolist(),
    )


def bake(work, examples, out):
    if out.resolve() in (work.resolve(), (work / "layers").resolve()):
        raise ValueError("Choose a new working directory for the take")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("motion", "textiles"):
        link, src = out / name, (work / name).resolve(strict=True)
        if not link.exists():
            link.symlink_to(src, target_is_directory=True)
        if link.resolve() != src:
            raise ValueError(f"Unexpected input directory {link}")
    with np.load(work / "soles.npz", allow_pickle=False) as z:
        soles = {"Lead" + s: z["Lead" + s] for s in SIDES}
    src = cycle(examples)
    raw = source(work, SHOT, "Lead")
    before = source_digest(raw)
    ref = load(raw, work)
    marks = support(ref, soles)
    phase = np.interp(np.arange(N), marks, np.arange(len(marks)) * 0.5)
    take = timing_only(ref, soles, src, phase)
    compare(take, ref, soles)
    # Leave unedited keys exactly as released, including the full hold at the end.
    for name in take.parents:
        if name.startswith(("Thigh.", "Shin.", "Foot.")):
            changed = np.max(abs(take.R[name] - ref.R[name]), axis=(1, 2)) > 1e-7
            take.place(name, np.where(changed[:, None, None], take.R[name], ref.R[name]))
    save(take, out, before)
    t = load(source(out, SHOT, "Lead"), out)
    framing = dict(before=footprint(ref, soles, original=True), after=footprint(t, soles))
    if framing["after"]["bottom_margin_px"] < 36 or framing["after"]["rightmost_px"] > 645:
        raise ValueError("Recheck shoes and subtitles")
    report = dict(
        framing=framing,
        shot=SHOT,
        actor="Lead",
        frames=t.F,
        fps=25,
        motion_window=[1, N],
        upstream=UPSTREAM,
        transfer="double support timing only",
        examples={k: sha(examples / k) for k in ["walk.bvh", "walk.csv", "mix.csv"]},
        source=source_digest(ref),
        pose=source_digest(t),
        archive_sha256=sha(archive(t, out)),
        **compare(t, ref, soles),
    )
    (out / "stride.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "examples", "out"):
        parser.add_argument(key, type=Path)
    result = bake(**vars(parser.parse_args()))
    print("Shared support at", result["after"]["shared_frames"], "pose", result["pose"])

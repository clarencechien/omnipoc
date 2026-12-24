"""Tighten fibre contacts at the photographed pose without changing camera or rig.

Blender -P izakaya_refine.py -- stage WORK CACHE OUT
    Continue a stage run and rephotograph frames whose groom still had contact.
Blender -P izakaya_refine.py -- hands WORK CACHE OUT --samples 28
    Render the matched side camera with the same residual check at every tick.

Keep the base settings and the ten-pass groom in the production record. A
local projection, if needed, starts at the final guide-driven hair positions.
Each extra neighbourhood search is recorded with its code hash.
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
from wisp import Hair

RECIPE = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def verify(row, passes):
    """Test the photographed curve positions and the provenance of each re-bin."""
    if not row["audit_pairs"] or any(
        row[k] for k in ("after", "peak_after_um", "over_50um", "over_100um")
    ):
        raise ValueError(f"Unresolved strand at {row['frame']}")
    if "refinement" in row:
        retry = row["refinement"]
        attempts = retry["attempts"]
        if (
            not 1 <= len(attempts) <= 4
            or retry["recipe_sha256"] != RECIPE
            or retry["base_passes"] != passes
            or retry["base_pairs"] < 1
            or retry["base_peak_um"] < 1
            or retry["contact_rebuilds"] != len(attempts)
            or attempts[-1] != [len(attempts), 0, 0.0]
            or any(
                k != i or count < 1 or um < 1 for i, (k, count, um) in enumerate(attempts[:-1], 1)
            )
            or not (0 <= retry["delta_p95_mm"] <= retry["delta_peak_mm"] < 2.2)
            or not (0 <= retry["root_peak_mm"] <= 0.19005)
            or not (0 <= row["max_change_um"] <= 1080.05)
            or not (1 <= retry["changed_points"] <= retry["points"])
        ):
            raise ValueError(f"Invalid contact projection at {row['frame']}")


class CheckedHair(Hair):
    def prepare(self, frame):
        offset, base, t0 = super().prepare(frame)
        if not base[3]:
            return offset, base, t0, None

        # A closing move can put a pair outside the original neighbourhood
        # into contact. Rebuild the broad phase around the exact current
        # positions and project only local contacts. follow(..., passes=0)
        # runs its adjacency closure and final audit without a length pass.
        # Preserve the bind shape for random access and shutter evaluation.
        rest = self.rest
        first = self.tmp.copy()
        trials = []
        try:
            for count in range(1, 5):
                self.rest = self.tmp.copy() if trials else first
                stats = self.project(np.zeros_like(offset), 0)
                trials.append([count, int(stats[3]), round(float(stats[4] * 1e6), 3)])
                if not stats[3]:
                    break
            else:
                raise ValueError(f"Unresolved fibre contact {self.tag} {frame} {trials}")
        finally:
            self.rest = rest

        # Keep original input statistics, final output statistics, and
        # enforce strand.cpp's travel limits against the original target,
        # not just against the most recent projection.
        original = rest + offset[self.ids]
        travel = np.linalg.norm(self.tmp - original, axis=1)
        roots = travel[self.fibers[:, 0]]
        if travel.max() > 0.00108005 or roots.max() > 0.00019005:
            raise ValueError(f"Excess fibre displacement for {self.tag} at {frame}")
        stats[:3] = base[:3]
        stats[7] = float(travel.max())
        delta = np.linalg.norm(self.tmp - first, axis=1) * 1000
        record = dict(
            recipe_sha256=RECIPE,
            base_passes=self.passes,
            base_pairs=int(base[3]),
            base_peak_um=round(float(base[4] * 1e6), 3),
            attempts=trials,
            contact_rebuilds=len(trials),
            changed_points=int(np.count_nonzero(delta)),
            points=len(delta),
            root_peak_mm=round(float(roots.max()) * 1000, 6),
            delta_p95_mm=round(float(np.percentile(delta, 95)), 6),
            delta_peak_mm=round(float(delta.max()), 6),
        )
        print("RECHECKED", self.tag, frame, json.dumps(record), flush=True)
        return offset, stats, t0, record

    def pose(self, frame, result=None):
        off, counts, t0, record = result if result is not None else self.prepare(frame)
        row = super().pose(frame, (off, counts, t0))
        if record:
            row["refinement"] = record
        verify(row, self.passes)
        return row


def inventory(root, base):
    """Compute the pickup list without weakening the resume settings check."""
    from izakaya_lens import ALL, mark

    redo = []
    missing = []
    for i in range(1, 147):
        side = root / f"{i:04}.json"
        png = side.with_suffix(".png")
        if not side.exists() or not png.exists():
            missing.append(i)
            continue
        row = json.loads(side.read_bytes())
        if row["settings"] != base or row["frame"] != i or row["view"] != mark(i)[0]:
            raise ValueError(f"Different frame or production settings: {side}")
        if hashlib.sha256(png.read_bytes()).hexdigest() != row["sha256"]:
            missing.append(i)
            continue
        hairs = row["hairs"]
        if set(hairs) != set(ALL) or any(
            x["frame"] != i or not x["audit_pairs"] for x in hairs.values()
        ):
            raise ValueError(f"Missing groom receipt: {side}")
        if any(x["after"] for x in hairs.values()):
            redo.append(i)
        else:
            for x in hairs.values():
                verify(x, base["passes"])
    return redo, missing


def retake(options, stage):
    root = options.out
    report = root / "production.json"
    production = json.loads(report.read_bytes())
    s = production["settings"]
    if (s["engine"], s["device"], s["fps"], s["width"], s["height"], s["passes"], s["shot"]) != (
        "CYCLES",
        "CPU",
        25,
        1280,
        720,
        10,
        "28d",
    ):
        raise ValueError("Use the original 28d production settings")
    if s["scripts"] != stage.sources() or s["blender"] != stage.bpy.app.version_string:
        raise ValueError("Changed rig, camera or Blender")
    if s["set_sha256"] != stage.sha(M.parents[2] / "atelier" / "shots" / "28d.blend"):
        raise ValueError("Different stage")
    for n in stage.ALL:
        if s["motion"][n] != stage.sha(options.work / "motion" / ("28d-" + n + ".npz")) or s[
            "pads"
        ][n] != stage.sha(options.cache / (n + "-pads.npz")):
            raise ValueError(f"Changed motion or hand correction: {n}")
    redo, missing = inventory(root, s)
    print("PICKUPS", redo, "remaining", len(missing), flush=True)
    if not redo and not missing:
        return
    # Preserve inspected versions until the replacement images and their
    # receipts have been verified. Temp images are atomically installed by stage.
    archive = options.cache / "pickup" / root.name
    for i in redo:
        side = root / f"{i:04}.json"
        dest = archive / json.loads(side.read_bytes())["sha256"]
        dest.mkdir(parents=True, exist_ok=True)
        for path in (side, side.with_suffix(".png")):
            backup = dest / path.name
            if backup.exists() and stage.sha(backup) != stage.sha(path):
                raise ValueError(f"Existing backup differs {backup}")
            if not backup.exists():
                shutil.copy2(path, backup)
    opts = SimpleNamespace(
        work=options.work,
        cache=options.cache,
        out=root,
        review_first=False,
        frames=redo + missing,
        redo=True,
        shutter=s["shutter"],
        width=s["width"],
        samples=s["samples"],
        passes=s["passes"],
        jobs=3,
    )
    stage.task(opts)
    if json.loads(report.read_bytes()) != production or any(inventory(root, s)):
        raise ValueError("Changed cast or incomplete pickups")


def main():
    import izakaya_stage as stage

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("camera", choices=("stage", "hands"))
    for key in ("work", "cache", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--samples", type=int, default=28, help="Side camera only")
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    # Scope the change to the casting factory, keeping previous films and
    # the camera/exposure hash independent of the adaptive collision pass.
    with patch.object(stage, "Hair", CheckedHair):
        if opts.camera == "stage":
            retake(opts, stage)
        else:
            from toast_detail import roll

            opts.overhead = opts.before = opts.redo = False
            opts.width = 1280
            opts.shutter = 126.0
            opts.passes = 10
            opts.offsets = None
            if opts.samples < 1:
                p.error("Invalid sample count")
            for name in stage.ALL:
                roll(opts, name)


if __name__ == "__main__":
    main()

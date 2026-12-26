"""Resolve contacts that stalled after three neighbourhood rebuilds in 28d.

Drop-in Blender entry point for the Cheers cameras. The ordinary rig, ten
passes, contact distance, radii, travel bounds and final audit stay intact.
Record this adjunct separately on just the photographed poses that use it.
"""

import hashlib
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

EXTENSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

ROOT_WEIGHT = 0.014


def validate_projection(record):
    change = record.get("root_projection")
    if len(record["attempts"]) < 4 and change is None:
        return
    if (
        change != dict(source_sha256=EXTENSION, attempt=4, minimum_weight=ROOT_WEIGHT)
        or len(record["attempts"]) != 4
        or record["attempts"][-1] != [4, 0, 0.0]
        or not 0 <= record["root_peak_mm"] <= 0.19005
        or not 0 < record["delta_peak_mm"] < 2.2
    ):
        raise ValueError("Unverified root projection")


def resolved_class():
    from izakaya_refine import CheckedHair

    class RootProjection(CheckedHair):
        def prepare(self, frame):
            self.rebuild = 0
            result = super().prepare(frame)
            record = result[3]
            if self.rebuild == 4:
                record["root_projection"] = dict(
                    source_sha256=EXTENSION, attempt=4, minimum_weight=ROOT_WEIGHT
                )
                validate_projection(record)
                print(
                    "ROOT PROJECTION",
                    self.tag,
                    frame,
                    record["changed_points"],
                    record["delta_peak_mm"],
                    flush=True,
                )
            return result

        def project(self, offset, passes):
            # Only the zero-pass closure uses this counter. Bind and normal
            # playback see the original root weights. Moving roots slightly
            # keeps a stalled pair from being snapped back to float precision.
            if passes:
                return super().project(offset, passes)
            self.rebuild += 1
            if self.rebuild != 4:
                return super().project(offset, passes)
            saved = self.elastic
            try:
                self.elastic = np.maximum(saved, np.float32(ROOT_WEIGHT))
                return super().project(offset, passes)
            finally:
                self.elastic = saved

    return RootProjection


def main():
    import grip_stage
    import cheers_stage

    i = sys.argv.index("--") + 1
    with patch.object(grip_stage, "CheckedHair", resolved_class()):
        if sys.argv[i] == "macro":
            del sys.argv[i]
            runpy.run_path(str(M / "cheers_macro.py"), run_name="__main__")
        else:
            cheers_stage.main()


if __name__ == "__main__":
    main()

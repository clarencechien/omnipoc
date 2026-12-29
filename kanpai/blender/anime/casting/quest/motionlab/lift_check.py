"""Verify the loaded arms, neighbours and sight lines of the 28d shoulder take.

Run in Blender with -- WORK CACHE OUTPUT --layers CAPTURE. The optional
'hands' subcommand additionally displaces one evaluated point on purpose.
"""

from pathlib import Path
import sys
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path.insert(0, str(M))
import lift_stage as lift
import cheers_exchange_check as checks
import cheers_hand_probe as hand_probe
import cheers_sections as sections
import grip_exposure


def hands(opt):
    with patch.object(hand_probe, "perform", lift.perform):
        proof = hand_probe.verify(opt.work, opt.cache, opt.layers)
    proof["scripts"].update(
        {
            p: lift.table.stage.sha(M / p)
            for p in ("lift_motion.py", "lift_stage.py", "lift_check.py")
        }
    )
    sections.persist(opt.out / "lift-hands.json", proof)


def verify(opt):
    # Inspect the original face-only skeleton before appending the extra
    # deformation channel. The full-clothes and room passes bake all bones.
    with patch.object(checks, "take", lift.motion.take):
        faces = checks.inspect(opt.work, log=opt.out / "axes.json")
    sources = sections.sleeve_sources()
    with lift.perform(), patch.object(grip_exposure, "take", lift.table.stage.take):
        clothes = {
            n: sections.sleeve(opt, face["surface"], n, sources) for n, face in faces.items()
        }
    with lift.perform(), patch("cheers_clearance.HandTrace", checks.aligned_trace(opt.cache)):
        sections.measured_room(lift.table.stage.build(opt), opt, faces, clothes)


if __name__ == "__main__":
    i = sys.argv.index("--") + 1
    separate = sys.argv[i] == "hands"
    if separate:
        sys.argv.pop(i)
    opt = lift.table.options(__doc__, compare=True)
    if opt.frames or not opt.layers:
        raise ValueError("Expected the whole take and its independent hand capture")
    opt.out.mkdir(parents=True, exist_ok=True)
    (hands if separate else verify)(opt)

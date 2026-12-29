"""28d | Retake the izakaya exchange with articulated shoulder blades.

Inside Blender, use -- prepare WORK CACHE first. For the ensemble, pass
-- WORK CACHE OUTPUT --width 1280 --samples 44 --shutter 126 --passes 10.
"""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
import actor
import cheers_exchange as exchange
import cheers_stage as cheers
import lift_motion as motion

table = exchange.table
previous = cheers.signature


def signature(t):
    h = sha256(previous(t).encode())
    h.update((M / "lift_motion.py").read_bytes())
    return h.hexdigest()


@contextmanager
def cast(take=motion.solo):
    """Extend the Blender armature only while creating these six actors."""
    original = actor.bones

    def bones(who, add):
        original(who, add)
        add(*motion.helper(who))

    with patch.object(actor, "bones", bones), patch.multiple(
        cheers, take=take, signature=signature
    ):
        yield


@contextmanager
def perform():
    from lift_sleeve import tailor

    with cast(motion.take), exchange.perform(), tailor():
        facing = table.stage.take
        previous_sources = table.stage.sources
        actors = {}

        def dressed(work, name):
            if name not in actors:
                actors[name] = motion.rigged(facing(work, name))
            return actors[name]

        def sources():
            files = ["lift_motion.py", "lift_sleeve.py", "lift_stage.py"]
            return {**previous_sources(), **{f: table.stage.sha(M / f) for f in files}}

        with patch.multiple(table.stage, take=dressed, sources=sources):
            yield


def main():
    job = sys.argv[sys.argv.index("--") + 1]
    if job in ("prepare", "section", "contact"):
        with cast():
            cheers.main()
    elif job == "capture":
        import grip_capture

        work, cache, output = map(Path, sys.argv[sys.argv.index("--") + 2 :])
        with cast(), cheers.performance(), patch.multiple(
            grip_capture, take=motion.solo, signature=signature
        ):
            for name in grip_capture.ALL:
                grip_capture.report_mesh(work, cache, output, name)
    else:
        opt = table.options(__doc__)
        with perform():
            table.stage.task(opt)


if __name__ == "__main__":
    main()

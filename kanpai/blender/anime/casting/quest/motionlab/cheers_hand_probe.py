"""Quick counter-test of the six 28d hand traces, in Blender without clothes or Cycles.

Run inside Blender with -- WORK CACHE LAYERS OUTPUT.json. A deliberate
0.1 mm error must be detected even if the subdivision order is different.
Only an in-memory copy of the final comparison pose is changed.
"""

from copy import copy
from pathlib import Path
import argparse
import json
import sys

import bpy
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from actor import Actor
from cheers_exchange_check import aligned_trace, perform, table
from studio import clear


def counter_test(trace, actor, graph):
    # Use a fresh copy of the last sample. The capture, skin, and reference
    # used by the production checker remain unmodified.
    control = copy(trace)
    control.info = trace.info.copy()
    control.samples = trace.samples.copy()
    control.samples[-1, 119, 1] += 0.1
    try:
        control.check(actor, graph, 146)
    except ValueError as err:
        details = err.args[0]
        if (
            not isinstance(details, tuple)
            or details[:3] != ("Hand drift in mm", trace.name, 146)
            or not 0.089 <= details[3] <= 0.111
        ):
            raise
        return round(details[3], 6)
    raise ValueError("The deliberately shifted reference should have failed")


def verify(work, cache, layers):
    stage = table.stage
    probe = aligned_trace(cache)
    records = {}
    with perform():
        for name in table.plan.MARKS:
            scene = clear()
            motion = stage.take(work, name)
            scene.frame_end = motion.F
            actor = Actor(name, detail=1, shot="28d").setup(["skin"])
            stage.bake(actor, motion, world=True)
            stage.hands(actor, motion, cache)
            stage.polish(actor)
            table.place(actor)
            trace = probe(layers, name, stage.sha(cache / (name + "-pads.npz")))
            for frame in range(1, 147):
                scene.frame_set(frame)
                graph = bpy.context.evaluated_depsgraph_get()
                if frame == 146:
                    rejected = counter_test(trace, actor, graph)
                trace.check(actor, graph, frame)
            if not np.isfinite(rejected):
                raise ValueError("Missing control")
            records[name] = dict(**trace.info, shifted_delta_mm=rejected)
            print("HAND", name, trace.info["max_delta_mm"], "REJECT", rejected, flush=True)
    files = (
        "cheers_hand_probe.py",
        "cheers_hand_ids.py",
        "cheers_exchange_check.py",
        "cheers_clearance.py",
        "cheers_exchange.py",
        "grip_capture.py",
    )
    return dict(
        shot="28d",
        blender=bpy.app.version_string,
        scripts={p: stage.sha(M / p) for p in files},
        control=dict(frame=146, live_vertex=119, axis="Y", offset_mm=0.1),
        hands=records,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for option in ("work", "cache", "layers", "dest"):
        cli.add_argument(option, type=Path)
    opt = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if opt.dest.exists():
        cli.error("Use a fresh destination for this diagnostic")
    proof = verify(opt.work, opt.cache, opt.layers)
    opt.dest.parent.mkdir(parents=True, exist_ok=True)
    with opt.dest.open("x") as out:
        json.dump(proof, out, indent=2, allow_nan=False)
        out.write("\n")

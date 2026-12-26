"""Film a second 28d at the izakaya table with the Cheers performances.

blender -b --factory-startup -t 4 --python-exit-code 1 -P cheers_table.py \
    -- WORK CACHE DEST --width 1280 --samples 40
"""

import argparse
from contextlib import contextmanager
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
from mathutils import Matrix
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import cheers_blocking as plan
from cheers_cuff import tailor
from cheers_eyeline import company as partners
import cheers_stage
from cheers_fibre import resolved_class
from cheers_supper import service
import grip_stage
import izakaya_stage as stage
from joints import zr
from shapes import blank
import shutter


def place(actor):
    """Reposition every child after the full local motion has been solved.

    The change of coordinates is constant through the take, with no scale
    or pitch. Gravity and the solve in the actor's own frame are invariant.
    The lamp targets and lens get updated world-space marks.
    """
    t = actor.take
    if actor.rig.parent or np.ptp(t.world, axis=0).max() > 1e-10:
        raise ValueError("Expected a fixed, unparented 28d floor rig")
    target = plan.world(actor.who)
    change = target @ np.linalg.inv(t.world[0])
    np.testing.assert_allclose(change[2], [0, 0, 1, 0], atol=1e-6)
    np.testing.assert_allclose(change[:3, :3].T @ change[:3, :3], np.eye(3), atol=1e-6)
    root = blank("Floor mark | " + actor.who)
    root.matrix_world = Matrix(change.tolist())
    actor.rig.parent = root
    actor.table_frame = change
    t.world = np.broadcast_to(target, t.world.shape).copy()
    actor.marks = stage.features(t)
    return actor


def light(company, original, angle):
    original(company, angle)
    company.service = service(company)
    for portrait in company.stage.rims:
        # Keep the key partly tied to the room and the edge tied to the
        # hair. Avoid two hot rims at the point where the actors lean in.
        turn = portrait.actor.table_frame
        theta = np.arctan2(turn[1, 0], turn[0, 0])
        for lamp, vector, _ in portrait.boxes:
            edge = lamp.name.startswith(("Warm edge |", "Rake |"))
            gain = 0.88 if edge else 0.61
            vector[:] = zr(gain * theta) @ vector
            if edge:
                lamp.data.energy *= 0.83
            if lamp.name.startswith("Bounce |"):
                lamp.data.energy *= 1.12
        portrait.pose(1)
    bpy.context.view_layer.update()


@contextmanager
def dinner():
    # The cast and both closets belong to the original 28d production.
    # All changes are scoped to this shot and a separate set of receipts.
    with patch.object(
        grip_stage, "CheckedHair", resolved_class()
    ), cheers_stage.performance(), tailor():
        original = stage.casting
        performance = stage.take
        players = {}

        def facing(work, name):
            if not players:
                players.update(partners(work, performance))
            return players[name]

        source_files = stage.sources
        original_light = stage.light

        def sources():
            paths = [
                M / f"cheers_{stem}.py"
                for stem in ("blocking", "table", "supper", "fibre", "eyeline", "cuff")
            ]
            paths += [M.parents[1] / f"{p}.py" for p in ("snacks", "light", "recover", "seating")]
            return {**source_files(), **{p.name: stage.sha(p) for p in paths}}

        cuts = [r[1] for r in plan.CUTS]
        with patch.dict(shutter.CUTS, {"28d": cuts}), patch.multiple(
            stage,
            take=facing,
            casting=lambda options, name: place(original(options, name)),
            light=lambda company, angle: light(company, original_light, angle),
            expose=plan.expose,
            path=plan.path,
            project_features=plan.project_features,
            mark=plan.mark,
            sources=sources,
        ):
            yield


def options(description, *, compare=False):
    parser = argparse.ArgumentParser(description=description)
    for key in ("work", "cache", "out"):
        parser.add_argument(key, type=Path)
    if compare:
        parser.add_argument("--layers", type=Path, help="Compare with the hand viewer buffers")
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--passes", type=int, default=10)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--shutter", type=float, default=126.0)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--frames", nargs="+", type=int, choices=range(1, 147), metavar="FRAME")
    parser.set_defaults(redo=False, review_first=False)
    opt = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if (
        not 0 <= opt.shutter <= 320
        or opt.width % 16
        or min(opt.jobs, opt.width, opt.samples, opt.passes) < 1
    ):
        parser.error("Invalid exposure or dimensions")
    return opt


if __name__ == "__main__":
    opt = options(__doc__)
    with dinner():
        stage.task(opt)

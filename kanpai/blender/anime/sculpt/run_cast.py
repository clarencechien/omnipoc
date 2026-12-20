"""Compile the new cast on top of the prior three-view registration."""

from pathlib import Path
import sys

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "turn"))
import render_cast as turn
from render_cast import run

sys.path.insert(0, str(D))
import meshwork, loft


def fit(s, h, who):
    rec = turn.fit(s, h, who)
    rec["topology"] = meshwork.resculpt(s, h, who)
    import bpy

    bpy.context.view_layer.update()
    loft.style(s, h, who)
    return rec


def costume(s, who):
    turn.costume(s, who)
    import facings

    facings.finish(s, who)


if __name__ == "__main__":
    turn.groom.fibers = loft.draw
    run.faces.fit = fit
    run.sweeps.style = lambda *args: None
    run.sewing.fit = costume
    run.settle = loft.settle
    run.render.Hair = loft.Hair
    if "--film" in sys.argv:
        from functools import partial
        import film

        film.movie = partial(film.movie, crf=17)
    if "--studio" in sys.argv:
        import rotations

        sys.modules["headshots"] = rotations
    run.main()

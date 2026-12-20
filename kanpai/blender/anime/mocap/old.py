"""Re-photograph the preceding saved Lead under the same fitting lights."""

import bpy, sys
from pathlib import Path

D = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(D / "physique"), str(D / "sculpt")]
import study

s = bpy.context.scene
s.render.resolution_percentage = 100
work = Path(sys.argv[-1]).resolve() / "before"
work.mkdir(exist_ok=True, parents=True)
study.draw(s, work, ["Lead", "whole-1", "whole-54", "turn-54", "R-64", "tailor-1"])

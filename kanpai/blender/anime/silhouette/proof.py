"""Read the rig back from disk and evaluate deformation on the actual saved mesh."""

import bpy, sys, json
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "physique"), str(D.parent / "sculpt")]
import clearance, study
from check_actor import check

if __name__ == "__main__":
    scene = bpy.context.scene
    work = Path(sys.argv[-1]).resolve()
    work.mkdir(parents=True, exist_ok=True)
    old = "--original" in sys.argv
    if not old:
        assert scene.get("silhouette_fit")
        check(scene, work)
        scene.render.resolution_percentage = 100
        frames = range(1, scene.frame_end + 1)
    else:
        frames = [1, 32, 54, 64, 81, 120, scene.frame_end]
    report = clearance.check(scene, ["Lead"], frames)
    (work / "motion.json").write_text(json.dumps(report, indent=2) + "\n")
    study.draw(scene, work, ["Lead", "whole-1", "whole-54", "turn-54", "R-64", "r-64", "l-64", "L-64"])

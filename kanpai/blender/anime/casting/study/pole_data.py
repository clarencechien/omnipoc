"""Rebuild the embedded joint samples of arm.html with Blender 4.3.2.

blender -b --factory-startup --python-exit-code 1 -P casting/study/pole_data.py
"""

from pathlib import Path
import json
import sys

import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
import mocap_reach as demo
import rigs


def sample(who):
    if who == "Rigify":
        rig, names, pole = demo.new_rig()
    else:
        rigs.clear()
        rig = rigs.Actor(who).rig
        rigs.make_ik(rig)
        names = ("Reach Wrist.L", "Arm.L", "Forearm.L", "Wrist.L")
        pole = "Pole Forearm.L"
    bpy.context.scene.frame_set(1)
    poses = list(demo.plan(rig, names))
    demo.animate(rig, names, pole, poses)
    return demo.check(rig, names, poses)


def millimetres(pair):
    return [[round(1000 * v, 3) for v in point] for point in pair]


def data():
    rows = {"CMU": [millimetres((e - s, w - s)) for s, e, w in demo.read_clip()]}
    for who in ("Rigify", "Bob", "Pony", "Lead", "Junior", "Senior", "Host"):
        rows[who] = [millimetres(pair) for pair in sample(who)]
    assert all(len(poses) == demo.FRAMES for poses in rows.values())
    return rows


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Use blender -b --factory-startup")
    text = json.dumps(data(), separators=(",", ":"), allow_nan=False)
    page = D / "arm.html"
    tag = '<script type="application/json" id="centres">'
    before, _, section = page.read_text(encoding="utf-8").partition(tag)
    _, end, after = section.partition("</script>")
    assert end and tag not in after
    page.write_text(before + tag + text + end + after, encoding="utf-8")

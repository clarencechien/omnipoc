"""Two orthographic views of the same posed right shoulder, with three fittings.

Use Blender to render six stills. Run the script with ordinary Python to lay
them out. The camera, rig, pose, sleeve material and lighting are fixed.
"""

import argparse
import math
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import numpy as np

TICK = 68
ANGLES = (0, -56)


def shoot_pair(work, folder, initial):
    import bpy
    import sweep_probe as probe
    from studio import configure, lamp, aim, shoot
    from joints import point, zr

    actor = next(t for t in probe.takes(work, "10") if t.who == "Junior")
    if initial:
        with patch.object(probe.stage.sleeve, "ease_inset", lambda a: {}):
            body = probe.prepare(actor, work)
    else:
        body = probe.prepare(actor, work)
    t = body.take
    s = bpy.context.scene
    cam = configure(s, 8, (0.44, 0.51, 0.60))
    s.cycles.device = "CPU"
    s.view_settings.exposure = -0.95
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 2
    s.frame_set(TICK)
    i = TICK - 1
    sh, el = [t.at(n + ".R")[i] for n in ("Arm", "Forearm")]
    center = point(t.world[i], 0.58 * sh + 0.42 * el)
    z = np.array([0.0, 0.0, 1.0])
    front = np.array([0.0, -1.0, 0.0])
    right = np.array([1.0, 0.0, 0.0])
    cam.data.ortho_scale = 0.362
    for name, offset, watts, width, color in [
        ("Soft", front * 0.78 + right * 0.26 + 0.60 * z, 28, 0.42, (1.0, 0.78, 0.54)),
        ("Edge", -0.59 * front + 0.41 * z - 0.45 * right, 36, 0.39, (1.0, 0.77, 0.41)),
        ("Sky", front * 0.25 + 0.29 * z - 0.90 * right, 12, 0.63, (0.54, 0.80, 1.0)),
    ]:
        lamp(s, name, center + offset, center, watts, width, color)
    facings = []
    if not initial:
        for ob in body.rig.children:
            if ob.type != "MESH" or not ob.name.removeprefix("Lining | ").startswith("Shirt front"):
                continue
            if ob.data.shape_keys:
                k = ob.data.shape_keys.key_blocks.get("Armhole | ease.R")
                if k is not None:
                    facings.append(k)
        if len(facings) < 2:
            raise ValueError("Missing the shirt and its lining")
    for row, angle in enumerate(ANGLES):
        cam.location = center + 2.1 * (zr(math.radians(angle)) @ front)
        aim(cam, center)
        for col in ([0] if initial else [1, 2]):
            for k in facings:
                k.value = float(col == 2)
            bpy.context.view_layer.update()
            target = folder / f"arm-{row*3+col}.png"
            if target.exists():
                raise FileExistsError(target)
            shoot(s, target, 480, 480)
            print("SHOULDER", target.name, flush=True)


def layout(folder, dest):
    from cut_motion import run
    from sweep_compare import labels

    with tempfile.TemporaryDirectory() as d:
        wd = Path(d)
        title = wd / "fit.ass"
        labels(title, "10", "", "", "")
        header = title.read_text().split("Dialogue:")[0]
        header = header.replace("PlayResX: 1280", "PlayResX: 1536").replace(
            "PlayResY: 720", "PlayResY: 1200"
        )
        entries = [
            ("Title", 32, 18, "拍手時的右肩"),
            ("Right", 1504, 28, "第 10 鏡　後輩　第 68 格"),
            ("Before", 32, 80, "原本的袖窿"),
            ("Before", 528, 80, "調整外套和襯裡"),
            ("After", 1024, 80, "連同內層襯衫一起調整"),
            ("Info", 32, 1118, "上排從正面看上臂接到肩頭的弧線，下排轉到側面找腋下露出的白襯衫。"),
            (
                "Before",
                32,
                1160,
                "兩個角度都用同一格骨架和試衣燈光。三欄依序改動布料，手臂與手腕保持原位。",
            ),
        ]
        for face, x, y, line in entries:
            header += f"Dialogue: 0,0:00:00.00,0:01:00.00,{face},,0,0,0,,{{\\pos({x},{y})}}{line}\n"
        title.write_text(header, encoding="utf-8")
        if dest.exists():
            raise FileExistsError(dest)
        run(
            [
                "-framerate",
                "25",
                "-i",
                str(folder / "arm-%d.png"),
                "-filter_threads",
                "1",
                "-vf",
                "tile=3x2:padding=16:color=0x181921,pad=1536:1200:32:122:color=0x181921,"
                "drawbox=32:115:480:3:color=0x857e79:t=fill,drawbox=528:115:480:3:color=0x857e79:t=fill,"
                "drawbox=1024:115:480:3:color=0xffbe63:t=fill,ass=fit.ass",
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-q:v",
                "1",
                "-pix_fmt",
                "yuvj444p",
                str(dest),
            ],
            cwd=wd,
        )


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("destination", type=Path)
    if "--" in sys.argv:
        args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
        args.destination.mkdir(parents=True, exist_ok=True)
        for initial in (True, False):
            shoot_pair(args.folder, args.destination, initial)
    else:
        args = p.parse_args()
        layout(args.folder.resolve(), args.destination.resolve())

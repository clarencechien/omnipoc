"""Render the same six comparisons from two lift_profile --studio runs.

Blender -- OLD_PROFILE_DIRECTORY NEW_PROFILE_DIRECTORY OUTPUT.jpg
"""

from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(M), str(M.parents[1])]
PEOPLE = {
    "Lead": "男主角",
    "Junior": "後輩",
    "Senior": "前輩",
    "Host": "店長",
    "Bob": "短髮女生",
    "Pony": "馬尾女生",
}


def faces(q, mask=None):
    n, m = q.shape[:2]
    if mask is None:
        mask = np.ones((n - 1, m), bool)
    r, c = np.nonzero(mask)
    a = r * m + c
    b = r * m + (c + 1) % m
    return np.column_stack((a, b, b + m, a + m))


def render(name, frame, geometry, path):
    import bpy
    from studio import clear, configure, aim, lamp
    from shapes import material, col
    from light import photograph

    scene = clear()
    cam = configure(scene, 16, world=(0.26, 0.32, 0.37))
    scene.cycles.device = "CPU"
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.view_settings.exposure = -0.65
    tone = scene.world.node_tree.nodes["Background"].inputs[0].links[0].from_node
    grad = tone.inputs[2].links[0].from_node
    for i, shade in enumerate(("1b2a36", "364c59")):
        grad.color_ramp.elements[i].color = (*col(shade) * 1.55, 1.0)
    scene.render.resolution_x = 400
    scene.render.resolution_y = 300
    with np.load(geometry, allow_pickle=False) as d:
        if int(d["frame"]) != frame:
            raise ValueError("Studio frame mismatch for " + name)
        sign = 1 if str(d["tag"]) == ".L" else -1
        for field, color in [("sleeve", "77b9ad"), ("torso", "45667a")]:
            mesh = bpy.data.meshes.new(field)
            q = d[field]
            mask = d["mask"] if field == "torso" else None
            mesh.from_pydata(q.reshape(-1, 3).tolist(), [], faces(q, mask).tolist())
            mesh.update()
            mesh.materials.append(material(field, color, 0.67, 0.20))
            for p in mesh.polygons:
                p.use_smooth = True
            scene.collection.objects.link(bpy.data.objects.new(field, mesh))
    theta = np.deg2rad(29)
    axis = np.array([sign * np.cos(theta), np.sin(theta), 0.12])
    axis /= np.linalg.norm(axis)
    right = np.cross([0, 0, 1], axis)
    right /= np.linalg.norm(right)
    up = np.cross(axis, right)
    width = 0.46 if name in ("Host", "Senior") else 0.325
    target = width * (-0.07 * sign * right - 0.10 * up)
    cam.location = target + 1.5 * axis
    aim(cam, target)
    cam.data.ortho_scale = width
    lamp(
        scene, "Key", axis * 0.44 + up * 0.72 - 0.55 * right, (0, 0, 0), 13.4, 0.55, (1, 0.91, 0.80)
    )
    lamp(
        scene, "Fill", axis * 0.62 - 0.02 * up + 0.54 * right, (0, 0, 0), 4.9, 0.6, (0.68, 0.84, 1)
    )
    lamp(
        scene, "Edge", -0.66 * axis + 0.5 * up + 0.3 * right, (0, 0, 0), 16.2, 0.44, (0.88, 0.98, 1)
    )
    photograph(scene, path)


def assemble(paths, frames, output, font="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
    """Lay out matched renders without any retouching of the surfaces."""
    cmd = ["ffmpeg", "-loglevel", "error", "-nostdin", "-filter_complex_threads", "1", "-n"]
    positions = []
    rows = []
    filters = []

    def label(x, y, size, color, text):
        rows.append(
            f"drawtext=fontfile={font}:text='{text}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}"
        )

    label(36, 26, 38, "fdf6e5", "乾杯クエスト     舉杯時的肩線")
    label(
        911, 35, 23, "92c8c5", "居酒屋   28d       同一格、同角度對照      淺綠為衣袖，藍色為衣身"
    )
    for index, (key, person) in enumerate(PEOPLE.items()):
        r, c = divmod(index, 2)
        y = 94 + 369 * r
        x = 36 + 844 * c
        label(x, y, 24, "fff9ea", person)
        label(x + 140, y + 3, 20, "98b1bf", f"第 {frames[key]} 格")
        for offset, (title, tint) in enumerate([("原版", "becdd4"), ("調整後", "99e1cb")]):
            i = 2 * index + offset
            u = x + 408 * offset
            label(u + 307, y, 22, tint, title)
            positions.append(f"{u}_{y+40}")
            cmd += ["-threads", "1", "-i", str(paths[i])]
            filters.append(f"[{i}:v]scale=400:300:flags=lanczos,format=yuv444p,setsar=1[v{i}]")
    layout = "|".join(positions)
    inputs = "".join(f"[v{i}]" for i in range(12))
    # xstack normalises the minimum offset on some FFmpeg versions. Anchor
    # the montage to a one-pixel matte at the origin in all versions.
    filters += [
        "color=c=0x0f202a:s=2x2:d=0.04,format=yuv444p[origin]",
        inputs
        + "[origin]xstack=inputs=13:layout="
        + layout
        + "|0_0:fill=0x0f202a,pad=1724:1234:0:0:0x0f202a,"
        + ",".join(rows),
    ]
    cmd += [
        "-filter_complex",
        ";".join(filters),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        "-threads",
        "1",
        str(output),
    ]
    subprocess.run(cmd, check=True)


def main(old, new, out):
    old_doc = json.loads((old / "exchange-profile.json").read_bytes())
    new_doc = json.loads((new / "lift-profile.json").read_bytes())
    frames = {}
    with TemporaryDirectory(dir=out.parent) as tmp:
        paths = []
        for name in PEOPLE:
            f = old_doc["cast"][name]["peak"]
            if f != new_doc["cast"][name]["original_peak"]:
                raise ValueError("Different reference poses")
            frames[name] = f
            for folder in (old, new):
                path = Path(tmp) / f"{len(paths):02d}.png"
                render(name, f, folder / (name + ".npz"), path)
                paths.append(path)
        assemble(paths, frames, out)


if __name__ == "__main__":
    main(*map(Path, sys.argv[sys.argv.index("--") + 1 :]))

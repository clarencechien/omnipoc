"""Shot 20, tick 90. Separate a real opening in the sleeve from low contrast.

Run in Blender with WORK MASK.json to sample the surface IDs. Run under
regular Python with PRINTS MASK.json REPORT.json to measure two native takes.
The colour measurement uses full-scene decoded pictures, never the solo rig.
"""

import argparse, json, sys, subprocess
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
FRAME = 90
X, Y, W, H = 316, 351, 44, 30
LEGEND = {
    "w": "Arm.R",
    "e": "Shirt edge",
    "c": "Barrel cuff.R",
    "h": "Hem.",
    "s": "Set sleeve.R",
    "b": "Sleeve hem.R",
    "l": "Lining | Set sleeve.R",
    ".": "Whiteboard",
}


def sample(work):
    import bpy
    from mathutils import Vector
    from sweep_probe import takes, prepare
    from location import camera, point_camera
    import launch

    t = next(t for t in takes(work, "20") if t.who == "Junior")
    prepare(t, work)
    scene = bpy.context.scene
    launch.board((0.0, 1.75, 1.394), True)
    cam = camera(scene, "Read cuff")
    point_camera(
        cam, (0.036, -3.634, 1.563), (0.033, 1.434, 1.433), 38.57, 8.45, (0.0, 1.231, 1.391)
    )
    scene.frame_set(FRAME)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    eye = cam.evaluated_get(graph)
    matrix = (eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted()).inverted()
    origin = eye.matrix_world.translation
    rows = []
    for y in range(Y, Y + H):
        row = ""
        for x in range(X, X + W):
            p = matrix @ Vector([(x + 0.5) / 640 - 1, 1 - (y + 0.5) / 360, 0, 1])
            hit = scene.ray_cast(graph, origin, (p.xyz / p.w - origin).normalized())
            name = hit[4].name if hit[0] else "uncovered"
            code = next((k for k, fn in LEGEND.items() if name.startswith(fn)), None)
            if not code:
                raise ValueError((x, y, name))
            row += code
        rows.append(row)
    return dict(shot="20", tick=FRAME, rect=[X, Y, W, H], legend=LEGEND, rows=rows)


def validate(mask):
    if (mask["shot"], mask["tick"], mask["rect"], mask["legend"]) != (
        "20",
        FRAME,
        [X, Y, W, H],
        LEGEND,
    ):
        raise ValueError("Wrong composition or surface map")
    ids = np.array([list(row) for row in mask["rows"]])
    if ids.shape != (H, W):
        raise ValueError("Wrong frame crop")
    for x in range(334, 342):
        column = "".join(ids[:, x - X])
        if (
            "." in column
            or not column.startswith("w")
            or "c" not in column
            or not column.endswith("s")
        ):
            raise ValueError(("Check wrist continuity", x, column))
    return ids


def pixels(ids, code):
    """Sample interiors, excluding anti-aliased boundaries and the crop edge."""
    v = ids == code
    core = np.zeros(v.shape, dtype=bool)
    core[1:-1, 1:-1] = v[1:-1, 1:-1] & v[:-2, 1:-1] & v[2:, 1:-1] & v[1:-1, :-2] & v[1:-1, 2:]
    if core.sum() < 16:
        raise ValueError("Not enough pixels")
    return core


def measure(folder, ids, expected):
    from sweep_render import confirm, STOCK_BOARD

    sources = []
    for p in folder.glob("20-???-???.mp4"):
        j = json.loads(p.with_suffix(".json").read_bytes())
        if j["lo"] <= FRAME <= j["hi"]:
            sources.append((p, j))
    if len(sources) != 1:
        raise ValueError("Missing or duplicated high-five frame")
    path, info = sources[0]
    confirm(path, "20", info["lo"], info["hi"], info["spp"])
    offset = FRAME - info["lo"]
    row = info["frames"][offset]
    if row["index"] != FRAME or row["config"].get("board", STOCK_BOARD) != expected:
        raise ValueError("Unexpected whiteboard")
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-ss",
            str(offset / 25),
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-filter_threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    rgb = np.frombuffer(raw, np.uint8).reshape(720, 1280, 3)[Y : Y + H, X : X + W]
    result = dict(board_tint=expected, source=path.name, sha256=info["sha256"])
    for name, code in [("board", "."), ("cuff", "c")]:
        subset = rgb[pixels(ids, code)]
        mean = subset.mean(0)
        result[name] = dict(
            points=len(subset),
            rgb=mean.round(3).tolist(),
            luma=round(float(mean @ [0.2126, 0.7152, 0.0722]), 3),
        )
    result["absolute_luma_gap"] = round(abs(result["board"]["luma"] - result["cuff"]["luma"]), 3)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("mask", type=Path)
    cli.add_argument("report", type=Path, nargs="?")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    if args.report:
        from sweep_render import STOCK_BOARD, WALL_BOARD

        proof = json.loads(args.mask.read_bytes())
        ids = validate(proof)
        proof["first"] = measure(args.folder, ids, STOCK_BOARD)
        proof["updated"] = measure(args.folder / "pickups", ids, WALL_BOARD)
        if proof["updated"]["absolute_luma_gap"] < max(12, proof["first"]["absolute_luma_gap"]):
            raise ValueError("Recheck cuff against the board")
        path = args.report
    else:
        proof = sample(args.folder)
        validate(proof)
        path = args.mask
    path.write_text(json.dumps(proof, indent=2, allow_nan=False) + "\n")

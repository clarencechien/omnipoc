"""Separate a real opening in the sleeve from low contrast.

At ticks 98 and 105 pass --jacket to test the suit against the shirt using
the same camera, arm pose and alternating foot placements in both fits.
Use --fan for the same test at the restaurant in shot 09, tick 48.

Run in Blender with WORK MASK.json to sample the surface IDs. Run under
regular Python with PRINTS MASK.json REPORT.json to measure two native takes.
Add --reel CLIP.mp4 to compare the last camera pass with its subtitled release.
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
    point_camera(cam, *launch.WALL_LENS)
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
    return decoded(path, offset, ids, expected, info["sha256"])


def decoded(path, offset, ids, expected, checksum):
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
    result = dict(board_tint=expected, source=path.name, sha256=checksum)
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


def check_contrast(proof):
    from sweep_render import WALL_BOARD

    ids = validate(proof)
    for label in ("camera", "encoded"):
        result = proof[label]
        if result["board_tint"] != WALL_BOARD:
            raise ValueError("Unexpected background tint")
        for panel, code in (("board", "."), ("cuff", "c")):
            v = result[panel]
            if (
                v["points"] != int(pixels(ids, code).sum())
                or np.shape(v["rgb"]) != (3,)
                or not all(0 <= c <= 255 for c in v["rgb"])
                or not abs(float(np.asarray(v["rgb"]) @ [0.2126, 0.7152, 0.0722]) - v["luma"])
                < 0.002
            ):
                raise ValueError("Recheck interior colours")
        gap = round(result["cuff"]["luma"] - result["board"]["luma"], 3)
        if gap != result["absolute_luma_gap"] or gap < 12:
            raise ValueError("Check the white cuff after encoding")


def print_and_reel(folder, mask, path):
    """Do not reuse a material mask from a different arm pose."""
    from sweep_edit import reviewed, review_offset
    from sweep_render import WALL_BOARD

    ids = validate(mask)
    photo = measure(folder, ids, WALL_BOARD)
    info = json.loads(path.with_suffix(".json").read_bytes())
    start = review_offset("20", info)
    parts = info["retakes"]["20"]["sources"]
    active = [s for s in parts if s["lo"] <= FRAME <= s["hi"]]
    if not active or active[-1]["sha256"] != photo["sha256"]:
        raise ValueError("This shot uses a different camera batch")
    sha = reviewed("20", path, parts)
    cut = decoded(path, start + FRAME - 1, ids, WALL_BOARD, sha)
    result = dict(mask, camera=photo, encoded=cut)
    check_contrast(result)
    return result


JACKET_ZONE = (996, 408, 26, 81)
JACKET_TICKS = (98, 105)
CHECKS = {"20": (JACKET_ZONE, JACKET_TICKS), "09": ((863, 461, 43, 114), (48,))}


def jacket_check(receipt):
    """Count the actual materials in the right armhole, excluding the lapel."""
    zone, ticks = CHECKS[receipt.get("shot", "20")]
    if tuple(receipt["rect"]) != zone or receipt["actor"] != "Senior":
        raise ValueError("Wrong seam")
    _, _, width, height = zone
    if [row["frame"] for row in receipt["frames"]] != list(ticks):
        raise ValueError("Missing contact frames")
    for row in receipt["frames"]:
        for key in ("fitting", "final"):
            counts = row[key]
            if sum(counts.values()) != width * height or any(n < 0 for n in counts.values()):
                raise ValueError("Partial armhole check")
            for surface in ("Coat forepart.R", "Set sleeve.R"):
                if not any(n and k.startswith(surface) for k, n in counts.items()):
                    raise ValueError("Armhole outside the crop")
            shirt = sum(n for k, n in counts.items() if "Shirt front" in k)
            if (key == "fitting" and not shirt) or (key == "final" and shirt):
                raise ValueError(("Check the shirt under the jacket", row["frame"], key, shirt))


def check_jacket(work, shot="20"):
    """A sleeve can clear bare skin and still leave a stripe of shirt exposed."""
    from collections import Counter
    from unittest.mock import patch
    import bpy
    from mathutils import Vector
    from sweep_probe import takes, prepare
    from location import camera, point_camera
    from sweep_inset import ALLOWANCE
    from sweep_shirt import right_tuck
    from launch import WALL_LENS
    from party import FAN_LENS

    zone, ticks = CHECKS[shot]
    right, left = ALLOWANCE[shot, "Senior"]
    old = 0.089 if shot == "20" else right
    rows = [dict(frame=i) for i in ticks]
    x0, y0, width, height = zone
    for key, amount in (("fitting", old), ("final", right)):
        t = next(t for t in takes(work, shot) if t.who == "Senior")
        adjust = (
            (lambda base, chest, **kwargs: base)
            if shot == "09" and key == "fitting"
            else right_tuck
        )
        with patch.dict(ALLOWANCE, {(shot, "Senior"): (amount, left)}), patch(
            "sweep_shirt.right_tuck", adjust
        ):
            prepare(t, work)
        scene = bpy.context.scene
        cam = point_camera(camera(scene, "Read armpit"), *(FAN_LENS if shot == "09" else WALL_LENS))
        for row in rows:
            scene.frame_set(row["frame"])
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            eye = cam.evaluated_get(graph)
            inv = (
                eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted()
            ).inverted()
            eye_point = eye.matrix_world.translation
            visible = Counter()
            for y in range(y0, y0 + height):
                for x in range(x0, x0 + width):
                    p = inv @ Vector([(x + 0.5) / 640 - 1, 1 - (y + 0.5) / 360, 0, 1])
                    direction = (p.xyz / p.w - eye_point).normalized()
                    hit = scene.ray_cast(graph, eye_point, direction)
                    visible[hit[4].name if hit[0] else "Background"] += 1
            row[key] = dict(visible)
            print("JACKET", row["frame"], key, visible, flush=True)
    result = dict(
        shot=shot,
        actor="Senior",
        rect=zone,
        frames=rows,
        right_inset_mm=[old * 1000, right * 1000],
        clock="Native 1280x720, 1-based",
    )
    if shot == "09":
        result["changed"] = "The right side of the shirt and its lining only"
    jacket_check(result)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("mask", type=Path)
    cli.add_argument("report", type=Path, nargs="?")
    seam = cli.add_mutually_exclusive_group()
    seam.add_argument(
        "--reel", type=Path, help="Check the same pose before and after the bilingual edit"
    )
    seam.add_argument("--jacket", action="store_true", help="Check the high five in Blender")
    seam.add_argument("--fan", action="store_true", help="Check the fan scene in Blender")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    if args.reel:
        if not args.report:
            cli.error("Use NATIVE_DIR MASK.json REPORT.json --reel CLIP.mp4")
        proof = print_and_reel(args.folder, json.loads(args.mask.read_bytes()), args.reel)
        path = args.report
    elif args.jacket or args.fan:
        if args.report:
            cli.error("Use WORK REPORT.json with --jacket or --fan")
        proof = check_jacket(args.folder, "09" if args.fan else "20")
        path = args.mask
    elif args.report:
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

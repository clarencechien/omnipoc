"""Film a matched two-lane lower-body study of 30a. Blender Cycles on CPU."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent, HERE.parents[1], HERE.parents[1] / "study")]
import stride_side as side
from stride_take import sha
from joints import zr
import stride_cuff
from apply_take import load, source_digest
from motion_guide import source
from check_swing import dress
from stage import setup
from studio import shoot
import tailoring

W, H = 1280, 720
LANE, PITCH = 1.20, 4.5
COUNT = 72


def build(work, study, tmp, samples):
    note = json.loads((study / "load.json").read_text())
    original = load(source(work, "30a", "Lead"), work)
    revised = load(deepcopy(original), study)
    if original.F != COUNT or not np.array_equal(original.world, revised.world):
        raise ValueError("Unexpected timing or marks")
    for s in (".L", ".R"):
        k = "Foot" + s
        np.testing.assert_allclose(revised.world_at(k), original.world_at(k), atol=1e-8, rtol=0)
        np.testing.assert_array_equal(revised.R[k], original.R[k])
    scene, cam = setup("30a", (0.46, 0.53, 0.59), 0.08)
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.render.use_motion_blur = False
    scene["glow"] = 0.0
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = LANE * 2
    cam.data.dof.use_dof = False
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (np.radians(90 - PITCH), 0, 0)
    tailoring.install()
    stride_cuff.install()
    side.FLOOR = 0.0035
    side.ground()
    side.side_lights(scene)
    # Rigid reorientation only, preserving the distance between heel strikes.
    start = original.world[0].copy()
    turn = zr(np.pi / 2) @ start[:3, :3].T
    trav = (turn @ (original.world[:, :3, 3] - start[:3, 3]).T).T
    if np.max(abs(trav[:, 1:])) > 1e-5:
        raise ValueError("Expected a straight, level take")
    xx = trav[:, 0] - np.mean(trav[:, 0])
    poses = {}
    for lane, t, sign in (("before", original, -1), ("after", revised, 1)):
        fingerprint = source_digest(t)
        if note[lane]["pose"] != fingerprint:
            raise ValueError("Changed motion in " + lane)
        t.world[:, :3, :3] = turn @ t.world[:, :3, :3]
        t.world[:, 0, 3] = xx + sign * LANE / 2
        t.world[:, 1, 3] = 0.0
        dest = tmp / lane
        dest.mkdir()
        dress(scene, dest, t)
        poses[lane] = dict(
            pose=fingerprint, cloth=json.loads(next((dest / "cloth").glob("*.json")).read_text())
        )
    return scene, cam, xx, poses


def main(work, study, out, samples, frames):
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as base:
        scene, cam, xx, poses = build(work, study, Path(base), samples)
        spec = dict(
            shot="30a",
            actor="Lead",
            projection="ortho",
            lane_width_m=LANE,
            grid_mm=100,
            camera_pitch=PITCH,
            engine="CYCLES",
            device="CPU",
            samples=samples,
            dimensions=[W, H],
            blender=bpy.app.version_string,
            poses=poses,
        )
        receipt = out / "setup.json"
        if receipt.exists() and json.loads(receipt.read_bytes()) != spec:
            raise ValueError("Different side study")
        receipt.write_text(json.dumps(spec, indent=2) + "\n")
        for i in frames:
            if not 1 <= i <= COUNT:
                raise ValueError(i)
            image = out / f"{i:04d}.png"
            if image.exists():
                raise FileExistsError(image)
            scene.frame_set(i)
            cam.location = (xx[i - 1] + 0.036, -3.4, 0.538 + 3.4 * np.tan(np.deg2rad(PITCH)))
            bpy.context.view_layer.update()
            shoot(scene, image, W, H, denoise=True)
            print("STUDY", i, sha(image), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "study", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--frames", type=int, nargs="+", default=range(1, COUNT + 1))
    main(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))

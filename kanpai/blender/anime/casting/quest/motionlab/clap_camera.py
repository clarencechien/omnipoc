"""The actual birthday close-up. Geometry is only used for scoring after inference."""

from pathlib import Path
import argparse
import sys
import numpy as np

FIRST = 121
N = 40
SIZE = (1280, 720)
TIP_NAMES = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
# Track the birthday guest by eye. Independent of the rig and of the new clap.
BOXES = np.array([[1, 613, 397, 750], [20, 646, 390, 771], [40, 637, 385, 802]], "f")


def calibration(index):
    """World-to-pinhole transforms of the dolly in Party.goto, shot 27."""
    index = np.asarray(index)
    if index.ndim != 1 or index.min() < 0 or index.max() >= N:
        raise ValueError("The plate covers only shot 27 frames 121 to 160")
    v = (FIRST + index - 109.0) / 108.0
    pos = np.column_stack((-0.208 + 0.381 * v, -1.495 + 0.291 * v, 1.349 - 0.137 * v))

    def normalized(d):
        return d / np.linalg.norm(d, axis=-1, keepdims=True)

    forward = normalized([0.0, 0.622, 1.166] - pos)
    right = normalized(np.cross(forward, [0.0, 0.0, 1.0]))
    down = np.cross(forward, right)
    rotation = np.stack((right, down, forward), 1)
    k = np.repeat(np.eye(3)[None], len(v), axis=0)
    k[:, 0, 0] = k[:, 1, 1] = SIZE[0] * (52.57 + 2.97 * v) / 36
    k[:, :2, 2] = np.array(SIZE) / 2.0
    box = np.stack([np.interp(index + 1, BOXES[:, 0], x) for x in BOXES.T[1:]], 1)
    return pos, rotation, k, box


def comparison(work, original):
    """Track both wrist displacements used in the separate acting study."""
    import json
    from unittest.mock import patch
    import applause
    from celebrate import birthday

    applause.install()
    with patch.object(applause, "BIRTHDAY_BEATS", None):
        free = birthday(work, "27")
    new = birthday(work, "27")
    here = Path(__file__).resolve().parent
    check = json.loads((here / "clap-check.json").read_text())["27"]["Lead"]
    if new.impacts != [int(f) for f in check["contacts_mm"]]:
        raise ValueError("Recheck the timing of the new strikes")
    output = dict(first=109, last=217, window_frames=4)
    timing = {}
    for variant, take in [("free", free), ("revised", new)]:
        points = np.stack([take.at("Wrist." + s) for s in "RL"], 1)[114:247]
        step = 1000 * np.linalg.norm(np.diff(points, axis=0), axis=-1)
        second = 1000 * np.linalg.norm(np.diff(points, n=2, axis=0), axis=-1)
        timing[variant] = dict(
            impacts=take.impacts,
            measurement_frames=[115, 247],
            p95_wrist_step_mm=round(float(np.percentile(step, 95)), 2),
            max_wrist_step_mm=round(float(step.max()), 2),
            max_second_difference_mm=round(float(second.max()), 2),
        )
    output["timing"] = timing
    for label, take in [("original", original), ("revised", new)]:
        trace = {}
        for suffix in (".R", ".L"):
            p = take.at("Wrist" + suffix)
            travel = 1000.0 * np.linalg.norm(p[4:] - p[:-4], axis=1)
            if label == "revised":
                mean = travel[np.asarray(new.impacts) - 5].mean()
                if abs(mean - check["four_frame_approach_mean_mm"][suffix]) > 0.0051:
                    raise ValueError("Wrist measurements disagree")
            trace[suffix] = travel[109 - 5 : 217 - 4].round(3).tolist()
        output[label] = trace
    (work / "wrist-travel.json").write_text(json.dumps(output, indent=2) + "\n")


def reference(work, compare=False):
    # Only called in Blender. rgb_motion imports the lens and three hand-set
    # boxes above. No pose data enters either feature extraction network.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from motion_guide import source
    from celebrate import birthday

    t = birthday(work, "27")
    rest = source(work, "23", "Lead")
    for k in t.parents:
        np.testing.assert_array_equal(t.rest[k], rest.rest[k])
    keys = [k + "." + tag for k in ("Arm", "Forearm", "Wrist") for tag in "LR"]
    at = np.arange(N) + FIRST - 1
    pos, cv, k, _ = calibration(np.arange(N))
    world = np.stack([t.world_at(key)[at] for key in keys], 1)
    image = np.einsum("nij,nkj->nki", k @ cv, world - pos[:, None])
    uv = image[..., :2] / image[..., 2:]
    # Compare the terminal bone of each digit with SOMA's *End. These
    # skeletal landmarks sit slightly inside the animated skin surface.
    tips = np.stack(
        [t.world_at(f"Finger.{i}.3.{side}", 1)[at] for side in "LR" for i in range(1, 6)], axis=1
    )
    pinhole = np.einsum("nij,nkj->nki", k @ cv, tips - pos[:, None])
    uv_tips = (pinhole[..., :2] / pinhole[..., 2:]).reshape(N, 2, 5, 2)
    xyz = np.stack([t.at(key)[at] - t.at("Pelvis")[at] for key in keys], 1)
    camera_to_actor = np.swapaxes(cv @ t.world[at, :3, :3], -1, -2)
    np.savez_compressed(
        work / "clap-reference.npz",
        uv=uv,
        xyz=xyz,
        camera_to_actor=camera_to_actor,
        keys=keys,
        uv_tips=uv_tips,
        tip_order=TIP_NAMES,
    )
    print("CLAP REFERENCE", uv.min((0, 1)), uv.max((0, 1)))
    if compare:
        comparison(work, t)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("--compare", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    reference(args.work, args.compare)

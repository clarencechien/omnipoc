"""Run official GEM-X native77 components on the original witness RGB frames.

Input is pixels, a manually specified crop track, a 25 Hz clock and the
witness lens. No pose, depth, mask, Blender metadata, scene or training
samples are supplied. The two walk views keep a fixed orientation. The applause
plate uses a calibrated moving lens. Check translation on the stationary view only.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import numpy as np

GEM = "4aef1452e5df171deff4f293c08e643eb450981e"
REV = "b111f2dcf3ebcf57965fd53499cb645dfa5ba25c"
FILES = {
    "pose": (
        "body_s240000.ckpt",
        3538753341,
        "e244d27f2834eb6382c5f6b9cbf2a38681b685514a1b2e86f8f3d2592d614959",
    ),
    "keypoints": (
        "vitpose.pth",
        3388483384,
        "8e3eec71dbd6bb745eba8c6debe3e4b97bcfd1d01f300099f2eedf50b9a80c8e",
    ),
    "motion": (
        "motion_native77_e774_s292175.ckpt",
        187134331,
        "c7790f4587e518bcea40cb8281c9be2233d37f6caa668835462542760dcf82aa",
    ),
    "stats": (
        "motion_stats_raw.npz",
        21320,
        "b7719b634e0fc1f001005605d117d77448c8d4a110923149df58529c68112ed6",
    ),
}


def verified(path, key):
    _, size, digest = FILES[key]
    with open(path, "rb") as fp:
        if (
            os.fstat(fp.fileno()).st_size != size
            or hashlib.file_digest(fp, "sha256").hexdigest() != digest
        ):
            raise ValueError(f"Unexpected {key} checkpoint, check revision {REV}")
    return path


def read_frames(folder, count, fixed=False, clap=False):
    # Duplicate frames on the 30 Hz timeline, no optical-flow hallucination.
    for index in range(1, count + 1):
        if not (folder / f"{index:04}.png").is_file():
            raise FileNotFoundError(f"Missing witness RGB frame {index}")
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-framerate",
            "25",
            "-start_number",
            "1",
            "-i",
            str(folder / "%04d.png"),
            "-vf",
            f"trim=end_frame={count},fps=30",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    shape = (720, 1280) if clap else (576, 1024) if fixed else (720, 640)
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, *shape, 3)
    if len(frames) != round(count * 30 / 25):
        raise ValueError(f"Expected {shape[1]}×{shape[0]} witness frames at 25 fps")
    return frames


def framing(count, fixed):
    if fixed:
        # Manual centres and padded height from the five visible RGB frames.
        # Index in the original 25 fps timebase, then x, y, size in pixels.
        track = np.array(
            [
                [1, 240, 290, 480],
                [13, 359, 289, 508],
                [26, 523, 284, 522],
                [38, 687, 292, 540],
                [50, 835, 298, 562],
            ],
            dtype=np.float32,
        )
        index = 1 + np.floor((np.arange(count) + 0.5) * 25 / 30)
        if index[-1] > track[-1, 0]:
            raise ValueError("Fixed camera covers the first 50 frames only")
        boxes = np.stack([np.interp(index, track[:, 0], x) for x in track.T[1:]], 1)
        focal, x, y = 1024 * 59 / 36, 512, 288
    else:
        track = np.array([320.0, 360.0, 646.0], dtype=np.float32)
        boxes = np.tile(track, (count, 1))
        focal, x, y = 640 * 69.5 / 36, 320, 360
    camera = np.array([[focal, 0.0, x], [0.0, focal, y], [0.0, 0.0, 1.0]], dtype=np.float32)
    return track.tolist(), boxes.astype(np.float32), camera


def load_config():
    from gem.inference.body_video import load_body_video_config
    import gem

    path = Path(gem.__file__).resolve().parent.parent / "docs/configs/body_video_native77.yaml"
    return load_body_video_config(path)


def run(part, frames, config, weight, stats, out, batch, fixed=False, clap=False):
    import torch
    from gem.inference.body_video import extract_body_features, body_release
    from gem.common.pose2d import load_native77_detector
    from gem.pose.api import load_pose_checkpoint
    from gem.inference.motion import load_predictor, run_motion
    from gem.inference.camera_motion import camera_angular_velocity

    count = len(frames)
    digest = hashlib.sha256(frames).hexdigest()
    if clap:
        from clap_camera import BOXES, calibration

        index = np.floor((np.arange(count) + 0.5) * 25 / 30).astype(int)
        _, rotation, camera, boxes = calibration(index)
        crop = BOXES.tolist()
        rotation = torch.from_numpy(rotation.astype("f"))
        camera, boxes = camera.astype("f"), boxes.astype("f")
    else:
        crop, boxes, camera = framing(count, fixed)
        rotation = torch.eye(3).repeat(count, 1, 1)
    K = torch.from_numpy(camera)
    start = time.monotonic()
    out.mkdir(parents=True, exist_ok=True)
    print("RGB", part, frames.shape, digest, flush=True)
    result = {}
    condition = config["motion"]["condition_spec"]
    # Each image network is stateless. A 25->30 Hz duplicate may reuse its
    # feature vector, but Motion always receives the entire 30 Hz sequence.
    done = 0
    times = []
    reused = None
    net_frames = frames
    restore = None
    if part in ("keypoints", "pose"):
        previous = out / (part + ".npz")
        if previous.is_file():
            with np.load(previous, allow_pickle=False) as partial:
                reused = partial["points" if part == "keypoints" else "tokens"]
                done = len(reused)
                if done > count or hashlib.sha256(frames[:done]).hexdigest() != str(
                    partial["digest"]
                ):
                    raise ValueError("Cached conditions have a different RGB prefix")
            info = json.loads(previous.with_suffix(".json").read_text())
            if (info["code"], info["weights"], info["crop"], info["intrinsics"]) != (
                GEM,
                REV,
                crop,
                K.tolist(),
            ):
                raise ValueError("Cached model or camera differs")
            if done == count:
                print("Already extracted", part, count)
                return
            times = info["passes"]
        cameras = K.expand(count, 3, 3)
        hashes = [
            (hashlib.sha256(frame).digest(), box.tobytes(), k.numpy().tobytes())
            for frame, box, k in zip(frames[done:], boxes[done:], cameras[done:], strict=True)
        ]
        unique = {}
        indices = []
        positions = []
        for i, key in enumerate(hashes):
            if key not in unique:
                unique[key] = len(indices)
                indices.append(i)
            positions.append(unique[key])
        net_frames = frames[done:][indices]
        net_boxes = boxes[done:][indices]
        restore = np.array(positions)
        print("NEW IMAGES", len(net_frames), "PREFIX", done, flush=True)
    if part == "keypoints":
        release = config["observations"]["release_id"]
        if release != condition["observation_source"]:
            raise ValueError("Wrong keypoint release")
        model = load_native77_detector(weight, release_id=release, device="cpu", batch_size=batch)
        result["points"] = model.predict(net_frames, net_boxes).cpu().numpy()
    elif part == "pose":
        model = load_pose_checkpoint(weight, body_release(config), device="cpu")
        features, version = extract_body_features(
            net_frames,
            net_boxes,
            K[done:][indices] if K.ndim == 3 else K,
            model,
            batch_size=batch,
            device="cpu",
        )
        if version != condition["pose_release_id"]:
            raise ValueError("Wrong feature release")
        result["tokens"] = features.numpy()
    elif part == "motion":
        for stage in ["pose", "keypoints"]:
            info = json.loads((out / (stage + ".json")).read_text())
            if (info["code"], info["weights"], info["crop"], info["intrinsics"]) != (
                GEM,
                REV,
                crop,
                K.tolist(),
            ):
                raise ValueError("Conditions use a different model or camera")
            with np.load(out / (stage + ".npz"), allow_pickle=False) as z:
                if str(z["digest"]) != digest:
                    raise ValueError(f"Different RGB source for {stage}")
                if stage == "pose":
                    features = torch.from_numpy(z["tokens"])
                else:
                    points = torch.from_numpy(z["points"])
        predictor = load_predictor(weight, config["motion"], stats_path=stats, device="cpu")
        sequence = {
            "condition_spec": condition,
            "length": torch.tensor([count]),
            "f_imgseq": features[None],
            "kp2d_native77": points[None],
            "bbx_xys": torch.from_numpy(boxes)[None],
            "K_fullimg": K.expand(1, count, 3, 3).clone(),
            "cam_angvel": camera_angular_velocity(rotation)[None],
            "frame_times": (torch.arange(count, dtype=torch.float64) / 30)[None],
            "sampling_fps": 30.0,
        }
        with torch.inference_mode():
            data = run_motion(predictor, sequence)
        for k, a in data["pred_soma_params_incam"].items():
            result[k] = a[0].cpu().numpy()
        result["contact_logits"] = data["static_conf_logits"][0].cpu().numpy()
    else:
        raise ValueError(part)
    if restore is not None:
        for k, values in result.items():
            result[k] = (
                values[restore] if reused is None else np.concatenate([reused, values[restore]])
            )
    seconds = time.monotonic() - start
    times.append(
        dict(first=done, stop=count, unique_images=len(net_frames), seconds=round(seconds, 3))
    )
    if not all(np.isfinite(x).all() for x in result.values()):
        raise ValueError("Invalid RGB output")
    meta = dict(
        stage=part,
        code=GEM,
        weights=REV,
        device="cpu",
        torch=torch.__version__,
        batch=batch,
        fps=30,
        frames=count,
        rgb_sha256=digest,
        crop=crop,
        intrinsics=K.tolist(),
        passes=times,
        seconds=round(sum(p["seconds"] for p in times), 3),
        fields={k: v.shape for k, v in result.items()},
    )
    np.savez_compressed(out / (part + ".npz"), digest=digest, **result)
    (out / (part + ".json")).write_text(json.dumps(meta, indent=2) + "\n")
    print("COMPLETED", part, seconds, meta["fields"], flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("frames", type=Path)
    p.add_argument("weights", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--part", required=True, choices=["keypoints", "pose", "motion"])
    p.add_argument("--count", type=int, default=116)
    camera_group = p.add_mutually_exclusive_group()
    camera_group.add_argument("--fixed", action="store_true")
    camera_group.add_argument("--clap", action="store_true")
    p.add_argument("--threads", type=int, default=3)
    p.add_argument("--batch", type=int, default=2)
    a = p.parse_args()
    import torch

    torch.set_num_threads(a.threads)
    torch.set_num_interop_threads(1)
    config = load_config()
    stats = verified(a.weights / FILES["stats"][0], "stats") if a.part == "motion" else None
    weight = verified(a.weights / FILES[a.part][0], a.part)
    if a.clap and a.count != 40:
        p.error("Use --count 40 with --clap")
    frames = read_frames(a.frames, a.count, a.fixed, a.clap)
    run(a.part, frames, config, weight, stats, a.out, a.batch, a.fixed, a.clap)


if __name__ == "__main__":
    main()

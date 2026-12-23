"""CPU guide encoder and decoder for NVIDIA MotionBricks SOMA N1.

Independent NumPy implementation of the public 30 Hz ONNX interface. Inputs
use global rest-relative rotations in SOMA coordinates. Only 4 + 4 poses are
passed to the predictor per interval. No example motion library is required.
"""

import hashlib
import time
from pathlib import Path

import numpy as np

from joints import T, mul, partial, smooth, unit, yr

REVISION = "54fc563aeaaf819a753d72cc9fdc6713989cdd43"
FP16 = "6c9f78e23decbda8e1cfd1b0cc96980ea4b24b3ca2c808d03b058f48f82fc9ef"
REST = "57add41fb635ad9b43e85478954c05087b07d57184676ebb5cfe3c5864b5daac"
NEUTRAL = "5829af4a5333abdba5ad449360b868faacee99d395971e62f35c0e7169432b63"
SOMA_NAMES = (
    "Hips Spine1 Spine2 Chest Neck1 Neck2 Head Jaw LeftEye RightEye "
    "LeftShoulder LeftArm LeftForeArm LeftHand LeftHandThumbEnd LeftHandMiddleEnd "
    "RightShoulder RightArm RightForeArm RightHand RightHandThumbEnd RightHandMiddleEnd "
    "LeftLeg LeftShin LeftFoot LeftToeBase RightLeg RightShin RightFoot RightToeBase"
).split()
PARENTS = (
    -1,
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    6,
    6,
    3,
    10,
    11,
    12,
    13,
    13,
    3,
    16,
    17,
    18,
    19,
    19,
    0,
    22,
    23,
    24,
    0,
    26,
    27,
    28,
)


def verify(file, digest):
    with Path(file).open("rb") as fp:
        actual = hashlib.file_digest(fp, "sha256").hexdigest()
    if actual != digest:
        raise ValueError(f"Check the revision of {file}. Expected {digest}, saw {actual}")


def skeleton(file):
    verify(file, REST)
    return np.load(file, allow_pickle=False).astype(float)


def fk(rest, root, rotations):
    """Offsets measured in the same neutral pose as the global rotations."""
    p = np.empty(rotations.shape[:-1])
    p[:, 0] = root
    for i, parent in enumerate(PARENTS[1:], 1):
        p[:, i] = p[:, parent] + mul(rotations[:, parent], rest[i] - rest[parent])
    return p


def heading(p):
    delta = p[:, 26] - p[:, 22]
    return np.arctan2(delta[:, 2], -delta[:, 0])


def encode(pos, rot, tokens):
    if pos.shape != (8, 30, 3) or rot.shape != (8, 30, 3, 3) or not 6 <= tokens <= 16:
        raise ValueError("Expected 4 + 4 SOMA poses, 6–16 tokens")
    origin = pos[3, 0] * [1, 0, 1]
    yaw = yr(heading(pos)[3] - np.pi / 2)
    aligned = mul(yaw.T, pos - origin)
    axes = yaw.T @ rot
    base = aligned[:, 0]
    h = heading(aligned)
    following = np.array([1, 2, 3, 3, 5, 6, 7, 7])
    dh = h[following] - h
    vel = (base[following] - base) * 30
    centered = aligned[:, 1:] - base[:, None] * [1, 0, 1]
    fields = {
        "global_root_values": np.c_[base, np.cos(h), np.sin(h)],
        "local_root_values": np.c_[
            30 * np.arctan2(np.sin(dh), np.cos(dh)), vel[:, 0], vel[:, 2], base[:, 1]
        ],
        "local_poses": np.c_[centered.reshape(8, -1), T(axes[..., :2]).reshape(8, -1)],
    }
    inputs = {key: val[None].astype(np.float32) for key, val in fields.items()}
    inputs.update(
        {
            "has_global_root_values": np.ones((1, 8), np.int32),
            "has_local_root_values": np.array([[1, 1, 1, 0, 1, 1, 1, 0]], np.int32),
            "has_local_poses": np.ones((1, 8), np.int32),
            "allowed_pred_num_tokens": np.eye(11, dtype=np.int32)[[tokens - 6]],
        }
    )
    return inputs, origin, yaw


def decode(features, origin, yaw):
    if features.shape[1] != 366 or not np.isfinite(features).all():
        raise ValueError("Invalid prediction")
    pos = origin + mul(yaw, features[:, :3])
    xy = features[:, 92:272].reshape(-1, 30, 2, 3)
    x = unit(xy[:, :, 0])
    z = unit(np.cross(x, xy[:, :, 1]))
    rot = yaw @ np.stack((x, np.cross(z, x), z), axis=-1)
    if np.abs(np.linalg.det(rot) - 1).max() > 1e-5:
        raise ValueError("Degenerate rotation in prediction")
    return pos, rot, np.clip(features[:, -4:], 0, 1)


def pin(root, rot, target, guide, width=6):
    """Remove residual prediction offset at the join, taper over 0.2 s."""
    weight = smooth(1 - np.arange(len(root)) / width)
    errors = []
    for i, w in ((0, weight), (-1, weight[::-1])):
        gap = target[i] - root[i]
        delta = guide[i] @ T(rot[i])
        errors.append(round(float(np.linalg.norm(gap) * 1000), 3))
        root += gap * w[:, None]
        rot[:] = partial(delta, w[:, None]) @ rot
    return errors


def bind_frames(file):
    """An upright pose has non-identity joint frames, including hips and shins."""
    verify(file, NEUTRAL)
    with np.load(file, allow_pickle=False) as data:
        key = "t_pose_world__v0.2.0"
        names = data[key + "__joint_names"].tolist()
        frames = data[key][[names.index(k) for k in SOMA_NAMES]].astype(float)
    u, _, vh = np.linalg.svd(frames)
    return u @ vh


class Predictor:
    def __init__(self, model, neutral=None, threads=3):
        import onnxruntime as ort

        verify(model, FP16)
        self.bind = bind_frames(neutral or Path(model).with_name("neutral.npz"))
        config = ort.SessionOptions()
        config.intra_op_num_threads = threads
        config.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(model), config, providers=["CPUExecutionProvider"])
        self.version = ort.__version__

    def predict(self, pos, rot, tokens):
        inputs, origin, yaw = encode(pos, rot @ self.bind, tokens)
        started = time.monotonic()
        data, count = self.session.run(["pred_global_motions", "pred_num_tokens"], inputs)
        elapsed = time.monotonic() - started
        if count[0] != tokens:
            raise ValueError(f"Expected {tokens} tokens, received {count[0]}")
        root, angles, contacts = decode(data[0, 3 : 4 * tokens - 3].astype(float), origin, yaw)
        angles = angles @ T(self.bind)
        errors = pin(root, angles, pos[[3, 4], 0], rot[[3, 4]])
        info = dict(
            tokens=tokens,
            steps=len(root) - 1,
            seconds=round(elapsed, 4),
            unpinned_root_error_mm=errors,
        )
        return root, angles, contacts, info

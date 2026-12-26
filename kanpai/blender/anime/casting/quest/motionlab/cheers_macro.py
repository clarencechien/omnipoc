"""Photograph the wrist from a virtual camera fixed to each moving tankard.

Blender: -P cheers_macro.py -- WORK CACHE OUT [--samples 40] [--cast Bob]
The ordinary scene, contact solve, shutter, lights, exposure and camera
receipts come from the portrait production. Only the optics change.
"""

import argparse
import gc
from pathlib import Path
import sys

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from cheers_portrait import ACCENT, ORDER, roll, sample
from joints import unit


def digits(normal):
    """Sum of the five normal magnitudes. Excludes palm patches, shear and torque."""
    force = np.asarray(normal, dtype=float)
    if force.shape != (146, 7) or not np.isfinite(force).all() or np.min(force) < 0:
        raise ValueError("Expected 146 frames with seven magnitudes")
    return force[:, 2:].round(3).sum(1)


def moments(normal):
    load = digits(normal)
    if load.max() <= load[0]:
        raise ValueError("No increase in finger load")
    return (1, int(load.argmax()) + 1)


def basis(view, at, up):
    """Blender looks down local -Z, with Y pointing up."""
    towards = unit(at - view)
    right = unit(np.cross(towards, up))
    return np.column_stack((right, np.cross(right, towards), -towards))


class OnHandle:
    name = "macro"
    source = Path(__file__).resolve()
    span = 0.320
    lens = 82.0
    stop = 16.0

    @classmethod
    def track(cls, t):
        (tag,) = t.props
        post = t.world @ t.props[tag]
        side = 1 if tag == ".L" else -1
        azimuth, pitch = np.deg2rad((side * 64.0, 14.0))
        direction = np.array(
            [
                np.sin(azimuth) * np.cos(pitch),
                -np.cos(azimuth) * np.cos(pitch),
                np.sin(pitch),
            ]
        )
        # The same magnification, mirrored laterally for left-handed grips.
        center = np.array([side * 0.019, 0.037, 0.004])

        def pose(f):
            m = sample(post, f)
            up = unit(m[:3, 2])
            across = unit(np.cross(m[:3, 1], up))
            axes = np.column_stack((across, np.cross(up, across), up))
            ray = axes @ direction
            at = m[:3, 3] + axes @ center
            eye = at + ray * (cls.span * cls.lens / 36.0)
            sharp = at + 0.017 * ray
            return eye, at, cls.lens, cls.stop, sharp, up

        return pose

    @staticmethod
    def place(cam, view, at, focal, stop, focus, up):
        from location import point_camera
        from mathutils import Matrix

        point_camera(cam, view, at, focal, stop, focus)
        # Track the roll of the glass as well as its position. No image
        # stabilisation or warp is applied after photography.
        cam.rotation_quaternion = Matrix(basis(view, at, up).tolist()).to_quaternion()

    @classmethod
    def audit(cls, cam, actual):
        view, at, _, _, _, up = actual
        rotation = np.asarray(cam.matrix_world)[:3, :3]
        error = np.abs(rotation - basis(view, at, up)).max()
        if error > 1e-5 or cam.data.sensor_width != 36 or cam.data.dof.aperture_fstop != cls.stop:
            raise ValueError("The tankard camera lost registration")
        return dict(
            target=at.tolist(),
            orientation=rotation.tolist(),
            post_up=up.tolist(),
            rotation_error=float(error),
            width_at_target_mm=cls.span * 1000,
        )


def photograph(opt):
    from cheers_stage import performance

    opt.shutter = 126.0
    opt.passes = 10
    opt.overhead = False
    with performance(True):
        for name in opt.cast or ORDER:
            with np.load(opt.cache / (name + "-load.npz")) as force:
                with np.load(opt.cache / (name + "-pads.npz")) as pads:
                    if str(force["signature"]) != str(pads["signature"]) or not np.array_equal(
                        force["contacts"], pads["contacts"]
                    ):
                        raise ValueError(("Different contact solves", name))
                opt.offsets = [f - ACCENT[name] for f in moments(force["normal"])]
            roll(opt, name, OnHandle)
            gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "cache", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--cast", choices=ORDER, nargs="+")
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--redo", action="store_true")
    opt = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if opt.samples < 1 or opt.width < 16 or opt.width % 16:
        parser.error("Check camera samples and resolution")
    photograph(opt)

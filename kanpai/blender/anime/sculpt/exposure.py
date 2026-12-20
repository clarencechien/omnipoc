"""Cycles beauty pass with the external Open Image Denoise worker."""

import bpy
import numpy as np
import subprocess
import tempfile
from pathlib import Path


def render(scene, dest):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        scene.render.filepath = str(tmp / "pass.exr")
        fmt = scene.render.image_settings
        fmt.file_format = "OPEN_EXR"
        fmt.color_depth = "16"
        fmt.color_mode = "RGBA"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath)
        w, h = im.size
        rgba = np.empty((h, w, 4), "f")
        im.pixels.foreach_get(rgba.ravel())
        rgb = rgba[:, :, :3] + (1 - rgba[:, :, 3:]) * [1.12, 1.158, 1.25]
        np.save(tmp / "hdr.npy", np.ascontiguousarray(rgb, dtype="f"))
        subprocess.run(
            [
                "python3",
                str(Path(__file__).resolve().parents[1] / "denoise.py"),
                str(tmp / "hdr.npy"),
                str(tmp / "rgb.npy"),
            ],
            check=True,
        )
        cleaned = np.load(tmp / "rgb.npy")
        rgba[:, :, :3] = 0.94 * cleaned + 0.06 * np.minimum(rgb, cleaned * 1.9 + 0.09)
        rgba[:, :, 3] = 1
        im.pixels.foreach_set(rgba.ravel())
        fmt.file_format = "PNG"
        fmt.color_depth = "8"
        fmt.color_mode = "RGB"
        im.save_render(str(dest), scene=scene)
        bpy.data.images.remove(im)

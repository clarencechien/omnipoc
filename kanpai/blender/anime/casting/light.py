"""Composite the three path traced signals in scene-linear space before AgX."""

import bpy, numpy as np, subprocess, tempfile, os
from pathlib import Path


def guides(s, directory):
    s.render.use_compositing = True
    s.use_nodes = True
    s.view_layers[0].cycles.denoising_store_passes = True
    tree = s.node_tree
    if not tree.nodes.get("Contact signals"):
        tree.nodes.clear()
        source = tree.nodes.new("CompositorNodeRLayers")
        source.layer = s.view_layers[0].name
        beauty = tree.nodes.new("CompositorNodeComposite")
        beauty.location = (420.0, 330.0)
        tree.links.new(source.outputs["Image"], beauty.inputs[0])
        passes = tree.nodes.new("CompositorNodeOutputFile")
        passes.name = "Contact signals"
        passes.location = (435.0, 28.0)
        passes.format.file_format = "OPEN_EXR"
        passes.format.color_depth = "16"
        passes.format.exr_codec = "ZIP"
        passes.format.color_mode = "RGB"
        passes.file_slots.clear()
        for key, name in [("albedo", "Denoising Albedo"), ("normal", "Denoising Normal")]:
            socket = passes.file_slots.new(key)
            tree.links.new(source.outputs[name], socket)
    tree.nodes["Contact signals"].base_path = str(directory)


def read(path):
    pic = bpy.data.images.load(str(path), check_existing=False)
    w, h = pic.size
    a = np.empty((h, w, 4), "f")
    pic.pixels.foreach_get(a.ravel())
    return pic, a


def glow(base, exposure, amount):
    """Low-amplitude diffusion, computed in scene-linear light before AgX."""
    h, w = base.shape[:2]
    # Only the bright core blooms, including colour. A wide kernel
    # is inexpensive and stable on a quarter-resolution pyramid.
    visible = np.maximum(0.0, base) * 2.0**exposure
    intensity = np.max(visible, axis=2, keepdims=True)
    mask = np.maximum(0.0, intensity - 1.076)
    highlights = (
        base * ((mask**1.5) / ((mask + 0.303) ** 0.5 * (intensity + 0.007))) / (1.0 + intensity * 0.047)
    )
    y = np.linspace(-1.0, 1.0, h, dtype="f")[:, None]
    x = np.linspace(-1.0, 1.0, w, dtype="f")[None]
    shaded = base * (1.0 - 0.067 * (x * x + 0.66 * y * y) ** 1.45)[..., None]

    def pyramid(v):
        hh, ww = v.shape[:2]
        v = np.pad(v, ((0, hh % 2), (0, ww % 2), (0, 0)), mode="edge")
        return (v[::2, ::2] + v[1::2, ::2] + v[::2, 1::2] + v[1::2, 1::2]) * 0.25

    def gaussian(v, sigma):
        vals = np.arange(-int(sigma * 2.84), int(sigma * 2.84) + 1, dtype="f")
        a = np.exp(-0.5 * (vals / sigma) ** 2)
        a /= a.sum()
        n = len(a) // 2
        for axis in (0, 1):
            sh = v.shape
            pads = [(0, 0)] * 3
            pads[axis] = (n, n)
            tmp = np.pad(v, pads, mode="edge").swapaxes(axis, 0)
            q = np.zeros_like(v).swapaxes(axis, 0)
            for i, k in enumerate(a):
                q += tmp[i : i + sh[axis]] * k
            v = q.swapaxes(0, axis)
        return v

    def expand(v):
        for axis, size in ((1, w), (0, h)):
            x = (np.arange(size, dtype="f") + 0.5) * (v.shape[axis] / size) - 0.5
            j = np.floor(x).astype(int)
            t = (x - j).astype("f")
            t = t[:, None, None] if not axis else t[None, :, None]
            v = np.take(v, j, axis, mode="clip") * (1.0 - t) + np.take(v, j + 1, axis, mode="clip") * t
        return v

    a = pyramid(pyramid(highlights))
    b = pyramid(a)
    halo = 0.097 * expand(gaussian(a, 0.00159 * w + 0.34)) + 0.081 * expand(
        gaussian(b, 0.00384 * w + 0.41)
    )
    return shaded + amount * halo


def photograph(s, dest):
    with tempfile.TemporaryDirectory() as folder:
        d = Path(folder)
        fmt = s.render.image_settings
        before = fmt.file_format, fmt.color_mode, fmt.color_depth
        fmt.file_format = "OPEN_EXR"
        fmt.color_depth = "16"
        fmt.color_mode = "RGBA"
        s.render.filepath = str(d / "beauty.exr")
        guides(s, d)
        bpy.ops.render.render(write_still=True)
        pic, a = read(s.render.filepath)
        rgb = a[..., :3]
        np.save(d / "color.npy", np.ascontiguousarray(rgb))
        for key in ("normal", "albedo"):
            im, val = read(next(d.glob(key + "*.exr")))
            np.save(d / (key + ".npy"), np.ascontiguousarray(val[..., :3]))
            bpy.data.images.remove(im)
        subprocess.run(
            [
                os.getenv("KANPAI_PYTHON", "python3"),
                str(Path(__file__).with_name("recover.py")),
                str(d),
            ],
            check=True,
        )
        base = np.load(d / "clean.npy")
        a[..., :3] = base + 0.061 * (np.minimum(rgb, base * 1.82 + 0.053) - base)
        if s.get("glow", 0.0) > 0.0:
            a[..., :3] = glow(a[..., :3], s.view_settings.exposure, s["glow"])
        pic.pixels.foreach_set(a.ravel())
        fmt.file_format, fmt.color_mode, fmt.color_depth = before
        pic.save_render(str(dest), scene=s)
        bpy.data.images.remove(pic)

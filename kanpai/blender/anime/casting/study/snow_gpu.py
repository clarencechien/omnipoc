"""Run one continuous, full-detail river performance in the official Blender build."""

import functools
import json
from pathlib import Path
import sys
import tempfile
import time

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
import bpy
import numpy as np
import deliver
import light
import sequence
import shutter
from five import device, report

SHOT = "30b"


def composite(s, dest):
    """Same linear beauty mix and AgX finish as light.photograph.

    The official Blender archive includes OIDN. Run it in the compositor
    using the same two noisy guide passes as the external CPU filter.
    """
    with tempfile.TemporaryDirectory() as path:
        folder = Path(path)
        fmt = s.render.image_settings
        before = fmt.file_format, fmt.color_mode, fmt.color_depth
        fmt.file_format, fmt.color_depth, fmt.color_mode = "OPEN_EXR", "16", "RGBA"
        s.render.filepath = str(folder / "clean.exr")
        s.render.use_compositing = s.use_nodes = True
        s.view_layers[0].cycles.denoising_store_passes = True
        tree = s.node_tree
        raw = tree.nodes.get("Original beauty")
        if not raw:
            tree.nodes.clear()
            source = tree.nodes.new("CompositorNodeRLayers")
            source.layer = s.view_layers[0].name
            denoise = tree.nodes.new("CompositorNodeDenoise")
            denoise.prefilter = "FAST"
            denoise.use_hdr = True
            raw = tree.nodes.new("CompositorNodeOutputFile")
            raw.name = "Original beauty"
            raw.format.file_format, raw.format.color_depth = "OPEN_EXR", "16"
            raw.file_slots[0].path = "original"
            tree.links.new(source.outputs["Image"], raw.inputs[0])
            for key in ("Image", "Albedo", "Normal"):
                token = key if key == "Image" else "Denoising " + key
                tree.links.new(source.outputs[token], denoise.inputs[key])
            final = tree.nodes.new("CompositorNodeComposite")
            tree.links.new(denoise.outputs["Image"], final.inputs[0])
        raw.base_path = str(folder)
        bpy.ops.render.render(write_still=True)
        pic, a = light.read(s.render.filepath)
        noisy, ref = light.read(next(folder.glob("original*.exr")))
        bpy.data.images.remove(noisy)
        base = a[..., :3]
        if not np.isfinite(a).all() or not np.isfinite(ref).all() or float(base.std()) < 1e-4:
            raise ValueError("Blank or non-finite colour buffer")
        base += 0.061 * (np.minimum(ref[..., :3], base * 1.82 + 0.053) - base)
        a[..., :3] = light.glow(base, s.view_settings.exposure, s["glow"])
        pic.pixels.foreach_set(a.ravel())
        fmt.file_format, fmt.color_mode, fmt.color_depth = before
        pic.save_render(str(dest), scene=s)
        bpy.data.images.remove(pic)


def main(work, starts):
    start = time.monotonic()
    config = dict(
        shot=SHOT,
        width=1280,
        preview=False,
        spp=23,
        crf=16.3,
        bitrate=5150,
        shutter=119.0,
        source=deliver.render_sources(),
        inputs=deliver.take_inputs(work, SHOT),
    )
    stage = sequence.Company(work, SHOT)
    try:
        assert set(stage.actors) == {"Lead"} and stage.F == 145
        device(stage.s)
        # Denoise once, in composite(), with an unfiltered copy of the beauty.
        stage.s.cycles.use_denoising = False
        light.photograph = composite
        # The same open scene and clock cover all sections. Don't key the
        # camera a second time when starting a new frame directory.
        shutter.configure = functools.lru_cache(maxsize=1)(shutter.configure)
        backend = dict(
            blender=bpy.app.version_string,
            adapter=deliver.digest(Path(__file__)),
            filter="Compositor OIDN HDR FAST + raw mix + glow",
            cloth=json.loads((work / "cloth/30b-Lead.json").read_bytes()),
            scarf=json.loads((work / "muffler.json").read_bytes()),
        )
        for frames in deliver.sections(SHOT):
            if frames.start not in starts:
                continue
            folder = work / str(frames.start)
            stage.render(
                folder,
                frames,
                config["width"],
                config["spp"],
                ledger=folder / "run-000.jsonl",
                shutter=config["shutter"],
            )
            done, setup = deliver.read_ledger(
                folder, SHOT, frames, config["width"], config["spp"], config["shutter"]
            )
            assert set(done) == set(frames) and set(setup) == {"Lead"}
            info = dict(
                config={**config, "first": frames[0], "last": frames[-1]},
                frames=[done[i] for i in frames],
                setup=setup,
                backend=backend,
                elapsed=round(time.monotonic() - start, 3),
            )
            (folder / "info.json").write_text(json.dumps(info))
            report(block=frames.start, last=frames[-1], elapsed=info["elapsed"])
            start = time.monotonic()
    finally:
        stage.close()


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    main(Path(args[0]), set(map(int, args[1:])))

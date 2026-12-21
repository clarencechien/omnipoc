"""Make editable Blender versions of the two Cycles portraits.

Use a packaged bake from study/guides when available. In a source
checkout --solve WORK builds it from scratch with the film's C++ solver.
The high-resolution per-fibre contact pass remains a render-time effect.
"""

import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from actor import Actor
from duet import FPS, PLAYERS, N, Portrait, illuminate
from performer import bake, check
from studio import clear, configure
from wisp import Bindings, Hair, followers


def quantized(values, step):
    q = np.rint(np.asarray(values, dtype=float) / step)
    if not np.isfinite(q).all() or abs(q).max() > 32767:
        raise ValueError("Guide displacement outside the portable range")
    return q.astype("<i2")


def guide_file(folder, who):
    return folder / (who + ".npz")


def pack(folder, h):
    """Store first differences of rounded positions to prevent accumulated drift."""
    path = guide_file(folder, h.a.who)
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not h.samples and h.values.shape == (N, len(h.knots), 3)
    # Before the first pose, tmp still contains the undeformed generated
    # fibres, and rest has the per-fibre correction of the settled bind.
    first = quantized(h.values, 0.00001)
    difference = np.diff(first.astype("i4"), axis=0, prepend=np.zeros_like(first[:1], dtype="i4"))
    assert np.max(np.abs(difference)) < 32768
    correction = quantized(h.rest - h.tmp, 0.000001)
    # Keep a decimated set of landmarks as a compatibility check. Float
    # operations can differ by a few ulps across CPU architectures.
    np.savez_compressed(
        path,
        version=1,
        who=h.a.who,
        landmarks=h.knots[::11],
        lengths=np.diff(h.ranges, axis=1),
        delta=difference.astype("<i2"),
        settle=correction,
    )
    portable = unpack(path, h.a)
    motion = np.max(np.linalg.norm(h.values - portable.values, axis=-1))
    bind = np.max(np.linalg.norm(h.rest - portable.rest, axis=-1))
    assert motion < 9.0e-6 and bind < 0.96e-6, (motion, bind)
    print(
        "PACKED",
        h.a.who,
        path.stat().st_size,
        "guide/strand max um",
        motion * 1e6,
        bind * 1e6,
        flush=True,
    )
    return portable


def unpack(path, actor):
    h = Bindings(actor)
    with np.load(path, allow_pickle=False) as data:
        assert data["version"].item() == 1 and data["who"].item() == actor.who
        np.testing.assert_array_equal(data["lengths"], np.diff(h.ranges, axis=1))
        np.testing.assert_allclose(data["landmarks"], h.knots[::11], rtol=0, atol=1.0e-5)
        assert data["delta"].shape == (N, len(h.knots), 3)
        assert data["settle"].shape == h.rest.shape
        h.values = data["delta"].cumsum(axis=0, dtype="i4").astype("f") * np.float32(0.00001)
        h.rest += data["settle"].astype("f") * np.float32(0.000001)
    return h


def configure_edit(scene, a):
    who = a.who
    scene.name = who + " | Reaction"
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = N
    scene.render.resolution_x = 640
    scene.render.resolution_y = 720
    scene.render.use_persistent_data = False
    scene.render.filepath = "//frames/" + who + "-"
    scene["animation"] = (
        "Face and skeleton tracks, animated hair guides. Use render.py for individual fibre collisions and denoising."
    )
    scene["portrait"] = "Left" if who == "Bob" else "Right"
    for pos, label in [
        (1, "開始"),
        (19, "視線"),
        (34, "相望"),
        (51, "馬尾先笑"),
        (76, "短髮回應"),
        (105, "收住笑意"),
    ]:
        scene.timeline_markers.new(label, frame=pos)
    for ob in scene.objects:
        ob.select_set(False)
        if ob.type == "EMPTY":
            ob.empty_display_size = 0.007
    bpy.context.view_layer.objects.active = a.ctrl
    a.ctrl.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.camera = scene.camera
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_overlays = False
                view.shading.type = "SOLID"
                view.shading.color_type = "MATERIAL"
            if area.type == "PROPERTIES":
                area.spaces.active.context = "OBJECT"
    info = bpy.data.texts.new("如何調整表情")
    info.write(f"""乾杯クエスト  /  {who}
在時間軸拖曳或按空白鍵預覽 116 格近拍。兩個檔案的時間相同。
選取 Expression {who}，可在物件屬性的自訂屬性調整笑容、視線與眨眼。
選取 Skeleton | {who}，可在姿勢模式調整頭、肩和身體的關鍵格。
髮束使用烘焙的導引線。改動頭部動作後，原來的回彈時機仍會保留。
此檔的 F12 渲染不含逐格髮絲接觸解算及影片降噪。調整後請另存新檔。
""")
    scene.frame_set(1)


def probe(h, tick):
    # One near-side lock and its first visible fibre, in head space.
    i = next(j for j, g in enumerate(h.a.head.grooms) if g[0] in ("Tendril left", "Cheek curls"))
    obj, base, index = h.lofts[i]
    mesh = base + h.values[tick - 1, index]
    strand = h.a.head.grooms[i][3][0][0]
    start = 0
    for curve, count in h.curves:
        if strand == curve:
            end = start + count
            fiber = h.rest[start:end] + h.values[tick - 1, h.ids[start:end]]
            break
        start += count
    else:
        raise ValueError(strand.name)
    return {obj.name: mesh, strand.name: fiber}


def verify_scene(path, actor, expected):
    who = actor.who
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s = bpy.context.scene
    assert s.frame_start == 1 and s.frame_end == N and s.render.fps == FPS
    assert (s.render.resolution_x, s.render.resolution_y) == (640, 720)
    assert s.camera and s.render.use_motion_blur
    actor.rig = bpy.data.objects["Skeleton | " + who]
    actor.ctrl = bpy.data.objects["Expression " + who]
    actor.anchor = bpy.data.objects["Head space | " + who]
    error = check(s, actor, sorted(expected))
    peak = 0.0
    for f, shapes in expected.items():
        s.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        for name, want in shapes.items():
            ob = bpy.data.objects[name].evaluated_get(graph)
            out = np.empty_like(want)
            if ob.type == "CURVES":
                ob.data.attributes["position"].data.foreach_get("vector", out.ravel())
            else:
                ob.data.vertices.foreach_get("co", out.ravel())
            peak = max(peak, float(np.abs(out - want).max()))
    assert peak < 2.0e-6, peak
    print("REOPEN", who, len(expected), error, "guide max um", peak * 1.0e6, flush=True)


def build(args, who):
    s = clear()
    configure(s, args.spp)
    a = Actor(who, shot="study").setup(
        ["face", "groom"] if args.cache_only else ("skin", "clothes", "face", "groom")
    )
    t = Portrait(a)
    s.frame_end = N
    bake(a, t)
    if args.solve:
        args.solve.mkdir(parents=True, exist_ok=True)
        original = Hair(a, args.solve)
        hair = pack(args.directory / "guides", original)
        if args.cache_only:
            return
    else:
        path = guide_file(args.guides, who)
        if not path.is_file():
            raise FileNotFoundError(
                f"{path} missing. Build from source using --solve WORK, or use the packed guides."
            )
        hair = unpack(path, a)
    followers(hair)
    illuminate(s, a)
    configure_edit(s, a)
    stops = [1, 17, 23, 34, 51, 66, 76, 91, 105, N]
    expected = {tick: probe(hair, tick) for tick in stops} if args.check else {}
    path = args.directory / (who + "-reaction.blend")
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()), compress=True)
    print("SAVED", path, path.stat().st_size, flush=True)
    if args.check:
        verify_scene(path, a, expected)


def main():
    if not bpy.app.background:
        raise RuntimeError("Run from blender -b --factory-startup")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("actors", nargs="*")
    p.add_argument("--guides", type=Path, default=HERE / "guides")
    p.add_argument("--solve", type=Path, help="Recompute guides under a full source checkout")
    p.add_argument("--cache-only", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--spp", type=int, default=22)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.cache_only and (not args.solve or args.check):
        p.error("--cache-only needs --solve and does not build scenes for --check")
    if not set(args.actors).issubset(PLAYERS) or args.spp < 1:
        p.error("Use Bob or Pony and a positive sample count.")
    for who in args.actors or PLAYERS:
        build(args, who)


if __name__ == "__main__":
    main()

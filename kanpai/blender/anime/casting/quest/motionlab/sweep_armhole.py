"""Reproduce the service camera's view of Junior's left armhole.

Run in Blender with -- WORK OUT [--photo]. The only intervention between
the two tests is a local underlap key. Rays use exact pinhole pixel centres.
They measure the fabric hit, independent of lighting, depth of field or OIDN.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

M = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (M, M.parent, M.parents[1], M.parents[1] / "study")))
import sweep_axis as axis

TICK = 74
WINDOW = (298, 380, 328, 412)
STEM = "kanpai-sweep-armhole"


def hits(scene, graph):
    from mathutils import Vector

    eye = scene.camera.evaluated_get(graph)
    origin = eye.matrix_world.translation
    inverse = (
        eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted()
    ).inverted()
    labels = Counter()
    rear = []
    x0, y0, x1, y1 = WINDOW
    for y in range(y0, y1):
        for x in range(x0, x1):
            p = inverse @ Vector([(x + 0.5) / 640 - 1, 1 - (y + 0.5) / 360, 0, 1])
            ray = (p.xyz / p.w - origin).normalized()
            hit, _, normal, _, ob, _ = scene.ray_cast(graph, origin, ray)
            name = ob.name.split(" | Junior")[0] if hit else "background"
            labels[name] += 1
            if name == "Lining | Set sleeve.L" and normal @ ray > 0:
                rear.append([x, y])
    return dict(surfaces=dict(labels), back=rear)


def check(data):
    if (
        data["shot"] != "10"
        or data["tick"] != TICK
        or data["window"] != list(WINDOW)
        or data.get("profile") != axis.profile("10")
        or set(data["test"]) != {"flat", "turned"}
    ):
        raise ValueError("Check the pinhole window, sleeve fitting and edit tick")
    for key, item in data["test"].items():
        x0, y0, x1, y1 = WINDOW
        pixels = item["back"]
        surfaces = item["surfaces"]
        count = surfaces.get("Lining | Set sleeve.L", 0)
        if (
            sum(surfaces.values()) != (x1 - x0) * (y1 - y0)
            or any(not isinstance(n, int) or n < 1 for n in surfaces.values())
            or count < len(pixels)
            or len(set(map(tuple, pixels))) != len(pixels)
            or any(not (x0 <= x < x1 and y0 <= y < y1) for x, y in pixels)
            or not surfaces.get("Set sleeve.L")
            or not surfaces.get("Coat forepart.L")
            or (key == "flat" and [312, 393] not in pixels)
            or (key == "turned" and count != 0)
        ):
            raise ValueError(("Inspect the seam at the left armhole", key, count))
    return len(data["test"]["flat"]["back"])


def sheet(files, output):
    from sweep_compare import labels, run

    labels(
        files / "titles.ass",
        "10",
        "00:51.08　·　第 074 格",
        "後輩拍手時，腋下的黑點從哪裡來？",
        "看袖子接上衣身的地方。兩邊都用同一個姿勢和機位，僅放大試衣畫面。",
        "調整上臂後，仍看得見袖子裡布的背面",
        later="外袖沿縫線向內延伸 8 毫米",
        caption_y=610,
    )
    vf = "crop=156:120:158:42,scale=600:462:flags=lanczos,setsar=1"
    filt = f"[0:v]{vf}[l];[1:v]{vf}[r];[l]pad=1280:720:32:118:color=0x19191F[x];[x][r]overlay=x=648:y=118:shortest=1,ass=titles.ass[v]"
    run(
        [
            "-threads",
            "1",
            "-i",
            "flat.jpg",
            "-i",
            "turned.jpg",
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            filt,
            "-map",
            "[v]",
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(output.resolve()),
        ],
        cwd=files,
    )


def probe(work, files, photo):
    import bpy, studio, location
    import sweep_applause as a, sweep_platter as plate, sweep_stage as stage
    from sweep_render import quiet

    s = location.load("11")
    location.release_cameras(s)
    s.frame_end = plate.COUNT
    with stage.fitting("10"):
        platter = a.delivery(work).platter
        t = next(x for x in a.takes(work, "10") if x.who == "Junior")
        actor = a.prepare(t, work, scene=s)
    axis.confirm_actor("10", "Junior", actor)
    cam = a.camera(s, "Birthday strips")
    r = s.render
    r.resolution_x, r.resolution_y = 1280, 720
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = 78 / 1280, 409 / 1280
    r.border_min_y, r.border_max_y = 145 / 720, 427 / 720
    s.cycles.device = "CPU"
    s.cycles.samples = 5
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.13
    s.cycles.adaptive_min_samples = 2
    s.cycles.max_bounces = 4
    s.cycles.diffuse_bounces = s.cycles.glossy_bounces = 2
    s.frame_set(TICK)
    a.frame_camera(cam, TICK, platter)
    plate.lens(cam, TICK)
    if s.camera != cam:
        raise ValueError("A marker overrode the service camera")
    data = dict(shot="10", tick=TICK, window=list(WINDOW), profile=axis.profile("10"), test={})
    for label, weight in (("flat", 0.0), ("turned", 1.0)):
        for tag in axis.SIDES:
            sleeve = actor.surfaces["Set sleeve" + tag]
            sleeve.data.shape_keys.key_blocks["Turned allowance"].value = weight
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        data["test"][label] = hits(s, graph)
        print(
            "INNER SEAM",
            label,
            data["test"][label]["surfaces"],
            len(data["test"][label]["back"]),
            flush=True,
        )
        if photo:
            with quiet():
                studio.shoot(s, files / (label + ".jpg"), 1280, 720, True, 93)
    return data


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--photo", action="store_true")
    args = p.parse_args(argv)
    args.folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="seam-") as tmp:
        data = probe(args.work, Path(tmp), args.photo)
        check(data)
        if args.photo:
            sheet(Path(tmp), args.folder / (STEM + ".jpg"))
    with (args.folder / (STEM + ".json")).open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])

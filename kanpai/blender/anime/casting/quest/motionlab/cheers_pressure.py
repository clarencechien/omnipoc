"""A one-to-one contact sheet of the six grips, registered to the handles."""

import argparse
import json
from pathlib import Path

import numpy as np

from cheers_macro import OnHandle, ORDER, basis, digits, moments
from cheers_compare import FONT
from cheers_design import TILES, CREAM, GROUND, HONEY
from cheers_edit import PREFIX, camera_check, receipt, receipts
from cut_motion import digest, note, run


def pair(folder, group, curves, name):
    """Tie each macro to the production exposure, seven-patch solve and wrist angle."""
    row = curves[name]
    load = digits(row["normal_N"])
    first, peak = moments(row["normal_N"])
    files, data = [], []
    for f in (first, peak):
        main = group[f - 1]
        path, info = receipt(folder, name, f)
        camera_check(info["settings"], main["settings"], name, camera="macro")
        if main["frame"] != f or main["hairs"][name] != info["hairs"]:
            raise ValueError(("Take differs", name, f))
        if abs(info["deviation"] - row["current"][f - 1][0]) > 0.0007:
            raise ValueError(("Wrist differs", name, f))
        p = np.asarray(info["view"])
        q = np.asarray(info["target"])
        up = np.asarray(info["post_up"])
        span = np.linalg.norm(q - p) * info["filmback_mm"] / info["lens_mm"]
        if not np.isclose(span, OnHandle.span, atol=1e-6) or info["lens_mm"] != OnHandle.lens:
            raise ValueError(("Changed magnification", name, f))
        angle = basis(p, q, up)
        if not np.allclose(angle, info["orientation"], atol=1e-5):
            raise ValueError(("Camera has slipped", name, f))
        files.append(path)
        data.append(
            dict(
                frame=f,
                exposure=info["sha256"],
                ensemble=main["sha256"],
                fingers_N=round(float(load[f - 1]), 3),
                wrist_deg=info["deviation"],
                projection=info["projection"],
                seconds=info["seconds"],
                samples=info["settings"]["samples"],
            )
        )
    if data[0]["exposure"] == data[1]["exposure"]:
        raise ValueError("Two different moments required")
    errors = {}
    for k in ("handle", "cup", "top", "base", "wrist"):
        xy = np.array([v["projection"][k] for v in data])
        drift = float(np.linalg.norm((xy[1] - xy[0]) * [1280, 720]))
        if not drift < 0.01:
            raise ValueError(("Camera registration lost", name, k, drift))
        if k in ("handle", "wrist") and not np.all((xy > 0.14) & (xy < 0.86)):
            raise ValueError(("Grip leaves frame", name, k))
        errors[k] = round(drift, 6)
    before, after = np.array(row["digit_tips_mm"])[[first - 1, peak - 1]]
    return files, dict(
        poses=data,
        calibration_px=errors,
        side=row["side"],
        increase_pct=round(100 * float(load[peak - 1] / load[first - 1] - 1), 2),
        tip_change_mm=np.linalg.norm(after - before, axis=1).round(4).tolist(),
    )


def assemble(rows, images, dest, font=FONT):
    if not font.is_file() or any(k in str(font) for k in ":',[];"):
        raise ValueError("Expected a local Noto CJK font path")
    if len(images) != 12 or len(set(images)) != 12:
        raise ValueError("Expected six pairs of unique frames")
    args = []
    for p in images:
        args += ["-threads", "1", "-i", str(p)]

    def text(value, x, y, size, color=CREAM):
        return (
            f"drawtext=fontfile='{font}':text='{value}':fontsize={size}:"
            f"fontcolor={color}:x={x}:y={y}:expansion=none"
        )

    labels = [
        text("起始握姿", 48, 34, 52),
        text("五指加力", 1360, 34, 52, HONEY),
        text("同一杯把視角　·　原生 720p", 48, 116, 30),
        text("加力幅度依五指接觸面的正向力合計估算", 1360, 116, 30),
    ]
    places = []
    for i, name in enumerate(ORDER):
        y = 182 + 818 * i
        places.extend([f"0_{y-182}", f"1312_{y-182}"])
        role = TILES[name][0]
        v = rows[name]
        a, b = v["poses"]
        side = "左手" if v["side"] == ".L" else "右手"
        labels += [
            text(f"{i+1:02}    {role}    ·    {side}", 48, y + 743, 34, HONEY),
            text(f"第 {a['frame']:03d} 格    ·    折腕 {a['wrist_deg']:.2f}°", 776, y + 743, 34),
            text(f"第 {b['frame']:03d} 格    ·    折腕 {b['wrist_deg']:.2f}°", 1360, y + 743, 34),
            text(f"五指加力  +{v['increase_pct']:.1f}%", 2284, y + 743, 34, HONEY),
        ]
    n = len(images)
    height = 182 + 818 * len(ORDER)
    sources = "".join(f"[p{i}]" for i in range(n))
    stack = ";".join([f"[{i}:v]format=yuvj444p[p{i}]" for i in range(n)])
    stack += f";{sources}xstack=inputs={n}:layout={'|'.join(places)}:fill={GROUND},"
    # 2 x 1280 with a 32 px central gutter and two 48 px margins.
    width = 2688
    stack += f"pad={width}:{height}:48:182:{GROUND}," + ",".join(labels) + "[page]"
    run(
        [
            *args,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            stack,
            "-map",
            "[page]",
            "-frames:v",
            "1",
            "-q:v",
            "1",
            "-threads",
            "1",
            str(dest),
        ]
    )
    return [width, height]


def sheet(main, folder, tracks, out):
    group = receipts(main)
    doc = json.loads(tracks.read_bytes())
    if doc["patches"][2:] != doc["finger_order"] or doc["frames"] != len(group):
        raise ValueError("Mismatched five-digit records")
    rows, files = {}, []
    for name in ORDER:
        paths, rows[name] = pair(folder, group, doc["actors"], name)
        files.extend(paths)
    shots = [v for r in rows.values() for v in r["poses"]]
    if len({v["exposure"] for v in shots}) != 12 or len({v["samples"] for v in shots}) != 1:
        raise ValueError("Repeated or mixed plates")
    out.mkdir(exist_ok=True, parents=True)
    dest = out / (PREFIX + "pressure.jpg")
    size = assemble(rows, files, dest)
    note(
        dest,
        order=ORDER,
        rows=rows,
        dimensions=size,
        frames=12,
        device="CPU",
        renderer="CYCLES",
        tracks_sha256=digest(tracks),
        width_at_target_mm=1000 * OnHandle.span,
        lens_mm=OnHandle.lens,
        samples=shots[0]["samples"],
        seconds=round(sum(q["seconds"] for q in shots), 2),
        selection="Frame 1 and the largest sum of five estimated finger normal forces. No palm patches or shear. The sum is not a net wrench.",
        calibration="Distance in pixels between the projections of each landmark in the two shots.",
        tip_order=doc["finger_order"],
    )
    print(dest, dest.stat().st_size, digest(dest))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("main", "macro", "tracks", "out"):
        p.add_argument(key, type=Path)
    opt = p.parse_args()
    sheet(opt.main, opt.macro, opt.tracks, opt.out)

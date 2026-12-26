"""Review the mesh checks and cut the table retake on the original song clock."""

import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import cheers_blocking as plan
from cheers_cuff import check_reports
from cheers_edit import BASE, PREFIX, receipts
from cut_motion import digest, run
import izakaya_edit as editor


def check_sources(spec, report):
    if (
        report["shot"] != "28d"
        or report["marks"] != {k: list(v) for k, v in plan.MARKS.items()}
        or report["intersections"]
        or set(report["meshes"]) != {"table", *plan.MARKS}
        or min(report["meshes"].values()) <= 0
        or report["counts"]["mesh_pairs"] <= 0
        or report["counts"]["box_candidates"] <= 0
    ):
        raise ValueError("Incomplete table geometry or a cross-cast intersection")
    if set(report.get("eyes") or []) != set(plan.MARKS):
        raise ValueError("Missing table eyeline checks")
    for name, eye in report["eyes"].items():
        r = eye["surface"]
        if (
            r["eyes_tested"] != 292
            or r["lid_or_lip_issues"]
            or r["glasses"]
            or r["min_open_pupil_clearance_mm"] <= 0
            or r["max_seam_mm"] >= 0.001
            or r["glasses_tests"] != (730 if name in ("Senior", "Lead") else 0)
            or not 0
            <= eye["attention"]["after_deg"]
            < eye["attention"]["pupils_only_deg"]
            < eye["attention"]["before_deg"]
            or not 0 < eye["attention"]["max_head_step_deg"] < 6.0
            or not 0 < eye["attention"]["max_step_deg"] < 9.0
        ):
            raise ValueError("Failed table gaze check for " + name)
    if set(report.get("costumes") or {}) != set(plan.MARKS):
        raise ValueError("Incomplete wardrobe inspection")
    for name, phases in report["costumes"].items():
        check_reports(phases, report["eyes"][name]["surface"], report["shutter"], name)
    if "hands" in report:
        hands = report["hands"]
        if set(hands) != set(plan.MARKS) or any(
            v["frames"] != editor.COUNT
            or v["vertices"] <= 0
            or len(v["source"]) != 64
            or not 0 <= v["max_delta_mm"] <= 0.01
            for v in hands.values()
        ):
            raise ValueError("Incomplete wrist comparison")
    for k in ("blender", "width", "passes", "set_sha256", "shutter", "motion", "pads"):
        if report[k] != spec[k]:
            raise ValueError(f"Geometry check belongs to a different {k}")
    scripts = dict(report["scripts"])
    for name in ("cheers_clearance.py", "cheers_shell.py"):
        if scripts.pop(name) != digest(M / name):
            raise ValueError("Stale distance test")
    if scripts != spec["scripts"]:
        raise ValueError("Unmatched rendering and contact tests")
    for name in ("blocking", "table", "supper", "fibre", "eyeline", "cuff"):
        filename = "cheers_" + name + ".py"
        if scripts[filename] != digest(M / filename):
            raise ValueError(f"Changed table recipe: {filename}")


def check_samples(report):
    pairs = {"/".join(p) for p in plan.PAIRS}
    rows = report["samples"]
    if len(rows) != editor.COUNT * 3:
        raise ValueError("Expected the three samples for every exposure")
    delta = report["shutter"] / 720.0
    for i, row in enumerate(rows):
        if (
            row["frame"] != i // 3 + 1
            or row["offset"] != (-delta, 0.0, delta)[i % 3]
            or set(row["glass_hull_mm"]) != pairs
        ):
            raise ValueError("Mixed or missing shutter samples")
        for low, high in row["glass_hull_mm"].values():
            if not (0 < low <= high + 0.00001 and high - low <= 0.01):
                raise ValueError("No certified separating plane for the glass shells")
    for key in sorted(pairs):
        hit = min(rows, key=lambda row: row["glass_hull_mm"][key][0])
        f = hit["frame"]
        evidence = dict(frame=f, offset=hit["offset"], interval_mm=hit["glass_hull_mm"][key])
        if (
            evidence != report["closest"][key]
            or "/".join(plan.view(f)[3]) != key
            or evidence["interval_mm"][1] > 8.0
        ):
            raise ValueError(f"Missed the approach of {key}")
    return report["closest"]


def validate(folder, proof):
    report = json.loads(proof.read_bytes())
    with patch.object(editor, "mark", plan.mark):
        rows = receipts(folder)
    check_sources(rows[0]["settings"], report)
    if json.loads((folder / "production.json").read_bytes())["cloth"] != {
        n: r["center"]["cloth"] for n, r in report["costumes"].items()
    }:
        raise ValueError("Unmatched stage wardrobe")
    nearest = check_samples(report)
    for row in rows:
        f = row["frame"]
        expected = plan.path(float(f))
        if (
            row["camera_mm"] != round(expected[2], 3)
            or set(row["projection"]) != set(plan.MARKS)
            or row["focus"] <= 0
        ):
            raise ValueError(f"Unexpected camera at {f}")
        for name in plan.view(f)[3]:
            marks = row["projection"][name]
            for key in ("eye", "mouth", "handle", "wrist", "cup", "crown"):
                x, y = marks[key]
                if not (0.02 <= x <= 0.98 and 0.01 <= y < 0.85):
                    raise ValueError(("Offscreen", f, name, key, x, y))
    return rows, nearest


def edit(folder, proof, out, base=BASE):
    rows, nearest = validate(folder, proof)
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        with patch.multiple(editor, CUTS=plan.CUTS, mark=plan.mark):
            editor.edit(folder, work, base)
        frame_hashes = [r["sha256"] for r in rows]
        for stem, key in [("720p", "table"), ("lyrics", "table-lyrics"), ("mv", "mv-table")]:
            src = work / ("kanpai-izakaya-" + stem + ".mp4")
            dest = out / (PREFIX + key + ".mp4")
            meta = json.loads(src.with_suffix(".json").read_bytes())
            if meta["sha256"] != digest(src):
                raise ValueError(src)
            meta.update(
                cuts=plan.CUTS,
                clearance_sha256=digest(proof),
                production_sha256=digest(folder / "production.json"),
                nearest=nearest,
            )
            if stem == "720p":
                meta["native_frames"] = frame_hashes
            src.replace(dest)
            dest.with_suffix(".json").write_text(
                json.dumps(meta, indent=2, allow_nan=False) + "\n"
            )
        # Contact sheet made from the native plates before captioning.
        frames = [nearest["/".join(pair)]["frame"] for pair in plan.PAIRS] + [120]
        select = "+".join(f"eq(n,{i-1})" for i in frames)
        poster = work / (PREFIX + "table.jpg")
        run(
            [
                "-framerate",
                "25",
                "-start_number",
                "1",
                "-i",
                str(folder / "%04d.png"),
                "-vf",
                f"select='{select}',scale=736:414:flags=lanczos,tile=2x2",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(poster),
            ]
        )
        poster.replace(out / poster.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "proof", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--base", type=Path, default=BASE)
    opt = parser.parse_args()
    edit(opt.folder.resolve(), opt.proof.resolve(), opt.out.resolve(), opt.base.resolve())

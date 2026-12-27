"""Check a long 28d shot with restartable room measurements.

Run in Blender with the arguments of cheers_exchange_check.py. The same
checker measures each subframe. A resumed run rechecks the actual arms in
order, so every hand keeps one material bijection across the whole take.
"""

from copy import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
BLOCK = 12
N = 146


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(data.encode("utf-8")).hexdigest()


def windows():
    return [list(range(i, min(N + 1, i + BLOCK))) for i in range(1, N + 1, BLOCK)]


def persist(path, payload):
    data = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if json.loads(path.read_bytes()) != payload:
            raise ValueError("Use a new output path for changed evidence")
        return
    with path.open("x") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def record(row, frames):
    """Bind the exact measured ticks and counts to the interval."""
    ticks = row["samples"]
    offsets = (-row["shutter"] / 720, 0.0, row["shutter"] / 720)
    if (
        row["intersections"]
        or [(r["frame"], r["offset"]) for r in ticks]
        != [(f, offset) for f in frames for offset in offsets]
        or set(row["counts"]) != {"mesh_pairs", "box_candidates", "triangle_tests"}
        or min(row["counts"].values()) < 0
        or row["counts"]["mesh_pairs"] < 1
        or not 0 < row["seconds"] < 1e5
        or set(row["hands"]) != set(row["marks"])
    ):
        raise ValueError("Invalid time range, geometry or counters")
    for hand in row["hands"].values():
        if (
            hand["frames"] != frames[-1]
            or hand["material_frames"] != frames[-1]
            or not 0 <= hand["max_delta_mm"] <= 0.01
        ):
            raise ValueError("Incomplete hand replay")
    return dict(
        first=frames[0],
        last=frames[-1],
        samples_sha256=digest(ticks),
        counts=row["counts"],
        seconds=row["seconds"],
    )


def check_sections(report):
    sections = report["sections"]
    if sections["checker"] != sha256(Path(__file__).read_bytes()).hexdigest():
        raise ValueError("Changed verifier")
    docs = sections["blocks"]
    ticks = report["samples"]
    if len(docs) != len(windows()) or len(ticks) != 3 * N:
        raise ValueError("Missing blocks or shutter samples")
    for item, frames in zip(docs, windows()):
        rows = ticks[3 * (frames[0] - 1) : 3 * frames[-1]]
        if (
            (item["first"], item["last"]) != (frames[0], frames[-1])
            or digest(rows) != item["samples_sha256"]
            or [r["frame"] for r in rows] != [f for f in frames for _ in range(3)]
        ):
            raise ValueError("Block interrupted or measurements changed")
    for key, count in report["counts"].items():
        if count != sum(s["counts"][key] for s in docs):
            raise ValueError("Mismatched counter " + key)
    if report["seconds"] != round(sum(s["seconds"] for s in docs), 3):
        raise ValueError("Mismatched measurement time")


def signature(report):
    per_block = {"counts", "seconds", "samples", "closest", "hands", "intersections"}
    return digest({k: v for k, v in report.items() if k not in per_block})


def combine(parts, source):
    from cheers_table_edit import check_samples

    if len(parts) != len(windows()) or len({signature(report) for report in parts}) != 1:
        raise ValueError("Incomplete pass or changed shot")
    rows = [record(r, w) for r, w in zip(parts, windows())]
    result = dict(parts[-1])
    result["samples"] = [tick for part in parts for tick in part["samples"]]
    result["seconds"] = round(sum(item["seconds"] for item in rows), 3)
    result["counts"] = {key: sum(item["counts"][key] for item in rows) for key in result["counts"]}
    result["sections"] = dict(
        checker=sha256(Path(__file__).read_bytes()).hexdigest(), signature=source, blocks=rows
    )
    closest = {}
    for key in result["closest"]:
        tick = min(result["samples"], key=lambda item: item["glass_hull_mm"][key][0])
        closest[key] = dict(
            frame=tick["frame"], offset=tick["offset"], interval_mm=tick["glass_hull_mm"][key]
        )
    result["closest"] = closest
    check_samples(result)
    check_sections(result)
    return result


def measured_room(company, opt, faces, clothes):
    """Call the original inspector unchanged for each consecutive group."""
    import bpy
    import cheers_clearance as geometry
    from cheers_hand_ids import check_receipt
    from cheers_exchange_edit import evidence

    stage = geometry.stage
    marks = geometry.plan.MARKS
    key_hash = stage.sha(M / "cheers_hand_ids.py")
    pads = {n: stage.sha(opt.cache / (n + "-pads.npz")) for n in marks}
    traces = {n: geometry.HandTrace(opt.layers, n, pads[n]) for n in marks}

    def trace(folder, name, sha):
        if folder != opt.layers or sha != pads[name]:
            raise ValueError("Changed grip data")
        return traces[name]

    source = digest(
        dict(
            scripts=stage.sources(),
            checker=stage.sha(Path(__file__)),
            keys=key_hash,
            geometry=stage.sha(M / "cheers_clearance.py"),
            shell=stage.sha(M / "cheers_shell.py"),
            room=stage.sha(M.parents[2] / "atelier" / "shots" / "28d.blend"),
            blender=bpy.app.version_string,
            marks=marks,
            passes=opt.passes,
            width=opt.width,
            shutter=opt.shutter,
            eyes=faces,
            cloth=clothes,
            pads=pads,
            motion={n: stage.sha(opt.work / "motion" / ("28d-" + n + ".npz")) for n in marks},
            layers={n: traces[n].info["source"] for n in marks},
        )
    )
    folder = opt.out / "sections" / source
    parts = []
    geometry.selection(company)
    with patch.object(geometry, "HandTrace", trace):
        for group in windows():
            sub = copy(opt)
            sub.out = folder / f"{group[0]:04}-{group[-1]:04}"
            sub.frames = group
            receipt = sub.out / "cheers-table-test.json"
            proof = sub.out / "verified.json"
            if not proof.is_file():
                geometry.inspect(company, sub, faces, clothes)
                result = json.loads(receipt.read_bytes())
                record(result, group)
                persist(proof, dict(input=source, result=digest(result)))
            else:
                result = json.loads(receipt.read_bytes())
                if json.loads(proof.read_bytes()) != dict(input=source, result=digest(result)):
                    raise ValueError("Changed segment or source")
                record(result, group)
                for frame in group:
                    company.s.frame_set(frame)
                    graph = bpy.context.evaluated_depsgraph_get()
                    for n, probe in traces.items():
                        probe.check(company.actors[n], graph, frame)
                print("REPLAY", group[0], group[-1], flush=True)
            for n, probe in traces.items():
                if result["hands"][n]["source"] != probe.info["source"]:
                    raise ValueError("Wrong hand source")
            parts.append(result)
            print("BLOCK OK", group[0], group[-1], source[:12], flush=True)
    report = combine(parts, source)
    report["hands"] = {n: probe.info for n, probe in traces.items()}
    for hand in report["hands"].values():
        check_receipt(hand, key_hash)
    evidence(report)
    persist(opt.out / "cheers-table-clearance.json", report)
    print("VERIFIED ROOM", len(report["samples"]), report["closest"], flush=True)


def sleeve_sources():
    import bpy

    root = M.parents[1]
    sources = {
        str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*.py"))
        if p.is_file() and p.resolve() != Path(__file__).resolve()
    }
    sources.update({p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(M.glob("*.cpp"))})
    sources["Blender"] = bpy.app.version_string
    return sources


def sleeve(opt, face, name, sources):
    from cheers_cuff import verify, check_reports

    key = digest(
        dict(
            sources=sources,
            face=face,
            actor=name,
            shutter=opt.shutter,
            maps=[
                sha256((opt.cache / (name + tag + ".npz")).read_bytes()).hexdigest()
                for tag in ("-pads", "-load")
            ],
            motion=sha256(
                (opt.work / "motion" / ("28d-" + name + ".npz")).read_bytes()
            ).hexdigest(),
        )
    )
    path = opt.out.parent / "checkpoints" / (name + "-" + key + ".json")
    if path.is_file():
        item = json.loads(path.read_bytes())
        result = item["reports"]
        if key != item["input"] or digest(result) != item["sha256"]:
            raise ValueError("Changed sleeve proof for " + name)
        check_reports(result, face, opt.shutter, name)
        print("RESUMED", name, key[:12], flush=True)
        return result
    result = verify(opt, face, name)
    check_reports(result, face, opt.shutter, name)
    persist(path, dict(input=key, sha256=digest(result), reports=result))
    print("PRESERVED", name, key[:12], flush=True)
    return result


def main():
    from cheers_exchange_check import inspect, perform, table, aligned_trace
    import grip_exposure

    opt = table.options(__doc__, compare=True)
    if opt.frames or not opt.layers:
        raise ValueError("The full shot and independent hand captures are required")
    opt.out.mkdir(parents=True, exist_ok=True)
    faces = inspect(opt.work, log=opt.out / "axes.json")
    sources = sleeve_sources()
    with perform(), patch.object(grip_exposure, "take", table.stage.take):
        clothes = {n: sleeve(opt, face["surface"], n, sources) for n, face in faces.items()}
    with perform(), patch("cheers_clearance.HandTrace", aligned_trace(opt.cache)):
        measured_room(table.stage.build(opt), opt, faces, clothes)


if __name__ == "__main__":
    main()

"""Verify local and GPU parts of a shot without exporting private Modal identifiers."""

import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from deliver import digest, sections, take_inputs, render_sources, inspect
from timeline import CUTS, DURATIONS
from verify import frame_hashes


def receipt(journal):
    """Only count transfers that finished, passed validation and reached disk."""
    records = [json.loads(r) for r in journal.read_text().splitlines() if r.strip()]

    def one(key):
        (item,) = [row for row in records if key in row]
        return item

    assert records[-1].get("client_closed") and all(
        a["wall_s"] <= b["wall_s"] for a, b in zip(records, records[1:])
    )
    saved = [r for r in records if "saved" in r]
    assert saved and len(saved) == sum("delivered" in r for r in records)
    shot = saved[0]["saved"].split("-")[0]
    plan = {f.start: f for f in sections(shot)}
    request = one("starts")
    starts = request["starts"]
    assert request.get("shot", shot) == shot and starts == sorted(set(starts))
    done = {}
    frames = [r for r in records if "frame" in r]
    assert [r["frame"] for r in frames] == [i for k in starts for i in plan[k]][: len(frames)]
    costs = {r["frame"]: r for r in frames}
    kept = 0
    for k, item in zip(starts, saved, strict=False):
        span = plan[k]
        name = f"{shot}-{k:03}-{span[-1]:03}"
        assert item["saved"] == name
        (block,) = [r for r in records if r.get("block") == k]
        (encoded,) = [r for r in records if r.get("encoding") == k]
        assert block["last"] == span[-1]
        assert costs[span[-1]]["wall_s"] <= block["wall_s"] <= encoded["wall_s"] <= item["wall_s"]
        done[name] = dict(
            sha256=item["sha256"],
            bytes=item["bytes"],
            encoded_wall_s=encoded["wall_s"],
            received_wall_s=item["wall_s"],
            blender_s=block["elapsed"],
        )
        kept += len(span)
    assert len(done) == len(saved)
    complete = any("job_s" in r for r in records)
    if complete:
        assert len(done) == len(starts) and len(frames) == kept
    device, envelope = one("device"), one("timeout")
    stats = dict(
        device=device["device"],
        cycles=device["backend"],
        blender=device["version"],
        requested_starts=starts,
        completed_request=complete,
        saved=list(done),
        delivered_frames=kept,
        extra_rendered_edits=[r["frame"] for r in frames[kept:]],
        cpu_cores=envelope.get("cores", 6),
        ram_gib=envelope.get("ram_gib", 24),
        sandbox_timeout_s=envelope["timeout"],
        data_sha256=one("payload")["payload"],
        uploaded_bytes=one("uploaded")["uploaded"],
        retransmitted_chunks=sum(r.get("missing", 0) for r in records),
        local_wall_s=records[-1]["wall_s"],
        blender_wall_s=next((r["render_s"] for r in records if "render_s" in r), None),
        remote_work_s=one("job_s")["job_s"] if complete else None,
    )
    return shot, stats, done, costs


def check_backend(shot, backend, version):
    assert backend["blender"] == version
    if shot == "19":
        assert backend["adapter"] == digest(HERE / "office_gpu.py")
        assert backend["compositor"] == digest(HERE / "snow_gpu.py")
        assert backend["displays"] == {
            "Kana | dye sublimation": [1280, 520],
            "Team chat | evening": [1590, 908],
        }
        cloth = backend["cloth"]
    else:
        assert shot == "30b" and backend["adapter"] == digest(HERE / "snow_gpu.py")
        cloth = {"Lead": backend["cloth"]}
    for name, metrics in cloth.items():
        assert (
            metrics["layers"] == 2 and metrics["max_seam_mm"] < 0.01 and metrics["layer_mm"][0] > 0
        ), name
    return set(cloth)


def summary(work, journal, matched=None, additional=()):
    runs = [receipt(j) for j in (journal, *additional)]
    shot = runs[0][0]
    claims = {}
    for job, (s, stats, done, _) in enumerate(runs, 1):
        assert s == shot and not claims.keys() & done.keys()
        claims.update({key: job for key in done})
    source = render_sources()
    inputs = take_inputs(work, shot)
    hashes, output, gpu = [], [], []
    settings = backend = None
    setups = {}
    for span in sections(shot):
        ident = f"{shot}-{span[0]:03}-{span[-1]:03}"
        path = work / "parts" / f"{ident}.mp4"
        info = json.loads(path.with_suffix(".json").read_bytes())
        config = info["config"]
        assert digest(path) == info["sha256"]
        assert config["source"] == source and config["inputs"] == inputs
        assert not config["preview"] and config["shot"] == shot
        assert (config["first"], config["last"]) == (span[0], span[-1])
        current = {k: config[k] for k in ("width", "spp", "shutter", "crf", "bitrate")}
        settings = settings or current
        assert settings == current and len(info["frames"]) == len(span)
        job = claims.pop(ident, None)
        assert (job is not None) == ("backend" in info), ident
        if job is not None:
            _, stats, saved, costs = runs[job - 1]
            item = saved[ident]
            assert item["sha256"] == info["sha256"] and path.stat().st_size == item["bytes"]
            assert item["blender_s"] == info["elapsed"]
            backend = backend or info["backend"]
            assert backend == info["backend"]
            assert check_backend(shot, backend, stats["blender"]) == set(info["setup"])
            output.append(dict(name=ident, job=job, device=stats["device"], **item))
        else:
            output.append(
                dict(
                    name=ident,
                    device="CPU",
                    bytes=path.stat().st_size,
                    sha256=info["sha256"],
                    blender_s=info["elapsed"],
                )
            )
        assert setups.setdefault(job, info["setup"]) == info["setup"]
        for i, row in zip(span, info["frames"], strict=True):
            frame = row["frame"]
            assert frame["shot"] == shot and frame["edit"] == i
            assert set(row["hair"]) == set(info["setup"])
            assert all(m["audit_pairs"] > 0 for m in row["hair"].values())
            if job is not None:
                assert frame["elapsed"] == costs[i]["seconds"] and frame["pose"] == costs[i]["pose"]
                gpu.append(frame)
        inspect(path, len(span), settings["width"])
        decoded = frame_hashes(path)
        assert len(decoded) == len(span)
        hashes.extend(decoded)
    jobs = [r[1] for r in runs]
    assert not claims and len(hashes) == len(set(hashes)) == DURATIONS[shot]
    assert len(gpu) == sum(r["delivered_frames"] for r in jobs)
    report = dict(
        shot=shot,
        frames=len(hashes),
        gpu_frames=len(gpu),
        cpu_frames=len(hashes) - len(gpu),
        cuts=CUTS[shot],
        resolution=[settings["width"], settings["width"] * 9 // 16],
        samples=settings["spp"],
        shutter_degrees=settings["shutter"],
        device=", ".join(sorted({r["device"] for r in jobs})),
        cycles=", ".join(sorted({r["cycles"] for r in jobs})),
        renderer_sha256=source,
        inputs=inputs,
        verified_yuv_sha256=hashlib.sha256(bytes.fromhex("".join(hashes))).hexdigest(),
        received_bytes=sum(part["bytes"] for part in output if "job" in part),
        uploaded_bytes=sum(r["uploaded_bytes"] for r in jobs),
        retransmitted_chunks=sum(r["retransmitted_chunks"] for r in jobs),
        local_wall_s=round(sum(r["local_wall_s"] for r in jobs), 3),
        delivered_blender_s=round(sum(p["blender_s"] for p in output if "job" in p), 3),
        exposures_s=round(sum(r["elapsed"] for r in gpu), 2),
        mean_frame_s=round(statistics.mean(r["elapsed"] for r in gpu), 3),
        median_frame_s=round(statistics.median(r["elapsed"] for r in gpu), 3),
        jobs=jobs,
        children=output,
        simulation=backend,
    )
    if matched:
        checked = json.loads(matched.read_bytes())
        assert checked["shot"] == shot and checked["inputs"] == inputs
        assert checked["renderer_sha256"] == source and checked["spp"] == settings["spp"]
        assert checked["width"] == settings["width"] and checked["shutter"] == settings["shutter"]
        assert sum(r["angle_frames"] for r in checked["samples"]) == len(gpu)
        assert abs(checked["measured_gpu_exposures_s"] - report["exposures_s"]) < 0.12
        report["matched_cpu"] = checked
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("journal", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--additional-journal", type=Path, nargs="+", default=[])
    p.add_argument("--matched", type=Path)
    args = p.parse_args()
    entry = summary(args.work, args.journal, args.matched, args.additional_journal)
    with args.output.open("x") as out:
        print(json.dumps(entry, indent=2), file=out)
    print(
        entry["shot"],
        entry["gpu_frames"],
        entry["device"],
        entry["delivered_blender_s"],
        entry["local_wall_s"],
        entry["verified_yuv_sha256"],
    )


if __name__ == "__main__":
    main()

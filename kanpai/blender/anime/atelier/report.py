"""Check the edit against the retiming and contact logs from this render."""

from pathlib import Path
import sys, json, subprocess

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "ensemble"))
from beats import BOUNDS, timing, TAKES


def read(p):
    return json.loads(p.read_text())


def report(work):
    records = {}
    for cut in TAKES:
        rig = read(D / f"{cut}-audit.json")
        a, b = BOUNDS[cut]
        frames = read(work / f"{cut}-contacts.json")
        coat = read(work / f"{cut}-intersections.json")
        assert len(frames) == b - a
        assert len(coat) == rig["source_frames"] == TAKES[cut][-1]
        assert not rig["lead_jaw_contacts"] and max(rig["max_gap_mm"].values()) < 0.05
        start, n = timing(cut)
        residual = {}
        for i, f in enumerate(frames):
            detail = start <= i < start + n
            assert f["camera"] == ("Detail" if detail else "Master")
            assert f["spp"] == (3 if detail else 2)
            assert set(f["contacts"]) == {"Strands " + k for k in rig["actors"]}
            for who, v in f["contacts"].items():
                assert len(v[1]) == 5
                if len(v) > 2:
                    residual.setdefault(i + 1, {})[who] = v[2]
        records[cut] = dict(
            frames=len(frames),
            closeups=n,
            rig_poses=rig["source_frames"],
            hair_probes=residual,
            lining_intersections={k: v for k, v in coat.items() if v},
        )
        if cut == "30b":
            records[cut]["scarf_jacket"] = read(work / "scarf.json")
    baseline = read(D.parent / "native/probes.json")
    for cut, poses in baseline.items():
        records[cut]["lead_same_frames"] = {
            f: {
                "native": original["native"],
                "atelier": records[cut]["hair_probes"][int(f)]["Strands Lead"],
            }
            for f, original in poses.items()
        }
    for path, total in [("four", 523), ("bones", 523), ("compare", 523), ("mv", 4940)]:
        width, height = (1600, 504) if path == "compare" else (1280, 720)
        p = D / (path + ".mp4")
        v = subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(p)]
        )
        streams = json.loads(v)["streams"]
        assert {s["codec_type"] for s in streams} == {"video", "audio"}
        s = next(q for q in streams if q["codec_type"] == "video")
        assert (s["width"], s["height"], s["avg_frame_rate"], int(s["nb_read_frames"])) == (
            width,
            height,
            "25/1",
            total,
        )
        print(p.name, s["duration"], total)
    (D / "checks.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    report(Path(sys.argv[1]))

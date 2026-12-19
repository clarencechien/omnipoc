"""Cross-check the actual native frames and the evaluated rig against the edit."""

from pathlib import Path
from PIL import Image
import json, sys

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "ensemble"))
from beats import BOUNDS, timing, TAKES


def read(file):
    return json.loads(file.read_text())


def collect(work):
    records = {}
    for cut, (a, b) in BOUNDS.items():
        dg = read(work / "grade" / (cut + "-joints.json"))
        jaw = read(work / "grade" / (cut + "-jaw.json"))
        assert not jaw, (cut, jaw)
        dg["face"]["evaluated_jaw_hits"] = jaw
        if cut == "30b":
            scarf = read(work / "grade" / "scarf.json")
            assert not scarf, (cut, scarf)
            dg["scarf_jacket_face_pairs"] = scarf
        table = read(work / "grade" / (cut + "-intersections.json"))
        assert len(table) == dg["face"]["frames"] == TAKES[cut][2]
        assert dg["shoulder_seams_mm"] < 0.01 and not dg["face"]["jaw_hits"]
        assert all(
            max(side["length_range_mm"]) < 0.02 and side["join_mm"] < 0.01
            for side in dg["sides"].values()
        )
        checks = {f: t for f, t in table.items() if t}
        print(cut, len(table), "poses", len(checks), "with shell contact")
        assert not checks, (cut, checks)
        # Old hidden guides are still in the project for editing. Do not use
        # their stats to describe the final curves.
        dg["face"].pop("hair_contacts", None)
        dg["face"].pop("hair_guides", None)
        s, n = timing(cut)
        probes = {}
        counts = {}
        for i in range(b - a):
            path = work / "frames" / cut / f"{i+1:04}.png"
            with Image.open(path) as im:
                assert im.size == (1280, 720)
                im.verify()
            data = read(path.with_suffix(".json"))
            camera = "Detail" if s <= i < s + n else "Master"
            assert data["camera"] == camera, (cut, i, data["camera"])
            assert data["spp"] == (3 if camera == "Detail" else 2)
            assert len(data["contacts"]) == dg["face"]["cast"]
            for actor, x in data["contacts"].items():
                c = counts.setdefault(actor, dict(strands=x[0], corrections=0))
                assert x[0] == c["strands"] and len(x[1]) == 5
                c["corrections"] += sum(x[1])
                if len(x) > 2:
                    probes.setdefault(i + 1, {})[actor] = x[2]
        assert all(len(x) == len(counts) for x in probes.values())
        records[cut] = dict(
            frames=b - a,
            detail=n,
            rig=dg,
            lining_face_pairs=checks,
            fibres=counts,
            after_contacts=probes,
        )
    return records


def probes(work):
    original = read(D.parent / "cycles" / "residual.json")
    result = {}
    for cut, poses in original.items():
        result[cut] = {}
        for frame, values in poses.items():
            info = read(work / "frames" / cut / f"{int(frame):04}.json")
            result[cut][frame] = dict(
                previous=values["after"], native=info["contacts"]["Strands Lead"][2]
            )
    return result


if __name__ == "__main__":
    data = (probes if "--probes" in sys.argv else collect)(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(data, indent=2) + "\n")

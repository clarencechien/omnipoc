"""Deliver contact sheets, the new take, frame-locked previous take and solver audit."""

from pathlib import Path
import sys, json
from PIL import Image

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from pattern import cut
from turn import edit as gallery


def photos(work):
    gallery.D = D
    gallery.portraits(work)
    # Reference is the front design sheet. Both rendered columns show
    # take 28d pose 2 under the same camera, focal scale and lights.
    tags = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"]
    guide = [
        (241, 134, 267),
        (252, 126, 252),
        (282, 146, 292),
        (309, 127, 254),
        (299, 112, 224),
        (295, 133, 266),
    ]
    panel = Image.new("RGB", (1200, 2400))
    old = Image.open(D.parent / "turn/rotation.jpg")
    new = Image.open(D / "rotation.jpg")
    for row, (who, (cx, cy, w)) in enumerate(zip(tags, guide)):
        with Image.open(D.parent / "turn/refs" / (who + ".png")) as ref:
            tile = ref.crop((cx - w // 2, cy - w // 2, cx - w // 2 + w, cy - w // 2 + w))
            panel.paste(tile.resize((400, 400), Image.Resampling.LANCZOS), (0, row * 400))
        for j, im in enumerate([old, new], 1):
            panel.paste(
                im.crop((0, 480 * row, 480, 480 * row + 480)).resize(
                    (400, 400), Image.Resampling.LANCZOS
                ),
                (j * 400, row * 400),
            )
    panel.save(D / "faces.jpg", quality=92, subsampling=0)


def film(work):
    base = D.parent / "turn"
    cut.edit(work, D, base / "four.mp4", "重修網格與髮流", compare_crf=23)
    cut.report(work, D, base)
    records = cut.read(D / "checks.json")
    for key, row in records.items():
        seams = cut.read(work / (key + "-seams.json"))
        assert seams["frames"] == row["rig"]["source_frames"]
        assert set(seams["actors"]) == set(row["fit"])
        for test in seams["actors"].values():
            assert not (test["flipped_edges"] or test["extra_edges"] or test["bad_boundary_frames"])
        row["seams"] = seams["actors"]
        assert len(row["hair_probes"]) == row["frames"]
        frames = cut.read(work / (key + "-contacts.json"))
        for frame in frames:
            for who, rec in row["fit"].items():
                assert frame["contacts"]["Strands " + who][0] == rec["settle"]["fibres"]
        probes = [p for people in row["hair_probes"].values() for p in people.values()]
        row["overlap_counts"] = [sum(int(q[i]) for q in probes) for i in (0, 1)]
        print(key, len(probes), row["overlap_counts"])
    (D / "checks.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if "--film" not in sys.argv:
        photos(work)
    if "--photos" not in sys.argv:
        film(work)

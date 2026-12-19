"""Cut the four retimed takes and lay out the separately photographed models."""

from pathlib import Path
import sys, json
from PIL import Image

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from pattern import cut


def portraits(work):
    tags = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"]
    panel = Image.new("RGB", (3 * 480, 6 * 480))
    for row, who in enumerate(tags):
        for col in range(3):
            with Image.open(work / "studies/28d" / f"{who}-{col}.jpg") as image:
                assert image.size == (1280, 720)
                panel.paste(
                    image.crop((280, 0, 1000, 720)).resize((480, 480), Image.Resampling.LANCZOS),
                    (480 * col, 480 * row),
                )
    panel.save(D / "rotation.jpg", quality=95, subsampling=0)


def bodies(work):
    tags = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"]
    panel = Image.new("RGB", (3 * 466, 6 * 720))
    for row, who in enumerate(tags):
        for col in range(3):
            with Image.open(work / "bodies/28d" / f"{who}-{col}.jpg") as im:
                assert im.size == (1280, 720)
                panel.paste(im.crop((407, 0, 873, 720)), (466 * col, 720 * row))
    panel.save(D / "full.jpg", quality=95, subsampling=0)


def film(work):
    base = D.parent / "pattern"
    cut.edit(work, D, base / "four.mp4", "三視圖建模")
    cut.report(work, D, base)
    records = cut.read(D / "checks.json")
    for name, row in records.items():
        seams = cut.read(work / (name + "-seams.json"))
        assert seams["frames"] == row["rig"]["source_frames"]
        assert set(seams["actors"]) == set(row["rig"]["actors"])
        for test in seams["actors"].values():
            assert not (test["flipped_edges"] or test["extra_edges"] or test["bad_boundary_frames"])
        row["seams"] = seams["actors"]
    (D / "checks.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if "--film" not in sys.argv:
        portraits(work)
        if "--photos" not in sys.argv:
            bodies(work)
    if "--photos" not in sys.argv:
        film(work)

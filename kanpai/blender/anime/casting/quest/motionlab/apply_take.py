"""Private shot overrides. Stock shoot.py and the master edit stay unchanged."""

from pathlib import Path
import hashlib
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from motion_guide import CAST


def archive(t, work):
    return work / "bakes" / f"{t.shot}-{t.who}.npz"


def source_digest(t):
    """Refuse a stale bake after the original poses or marks have changed."""
    digest = hashlib.sha256()
    for x in [t.world, t.at("Pelvis"), *(t.R[k] for k in t.parents)]:
        digest.update(np.rint(x * 1.0e6).astype("<i8").tobytes())
    return digest.hexdigest()


def save(t, work, before):
    target = archive(t, work)
    target.parent.mkdir(parents=True, exist_ok=True)
    arrays = dict(
        root=t.at("Pelvis"),
        bones=list(t.parents),
        angles=np.stack([t.R[k] for k in t.parents]),
        before=before,
        log=json.dumps(t.solve_log),
    )
    if t.shot == "23":
        arrays["case"] = t.case
    np.savez_compressed(target, **arrays)


def load(t, work):
    target = archive(t, work)
    with np.load(target, allow_pickle=False) as z:
        if z["before"].item() != source_digest(t) or z["bones"].tolist() != list(t.parents):
            raise ValueError(f"Stale performance, regenerate {target}")
        root = z["root"]
        for name, angle in zip(t.parents, z["angles"], strict=True):
            t.place(name, angle, root if name == "Pelvis" else None)
        t.solve_log = json.loads(str(z["log"]))
        if t.shot == "23":
            t.case = z["case"]
    t.audit()
    return t


def install():
    import commute
    import gait

    river, exit_group = commute.riverwalk, gait.homeward
    commute.riverwalk = lambda work: load(river(work), work)
    gait.homeward = lambda work, who: load(exit_group(work, who), work)


def compose_riverwalk():
    """The new stop lifts the head by 40 mm. Keep the full hairline in frame."""
    from line import Yesterday
    from stage import ease

    original = Yesterday.goto

    def compose(self, index, phase):
        original(self, index, phase)
        if self.shot == "23":
            # Blender's horizontal sensor fit expresses lens shift as a
            # fraction of the picture width. Ease in 49 px over the push.
            self.cam.data.shift_y = (49.0 / 1280) * ease(index, 64, 91)

    Yesterday.goto = compose


def treatment(work, *, materials=True):
    """Install the performance and garment changes for one Blender process."""
    import applause
    import tailoring
    import textiles

    install()
    applause.install()
    tailoring.install()
    if materials:
        compose_riverwalk()
        textiles.install(work / "textiles")


if __name__ == "__main__":
    import shoot

    start = sys.argv.index("--") + 1
    if "--treatment" in sys.argv[start:]:
        sys.argv.pop(sys.argv.index("--treatment", start))
        if sys.argv[start + 1] not in ("23", "27", "30a"):
            raise ValueError("Use a tested shot: 23, 27 or 30a")
        treatment(Path(sys.argv[start]))
    else:
        install()
    shoot.main()

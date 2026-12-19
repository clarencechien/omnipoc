"""Use the Pattern acting, cloth and film driver with the turnaround fitting pass."""

from pathlib import Path
import sys

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
from pattern import run
import numpy as np

sys.path.insert(0, str(D))
import groom, tailor, woven
from measure import MARKS
from likeness import reshape
from stagecraft import name
from groom720 import smooth

face_fit = run.faces.fit
sew = run.sewing.fit


def fit(s, h, who):
    ref = face_fit(s, h, who)
    fr, sd, bk, eye, chin, width, eyes, nose, lip, part, nape = MARKS[who]
    hero = who == "Lead"
    # Fit the ratio seen in the front elevation and the projection in profile.
    high = (chin - eye) / width
    h.scale.z *= np.clip(high / 0.691, 0.942, 1.04)
    h.scale.y *= np.clip(sd[1] * 2 / (fr[1] + bk[1]), 0.963, 1.043)
    h.scale.x *= 1.015 if hero else 0.988
    taper = {
        "Lead": 0.047,
        "Junior": 0.058,
        "Senior": 0.046,
        "Pony": 0.073,
        "Bob": 0.062,
        "Host": 0.023,
    }[who]

    def shape(p):
        u = 1 if hero else 1000
        p *= u
        x, y, z = p.T
        if hero:
            focus = (
                smooth((53 - abs(abs(x) - 67)) / 18)
                * smooth((49 - abs(z)) / 17)
                * smooth((-y - 80) / 49)
            )
            dz = focus * (z * 0.101 - 0.5)
            y += dz * z / 43
            z += dz
        lower = smooth((-z - 67) / 108)
        x *= 1 - taper * lower * smooth((abs(x) - 51) / 62)
        z += smooth((-z - 135) / 83) * np.clip(213 - 308 * high, -6, 9)
        # Soften the nasolabial depression and carry the cheek forward.
        y -= (
            5.2
            * np.exp(-(((abs(x) - 63) / 41) ** 2) - ((z + 94) / 34) ** 2)
            * smooth((-y - 66) / 57)
        )
        p /= u

    for o in h.children_recursive:
        if name(o) in ("New sculpt", "Face", "Mouth", "Throat", "Teeth", "Lash", "Nostril"):
            reshape(o, shape)
    ref.update(front_chin=high, profile_ratio=sd[1] * 2 / (fr[1] + bk[1]))
    ref["hair"] = groom.hair(s, h, who)
    ref["flipped"] = tailor.orient(s, who)
    return ref


def costume(s, who):
    sew(s, who, draft=tailor.draft)
    tailor.finish(s, who)
    woven.dress(s, who)
    tailor.trousers(s, who)
    print("SEAM", s.name, who, tailor.validate(s, who), flush=True)


if __name__ == "__main__":
    run.faces.fit = fit
    run.sweeps.style = lambda *args: None
    run.sewing.fit = costume
    if "--studio" in sys.argv:
        import rotations

        sys.modules["headshots"] = rotations
    run.main()

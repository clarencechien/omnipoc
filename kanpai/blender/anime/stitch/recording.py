"""Convert the Ultraleap sample AnimationClip into bilateral local joint rotations."""

from pathlib import Path
import re, hashlib
import numpy as np

D = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/ultraleap/UnityPlugin/08ea531c78d70364ae13d3a02467bbcb6404d582/Packages/Tracking%20Preview/Examples~/Main%20Examples/Hand%20Recorder/Animation/Example%20Hand%20Recording.asset"
DIGITS = ("index", "middle", "ring", "pinky", "thumb")


def extract(raw):
    assert (
        hashlib.sha256(raw).hexdigest()
        == "2fcb63aa9d550793d126785b2d5d08c59494715c81e55b93dd9030c756548215"
    )
    data = raw.decode().split("m_RotationCurves:")[1].split("m_CompressedRotationCurves:")[0]
    tracks = {}
    for curve in data.split("  - curve:")[1:]:
        path = curve.split("    path: ")[1].strip()
        if "/Wrist/" not in path:
            continue
        key = ("L" if "Hand_Left" in path else "R") + path.split("/")[-1]
        rows = re.findall(
            r"time: (\S+)\s+value: \{x: ([^,]+), y: ([^,]+), z: ([^,]+), w: ([^}]+)\}", curve
        )
        vals = np.array(rows, float)
        t = vals[:, 0]
        q = vals[:, 1:]
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0:
                q[i] *= -1
        qs = np.stack([np.interp(np.arange(43) / 15, t, v) for v in q.T], 1)
        tracks[key] = qs / np.linalg.norm(qs, axis=1)[:, None]
    return np.stack(
        [
            np.stack(
                [
                    np.stack(
                        [
                            tracks[s + d + "_" + j]
                            for j in (("meta", "a", "b") if d == "thumb" else ("a", "b", "c"))
                        ],
                        axis=1,
                    )
                    for d in DIGITS
                ],
                axis=1,
            )
            for s in ["R", "L"]
        ]
    )


if __name__ == "__main__":
    import sys, urllib.request

    raw = (
        Path(sys.argv[1]).read_bytes()
        if len(sys.argv) > 1
        else urllib.request.urlopen(URL, timeout=60).read()
    )
    qs = extract(raw)
    assert qs.shape == (2, 43, 5, 3, 4)
    np.save(D / "fingers.npy", qs.astype("f"))

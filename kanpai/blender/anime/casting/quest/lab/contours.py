"""Fit the shirt / jacket region to front and profile masks with charbaby.

The rear drawing is withheld from the first fit. These are silhouette diagnostics,
not a measure of facial resemblance, cloth motion or joint contact.
"""

import argparse
import json
from pathlib import Path
import sys

import cv2
import numpy as np

from sources import verify
from field import gate, delta

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sizing import CHART
from measure import segmentation, ART

cv2.setNumThreads(1)
AXES = [
    [[1, 0, 0], [0, 0, -1], [0, 1, 0]],
    [[0, -1, 0], [0, 0, -1], [1, 0, 0]],
    [[-1, 0, 0], [0, 0, -1], [0, -1, 0]],
]


def mesh(file, bounds):
    # Reduce dense stitches and narrow hems for the optimization only.
    with np.load(file, allow_pickle=False) as data:
        v, f = data["x"].astype(float), data["f"]
    z = v[f, 2]
    f = f[(z.max(1) > bounds[0] - 0.03) & (z.min(1) < bounds[1] + 0.03)]
    ids, inverse = np.unique(f.ravel(), return_inverse=True)
    v, f = v[ids], inverse.reshape(-1, 3)
    _, inverse = np.unique(np.round(v / 0.0045).astype(int), axis=0, return_inverse=True)
    count = np.bincount(inverse)
    p = np.stack([np.bincount(inverse, weights=x) / count for x in v.T], axis=1)
    f = inverse[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 0] != f[:, 2]) & (f[:, 1] != f[:, 2])]
    a, b, c = p[f].transpose(1, 0, 2)
    normals = np.zeros_like(p)
    cross = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(normals, f[:, k], cross)
    normals /= np.maximum(1e-10, np.linalg.norm(normals, axis=1, keepdims=True))
    return p, f, normals


def cameras(who, c, f, rows):
    def draw(v, k, r, t, h, w):
        image = np.zeros((h, w), np.uint8)
        q = (v @ r.T + t) @ k.T
        points = np.rint(q[:, :2] / q[:, 2:]).astype(np.int32)
        for tri in points[f]:
            cv2.fillConvexPoly(image, tri, 1)
        return image > 0

    out = []
    for mask, x0, axes in zip(segmentation(who), ART[who][:3], AXES, strict=True):
        top, bot = rows
        pad = min(x0, mask.shape[1] - x0, int(0.46 / c.unit))
        ref = mask[top:bot, x0 - pad : x0 + pad]
        focal = 100.0 / c.unit
        k = np.array([[focal, 0, pad], [0, focal, c.floor - top], [0, 0, 1.0]])
        out.append(
            dict(K=k, R=np.array(axes, float), t=np.array([0.0, 0.0, 100.0]), ref=ref, render=draw)
        )
    return out


def mask(view, x):
    return view["render"](x, view["K"], view["R"], view["t"], *view["ref"].shape)


def score(ref, img):
    return round(float(np.sum(ref & img) / np.sum(ref | img)), 6)


def fit(engine, root, name, *, front_solution=None):
    include_back = front_solution is not None
    file = root / name
    c = CHART[name]
    top = int(c.nape[2])
    bot = int(min(c.hip[2] + 36, c.wrist[2] + 4))
    bounds = (c.floor - np.array([bot, top])) * c.unit
    anchors = np.array(
        [
            (p * np.array([s, 1, 1]) - c.ground) * [1, -1, -1] * c.unit
            for p in (c.shoulder, c.elbow, c.wrist, c.hip)
            for s in (1, -1)
        ]
    )
    v, f, n = mesh(file / "body.npz", bounds)
    views = cameras(name, c, f, (top, bot))
    g = gate(v, bounds, anchors)
    centres = engine.make_centres(v, spacing=(0.167, 0.115), near=0.084)
    limit = 0.009
    w, _ = engine.fit_body(
        v,
        f,
        n,
        views if include_back else views[:2],
        centres,
        None,
        gate_vals=g,
        iters=6,
        max_pts=880,
        lam=0.33,
        max_match_px=17.0,
        max_disp=limit,
        side_max=0.92,
        log=lambda _: None,
    )
    result = dict(
        centres=np.vstack([a for a, b in centres]),
        sigma=np.concatenate([np.full(len(a), b) for a, b in centres]),
        bounds=bounds,
        anchors=anchors,
        weight=w,
        limit=limit,
    )
    # If the held-out back loses area, try all three masks. Blend solutions
    # in displacement space so that the fit can keep the frontal outline.
    reference = [mask(view, v) for view in views]
    names = ("front", "profile", "back")
    candidates = [1.0, 0.5, 0.25, 0.75] if include_back else [1.0]
    for share in candidates:
        result["weight"] = w if not include_back else share * w + (1.0 - share) * front_solution
        d = delta(v, result)
        if not np.isfinite(d).all() or np.max(abs(delta(anchors, result))) > 1.0e-9:
            raise ValueError("Invalid or unconstrained deformation")
        rows = {}
        plates = []
        for label, view, before in zip(names, views, reference, strict=True):
            ref = view["ref"]
            after = mask(view, v + d)
            rows[label] = [score(ref, before), score(ref, after)]
            plates.append(
                np.concatenate([np.stack((ref, x, x), axis=2) for x in (before, after)], axis=1)
            )
        if all(b >= a for a, b in rows.values()):
            break
    # BGR. White = overlap, yellow = sample only, blue = drawing only.
    target = max(p.shape[1] for p in plates)
    vis = np.vstack([np.pad(p, ((0, 0), (0, target - p.shape[1]), (0, 0))) for p in plates])
    report = dict(
        actor=name,
        vertices=len(v),
        upper_body_iou=rows,
        views_used=3 if include_back else 2,
        passes_all=all(b >= a for a, b in rows.values()),
        max_shift_mm=round(float(np.linalg.norm(d, axis=1).max() * 1000), 3),
        max_anchor_shift_mm=round(float(np.max(abs(delta(anchors, result))) * 1000), 6),
    )
    if include_back:
        report["three_view_share"] = share
    if not include_back and not report["passes_all"]:
        print("Retrying with the rear drawing", name, flush=True)
        fallback = fit(engine, root, name, front_solution=w)
        fallback["two_view_trial"] = rows
        report = fallback
    else:
        np.savez(file / "field.npz", **result)
        cv2.imwrite(str(file / "overlap.png"), vis.astype(np.uint8) * 255)
    (file / "fit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("actors", nargs="*")
    opt = p.parse_args()
    sys.path.insert(0, str(verify(opt.cache, only=["charbaby"])["charbaby"] / "src"))
    from charbaby.fit3d import body_fit

    for name in opt.actors or CHART:
        fit(body_fit, opt.work, name)

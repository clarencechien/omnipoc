"""Original drawing-space silhouette references and review measurements."""

from pathlib import Path
import numpy as np
from scipy import ndimage
from PIL import Image

A = Path(__file__).resolve().parents[1]
ART = {
    "Bob": (312, 739, 1228, 135, 207),
    "Pony": (300, 750, 1233, 119, 188),
    "Lead": (245, 625, 1066, 143, 227),
    "Junior": (255, 638, 1060, 134, 210),
    "Senior": (285, 730, 1259, 143, 253),
    "Host": (299, 739, 1238, 128, 221),
}


def segmentation(who):
    im = np.asarray(Image.open(A / "turn" / "refs" / (who + ".png")).convert("RGB")).astype(float)
    bg = np.median(im[:, 2:29, :], axis=(0, 1))
    diff = np.linalg.norm(im - bg, axis=-1)
    mask = diff > 34
    centers = ART[who][:3]
    edges = [0] + [(a + b) // 2 for a, b in zip(centers, centers[1:])] + [im.shape[1]]
    views = []
    for center, a, b in zip(centers, edges, edges[1:]):
        body = mask[:, a:b]
        body = ndimage.binary_closing(body, iterations=2)
        ids, count = ndimage.label(body)
        largest = np.bincount(ids.ravel())[1:].argmax() + 1
        body = np.pad(ids == largest, ((0, 0), (a, im.shape[1] - b)))
        views.append(body)
    return views


def spans(row, center):
    x = np.diff(np.r_[False, row, False].astype(int))
    return [
        (a - center, b - center) for a, b in zip(np.where(x > 0)[0], np.where(x < 0)[0]) if b - a >= 4
    ]


def samples(who, stride):
    m = segmentation(who)
    ctr = ART[who][:3]
    print(who, ctr)
    for a, c in zip(m, ctr):
        y, x = np.where(a)
        print(int(y.min()), int(y.max()), int(x.min() - c), int(x.max() - c))
    for v in range(0, len(m[0]), stride):
        ss = [spans(row[v], c) for row, c in zip(m, ctr)]
        print(v, *[" ".join(str(x) + "/" + str(y) for x, y in r) for r in ss], sep=" | ")


if __name__ == "__main__":
    import sys

    for who in sys.argv[1:] or ART:
        samples(who, 10)

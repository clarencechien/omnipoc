"""Develop flat sewing pieces from the neutral toiles with libigl (system Python)."""

from pathlib import Path
import os, json
import numpy as np
from blocks import panels, BANK, D


def sample(out):
    from studio import clear
    from actor import Actor
    from sizing import CHART

    bank = {}
    for who, shot in [(name, None) for name in CHART] + [("Lead", "30b")]:
        clear()
        a = Actor(who, shot=shot).setup(["clothes"])
        for p in panels(a):
            if shot and not p.key.startswith("Snow-"):
                continue
            for k in range(len(p.chunks)):
                q, mask = p.pattern(k)
                key = p.get(k)
                bank[key] = q
                bank[key + "_valid"] = mask
        print("TOILE", who, len(bank) // 2, flush=True)
    np.savez(out, **bank)


def norm(x):
    return np.linalg.norm(x, axis=-1)


def triangles(mask):
    i, j = np.where(mask)
    n = mask.shape[1] + 1
    f = n * i + j
    return np.vstack([f[:, None] + a for a in ([0, 1, n], [n, n + 1, 1])]).astype("i8")


def area(x, tri):
    o, a, b = x[tri].transpose((1, 0, 2))
    if x.shape[1] == 3:
        return norm(np.cross(a - o, b - o))
    return (a - o)[:, 0] * (b - o)[:, 1] - (a - o)[:, 1] * (b - o)[:, 0]


def fit(q, mask):
    import igl

    n, m = q.shape[:2]
    triangles0 = triangles(mask)
    keep, ids = np.unique(triangles0.ravel(), return_inverse=True)
    F = ids.reshape(-1, 3)
    X = q.reshape(-1, 3)[keep].astype("d").copy()
    # A flat woven starting mesh, with the warp grain running along
    # rows. A coat or skirt can widen along its length.
    across = norm(np.diff(q, axis=1))
    down = norm(np.diff(q, axis=0))
    across = np.maximum(across, 0.00015)
    Y = np.r_[0.0, np.cumsum(np.maximum(down.mean(1), 0.0006))]
    U = np.pad(across, ((0, 0), (1, 0))).cumsum(axis=1)
    U -= 0.5 * U[:, -1:]
    uv = np.stack(np.broadcast_arrays(U, Y[:, None]), axis=2)
    flat = uv.reshape(-1, 2)
    init = flat[keep].copy()
    # Keep the winding of the starting grid. The second triangle of
    # each cell is re-ordered to have the same normal.
    F[len(F) // 2 :] = F[len(F) // 2 :, [0, 2, 1]]
    assert np.all(area(init, F) > 1e-12)
    # Pin a single marker, free all other positions. The ARAP rotations
    # are found on each chart, with no springs across any pattern cut.
    pin = np.array([len(X) // 2], dtype="i4")
    data = igl.ARAPData()
    data.max_iter = 32
    igl.arap_precomputation(X, F, 2, pin, data)
    refined = igl.arap_solve(init[pin], data, init)
    if np.isnan(refined).any():
        raise ValueError("degenerate sewing piece")
    mag = area(X, F)
    # Guard against inversions in gathered cloth at the cut edges.
    for alpha in np.linspace(1, 0, 41):
        pt = refined * alpha + init * (1 - alpha)
        if np.all(area(pt, F) > 0.025 * area(init, F)):
            break
    flat[keep] = pt
    stats = {
        "triangles": len(F),
        "area_m2": round(float(area(pt, F).sum() / 2), 6),
        "drape_m2": round(float(mag.sum() / 2), 6),
        "blend": round(float(alpha), 3),
    }
    return flat.reshape(n, m, 2), stats, F, keep


def drawing(pieces, path):
    import html

    n = len(pieces)
    rows = int(np.ceil(n / 5))
    w, h = 1470, 154 + rows * 377
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<style>text{font-family:system-ui,sans-serif;fill:#352933;font-size:14px}</style>",
        '<rect width="100%" height="100%" fill="#f6efe7"/>',
        '<text x="31" y="51" style="font-size:31px;font-weight:bold">Kanpai Quest    /    Sewing patterns</text>',
        '<text x="31" y="91">Simulation cuts at common scale   ·   100 mm</text><path stroke="#754441" d="M 360 87 h 32"/>',
    ]
    for i, (key, pts, F) in enumerate(pieces):
        x = (i % 5) * 288 + 154
        y = 124 + (i // 5) * 377
        svg.append(f'<text x="{x}" y="{y+19}" text-anchor="middle">{html.escape(key)}</text>')
        B = pts * 320
        B += np.array([x, y + 189]) - 0.5 * (B.min(0) + B.max(0))
        edges = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        edge, k = np.unique(edges, return_counts=True, axis=0)

        def lines(listing):
            return " ".join(f"M{u:.1f},{v:.1f}L{j:.1f},{k:.1f}" for (u, v), (j, k) in B[listing])

        import igl

        loops = igl.boundary_loop_all(F.astype("i8"))
        shape = " ".join("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in B[loop]) + "Z" for loop in loops)
        tint = {
            "Pony": "#f3ca70",
            "Bob": "#ecad9f",
            "Lead": "#9398b4",
            "Junior": "#e7c497",
            "Senior": "#bf8391",
            "Host": "#7d94a9",
            "Snow": "#91bcd1",
        }[key.split("-")[0]]
        svg.append(f'<path fill-rule="evenodd" fill="{tint}" stroke="#403444" d="{shape}"/>')
        # Show grain lines through the actual material points.
        warp = edge[
            (k > 1)
            & (
                np.abs(B[edge[:, 0], 1] - B[edge[:, 1], 1])
                > np.abs(B[edge[:, 0], 0] - B[edge[:, 1], 0]) * 2
            )
        ]
        svg.append(
            f'<path fill="none" stroke="#392833" opacity=".29" stroke-width=".56" d="{lines(warp[::2])}"/>'
        )
    svg.append("</svg>")
    stage = path.with_suffix(".svg.part")
    stage.write_text("\n".join(svg) + "\n")
    stage.replace(path)


def run(src, out):
    bank = {}
    metrics = {}
    pieces = []
    with np.load(src) as f:
        for key in f.files:
            if key.endswith("_valid"):
                continue
            xy, m, tri, keep = fit(f[key], f[key + "_valid"])
            bank[key] = xy.astype("f")
            metrics[key] = m
            pieces.append((key, xy.reshape(-1, 2)[keep], tri))
    drawing(pieces, out.with_suffix(".svg"))
    out.with_suffix(".json").write_text(json.dumps(metrics, indent=2) + "\n")
    tmp = out.with_suffix(".stage.npz")
    np.savez_compressed(tmp, **bank)
    tmp.replace(out)
    print(len(bank), "pieces", sum(r["area_m2"] for r in metrics.values()), "m²", flush=True)


if __name__ == "__main__":
    import subprocess, tempfile

    with tempfile.TemporaryDirectory() as folder:
        samples = Path(folder) / "toiles.npz"
        job = (
            "import sys;sys.path.insert(0,"
            + repr(str(D))
            + ");import draft;draft.sample("
            + repr(str(samples))
            + ")"
        )
        subprocess.run(
            [
                os.environ.get("BLENDER", "blender"),
                "--factory-startup",
                "-b",
                "-t",
                "4",
                "--python-exit-code",
                "1",
                "--python-expr",
                job,
            ],
            check=True,
        )
        run(samples, BANK)

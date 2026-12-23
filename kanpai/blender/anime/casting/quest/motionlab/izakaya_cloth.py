"""Two independent fabric layers on the 28d acting take, including sleeve easing."""

from pathlib import Path
import numpy as np

from drape import costume
from joints import smooth, length, unit, lowpass
from tailoring import cap_delta, relax_lining
from sleeve_fit import ease_knit


def fit_sleeve(t, panel, raw):
    # Fit the 2D draft to the new elbow before advancing particles. Do not
    # play the earlier sleeve-cache on top of the integrated displacement.
    tag = panel.name[-2:]
    sh, el, wr = (t.at(k + tag) for k in ("Arm", "Forearm", "Wrist"))
    row = panel.rows / (len(panel.q) - 1)
    col = panel.cols / panel.q.shape[1]
    cap = smooth((0.414 - row) / 0.17)
    a = panel.associated
    center = np.interp(a.block.elbow[2], a.art(panel.grid)[..., 2].mean(1), row)
    hinge = smooth((0.218 - np.abs(row - center)) / 0.115) * smooth(
        ((0.77 if a.host else 0.94) - row) / 0.13
    )
    resistance = 11.8 * cap + (2.6 if a.suit else 0.43) * hinge
    resistance[[0, -1]] = 0
    ident = np.eye(len(row))
    grad = np.diff(ident, axis=0) / (np.diff(row) * 25)[:, None]
    curve = np.diff(grad, axis=0)
    fair = np.linalg.inv(ident + resistance[:, None] * (curve.T @ curve))
    eased = (fair @ raw.reshape(t.F, len(row), -1)).reshape(raw.shape)
    if a.suit:
        eased += 0.84 * cap_delta(eased, sh, el, row, col)
    flex = smooth((1 - (unit(el - sh) * unit(wr - el)).sum(-1)) / 0.85)
    delta = eased - raw
    limit = length(el - sh)[:, None] * (0.204 * cap + 0.065 * hinge * flex[:, None])
    delta *= np.minimum(1.0, limit[..., None] / np.maximum(length(delta), 1.0e-10))[..., None]
    delta[:, (0, -1)] = 0
    delta[:, :, -1] = delta[:, :, 0]
    return raw + delta


def finish(a, panels, outer, inner):
    # Both layers share a filtered centre of mass; leave their relative
    # tangential slip and normal separation untouched after contact.
    relax_lining(a, panels, outer, inner)
    common = 0.5 * (outer + inner)
    fluctuation = lowpass(common, 2) - common
    shift = (
        fluctuation * np.minimum(1.0, 0.00138 / np.maximum(1.0e-9, length(fluctuation)))[..., None]
    )
    outer += shift
    inner += shift
    from izakaya_layers import prepare

    prepare(a, panels, outer)


def wardrobe(s, a, folder, sub=4, iterations=6):
    if hasattr(a, "sleeve_cache") or hasattr(a, "fabric"):
        raise ValueError("Duplicate garment cache")
    Path(folder).mkdir(parents=True, exist_ok=True)
    t = a.take
    t.fit_sleeve = fit_sleeve
    t.finish_hem = finish
    source = costume(s, a, folder, sub=sub, iters=iterations)
    if a.senior:
        from izakaya_watch import fit_watch

        fit_watch(a)
    if a.who == "Pony":
        from blocks import panels

        for panel in panels(a):
            if panel.name.startswith("Bunched sleeve."):
                ease_knit(panel)
    from izakaya_layers import line

    line(a)
    return source


def boundaries(a, tag):
    prefixes = (
        "Set sleeve",
        "Indigo sleeve",
        "Bunched sleeve",
        "Lantern",
        "Nail ",
        "Barrel cuff",
        "Smocked cuff",
        "Sleeve hem",
        "Shirt sleeve lining",
        "Inside turn-up",
        "Cuff return",
        "Watch ",
    )
    for name, ob in a.surfaces.items():
        if name.startswith(prefixes) and name.endswith(tag):
            yield name, ob
    for ob in a.rig.children:
        if ob.name.startswith(("Kitchen cuff" + tag, "Inside turn-up" + tag)):
            yield ob.name, ob
        if ob.name.startswith(tuple("Lining | " + p + tag for p in prefixes[:4])):
            yield ob.name, ob

"""A fitted watch for Senior's left wrist, in the rotating forearm frame."""

import numpy as np

from joints import unit, vec
from needle import closed, ring
from shapes import material, ball


def fit_watch(a):
    t = a.take
    # Retire the generic bangle and button, only on this take.
    for ob in a.rig.children:
        if ob.name.startswith(("Watch band.L", "Watch rim")) or ob.name == "Watch":
            ob.hide_render = True
            ob.hide_set(True)
    wrist = t.rest["Wrist.L"][0]
    along = unit(t.bone("Twist.L"))
    dorsal = unit([1, 0, 0] - along * along[0])
    side = unit(np.cross(dorsal, along))
    # Let some of the wrist show before the cuff on this side only.
    for ob in [
        a.surfaces["Barrel cuff.L"],
        a.surfaces["Shirt sleeve lining.L"],
        a.cuff_edges[".L"],
    ]:
        co = np.empty((len(ob.data.vertices), 3), "f")
        ob.data.vertices.foreach_get("co", co.ravel())
        co -= 0.0054 * along
        ob.data.vertices.foreach_set("co", co.ravel())
        ob.data.update()
    basis = np.stack([dorsal, side, along])

    def wrap(q):
        return a.art(wrist + (q @ basis) * 0.001)

    link = "Twist.L"
    strap = material("Chestnut leather", "663b28", 0.5, 0.327, coat=0.051)
    gold = material("Brushed gold", "e4af62", 0.302, 0.42, metal=0.789)
    enamel = material("Midnight dial", "15202b", 0.281, 0.37, coat=0.37)
    light = material("Gilt indices", "f5c888", 0.247, 0.46, metal=0.536)
    mount = material("Watch back", "754c2e", 0.43, 0.259, metal=0.621)
    parts = {}

    def add(label, obj):
        name = label + ".L"
        parts[name] = a.surfaces[name] = obj

    # The inner radii include a small allowance for moving skin over
    # the styloid processes. Roll the two strap edges back under.
    theta = np.arange(80)[None, :] * (2 * np.pi / 80)
    u, v = np.cos(theta), np.sin(theta)
    edge = np.array(
        [
            [-8.4, 1.2],
            [-8.0, 0.23],
            [-7.0, 0],
            [7.0, 0],
            [8.0, 0.23],
            [8.4, 1.2],
            [8.25, 2.4],
            [7.0, 2.86],
            [-7.0, 2.86],
            [-8.25, 2.4],
        ]
    )
    z, r = edge.T[:, :, None]
    seat = -6.8
    band = vec((39.7 + r) * u, (43.7 + r) * v, z + seat)
    add("Watch band", ring(a, "Fitted leather", wrap(band), strap, link))
    # Concentric case, bezel and dial all follow the *same* rigid roll.
    # The watch is read on the dorsal side, below the shirt placket.
    n = unit(np.array([0.931, -0.365, 0.0]))
    x = unit(np.cross(n, [0, 0, 1]))
    origin = np.array([39.7, 43.7, 0]) * n + [0, 0, seat]

    def case(q):
        return wrap(origin + q @ np.stack([x, n, [0, 0, 1]]))

    def round_part(label, profile, mat, loop=False):
        w, h = np.array(profile).T[:, :, None]
        pt = case(vec(u * w, h, v * w))
        add(label, (ring if loop else closed)(a, label, pt, mat, link))

    round_part(
        "Watch back", [(14.4, 1.8), (15.8, 2.1), (16.6, 2.75), (16.45, 3.4), (15.86, 3.94)], mount
    )
    round_part(
        "Watch case",
        [
            (16.4, 3.75),
            (17.32, 4.25),
            (17.28, 6.4),
            (16.92, 7.33),
            (15.71, 7.76),
            (14.65, 7.72),
            (14.24, 7.14),
            (14.36, 5.37),
            (14.76, 3.75),
        ],
        gold,
        True,
    )
    round_part("Watch dial", [(14.78, 4.93), (14.77, 6.52), (14.51, 6.91), (14.26, 7.06)], enamel)
    for j in range(12):
        phi = j * np.pi / 6
        q = ball(
            [12.61 * np.sin(phi), 7.16, 12.61 * np.cos(phi)],
            [0.829 if j % 3 == 0 else 0.48, 0.32, 0.83],
            6,
            8,
        )
        add(f"Watch hour {j:02}", closed(a, "Index", case(q), light, link, 0))
    for j, (phi, size) in enumerate([(-1.07, 7.6), (0.87, 10.81)]):
        udir = np.array([np.sin(phi), 0.0, np.cos(phi)])
        axis = np.stack([np.cross(udir, [0, 1, 0]), [0, 1, 0], udir])
        q = (
            ball([0, 0, 0], [0.916, 0.274, size * 0.61], 7, 10) @ axis
            + udir * size * 0.43
            + [0, 7.53 + 0.22 * j, 0]
        )
        add(f"Watch hand {j}", closed(a, "Gilt hand", case(q), light, link, 0))
    add(
        "Watch pivot",
        closed(a, "Pivot", case(ball([0, 7.94, 0], [1.38, 0.53, 1.38], 7, 12)), gold, link),
    )
    a.timepiece = parts
    return parts

"""Lift the fibre layer off the heavy inner locks, in the groom's own space.

The spine offset is shared with every hair attached to a section. Preserve
its scalp attachment and the solver's radii, point counts and lock IDs.
"""

import numpy as np
from shapes import gauss, smooth, setv


def comb(g, name):
    coarse = g.tag not in ("Root feathering", "Tendril", "Face framing", "Fringe ends")
    tail = g.tag == "High pony"
    shade = g.color.node_tree.nodes["Principled BSDF"]
    setv(shade, Roughness=0.491, Anisotropic=0.53, Specular_IOR_Level=0.109)
    shade.inputs["Emission Strength"].default_value *= 0.88
    # Use a wider stripe than the subpixel highlight left by the source
    # comb. The UV remains attached as a lock bends past a key light.
    for node in g.color.node_tree.nodes:
        if node.type == "VECT_MATH" and node.operation == "MULTIPLY":
            node.inputs[1].default_value = (38.1, 1.83, 0.0)
        if node.type == "BUMP":
            node.inputs["Strength"].default_value = 0.375
            node.inputs["Distance"].default_value = 0.000201
        if node.type == "MAP_RANGE" and node.inputs[4].default_value > 1.5:
            node.inputs[3].default_value = 0.124
            node.inputs[4].default_value = 2.37
    trims = {
        "Lead": 0.28,
        "Pony": 0.253,
        "Junior": 0.244,
        "Bob": 0.16,
        "Senior": 0.17,
        "Host": 0.115,
    }
    groups = []
    for i, (q, rgb, _) in enumerate(g.shells):
        p = q.mean(1)
        x, d, z = p.T
        r = q - p[:, None]
        t = np.linspace(0, 1, len(x))
        phase = (i + 1) * 2.39996
        broad = smooth((np.linalg.norm(r, axis=-1).max() - 1.7) / 10)
        wake = smooth((t - 0.025) / 0.42)
        tips = smooth((t - 0.41) / 0.56)
        loose = (0.33 + 0.67 * broad) * wake
        side = smooth((abs(x) - 53) / 69)
        high = smooth((-z - 15) / 72)
        forehead = smooth((d - 32) / 78)
        round_side = gauss(z + 55, 55) * side
        wave = np.sin(phase + 4.31 * t)
        twist = np.cos(phase * 0.57 + 4.78 * t)
        edge = gauss(z + 41, 68) * side * forehead
        if name == "Lead":
            # A swept part. Taper the corners above the glasses and stagger
            # the ends at the ear. Keep the root of the sideburn in place.
            dx = np.sign(x) * round_side * (-13.5 + 7.1 * wave)
            dy = 4.8 * high * forehead * twist - 2.45 * side
            dz = 6.4 * wave * side + 3.5 * high - 5.9 * forehead * high * twist
        elif name == "Junior":
            # Two unequal waves, visible forehead, less weight over one eye.
            fore = gauss(x - 42, 37) * forehead * gauss(z + 38, 46)
            dx = 9.56 * fore + np.sign(x) * side * (4.3 * wave - 2.75)
            dy = 2.77 * wave * side + 3.1 * twist * high
            dz = -24.15 * fore + 6.15 * wave * edge + high * (4.8 + 5.8 * twist)
        elif name == "Pony":
            dx = np.sign(x) * round_side * (-10.6 + 4.2 * twist) + 3.4 * wave * high
            dy = -5.1 * forehead * high + 4.45 * twist * side
            dz = 2.7 * high - 7.5 * forehead * gauss(z + 40, 37) + 4.75 * wave * side
            if tail:
                dx = 5.1 * wave * tips
                dy = 3.6 * twist * tips
                dz = 3.1 * wave
        elif name == "Bob":
            # Sweep the cheek pieces towards the nape, with different
            # lengths where they break the silhouette below the ear.
            chin = side * smooth((z - 22) / 72)
            # Round the kink behind the earlobe. Narrow the corner
            # above it, then give the lower layers a longer return
            # towards the nape instead of cutting them to one point.
            back = smooth((-d - 21) / 91)
            hem = gauss(z - 83, 42)
            sidewall = gauss(z - 19, 32)
            bob = side * (10.5 * hem - 8.4 * sidewall - 4.1)
            dx = np.sign(x) * (bob + 3.23 * wave * side - 2.0 * chin)
            dy = -7.35 * chin + 2.83 * twist * high + back * (6.5 * sidewall - 14.7 * hem)
            dz = 3.4 * wave * side - 4.5 * chin * twist + 2.47 * back * hem * wave
        elif name == "Senior":
            dx = -4.3 * high * forehead + np.sign(x) * round_side * (3.8 * wave - 1.8)
            dy = 3.2 * high * twist
            dz = 4.7 * high * wave - 2.3 * side * twist
        else:
            dx = 2.11 * wave * high
            dy = 1.04 * twist * high
            dz = 2.7 * high * wave
        shift = np.stack((dx, dy, dz), axis=1) * loose[:, None]
        reduction = trims[name] * broad * (0.56 * wake + 0.44 * tips) * (0.84 + 0.16 * twist)
        if not coarse:
            shift *= 0.48
            reduction *= 0.54
        u = np.arange(q.shape[1]) * 2 * np.pi / q.shape[1]
        ridges = np.cos(4 * u + phase + tips[:, None] * 1.11)
        shape = 1 + 0.067 * (broad * (0.64 * wake + 0.36 * tips))[:, None] * ridges
        q[:] = p[:, None] + shift[:, None] + r * ((1 - reduction)[:, None] * shape)[:, :, None]
        # The loose outer fibres carry the sheen. The loft only provides
        # the shadow between locks, with a soft darkening at the root.
        rgb *= ((0.894 + 0.068 * twist + 0.066 * wake)[:, None] * (1 + 0.098 * ridges))[
            :, :, None
        ]
        groups.append((p, shift, reduction, wake, tips, broad))
    for rank, ((paths, radii), ids) in enumerate(zip(g.strands, g.lock_index)):
        for j, i in enumerate(ids):
            p, shift, trim, wake, tips, wide = groups[i]
            phase = (j + 3 * i + 11 * rank) * 2.39996
            part = 0.5 + 0.5 * np.sin(phase + tips * 2.1)
            fly = 1.0 if (j + 7 * i) % 13 == 0 else 0.28
            fan = (0.5 + wide) * fly * (0.34 * wake + 1.19 * tips)
            radial = paths[j] - p
            # Keep the lengths and continuity of the underlying guides.
            paths[j][:] = (
                p
                + shift
                + radial * (1 - trim * (0.09 + 0.36 * part))[:, None]
                + fan[:, None]
                * np.array([np.sin(phase), np.cos(phase), 0.67 * np.sin(phase * 3)])
            )
    g.warm *= np.array([1.094, 1.067, 1.038])
    g.light *= np.array([1.17, 1.138, 1.1])

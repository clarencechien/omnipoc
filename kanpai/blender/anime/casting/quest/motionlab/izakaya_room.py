"""Finish the ends of the pub for the reverse angles and the hand inserts."""

from math import pi, cos, sin
import numpy as np

from scenery import Parts, material, wood, luminous, col, zr
from tavern import windows


def returns():
    # The frontal set is open on the two short sides. Place real
    # screens and sidelights outside the floor marks, including in
    # secondary rays reflected by the glass.
    rng = np.random.default_rng(3117627)
    frame = wood("Partition | chestnut", "341b1a", "79401e", (0.93, 43.1, 71.6))
    rail = wood("Partition | slat", "251621", "a44822", (56.2, 71.3, 0.95))
    wenge = material("Dark wenge", "2d1a24", 0.338, 0.215)
    copper = material("Copper foot", "b26431", 0.238, 0.329, metal=0.681)
    paper = luminous("Shade | eggshell", "ffbe78", 3.21)
    sky = luminous("End wall | dusk", "1e2e50", 0.726)
    dark = luminous("Offices | harbour", "142342", 0.57)
    glass = luminous("Offices | lights", "ffc766", 3.459, True)
    festoon = luminous("Laneway | bulbs", "ffd17e", 11.25, True)
    p = Parts()
    for side in (-1, 1):
        centre = np.array([side * 4.115, -0.29, 0])
        turn = zr(side * pi * 0.5)
        p.local(centre, turn)
        p.box(sky, [0, -0.271, 1.77], [7.014, 0.031, 3.54])
        windows(p, dark, glass, rng, -3.37, 3.35, -0.191, 0.446, 2.549)
        for i in range(115):
            x = rng.uniform(-3.199, 3.257)
            z = rng.uniform(0.532, 2.54)
            ink = col("ffbd68" if i % 6 else "83c3ff")
            rad = rng.uniform(0.006, 0.022)
            p.oval(
                festoon, (x, -0.098, z), [rad] * 3, n=8, j=6, color=ink * rng.uniform(0.385, 1.68)
            )
        p.bake("Beyond the screen", flat=True)
        p.box(frame, [0, 0.068, 0.323], [6.7, 0.108, 0.646])
        p.box(rail, [0, 0.095, 2.87], [6.751, 0.119, 0.528])
        p.box(frame, [0, 0.112, 0.636], [6.76, 0.281, 0.054])
        p.box(wenge, [0, 0.124, 0.087], [6.77, 0.093, 0.14])
        for i, x in enumerate(np.arange(-3.25, 3.31, 0.185)):
            p.box(rail, [x, 0.018, 1.628], [0.032, 0.073, 2.101])
            if i % 6 == 0:
                p.box(frame, [x, 0.064, 1.561], [0.107, 0.176, 3.13])
                p.box(copper, [x, 0.156, 0.858], [0.113, 0.011, 0.031])
        for z in (1.283, 1.322, 2.0, 2.564):
            p.box(rail, [0, 0.04, z], [6.68, 0.068, 0.028])
        p.bake("Partition | lattice", edge=0.003)
        for x in (-2.69, -1.59, -0.48, 0.632, 1.751, 2.858):
            p.local(centre + turn @ [x, 0.127, 0.665], turn)
            p.lathe(wenge, [(0.0, 0.084), (0.041, 0.095), (0.059, 0.089)])
            p.lathe(paper, [(0.054, 0.073), (0.316, 0.069)])
            for i in range(7):
                z = 0.073 + 0.038 * i
                p.ring(copper, (0, 0, z), 0.074, 0.0022, n=32)
            for theta in np.arange(6) * pi / 3:
                p.rod(
                    frame,
                    [0.073 * cos(theta), 0.073 * sin(theta), 0.056],
                    [0.071 * cos(theta), 0.071 * sin(theta), 0.32],
                    0.003,
                    6,
                )
            p.lathe(wenge, [(0.311, 0.079), (0.322, 0.082), (0.331, 0.074)])
        p.bake("Paper lanterns on the sill")

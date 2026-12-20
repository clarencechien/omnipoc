"""Independent surface pairs beyond the sewn armholes and cuff tests.
Read the evaluated meshes, not the lower-resolution solver particles.
"""

import numpy as np
from collections import defaultdict
from itertools import product


class Wear:
    def __init__(self, a, triangle):
        self.a = a
        keys = set(a.surfaces)
        self.pool = defaultdict(triangle)
        self.results = {}
        self.samples = 0

        def containing(*words):
            return sorted(k for k in keys if k.startswith(words))

        coat = containing(
            "Jinbei",
            "Trousers",
            "Coat forepart",
            "Cardigan",
            "Gathered blouse",
            "Eight gore",
            "Rolled lapel",
        )
        apron = containing("Full apron", "Patch pocket", "Ribbon.")
        sleeves = containing("Set sleeve")
        self.pairs = list(product(["Arm.L", "Arm.R"], coat + apron))
        if a.host:
            self.pairs.extend(product(apron, coat))
            self.pairs.extend(product(["Full apron"], containing("Ribbon.", "Patch pocket")))
        if a.take.walk:
            extra = sleeves + containing(
                "Coat forepart", "Rolled lapel", "Notch collar", "Jacket collar"
            )
            ends = containing("Trailing scarf")
            self.pairs.extend(product(ends + ["Scarf bias wrap 1"], extra))
            self.pairs.append(tuple(ends))
        assert all(i in keys and j in keys for i, j in self.pairs)
        self.results = {" / ".join(pair): [0, 0, 0] for pair in self.pairs}

    def inspect(self, i, graph, arms, trace):
        self.samples += 1
        lookup = {}

        def load(k):
            if k not in lookup:
                if k in arms:
                    q, tree = arms[k]
                else:
                    q, tree = self.pool[k].read(self.a.surfaces[k], graph), None
                lookup[k] = [q, tree, q.min(axis=0), q.max(axis=0)]
            return lookup[k]

        def bvh(k):
            record = load(k)
            if record[1] is None:
                record[1] = self.pool[k].tree(record[0])
            return record[1]

        for first, second in self.pairs:
            _, _, a, b = load(first)
            q, _, c, d = load(second)
            if np.any(b < c) or np.any(d < a):
                continue
            contacts = bvh(first).overlap(bvh(second))
            if not contacts:
                continue
            pair = first + " / " + second
            prev = self.results[pair]
            prev[2] += 1
            if len(contacts) <= prev[0]:
                continue
            prev[:2] = [len(contacts), i]
            if trace:
                pts = q[[self.pool[second].polys[y][0] for x, y in contacts]]
                print(
                    "CONTACT",
                    self.a.shot,
                    self.a.who,
                    i,
                    pair,
                    len(contacts),
                    np.rint(pts.min(0) * 1000).astype(int),
                    np.rint(pts.max(0) * 1000).astype(int),
                    flush=True,
                )

    def export(self):
        return dict(frames=self.samples, stats=self.results)

"""Check each side of the dinner guests against the place setting.

Run alongside the wrist fitting so both checks use the same subdivision,
cloth bake and edit frame. The camera/desk checks run separately on set.
"""

from itertools import product
from pathlib import Path
import gzip, json
import numpy as np


class Pads:
    """Track the palm support on the actual skin before translating it to cake space."""

    def __init__(self, who, *, through=None):
        from sweep_waiting import LAND

        self.tag, _, _, _, self.down, self.up, self.free = LAND[who]
        if through is not None:
            self.down, self.up, self.free = 1, through, through
        self.arm = "Arm" + self.tag
        self.groups = None
        self.heights = []
        self.track = []

    def read(self, tick, ob, graph, skin):
        from sweep_tankard import sample_groups
        from sweep_table import PUB_TABLE as top

        if tick > self.free:
            return
        if tick != 1 + len(self.heights):
            raise ValueError("Missing frame in the supported hand")
        if self.groups is None:
            self.groups = sample_groups(ob, ob.evaluated_get(graph).data, self.tag)
        low = [ids[skin[ids, 2].argmin()] for ids in self.groups]
        self.heights.append(1000 * (skin[low, 2] - top.top))
        if self.down <= tick <= self.up:
            # Re-selecting the nearest point each frame could conceal a
            # sliding pad. Follow the same two material points throughout.
            if tick == self.down:
                self.lock = low[2:4]
            points = skin[self.lock]
            if not (
                np.all(points[:, :2] > [top.left, top.low])
                and np.all(points[:, :2] < [top.right, top.high])
            ):
                raise ValueError("Resting hand missed the table")
            self.track.append(points[:, :2].copy())

    def report(self):
        if len(self.heights) != self.free or len(self.track) != self.up - self.down + 1:
            raise ValueError("Incomplete resting hand")

        def bounds(values):
            return [round(float(v), 3) for v in (np.min(values), np.max(values))]

        heights = np.array(self.heights)
        hold = heights[self.down - 1 : self.up]
        travel = 1000 * np.linalg.norm(np.array(self.track) - self.track[0], axis=-1)
        return dict(
            arm=self.arm,
            hold=[self.down, self.up],
            frames=len(hold),
            minimum_at_start_mm=round(float(heights[0].min()), 3),
            minimum_at_release_mm=round(float(heights[-1].min()), 3),
            finger_height_mm=[bounds(finger) for finger in hold.T],
            pad_drift_mm=np.round(travel.max(0), 3).tolist(),
        )


def require_rest(who, report):
    pose = Pads(who)
    if (
        report.get("arm") != pose.arm
        or report.get("hold") != [pose.down, pose.up]
        or report.get("frames") != pose.up - pose.down + 1
    ):
        raise ValueError("Missing the full pause before applause")
    if not 5 < report["minimum_at_start_mm"] < 60 or not 8 < report["minimum_at_release_mm"] < 200:
        raise ValueError(("Check the arrival and release", who))
    check_pads(who, report)


def check_pads(who, report):
    spans = np.asarray(report["finger_height_mm"], float)
    drift = np.asarray(report["pad_drift_mm"], float)
    if (
        spans.shape != (5, 2)
        or not np.isfinite(spans).all()
        or (spans[:, 0] <= 0).any()
        or (spans[:, 1] < spans[:, 0]).any()
        or spans[2:4, 1].max() > 1.2
        or spans[1, 1] - spans[1, 0] < 3
        or drift.shape != (2,)
        or not np.isfinite(drift).all()
        or (drift < 0).any()
        or drift.max() > 0.6
    ):
        raise ValueError(("Check finger support and release", who, report))


class Rehearsal:
    def __init__(self, actor):
        from sweep_probe import arm_grain
        from sweep_sections import linings
        import sweep_shirt

        self.actor = actor
        self.pair = arm_grain(actor)
        self.layers = linings(actor, self.pair)
        self.sides = sweep_shirt.mark(actor) if actor.who == "Senior" else None
        self.rows = []
        self.settings = None
        if actor.shot == "26" and actor.who in ("Senior", "Junior"):
            import bpy
            from inspect_service import still_life, surfaces

            self.settings = still_life(bpy.context.scene)
            self.pieces = surfaces(
                (name, ob)
                for name, ob in actor.surfaces.items()
                if name.startswith(
                    ("Arm.", "Set sleeve.", "Sleeve hem.", "Barrel cuff.", "Shirt sleeve lining.")
                )
            )
            if [len(x) for x in (*self.settings, self.pieces)] != [27, 14, 10]:
                raise ValueError("Incomplete birthday table")
            self.pads = Pads(actor.who)
            self.contact = dict(
                trials=0, bilateral=0, touch=[], near_mm={}, min_skin_height_mm=None
            )

    def frame(self, tick, graph):
        import sweep_sections, sweep_shirt

        row = sweep_sections.frame(self.actor, self.pair, self.layers, graph, tick)
        row["source_time"] = float(tick)
        if self.sides is not None:
            row["shirt"] = sweep_shirt.inspect(self.actor, self.sides, graph, tick)
        self.rows.append(row)
        if self.settings is not None:
            self.place_setting(tick, graph)

    def place_setting(self, tick, graph):
        from inspect_service import Surface, compare, CAKE_POSITION
        from inspect_fives import near_contact
        from sweep_table import PUB_TABLE

        placed = {name: Surface(*v, graph) for name, v in self.pieces.items()}
        arm = self.pads.arm
        self.pads.read(tick, self.pieces[arm][0], graph, placed[arm].vertices)
        log = self.contact
        for first, second in product(
            [n for n in placed if n.endswith(".L")], [n for n in placed if n.endswith(".R")]
        ):
            log["bilateral"] += 1
            count = placed[first].overlaps(placed[second])
            if count:
                log["touch"].append([tick, first, second, count])
        if self.actor.take.clap_gap[tick - 1] < 0.014:
            log["near_mm"][tick] = near_contact(placed["Arm.L"], placed["Arm.R"])
        for name, area in placed.items():
            if name.startswith("Arm."):
                pts = area.vertices
                through = (
                    (pts[:, 0] >= PUB_TABLE.left)
                    & (pts[:, 0] <= PUB_TABLE.right)
                    & (pts[:, 1] >= PUB_TABLE.low)
                    & (pts[:, 1] <= PUB_TABLE.high)
                )
                if through.any():
                    minimum = round(float(1000 * (pts[through, 2].min() - PUB_TABLE.top)), 3)
                    current = log["min_skin_height_mm"]
                    if current is None or minimum < current:
                        log["min_skin_height_mm"] = minimum
            # The cake check moves area to the pedestal frame. Do it last.
            log["trials"] += compare(area, *self.settings, CAKE_POSITION, name, tick, log["touch"])

    def save(self, folder):
        import sweep_shirt
        from sweep_fittings import assess
        from score import LENGTH

        who = self.actor.who
        shot = self.actor.shot
        n = LENGTH[shot]
        if self.actor.take.F != n:
            raise ValueError("Unexpected subframe mapping")
        report = dict(
            shot=shot, actor=who, samples=n, frames=n, original_fit=False, results=self.rows
        )
        folder = Path(folder)
        folder.mkdir(exist_ok=True, parents=True)
        with gzip.open(folder / f"{shot}-{who}.json.gz", "xt", encoding="utf-8") as out:
            json.dump(report, out, separators=(",", ":"), allow_nan=False)
        detail, counts = assess(report, n, diagnostic=True)
        if self.sides is not None:
            shirt = self.front = sweep_shirt.summary(self.rows, n)
            print("SHIRT", shot, who, shirt, flush=True)
        print("ARMFIT", shot, who, detail, flush=True)
        if self.settings:
            self.contact["rest"] = self.pads.report()
            print("DINING", shot, who, self.contact, flush=True)
            return self.contact


def check(wait):
    from score import LENGTH

    n = LENGTH["26"]
    if set(wait) != {"Junior", "Senior"}:
        raise ValueError("Missing a guest at the cake")
    for who, record in wait.items():
        if (record["trials"], record["bilateral"]) != (410 * n, 25 * n) or record["touch"]:
            raise ValueError(("Check cake, glasses, dishes or opposite wrist", who))
        require_rest(who, record.get("rest", {}))
        h = record["min_skin_height_mm"]
        if h is None or not np.isfinite(h) or h <= 0:
            raise ValueError(("Check hand above the wood", who))
        near = record["near_mm"]
        if not near or min(map(int, near)) != {"Junior": 203, "Senior": 207}[who]:
            raise ValueError(("Check the first clap", who))
        for x in near.values():
            if x is not None and (not np.isfinite(x) or x < 0 or x > 20):
                raise ValueError("Unexpected palm separation")
    return len(wait) * n * 435

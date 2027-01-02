"""Independent shot-10 checks on the seated applause and visible underarm.

The cake, crockery and shirt are separate from the main table and skin
tests. Diagnose the original leak by projecting the original camera into
the evaluated meshes. Do not infer visibility from bone positions.
"""

import argparse
import json
from itertools import product
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_probe import prepare, costume_rays, lens_contacts, desks, frame_contacts
from sweep_audit import takes, impact_bounds
import sweep_spacing
from inspect_service import delivery, still_life, surfaces, Surface, compare, service_lens
from inspect_fives import near_contact
from location import camera, point_camera

DEFAULT = (32, 40, 41, 46, 48, 54, 62, 68, 86, 93, 135, 149, 160, 184, 186, 188, 202, 217)


def frame_camera(cam, i, platter):
    # Same focus pull and moving reverse angle as Party.goto.
    if i <= 61:
        p = platter[i - 1]
        pos, target, lens, near = service_lens(i, p)
        cam.data.clip_start = near
        point_camera(cam, pos, target, lens, 4.171, p + [0.0, -0.031, 0.271])
    else:
        cam.data.clip_start = 1.271
        u = (i - 62) / 156
        point_camera(
            cam,
            (0.047 - 0.106 * u, -2.179 + 0.167 * u, 1.516 - 0.161 * u),
            (0.0, 0.652, 1.091 + 0.021 * u),
            47.39 + 2.867 * u,
            5.619,
            (0.0, 0.713, 1.24),
        )

    cam.data.lens *= sweep_spacing.reverse(i)


def armpit(scene, graph):
    """Check the left suit seam on Senior at frame 186 in camera pixels."""
    eye = scene.camera.evaluated_get(graph)
    origin = eye.matrix_world.translation
    clip = eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted()
    inverse = clip.inverted()
    hits = {}
    # Follow the seat and the lens on the reverse. Keep the same area
    # and resolution. The seam and both panels must be visible here.
    for y in range(442, 484, 2):
        for x in range(1123, 1181, 2):
            point = inverse @ Vector([x / 640 - 1, 1 - y / 360, 0, 1])
            ray = (point.xyz / point.w - origin).normalized()
            result = scene.ray_cast(graph, origin, ray)
            name = result[4].name if result[0] else "Background"
            hits[name] = hits.get(name, 0) + 1
    return hits


def inspect(work, who, ticks, sections=None, *, observe=None):
    platter = delivery(work).platter
    t = next(t for t in takes(work, "10") if t.who == who)
    # The controller already includes 8–11 mm for the thickness of the
    # palms. Its gap proposes times only. Measure the actual hand surfaces.
    impacts = set() if who == "Lead" else set((np.flatnonzero(t.clap_gap < 0.014) + 1).tolist())
    if ticks is None:
        ticks = sorted(impacts)
        if not ticks:
            raise ValueError("Missing clap beats")
    a = prepare(t, work)
    scene = bpy.context.scene
    cam = camera(scene, "Service")
    crew = SimpleNamespace(s=scene, actors={who: a})
    rays = costume_rays(crew, None)
    if sections is not None:
        import sweep_sections as gauge

        pair = rays[who][1]
        layers = gauge.linings(a, pair)
        import sweep_shirt

        shirt_fronts = sweep_shirt.mark(a) if who == "Senior" else None
        rows = []
    stations = desks(crew, None)
    arms = surfaces(
        (k, ob)
        for k, ob in a.surfaces.items()
        if k.startswith(
            ("Arm.", "Set sleeve.", "Sleeve hem.", "Barrel cuff.", "Shirt sleeve lining.")
        )
    )
    table, cake = still_life(scene)
    if len(table) != 27 or len(cake) != 14 or len(arms) != 10:
        raise ValueError((len(table), len(cake), list(arms)))
    report = dict(
        shot="10",
        who=who,
        ticks=list(ticks),
        surfaces=list(arms),
        props=0,
        between_hands=0,
        intersections=[],
        arm_rays=[],
        desk=[],
        shirt={},
        nearest_mm={},
    )
    for i in ticks:
        scene.frame_set(i)
        frame_camera(cam, i, platter)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        if sections is not None:
            # This chapter uses the camera's integer ticks. Keep the clock
            # so the same run can feed the all-cast sleeve report.
            rows.append(dict(gauge.frame(a, pair, layers, graph, i), source_time=float(i)))
            if shirt_fronts:
                rows[-1]["shirt"] = sweep_shirt.inspect(a, shirt_fronts, graph, i)
        if who == "Senior" and i == 186:
            report["shirt"] = armpit(scene, graph)
        if observe is not None:
            observe(a, cam, graph, i)
        hits = lens_contacts(rays, scene, i)[who]
        if hits:
            report["arm_rays"].append([i, hits])
        collision = frame_contacts(stations, i)[who].get("touch")
        if collision:
            report["desk"].append([i, collision])
        active = {k: Surface(*data, graph) for k, data in arms.items()}
        for left, right in product(
            [k for k in active if k.endswith(".L")], [k for k in active if k.endswith(".R")]
        ):
            n = active[left].overlaps(active[right])
            report["between_hands"] += 1
            if n:
                report["intersections"].append(dict(frame=i, first=left, second=right, triangles=n))
        if i in impacts:
            report["nearest_mm"][i] = near_contact(active["Arm.L"], active["Arm.R"])
        for name, area in active.items():
            report["props"] += compare(
                area, table, cake, platter[i - 1], name, i, report["intersections"]
            )
        if not i % 25 or i in (40, 62, 68, 186, 217):
            print(
                "APPLAUSE",
                who,
                i,
                len(report["intersections"]),
                len(report["arm_rays"]),
                len(report["desk"]),
                flush=True,
            )
    if sections is not None:
        report["sections"] = gauge.summary(rows)
        if shirt_fronts and ticks == list(range(1, t.F + 1)):
            report["armholes"] = sweep_shirt.summary(rows, t.F)
        with sections.open("x", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    dict(
                        shot="10",
                        actor=who,
                        results=rows,
                        frames=t.F,
                        samples=t.F,
                        original_fit=False,
                    ),
                    separators=(",", ":"),
                    allow_nan=False,
                )
                + "\n"
            )
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("who", choices=("Senior", "Junior"))
    cli.add_argument(
        "--sections", type=Path, help="Also sample the sleeve and lining around the upper arm"
    )
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true")
    group.add_argument("--impacts", action="store_true")
    group.add_argument("--ticks", type=int, nargs="+", default=DEFAULT)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    ticks = list(range(1, 219)) if args.all else sorted(set(args.ticks))
    if min(ticks) < 1 or max(ticks) > 218:
        raise ValueError("Outside shot 10")
    report = inspect(args.work, args.who, None if args.impacts else ticks, args.sections)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    if args.sections is not None:
        from sweep_sections import require_fit

        require_fit(report["sections"], len(report["ticks"]))
    if args.all or args.impacts:
        impact_bounds(report["nearest_mm"])
    if args.all and args.who == "Senior":
        sweep_spacing.check_seam(report["shirt"])
        if args.sections and any(row["review"] for row in report["armholes"]["sides"].values()):
            raise ValueError("Check both sides of the shirt at the cake")
    if (
        report["intersections"]
        or report["arm_rays"]
        or report["desk"]
        or any("Shirt front" in k for k in report["shirt"])
    ):
        raise ValueError("Review contact report")

"""One headless CPU Cycles stage, resumable short GOPs, full native frames.

blender -b --factory-startup -t 4 --python-exit-code 1 -P sweep_render.py -- WORK OUT 21
"""

import argparse, contextlib, json, os, resource, shutil, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import spool
from score import LENGTH, BOUNDS, CASTING

# The cream-white cuff sits in front of the equally bright enamel board
# in the high five. Use a cool enamel in the set for the whole take.
STOCK_BOARD = "f5eedf"
WALL_BOARD = "98b7ca"


def compression(value):
    """Check user-specified x264 quantization before starting a long shoot."""
    factor = float(value)
    if not 0 < factor <= 51:
        raise ValueError("Choose a finite x264 CRF above 0 and at most 51")
    return factor


def print_crf(shot, override=None):
    return compression(override) if override is not None else (14 if shot == "21" else 16.4)


def board_finish(shot, ivory=False):
    if shot == "20":
        return STOCK_BOARD if ivory else WALL_BOARD
    if ivory:
        raise ValueError("Only shot 20 has this whiteboard")
    return None


def enamel(tint):
    import bpy
    import numpy as np
    from shapes import col

    panel = bpy.data.materials["Enamel board"]
    base = panel.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    if (
        not panel.users
        or base.is_linked
        or not np.allclose(base.default_value[:3], col(STOCK_BOARD), atol=1e-5)
    ):
        raise ValueError("Board shader changed")
    base.default_value = (*col(tint), 1.0)


def span(shot, lo, hi):
    if shot not in LENGTH or not (1 <= lo <= hi <= LENGTH[shot]):
        raise ValueError((shot, lo, hi))
    return f"{shot}-{lo:03}-{hi:03}"


def confirm(dest, shot, lo, hi, spp):
    info = json.loads(dest.with_suffix(".json").read_text())
    if (info["id"], info["shot"], info["lo"], info["hi"], info["spp"], info["device"]) != (
        span(shot, lo, hi),
        shot,
        lo,
        hi,
        spp,
        "cpu",
    ):
        raise ValueError(f"Wrong source {dest}")
    if info.get("engine") != "CYCLES" or any(r.get("height", 720) != 720 for r in info["frames"]):
        raise ValueError(f"Not a CPU Cycles 720p take {dest}")
    if dest.stat().st_size != info["bytes"] or spool.digest(dest) != info["sha256"]:
        raise ValueError(dest)
    spool.validate_rows(info["frames"], shot, lo, hi, spp, "cpu")
    spool.video_check(dest, hi - lo + 1)
    return info


def resumed(info, args):
    """Refuse to append another exposure profile to a partial take."""
    from sweep_lap import MEASURED
    import sweep_collar
    import sweep_lining

    for row in info["frames"]:
        if row.get("shot") and sweep_collar.forward(row["shot"], row["index"]):
            if set(row.get("collar", {})) != set(sweep_collar.subjects(row["shot"])):
                raise ValueError("Cannot resume a fitting without the collar inspection")
        if row.get("shot") in MEASURED and "lap" not in row.get("clearances", {}).get("Senior", {}):
            raise ValueError("The earlier fitting has no trouser measurements")
        if row["threshold"] != args.threshold:
            raise ValueError("Adaptive threshold changed")
        cfg = row.get("config")
        previous = (cfg or {}).get("print_crf")
        if print_crf(args.shot, previous) != print_crf(args.shot, getattr(args, "crf", None)):
            raise ValueError("Print CRF changed")
        if cfg is None:
            if (
                args.shot != "21"
                or not args.first_fitting
                or args.minimum != 4
                or args.bounces is not None
                or args.subdivision is not None
            ):
                raise ValueError("Use --first-fitting to resume the initial jump")
            continue
        from sweep_roll import require_pull
        import sweep_prop_grip

        import sweep_axis

        if args.shot in sweep_axis.FITS:
            sweep_axis.check_frame(args.shot, row)
        require_pull(args.shot, [cfg])
        sweep_prop_grip.require_settings(args.shot, cfg)
        import sweep_stationery

        sweep_stationery.require_settings(args.shot, [cfg])
        if args.shot in ("07", "17"):
            import sweep_stock

            sweep_stock.require_frame(args.shot, row)
        import sweep_pocket

        sweep_pocket.require_settings(args.shot, [cfg])
        import sweep_listener

        sweep_listener.require_settings(args.shot, [cfg])
        import sweep_spacing

        sweep_spacing.require_settings(args.shot, [cfg])
        if args.shot == "10":
            import sweep_platter

            sweep_platter.check_frame(row)
        if args.shot == "20":
            import sweep_notices

            sweep_notices.require(args.shot, [cfg])
            import sweep_rally

            sweep_rally.require([cfg])
        import sweep_place

        sweep_place.require_settings(args.shot, [cfg])
        sweep_place.require_frame(args.shot, row)
        import sweep_greeting

        sweep_greeting.require_settings(args.shot, [cfg])
        if args.shot == "28b":
            import sweep_dial

            sweep_dial.confirm(cfg.get("dial_cue"))
        if args.shot == "19":
            import sweep_wave

            if cfg.get("wave") != sweep_wave.REVISION:
                raise ValueError("Use a new print directory for the two waves")
        if args.shot == "04":
            import sweep_desk

            sweep_desk.profile(cfg)
        if args.shot == "15":
            import sweep_clinic, sweep_shirt

            if cfg.get("doctor_yoke") != sweep_shirt.LAB_REVISION:
                raise ValueError("Missing both sides of the lab coat")
            if cfg.get("reaction") != sweep_clinic.settings():
                raise ValueError("Cannot resume the earlier clinic gesture")
        if (
            args.shot in sweep_lining.CUTS
            and (args.shot != "11" or row.get("index", 74) >= 74)
            and cfg.get("elbow_backing") != sweep_lining.REVISION
        ):
            raise ValueError("Cannot resume an earlier sleeve lining")
        if args.shot == "20" and cfg.get("board", STOCK_BOARD) != board_finish(
            "20", args.ivory_board
        ):
            raise ValueError("Different whiteboard material")
        if (
            cfg["minimum"] != min(args.minimum, args.samples)
            or cfg["first_fitting"] != args.first_fitting
            or cfg["subdivision"] != args.subdivision
            or cfg.get("limit") != args.bounces
        ):
            raise ValueError("Changed render settings")


def save(folder, tmp, shot, lo, hi, spp, rows):
    """Check every decoded image and publish to disk or an active print buffer."""
    name = span(shot, lo, hi)
    dest = folder / f"{name}.mp4"
    if dest.exists() or dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    preview = tmp / dest.name
    cmd = spool.FF + [
        "-n",
        "-framerate",
        "25",
        "-start_number",
        str(lo),
        "-i",
        str(tmp / "%04d.png"),
        "-frames:v",
        str(hi - lo + 1),
        "-an",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "medium",
        "-crf",
        str(print_crf(shot, rows[0]["config"].get("print_crf"))),
        "-g",
        "48",
        "-level:v",
        "3.1",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-maxrate",
        "8900k",
        "-bufsize",
        "5200k",
        "-video_track_timescale",
        "12800",
        "-movflags",
        "+faststart",
        str(preview),
    ]
    subprocess.run(cmd, check=True)
    data = dict(
        id=name,
        shot=shot,
        lo=lo,
        hi=hi,
        spp=spp,
        device="cpu",
        engine="CYCLES",
        frames=rows,
        bytes=preview.stat().st_size,
        sha256=spool.digest(preview),
    )
    preview.with_suffix(".json").write_text(json.dumps(data) + "\n")
    confirm(preview, shot, lo, hi, spp)
    from sweep_buffer import publish

    publish(preview, dest, data)
    print("SWEEP saved", name, data["sha256"], flush=True)


@contextlib.contextmanager
def quiet():
    # Cycles lists every object on every frame. Preserve errors on stderr.
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        with open(os.devnull, "w") as f:
            os.dup2(f.fileno(), 1)
            yield
            sys.stdout.flush()
    finally:
        os.dup2(saved, 1)
        os.close(saved)


def plans(shot, first, last, size):
    if not (1 <= first <= last <= LENGTH[shot]) or size < 1:
        raise ValueError("Invalid frame range")
    n = (last - first + size) // size
    return [
        (first + (last - first + 1) * i // n, first - 1 + (last - first + 1) * (i + 1) // n)
        for i in range(n)
    ]


def retakes(shot, ticks, size):
    """Break sparse native pickups into strictly ordered, complete runs."""
    if size < 1:
        raise ValueError("Invalid batch size")
    if not ticks or len(set(ticks)) != len(ticks):
        raise ValueError("Missing or repeated pickup")
    ranges = []
    for i in sorted(ticks):
        span(shot, i, i)
        if ranges and i == ranges[-1][1] + 1 and i - ranges[-1][0] < size:
            ranges[-1] = (ranges[-1][0], i)
        else:
            ranges.append((i, i))
    return ranges


def build(work, shot):
    if shot in CASTING:
        return sweep_stage.legacy(work, shot)
    import shoot

    sweep_stage.install(shot, work)
    if shot == "15":
        import sweep_clinic

        return sweep_clinic.build(work)
    with sweep_stage.fitting(shot):
        stage = shoot.make(shot, work, False)
    if shot == "10":
        import sweep_platter

        pose = stage.goto

        def birthday_camera(i, u):
            pose(i, u)
            sweep_platter.lens(stage.cam, i)

        stage.goto = birthday_camera
    if shot == "20":
        import sweep_notices
        from sweep_probe import cast_of

        stage.notices = sweep_notices.mount(
            stage.s, stage.notes, {who: a.take for who, a in cast_of(stage).items()}
        )
    if shot == "17":
        import sweep_stationery

        sweep_stationery.install(stage)
    if shot == "04":
        import sweep_keys

        sweep_keys.install(stage)
    if shot == "05":
        import sweep_prop_grip

        sweep_prop_grip.fit_lever(stage)
    if shot == "08":
        import sweep_towel

        sweep_towel.install(stage)
    import sweep_place

    if shot in sweep_place.GLASSES:
        stage.setting = sweep_place.register(stage)
    return stage


def temporary_passes(scene, tmp):
    """Skip ZIP on the three transient EXRs when rendering in shared memory.

    This changes only the storage of half floats before Open Image Denoise.
    On disk or in a small tmpfs keep Blender's normal compression.
    """
    ram = Path("/dev/shm")
    if not tmp.resolve().is_relative_to(ram):
        return
    codec = "NONE" if shutil.disk_usage(tmp).free >= 512 * 1024**2 else "ZIP"
    from light import guides

    guides(scene, tmp)
    scene.render.image_settings.exr_codec = codec
    scene.node_tree.nodes["Contact signals"].format.exr_codec = codec


def run(args):
    import bpy
    from studio import shoot

    shot = args.shot
    import sweep_platter

    birthday = shot == "10"
    if args.samples < 1 or args.minimum < 1 or not 0 <= args.threshold <= 1:
        raise ValueError("Invalid path sampling settings")
    if args.only and (args.first != 1 or args.last is not None):
        raise ValueError("Pick either an interval or individual pickups")
    folder = args.output / "pickups" if args.only else args.output
    folder.mkdir(exist_ok=True, parents=True)
    needed = []
    from sweep_buffer import inspect_existing

    groups = (
        retakes(shot, args.only, args.size)
        if args.only
        else plans(shot, args.first, args.last or LENGTH[shot], args.size)
    )
    for lo, hi in groups:
        dest = folder / (span(shot, lo, hi) + ".mp4")
        existing = inspect_existing(dest, confirm, shot, lo, hi, args.samples)
        if existing is not None:
            resumed(existing, args)
        else:
            needed.append((lo, hi))
    if not needed:
        return
    t0 = time.monotonic()
    if args.first_fitting and shot != "21":
        raise ValueError("Only 21 has a first fitting")
    sweep_stage.sleeve.first_fitting = args.first_fitting
    if args.compact:
        from sequence import compact_pages

        compact_pages(14)
    tint = board_finish(shot, args.ivory_board)
    stage = build(args.work, shot)
    reverse = None
    if shot == "27":
        from sweep_reverse import Reverse
        from sweep_probe import cast_of

        reverse = Reverse(cast_of(stage))
        pad_ticks = cast_of(stage)["Junior"].applause_pad
    if tint is not None:
        enamel(tint)
    from sweep_probe import (
        desks,
        frame_contacts,
        costume_rays,
        lens_contacts,
        hem_objects,
        hem_contacts,
    )

    import sweep_collar

    rays = costume_rays(stage, args.subdivision)
    feet = hem_objects(stage, shot)
    stations = desks(stage, args.subdivision)
    collars = sweep_collar.prepare(args.work, stage, shot)
    s = stage.s
    s.cycles.device = "CPU"
    s.cycles.samples = args.samples
    s.cycles.use_adaptive_sampling = args.threshold > 0
    s.cycles.adaptive_threshold = args.threshold
    s.cycles.adaptive_min_samples = min(args.samples, args.minimum)
    if args.bounces:
        s.cycles.max_bounces = min(s.cycles.max_bounces, args.bounces)
        s.cycles.glossy_bounces = min(2, s.cycles.glossy_bounces)
        s.cycles.diffuse_bounces = min(2, s.cycles.diffuse_bounces)
    if args.subdivision:
        s.render.use_simplify = True
        s.render.simplify_subdivision_render = args.subdivision
    s.render.image_settings.compression = 7
    if s.render.engine != "CYCLES" or s.render.resolution_percentage != 100:
        raise ValueError("Expected native Cycles")
    config = dict(
        minimum=s.cycles.adaptive_min_samples,
        bounces=s.cycles.max_bounces,
        diffuse=s.cycles.diffuse_bounces,
        glossy=s.cycles.glossy_bounces,
        limit=args.bounces,
        subdivision=args.subdivision,
        first_fitting=args.first_fitting,
    )
    if args.crf is not None:
        config["print_crf"] = print_crf(shot, args.crf)
    if tint is not None:
        config["board"] = tint
    import sweep_lining

    if shot in sweep_lining.CUTS:
        from sweep_probe import cast_of

        sweep_lining.confirm(cast_of(stage), shot)
        config["elbow_backing"] = sweep_lining.REVISION
        if shot == "19":
            import sweep_wave

            config["wave"] = sweep_wave.confirm(cast_of(stage))
    import sweep_pair_cuffs as pairs

    if shot in pairs.CAST and not args.first_fitting:
        from sweep_probe import cast_of

        config["paired_cuffs"] = pairs.confirm(cast_of(stage), shot)
        if shot == "29a":
            config["first_clap_mm"] = round(
                1000.0 * float(max(cast_of(stage)["Bob"].take.clap_trim)), 3
            )
        if shot == "21":
            import sweep_gesture

            if not getattr(cast_of(stage)["Senior"], "raised_pad", False):
                raise ValueError("Check the carrying shoulder in the toast")
            config["raised_pad"] = True
            if not getattr(cast_of(stage)["Bob"], "lantern_load", False):
                raise ValueError("Check triceps under the lantern sleeve")
            config["lantern_load"] = True
            config["free_hand"] = sweep_gesture.check(
                {who: a.take.finger_release for who, a in cast_of(stage).items()}
            )
        if pairs.has_watch(shot):
            import sweep_watchseat

            config["watch_seat"] = sweep_watchseat.confirm(cast_of(stage)["Senior"])
        if shot in ("26", "27"):
            if not getattr(cast_of(stage)["Senior"], "tucked_for_clap", False):
                raise ValueError("Missing underarm allowance for applause")
            config["tucked_for_clap"] = True
        if shot == "26":
            import sweep_waiting

            config["waiting"] = sweep_waiting.confirm(cast_of(stage))
    import sweep_prop_grip

    for k, name in sweep_prop_grip.POSES:
        if k == shot:
            from sweep_probe import cast_of

            if not hasattr(cast_of(stage)[name].take, "prop_fitting"):
                raise ValueError("Object grip was not calibrated")
            config["prop_grip"] = sweep_prop_grip.REVISION[shot]
    if shot == "04":
        import sweep_desk
        from sweep_probe import cast_of

        if getattr(cast_of(stage)["Lead"].take, "desk_release", None) != sweep_desk.REVISION:
            raise ValueError("Missing desk clearance motion")
        config["desk_release"] = sweep_desk.REVISION
        config["keycaps"] = stage.key_revision
        sweep_desk.profile(config)
    if shot == "05":
        config["tap"] = stage.valve_revision
    if shot in ("04", "15"):
        import sweep_pocket
        from sweep_probe import cast_of

        config["pockets"] = sweep_pocket.verify(shot, cast_of(stage))
    if shot == "15":
        import sweep_shirt

        config["doctor_yoke"] = cast_of(stage)["Senior"].doctor_yoke
        if config["doctor_yoke"] != sweep_shirt.LAB_REVISION:
            raise ValueError("Check the lab coat")
        config["reaction"] = stage.reaction
    if shot == "08":
        config["towel"] = stage.towel_revision
    if shot in ("11", "12", "13", "24", "28a", "28b"):
        from sweep_probe import cast_of
        import sweep_barrel

        sweep_barrel.confirm(cast_of(stage), shot)
        config["clink_barrel"] = sweep_barrel.version(shot)
    if shot == "28b":
        import sweep_dial

        config["dial_cue"] = sweep_dial.confirm(cast_of(stage)["Lead"].take.dial_cue)
    if shot in ("17", "12", "28b"):
        from sweep_roll import PULL_MM
        from sweep_foldcheck import require_keys
        from sweep_probe import cast_of

        require_keys(cast_of(stage)["Lead"])
        config["cuff_pull_mm"] = PULL_MM[shot]
    if shot in ("07", "17"):
        from sweep_probe import cast_of
        from sweep_wrist import REVISION

        if getattr(cast_of(stage)["Lead"], "fitted_barrel", None) != REVISION:
            raise ValueError((shot, "Unfitted right shirt cuff"))
        config["right_shirt"] = REVISION
        from sweep_office import REVISION as jacket_version

        if getattr(cast_of(stage)["Lead"], "working_jacket", None) != jacket_version:
            raise ValueError((shot, "Unfitted jacket at the working wrist"))
        config["right_jacket"] = jacket_version
        import sweep_stationery

        import sweep_stock

        lead = cast_of(stage)["Lead"]
        config["stationery"] = sweep_stationery.config(lead.take)
        if (
            shot == "17"
            and getattr(lead, "badge_collar", None) != config["stationery"]["collar_tuck_mm"]
        ):
            raise ValueError("Missing shirt correction in the badge reaction")
    sweep_prop_grip.require_settings(shot, config)
    import sweep_listener

    if shot in sweep_listener.ACTORS:
        from sweep_probe import cast_of

        config["listeners"] = sweep_listener.check_cast(shot, cast_of(stage))
    import sweep_spacing

    if shot in sweep_spacing.REVISED:
        from sweep_probe import cast_of

        config["spacing"] = sweep_spacing.check_cast(shot, cast_of(stage))
    if birthday:
        from sweep_probe import cast_of

        config["platter"] = sweep_platter.confirm(cast_of(stage))
    if shot == "20":
        import sweep_notices

        import sweep_rally
        from sweep_probe import cast_of

        config["rally"] = sweep_rally.confirm(cast_of(stage))
        config["rally_elbows"] = sweep_rally.guest(cast_of(stage)["Junior"])
        config["notices"] = stage.notices
        sweep_notices.require(shot, [config])
    import sweep_place

    cork = None
    if shot in sweep_place.GLASSES:
        config["setting"] = stage.setting
        cork = sweep_place.Coasters(stage)
    if shot == "03":
        import sweep_greeting

        config["greeting"] = sweep_greeting.check_stage(stage)
    import sweep_axis

    if shot in sweep_axis.FITS:
        from sweep_probe import cast_of

        config["humerus"] = sweep_axis.confirm(shot, cast_of(stage))
    print("SWEEP setup", config, flush=True)
    print(
        "SWEEP ready",
        shot,
        len(s.objects),
        round(time.monotonic() - t0, 2),
        s.cycles.device,
        flush=True,
    )
    try:
        for lo, hi in needed:
            rows = []
            with tempfile.TemporaryDirectory(prefix="sweep-") as d:
                tmp = Path(d)
                temporary_passes(s, tmp)
                for i in range(lo, hi + 1):
                    start = time.monotonic()
                    stage.goto(i, (i - 1) / (LENGTH[shot] - 1))
                    if shot == "20":
                        if stage.notes.tick != i:
                            raise ValueError("Out-of-sync paper fall")
                        sweep_notices.compose(stage, i)
                    if shot == "17" and stage.badge_tick != i:
                        raise ValueError("Check badge timing")
                    if shot == "15" and (
                        stage.reaction_tick != i or stage.scope.tick != i or stage.seam.tick != i
                    ):
                        raise ValueError("Missing clinic reaction")
                    if shot == "04" and stage.keyboard_tick != i:
                        raise ValueError("Missing key travel")
                    if shot == "08" and stage.pressed_tick != i:
                        raise ValueError("Check folded towel against this pose")
                    held = reverse.show(i) if reverse is not None else None
                    bpy.context.view_layer.update()
                    checks = frame_contacts(stations, i, cork=cork)
                    sweep_place.require_frame(shot, dict(index=i, clearances=checks))
                    visibility = lens_contacts(rays, s, i)
                    axes = (
                        sweep_axis.measure(shot, rays, bpy.context.evaluated_depsgraph_get())
                        if shot in sweep_axis.FITS
                        else None
                    )
                    hems = hem_contacts(feet, i)
                    neckline = sweep_collar.read(collars, s, shot, i)
                    if shot in ("07", "17"):
                        stock = sweep_stock.inspect(stage, shot, i)
                        sweep_stock.require_frame(shot, {"index": i, "stock": stock})
                    blocked = reverse.foreground(s) if held else None
                    pose = time.monotonic() - start
                    dest = tmp / f"{i:04d}.png"
                    with quiet():
                        shoot(s, dest, 1280, 720)
                    row = dict(
                        shot=shot,
                        index=i,
                        master=BOUNDS[shot][0] + i,
                        width=1280,
                        height=720,
                        spp=args.samples,
                        threshold=args.threshold,
                        draft=False,
                        device="cpu",
                        config=config,
                        clearances=checks,
                        sleeve_rays=visibility,
                        hems=hems,
                        seconds=round(time.monotonic() - start, 3),
                        pose=round(pose, 3),
                        bytes=dest.stat().st_size,
                        sha256=spool.digest(dest),
                    )
                    if axes is not None:
                        row["upper_arm"] = axes
                        sweep_axis.check_frame(shot, row)
                    if shot == "04":
                        row["keyboard_mm"] = stage.depressed
                    if shot == "27" and i in pad_ticks:
                        row["applause_pad"] = True
                    if held:
                        row["reverse"] = held
                        row["blocked"] = blocked
                    if shot in ("07", "17"):
                        row["stock"] = stock
                    if neckline:
                        row["collar"] = neckline
                    rows.append(row)
                    if i in args.stills:
                        proof = folder / f"{shot}-{i:03}.png"
                        if proof.exists() and spool.digest(proof) != row["sha256"]:
                            raise ValueError(f"Different stored proof {proof}")
                        if not proof.exists():
                            with dest.open("rb") as f, proof.open("xb") as out:
                                shutil.copyfileobj(f, out)
                    print(
                        "SWEEP frame",
                        shot,
                        i,
                        row["seconds"],
                        row["pose"],
                        round(time.monotonic() - t0, 1),
                        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
                        flush=True,
                    )
                save(folder, tmp, shot, lo, hi, args.samples, rows)
    finally:
        stage.close()
    print("SWEEP done", shot, round(time.monotonic() - t0, 1), flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("work", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("shot")
    a.add_argument("--only", type=int, nargs="+")
    a.add_argument("--first", type=int, default=1)
    a.add_argument("--last", type=int)
    a.add_argument("--size", type=int, default=30)
    a.add_argument(
        "--crf", type=compression, help="x264 quality for clean batches, default 16.4 (14 in 21)"
    )
    a.add_argument("--samples", type=int, default=9)
    a.add_argument("--minimum", type=int, default=4)
    a.add_argument("--compact", action="store_true")
    a.add_argument(
        "--ivory-board",
        action="store_true",
        help="Reproduce the original whiteboard material in 20",
    )
    a.add_argument("--first-fitting", action="store_true", help="Match the first 21 elbow pattern")
    a.add_argument("--bounces", type=int, choices=(3, 4, 5))
    a.add_argument("--subdivision", type=int, choices=(1, 2))
    a.add_argument("--threshold", type=float, default=0.107)
    a.add_argument("--stills", type=int, nargs="*", default=[])
    run(a.parse_args(sys.argv[sys.argv.index("--") + 1 :]))

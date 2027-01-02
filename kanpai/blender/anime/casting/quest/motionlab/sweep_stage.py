"""Build a revised Quest stage in a dedicated headless Blender process."""

from pathlib import Path
import sys

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in [M, M.parent, M.parents[1], M.parents[1] / "study"]]
import sweep_motion as motion
import sweep_sleeve as sleeve
import sweep_table as table


def lift_rail(original):
    """Ease up with the crowd so the front glasses clear the rear eyes."""
    from joints import smooth

    def lens(i, u, hero):
        near, eye, aim, focal, iris, focus = original(i, u, hero)
        if 98 <= i <= 142:
            return near, eye, aim, focal, iris, focus
        if i < 98:
            rise = 0.086 + 0.606 * smooth((i - 12.0) / 41.0)
        else:
            rise = 0.253 + 0.292 * smooth((i - 143.0) / 27.0)
        x, y, z = eye
        return near, (x, y - 0.059 * rise, z + rise), aim, focal, iris, focus

    return lens


def fitting(shot):
    """Keep the selected armhole, hands and clothing scoped to one stage."""
    from contextlib import contextmanager
    import sweep_axis

    @contextmanager
    def costume():
        with sweep_axis.fitting(shot), performance(shot):
            yield

    return costume()


def performance(shot):
    """Retain access to the earlier costume for comparison tests."""
    from contextlib import nullcontext

    if shot == "10":
        import sweep_platter

        return sweep_platter.dressing()
    if shot == "20":
        import sweep_rally

        return sweep_rally.posing()
    return nullcontext()


def prepare(t, work, *, before_dial=None):
    import sweep_gait, sweep_prop_grip

    import sweep_stationery

    sweep_stationery.fit(t)
    sweep_prop_grip.fit(t)
    import sweep_place

    if t.shot in sweep_place.CAKE:
        t.pub_surface = table.PUB_TABLE.top
    table.plan(t)
    sweep_gait.perform(t, work)
    import sweep_listener

    import sweep_greeting

    sweep_greeting.act(t)
    sweep_listener.pose(t, work)
    motion.perform(t)
    if t.shot == "28b":
        import sweep_dial

        if before_dial is not None and t.who == "Lead":
            before_dial(t)
        sweep_dial.cue(t)
    t.fit_sleeve = sleeve.crown
    original = getattr(t, "finish_hem", None)

    def finish(a, panels, outer, inner):
        if original:
            original(a, panels, outer, inner)
        sleeve.finish(a, panels, outer, inner)
        from sweep_lap import settle

        settle(a, panels, outer, inner)
        if t.shot == "19":
            import sweep_dart

            sweep_dart.anchors(a, panels, outer)
        if t.shot in ("04", "15"):
            import sweep_pocket

            sweep_pocket.lay(a, panels, outer, inner)

    t.finish_hem = finish
    return t


def walkers(k):
    import sweep_gait

    if k in sweep_gait.WALK:
        return ("Junior",) if k == "18" else ("Lead",)
    return ()


def bind_sock(shot):
    if walkers(shot):
        from stride_cuff import install

        install(walkers(shot))


def hem_contact(shell, lining, ankles):
    """Resolve the moving, close-fitting ankle against both cloth layers."""
    from contact import clear_surface

    if len(ankles) != 2:
        raise ValueError("Expected one collider on each ankle")
    for foot in ankles:
        # Use the cloth cage. Its lowest row moves back toward the ankle
        # when subdivided, so leave room for the radius of the rolled hem.
        clear_surface(shell, foot, 0.0116, 0.040)
        clear_surface(lining, foot, 0.00885, 0.040)


def leg_layers(a):
    return a.surfaces["Trousers"], next(
        o for o in a.rig.children if o.name.startswith("Lining | Trouser fronts")
    )


def finish(a):
    if a.take.shot in ("04", "15"):
        import sweep_pocket

        sweep_pocket.bind(a)
    if a.who in walkers(a.take.shot):
        ankles = [
            o
            for o in a.rig.children
            if o.type == "MESH"
            and o.name.startswith("Ankle")
            and any(g.name.startswith("Shin.") for g in o.vertex_groups)
        ]
        if ankles:
            a.ankle_bridges = ankles
            hem_contact(*leg_layers(a), ankles)
    sleeve.relax(a)
    # A hidden watch still shortened the doctor's left cuff during dressing.
    # Leave the wrist unaltered beneath the lab coat.
    from sweep_pair_cuffs import wears_watch

    if a.senior and wears_watch(a.shot):
        from izakaya_watch import fit_watch

        fit_watch(a)
        if getattr(a, "fitted_cuffs", None):
            from sweep_watchseat import fit

            fit(a)
    table.guard(a)
    import sweep_lining

    sweep_lining.attach(a)
    if a.take.shot == "03" and a.who == "Junior" and hasattr(a.take, "greeting"):
        from sweep_greeting import reach_liner

        reach_liner(a)
    if a.take.shot == "17" and a.who == "Lead":
        import sweep_stationery

        sweep_stationery.fold_collar(a)
    if a.take.shot == "19":
        import sweep_wave

        sweep_wave.fit(a)
    return a


def install(shot=None, work=None):
    import finale

    bind_sock(shot)
    finale.jump_lens = lift_rail(finale.jump_lens)
    from players import Troupe

    previous = Troupe.add

    def add(self, t, **kwargs):
        prepare(t, self.work)
        with sleeve.pattern():
            result = previous(self, t, **kwargs)
        return finish(result)

    Troupe.add = add
    if shot == "27":
        # Retain the revised alternating applause and the checked fabric maps.
        import applause, textiles

        applause.install()
        textiles.install(work / "textiles")


def legacy(work, shot, *, names=None):
    """Use the original subframe clock and set dressing on Casting inserts."""
    from unittest.mock import patch
    import sequence

    if shot not in ("11", "19", "30b"):
        raise ValueError(shot)
    bind_sock(shot)
    Take = sequence.Take
    cloth = sequence.costume

    def take(*args, **kwargs):
        return prepare(Take(*args, **kwargs), work)

    def costume(s, a, path):
        cloth(s, a, path)
        finish(a)

    with patch.object(sequence, "Take", take), patch.object(
        sequence, "costume", costume
    ), sleeve.pattern():
        stage = sequence.Company(work, shot, names=names)
    goto = stage.goto
    stage.goto = lambda i, u: goto(i, prefetch=True)
    return stage

"""Orthographic camera checks of the actual hand and plate settings in 03.

A single diner per pass keeps the other actors out of the measuring view.
The film uses the complete cast and its own perspective camera.
"""

import argparse
from contextlib import nullcontext
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_desk_views as photo

VIEWS = (
    (1, "Junior", (-0.67, 0.362, 0.838), -27, 24, 0.538),
    (19, "Junior", (-0.675, 0.338, 0.868), -62, 38, 0.580),
    (51, "Bob", (-0.46, -0.955, 0.661), 61, 16, 0.485),
    (50, "Pony", (0.458, -0.944, 0.660), -57, 16, 0.485),
    (87, "Junior", (-0.282, 0.497, 0.850), 28, 28, 0.682),
)

TITLES = {
    1: ("後輩右手起勢", "後排的杯子原本穿過白袖口。杯子移向後方，右手照原來的路徑揮起"),
    19: ("杯把和手掌", "從斜上方看杯把轉向，讓出拇指和手腕經過的空間"),
    51: ("短髮女生的左手", "手肘放低，手掌沿著裙子轉。看靠小指一側的空隙"),
    50: ("馬尾女生的右手", "先把手心轉向下，再放到大腿旁。留意指尖和褲子之間的陰影"),
    87: ("後輩伸手招呼", "鏡頭切近時，左掌朝中間的酒杯攤開。右手仍在收回"),
}


def capture(work, folder, actor, before=False, only=None):
    import sweep_stage, sweep_place, sweep_greeting
    from sweep_probe import desks, frame_contacts
    from sequence import compact_pages
    from score import LENGTH
    import dining

    compact_pages(14)
    sweep_stage.install("03", work)
    with (
        patch.dict(dining.RECIPES, {"03": [actor]}),
        patch.object(sweep_greeting, "act", return_value=None) if before else nullcontext(),
    ):
        stage = dining.Meal("03", work)
    try:
        s = stage.s
        photo.lighting(s, folder)
        if stage.welcome_mugs != (dining.WELCOME_MUGS if before else sweep_greeting.MUGS):
            raise ValueError("The camera test must use the corresponding set")
        if not before:
            sweep_place.register(stage)
        stations = desks(stage, None)
        cork = None if before else sweep_place.Coasters(stage)
        for tick, who, at, az, elev, width in VIEWS:
            if actor != who or only and tick not in only:
                continue
            stage.goto(tick, (tick - 1) / (LENGTH["03"] - 1))
            photo.direct(s, at, az, elev, width)
            records = frame_contacts(stations, tick, cork=cork)
            if records[actor].get("touch"):
                raise ValueError((actor, tick, records))
            name = photo.expose(s, folder, before, tick)
            print("SEAT", actor, name, records, flush=True)
    finally:
        stage.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--initial", action="store_true")
    p.add_argument("--actor", choices=sorted({row[1] for row in VIEWS}))
    p.add_argument("--only", nargs="+", type=int, choices=tuple(TITLES))
    p.add_argument("--sheet", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    if a.sheet:
        if a.only or a.initial or a.actor:
            p.error("Use --sheet on its own")
        photo.sheet(a.work, a.folder, views=VIEWS, titles=TITLES, shot="03", original="原招手動作")
    elif not a.actor or a.only and set(a.only) - {t for t, who, *_ in VIEWS if who == a.actor}:
        p.error("Choose an actor and the corresponding time on the shot")
    else:
        capture(a.work, a.folder, a.actor, a.initial, a.only)

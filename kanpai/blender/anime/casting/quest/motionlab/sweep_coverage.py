"""Read back the exported film, distinguish rig tests from pictures on screen.

Run after sweep_edit.py --movie. No Blender or production caches required.
"""

import argparse
import json
from pathlib import Path

from cut_motion import HERE, BOUNDS, LENGTH, FPS, TOTAL, IDS
from cut_motion import chapter_list, check_picture, digest, frame_hashes, sound
from score import NAMES
from sweep_edit import BASE, SOURCE, review_paths, reviewed, review_frames

PRIOR = {"23": "河堤步態", "30a": "離店步態", "28d": "座位碰杯"}
ESTABLISHING = {"01", "14", "29b", "30c"}
ROLE = dict(
    Lead="男主角", Senior="前輩", Junior="後輩", Bob="短髮女生", Pony="馬尾女生", Host="店長"
)
JUMP = HERE / "kanpai-sweep-jump.mp4"
FIELDS = {"sleeves": "袖管", "tables": "桌板", "hems": "襪口"}
CODES = {"sleeves": "review", "tables": "touch", "hems": "review"}


def read(path):
    return json.loads(path.read_bytes())


def stamp(frame):
    minute, r = divmod(frame, 60 * FPS)
    return f"{minute:02}:{r/FPS:05.2f}"


def compare(previous, movie, replaced, required, excerpts=None):
    """Count changed decoded frames, not packets, cuts or records."""
    if len(previous) != TOTAL or len(movie) != TOTAL:
        raise ValueError("Incomplete film")
    if missing := set(required) - set(replaced):
        raise ValueError(("Missing requested chapters", sorted(missing)))
    if not set(replaced) <= set(IDS):
        raise ValueError("Unknown shot")
    changed = {}
    for k, (lo, hi) in BOUNDS.items():
        delta = [i + 1 for i in range(lo, hi) if previous[i] != movie[i]]
        if k in replaced:
            if list(replaced[k]) != [lo, hi] or len(delta) != LENGTH[k]:
                raise ValueError(("Partial retake or old frames in a retake", k, len(delta)))
        elif delta:
            raise ValueError(("Changed held chapter", k, delta[0]))
        changed[k] = len(delta)
    for k, pictures in (excerpts or {}).items():
        if k not in replaced:
            raise ValueError((k, "Reviewed shot missing from new pictures"))
        a, b = BOUNDS[k]
        if pictures != movie[a:b]:
            raise ValueError((k, "Reviewed excerpt differs from master"))
    return changed


def observations(k, take, cast):
    """Report per-actor exposure counts. A missing test is not a zero-hit pass."""
    counts = {}
    warnings = []
    for field, code in CODES.items():
        details = take[field]
        if set(details) - set(cast):
            raise ValueError((k, field, "Unexpected actor"))
        counts[field] = sum(t["checked"] for t in details.values())
        for who, row in details.items():
            length = 61 if (k == "10" and who == "Host") else LENGTH[k]
            if not 0 < row["checked"] <= length:
                raise ValueError((k, who, field, "Bad coverage"))
            if row["checked"] < length:
                warnings.append(f"{k} {ROLE[who]} {FIELDS[field]}只查 {row['checked']}/{length} 格")
            hits = sorted(set(v[0] for v in row[code]))
            if hits:
                if min(hits) < 1 or max(hits) > length:
                    raise ValueError((k, who, field, "Outside shot"))
                warnings.append(
                    f"{k} {ROLE[who]} {FIELDS[field]}第 " + "、".join(map(str, hits)) + " 格"
                )
        for who, actor in cast.items():
            expected = (
                field == "sleeves"
                or (field == "tables" and "support_surface" in actor)
                or (field == "hems" and k not in ("20", "21") and "feet" in actor)
            )
            if expected and who not in details:
                warnings.append(f"{k} {ROLE[who]}沒有{FIELDS[field]}檢查紀錄")
    return counts, warnings


def check_take(k, take, sha):
    if (
        take["shot"],
        take["start"],
        take["count"],
        take["device"],
        take["geometry"],
        take["fps"],
        take["sha256"],
    ) != (k, BOUNDS[k][0], LENGTH[k], "cpu", [1280, 720], FPS, sha):
        raise ValueError((k, "Retake receipt mismatch"))
    if k in ("07", "12", "17", "28b"):
        from sweep_roll import require_pull

        require_pull(k, take["settings"])
    import sweep_spacing

    sweep_spacing.require_settings(k, take.get("settings", []))
    if k == "10":
        import sweep_platter

        sweep_platter.check_take(take)
    if k == "20":
        import sweep_notices

        import sweep_rally

        sweep_notices.require(k, take.get("settings", []))
        sweep_rally.require(take.get("settings", []))
    import sweep_greeting

    sweep_greeting.require_settings(k, take.get("settings", []))
    import sweep_place

    sweep_place.require_settings(k, take.get("settings", []))
    if k in sweep_place.GLASSES and take.get("coaster_frames") != LENGTH[k]:
        raise ValueError((k, "Missing cork checks"))
    if take["first_fitting_ticks"]:
        raise ValueError((k, "Trial shots still present"))
    if take["lines"]["all_frames"] != LENGTH[k]:
        raise ValueError((k, "Missing caption checks"))
    if k == "22" and (take["lines"].get("center_x"), take["lines"].get("clear_left")) != (956, 704):
        raise ValueError((k, "Keep both lines clear of the runner's feet"))
    cursor = 1
    for clip in take["sources"]:
        if clip.get("pickup"):
            continue
        if clip["lo"] != cursor or clip["hi"] < cursor:
            raise ValueError((k, "Source gap"))
        cursor = clip["hi"] + 1
    if cursor != LENGTH[k] + 1:
        raise ValueError((k, "Wrong chapter length"))


def locate_review(folder, shot, signed):
    """Find the actual approved cut even when several versions share a shot.

    The JSON is only a lookup index. The caller checks the selected MP4's
    bytes, take sources, offset and decoded pictures before accepting it.
    """
    candidates = []
    for path in sorted(folder.glob("kanpai-sweep-*.mp4")):
        sidecar = path.with_suffix(".json")
        if not sidecar.is_file():
            continue
        info = read(sidecar)
        if (
            isinstance(info, dict)
            and info.get("sha256") == signed
            and shot in info.get("retakes", {})
        ):
            candidates.append(path)
    if len(candidates) != 1:
        raise ValueError((shot, "Pass the checked clip with --match"))
    return candidates[0]


def signoff(rig, feet, fittings, shirts, takes, warnings):
    """Compare the independent rehearsal ledgers against every on-screen role.

    Only the full film may use this gate. Partial reels may be reviewed before
    the other shots have been animated. Geometry samples do not certify acting.
    """
    from sweep_audit import WORLD_PROPS
    from sweep_clink import SHOTS as TOASTS
    from sweep_gait import WALK, SIDES
    from sweep_inset import SEATED_REST
    from sweep_sections import STATIONS, RAYS
    from sweep_shirt import VIEWS, COAT
    from sweep_steps import ledger

    expected = set(IDS) - set(PRIOR) - ESTABLISHING
    if set(takes) != expected or set(rig) != expected or warnings:
        raise ValueError(("Review the full cast, timeline and camera checks", warnings))
    if (
        fittings["mode"] != "strict"
        or set(fittings["shots"]) != expected
        or tuple(fittings["stations"]) != STATIONS
        or fittings["directions"] != RAYS
        or fittings["review"]
    ):
        raise ValueError("Need a complete, strict fitting report")
    artists = frames = paired = 0
    gait = {}
    for k, shot in rig.items():
        cast = shot["actors"]
        record = fittings["shots"][k]
        if not cast or set(record) != set(cast):
            raise ValueError((k, "Missing a sleeve fitting"))
        for who, actor in cast.items():
            drift = actor.get("world_prop_drift_mm", {})
            if set(drift) != set(WORLD_PROPS.get((k, who), ())) or any(
                set(values) != set(SIDES) or not all(0 <= v <= 0.001 for v in values.values())
                for values in drift.values()
            ):
                raise ValueError((k, who, "Check carried prop trajectories"))
            if (k, who) in (("07", "Lead"), ("17", "Lead")):
                item = actor.get("card" if k == "07" else "badge")
                if item != dict(
                    checked_through=42 if k == "17" else LENGTH[k],
                    markers=15,
                    free_joints=["Finger.2.1.R", "Finger.2.2.R"],
                    index_tip_constrained=True,
                ):
                    raise ValueError((k, who, "Check the index fingertip and release time"))
            sample = record[who]
            n = 61 if (k, who) == ("10", "Host") else LENGTH[k]
            rays = n * 2 * len(STATIONS) * RAYS * 2
            if (
                (sample["frames"], sample["keys"]) != (n, actor["ticks"])
                or sample["review"]
                or not n * 4 * len(STATIONS) <= sample["paired"] <= rays
                or takes[k]["sleeves"][who]["checked"] != n
            ):
                raise ValueError((k, who, "Sleeve coverage mismatch"))
            artists += 1
            frames += n
            if (k, who) == ("21", "Bob") and sample.get("upper_left_layers") != 2 * n:
                raise ValueError("Check both layers of the left lantern sleeve")
            paired += sample["paired"]
            if "feet" in actor:
                gait.setdefault(k, set()).add(who)
    sections = frames * 2 * len(STATIONS)
    possible = sections * RAYS * 2
    counts = dict(
        actor_frames=frames,
        sides=artists * 2,
        sections=sections,
        extra_view_frames=0,
        layer_rays=possible,
        paired=paired,
        open_directions=possible - paired,
        missing_skin=0,
        inward_rays=0,
    )
    if fittings["performances"] != artists or fittings["counts"] != counts:
        raise ValueError("Fitting totals disagree with the cast")
    if (
        shirts["actor"] != "Senior"
        or set(shirts["shots"]) != set(TOASTS) | set(SEATED_REST)
        or tuple(map(tuple, shirts["directions"])) != VIEWS
        or tuple(shirts["surfaces"]) != COAT
    ):
        raise ValueError("Missing shirt tests")
    tested = 0
    for k, record in shirts["shots"].items():
        sides = record["sides"]
        if (
            record["frames"] != LENGTH[k]
            or record["keys"] != rig[k]["actors"]["Senior"]["ticks"]
            or set(sides) != set(SIDES)
        ):
            raise ValueError((k, "Incomplete shirt sample"))
        if any(side["review"] or side["tested"] < 0 for side in sides.values()):
            raise ValueError((k, "Check the inside shirt"))
        tested += record["frames"]
    if not set(gait) == set(feet["updated"]) == set(feet["summary"]) == WALK | {"20", "21"}:
        raise ValueError("Check the walking, pivot and jump shots")
    if feet != ledger(feet["original"], feet["updated"]):
        raise ValueError("Check step totals and both movement passes")
    for k, who in gait.items():
        actors = feet["updated"][k]["actors"]
        if set(actors) != who or feet["summary"][k]["updated"]["actor_frames"] != LENGTH[k] * len(
            who
        ):
            raise ValueError((k, "Missing footwork"))
        for actor, report in actors.items():
            if (
                set(report["sides"]) != set(SIDES)
                or report["keys"] != rig[k]["actors"][actor]["ticks"]
            ):
                raise ValueError((k, actor, "Check both shoes at the edit clock"))
            if k in WALK and any(
                not side.get("roll", {}).get("transitions") for side in report["sides"].values()
            ):
                raise ValueError((k, actor, "Missing heel or forefoot tracking"))
    return (
        f"另查[上臂試衣紀錄](kanpai-sweep-fittings.json)的 {artists} 組角色動作。"
        f"左右臂共 {sections:,} 個截面，皮膚與布面可成對量測 {paired:,} 次。"
        f"其餘 {possible-paired:,} 個方向遇到開口或沒有對應布面，不能推論整片布都沒有穿模。"
        f"[前輩的襯衫](kanpai-sweep-shirts.json)另查 {len(shirts['shots'])} 鏡、{tested:,} 格。"
    )


def high_fives(checks):
    """The sleeve lining can be closer to the other hand than a cuff."""
    people = ("Bob", "Junior", "Lead", "Pony", "Senior")
    n = LENGTH["20"]
    report = checks["20"]
    for who in people:
        if report[who] != {"frames": n, "intersections": []}:
            raise ValueError((who, "Check high five fingers"))
    totals = []
    gaps = []
    for first, other, panel, beats in (
        ("Bob", "Junior", "Lantern", [98, 99, 100]),
        ("Pony", "Senior", "Bunched sleeve", [105, 106]),
    ):
        key = first + "-" + other
        row = report[key]
        required = {
            first: ["Arm", panel, "Smocked cuff", "Cuff return", "Sleeve lining"],
            other: [
                "Arm",
                "Set sleeve",
                "Sleeve hem",
                "Barrel cuff",
                "Shirt sleeve lining",
                "Sleeve lining",
            ],
        }
        count = n * len(required[first]) * len(required[other])
        stamps = row["contact_frame_upper_bound_mm"]
        if (
            row["frames"] != n
            or row["pairs"] != count
            or row["surfaces"] != required
            or row["intersections"]
            or set(stamps) != set(map(str, beats))
            or any(
                isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1
                for v in stamps.values()
            )
        ):
            raise ValueError((key, "Recheck upper arms, sleeves and palm contact"))
        totals.append(count)
        gaps.append(max(stamps.values()))
    return (
        f"第 20 鏡兩組擊掌共查了 {sum(totals):,} 對手臂與袖子表面，包含長袖裡布。"
        f"兩組[掌面最短距離的上界](kanpai-sweep-hands.json)在接觸格分別不超過 {gaps[0]:.3f}、{gaps[1]:.3f} 毫米。"
    )


def raised_glasses(hands, cups):
    """Keep the finger self-check and the test against the solid prop separate."""
    import sweep_tankard as jug

    n = LENGTH["21"]
    people = set(jug.CARRY) | {"Host"}
    if hands["21"] != {who: dict(frames=n, intersections=[]) for who in people}:
        raise ValueError("Check all twelve hands in the airborne toast")
    count = jug.check(cups)
    return (
        f"第 21 鏡逐格查了六人共 {2*n*len(people):,} 個[手部姿勢](kanpai-sweep-hands.json)。"
        f"五個實際拿杯的人另做 {count:,} 次[網格相交檢查](kanpai-sweep-tankard.json)，"
        "雙臂、拿杯側的袖子和前輩的手錶都沒有穿入七件硬質杯體。"
        "指尖到把手的取樣距離是上界，無法由此判定握力。"
    )


def handoff(pinch, roll):
    """Do not drop either the fingertip test or the moving cloth when cutting."""
    from sweep_roll import CONTACT, PULL_MM
    from sweep_foldcheck import OPPOSITE, SHELL

    if set(pinch) != {"07", "17", "24"} or set(roll) != set(PULL_MM):
        raise ValueError("Missing pinch or rolled cuff")
    for k, pair in pinch.items():
        scan = pair["revised"]
        angles = scan["index_peak_pip_deg"]
        if (
            scan["frames"] != LENGTH[k]
            or scan["intersections"]
            or set(angles) != {".L", ".R"}
            or not all(0 <= v <= 101.001 for v in angles.values())
        ):
            raise ValueError((k, "Check finger self-contact"))
    for k, scan in roll.items():
        if (
            scan["frames"] != LENGTH[k]
            or tuple(scan["surfaces"]) != SHELL
            or scan["overlaps"]
            or not 0 <= scan["max_seam_spread_mm"] <= 2.5
        ):
            raise ValueError((k, "Unverified working sleeve"))
        if k != "17":
            for part in ("Calfskin | strap", "Brushed case", "Lapis dial"):
                if not any(part in label for label in scan["obstacles"]):
                    raise ValueError((k, "Missing watch part", part))
    grab = roll["17"]
    against = grab.get("left_hand_against", [])
    if not set(OPPOSITE).issubset(against) or not all(
        any(a.startswith(part) for a in against)
        for part in ("Trouser fronts", "Coat forepart", "Pocket flap")
    ):
        raise ValueError("Incomplete free hand obstacles")
    loose = pinch["17"]["revised"]["little_finger_in_palm_deg"]
    if set(loose) != {str(i) for i in range(CONTACT[0], CONTACT[1] + 1)} or not all(
        35 <= v <= 60 for v in loose.values()
    ):
        raise ValueError("Check the loose little finger during the pull")
    gaps = grab["thumb_gap_upper_mm"]
    if (
        set(grab["obstacles"]) != set(OPPOSITE)
        or grab["hands"] != {"frames": LENGTH["17"], "intersections": []}
        or set(gaps) != {str(i) for i in range(CONTACT[0], CONTACT[1] + 1)}
        or not all(0 <= v < 1 for v in gaps.values())
    ):
        raise ValueError("Verify both hands and the thumb against the sleeve")
    return (
        f"第 07、17、24 鏡各查兩隻手，共 {sum(LENGTH[k] for k in pinch)*2} 次[手指自交檢查](kanpai-sweep-pinch.json)。"
        f"第 17 鏡拉袖時，第 {CONTACT[0]} 到 {CONTACT[1]} 格的拇指到外布最近距離上限為 {max(gaps.values()):.3f} 毫米。"
        f"連同兩次看錶，共查 {sum(LENGTH[k] for k in roll)} 格[袖口和另一隻手或手錶的交界](kanpai-sweep-roll.json)。"
    )


def neighbours(data):
    """Give each pair its own row, but count simultaneous hits once per shot."""
    from sweep_nearby import check

    prior, pairs = check(data)

    def arm(label):
        key, side = label.split(".")
        return ROLE[key] + {"L": "左臂", "R": "右臂"}[side]

    result = [
        "**兩人靠近時，先查哪隻手**",
        "",
        "左右以角色自己為準。調整前取第 10 鏡換座位前與第 20 鏡改肘部路徑前的試演。調整前欄的破折號表示沒有還原該鏡，0 格表示查過且沒測到相交。時間按全曲換算，方便在正片找到修後的同一格。擊掌時要相碰的兩隻手另驗。",
        "",
        "| 鏡號 | 檢查哪一對 | 逐格檢查 | 調整前相交 | 最早一格 | 修後相交 |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    controls = data["before"]
    items = data["dressed"]
    counted = 0
    evaluated = 0
    for k in sorted(items, key=lambda shot: BOUNDS[shot]):
        entry = items[k]
        old = controls.get(k)
        n = len(entry["ticks"])
        for label, (a, b) in entry["coverage"].items():
            left, right = label.split("/")
            times = {f for f, x, y, *_ in old["hits"] if (x, y) == (left, right)} if old else set()
            counted += len(times)
            evaluated += a * b * n
            start = stamp(BOUNDS[k][0] + min(times) - 1) if times else "—"
            was = f"{len(times)} 格" if old else "—"
            now = len({f for f, x, y, *_ in entry["hits"] if (x, y) == (left, right)})
            result.append(
                f"| {k} | {arm(left)}、{arm(right)} | {n} 格 | {was} | {start} | {now} 格 |"
            )
    if evaluated != pairs or counted < prior:
        raise ValueError("Check the pair breakdown")
    result.extend(
        [
            "",
            f"調整前逐對加總有 {counted} 格。同一格可能兩側同時相交，按鏡內格號合併後共 {prior} 格。表中只列[這次檢查的同場組合](sweep.md#擊掌前誰要先讓手)。",
            "",
        ]
    )
    return result


def report(movie, required, jump=None, matches=(), *, strict=False, checks=HERE, print_check=None):
    previous = read(BASE.with_suffix(".json"))
    meta = read(movie.with_suffix(".json"))
    if digest(movie) != meta["sha256"] or digest(BASE) != SOURCE or meta["source_sha256"] != SOURCE:
        raise ValueError("Check both masters")
    if not sound(movie) == sound(BASE) == meta["soundtrack"]:
        raise ValueError("Song changed")
    for key in ("fps", "chapters", "cues", "lyric_frames", "lyrics_sha256", "mode", "languages"):
        if previous[key] != meta[key]:
            raise ValueError(key)
    keys = check_picture(movie, TOTAL)
    chapters = chapter_list(movie)
    if chapters != chapter_list(BASE) or len(chapters) != len(IDS):
        raise ValueError("Shot order changed")
    for (title, start, end), k in zip(chapters, IDS, strict=True):
        if start not in keys or (start, end) != BOUNDS[k] or not title.startswith(k + " "):
            raise ValueError(k)
    shots = meta["replaced"]
    takes = meta["retakes"]
    if not shots or set(takes) != set(shots):
        raise ValueError("Mismatch between retakes and chapter list")
    if set(shots) & (set(PRIOR) | ESTABLISHING):
        raise ValueError("Check separate earlier editions")
    references = review_paths(shots, matches=matches)
    if "21" in shots and (jump or not takes["21"].get("matched_excerpt")):
        references.setdefault("21", jump or JUMP)
    for k, take in takes.items():
        signed = take.get("matched_excerpt")
        if signed and k not in references:
            references[k] = locate_review(HERE, k, signed)
        if k in references:
            check = reviewed(k, references[k], take["sources"])
            if signed and check != signed:
                raise ValueError((k, "Review differs from retake ledger"))
    delta = compare(
        frame_hashes(BASE),
        frame_hashes(movie),
        shots,
        required,
        {k: review_frames(k, path) for k, path in references.items()},
    )
    if sum(delta.values()) + meta["unmodified_frames"] != TOTAL:
        raise ValueError("Incorrect change count")
    rig = read(checks / "kanpai-sweep-rig.json")
    feet = read(checks / "kanpai-sweep-feet.json")
    if set(rig) != set(IDS) - set(PRIOR) - ESTABLISHING or feet["baseline_master"] != SOURCE:
        raise ValueError("Unexpected test selection")
    steps = feet["summary"]
    seen = sorted(set(steps) & set(shots))
    sha = meta["inserts_sha256"] if len(shots) > 1 else {next(iter(shots)): meta["insert_sha256"]}
    rows = []
    totals = dict.fromkeys(FIELDS, 0)
    warnings = []
    for k, name in zip(IDS, NAMES, strict=True):
        cast = rig.get(k, {}).get("actors", {})
        detail = {f: "—" for f in FIELDS}
        feet_n = "—"
        if k in takes:
            check_take(k, takes[k], sha[k])
            counts, audit = observations(k, takes[k], cast)
            warnings.extend(audit)
            for field, n in counts.items():
                detail[field] = n or "—"
                totals[field] += n
            feet_n = steps[k]["updated"]["actor_frames"] if k in steps else "—"
            outcome = "**重拍**"
        else:
            outcome = (
                "沿用" + PRIOR[k]
                if k in PRIOR
                else ("外景沿用" if k in ESTABLISHING else "沿用前版")
            )
        rows.append(
            f"| {k} {name} | {stamp(BOUNDS[k][0])} | {outcome} | {delta[k]}/{LENGTH[k]} | {len(cast) or '—'} | {detail['sleeves']} | {detail['tables']} | {detail['hems']} | {feet_n} |"
        )
    from sweep_lap import MEASURED

    measured = [k for k in IDS if k in MEASURED and k in takes]
    for k in measured:
        expected = dict(actor="Senior", checked=LENGTH[k], panel_pairs=6 * LENGTH[k], touch=[])
        if takes[k].get("lap") != expected:
            raise ValueError((k, "Unverified lap during photography"))
    lap_checks = sum(takes[k]["lap"]["panel_pairs"] for k in measured)
    values = sum(delta.values())
    gait = "、".join(seen) or "無"
    carried = "、".join(k for k in rig if k not in shots) or "無"
    status = (
        "這批有下列格號或覆蓋範圍需要複查。"
        if warnings
        else "這批已記錄的檢查沒有標出待覆核的格號。"
    )
    receipt = []
    mutual = []
    if strict:
        message = signoff(
            rig,
            feet,
            read(checks / "kanpai-sweep-fittings.json"),
            read(checks / "kanpai-sweep-shirts.json"),
            takes,
            warnings,
        )
        cuffs = handoff(
            read(checks / "kanpai-sweep-pinch.json"), read(checks / "kanpai-sweep-roll.json")
        )
        from sweep_wrist import compare as check_wrist
        from sweep_collar import require as require_collars, require_sides
        from sweep_barrel import (
            require as require_barrels,
            require_sip,
            require_watch,
            require_mirror,
        )
        from sweep_lining import require as require_lining
        from sweep_office import require as require_office
        import sweep_pair_cuffs as pairs
        import sweep_flanks, sweep_claps, sweep_contact, sweep_desk, sweep_clinic, sweep_scope, sweep_sight
        import sweep_listener_check, sweep_nearby, sweep_greeters, sweep_notice_check
        import sweep_platter_check, sweep_rally_check
        import sweep_pocket_check, sweep_collar, sweep_stationery_check, sweep_stock, sweep_seam
        import sweep_wave_check, sweep_reaction, sweep_thumb_check
        import sweep_dial_check, sweep_dial_exit
        import sweep_axis_check, sweep_armhole, sweep_handle

        between = sweep_flanks.check(read(checks / "kanpai-sweep-flanks.json"))
        sweep_clinic.check_coat(read(checks / "kanpai-sweep-yoke.json"))

        wrist = read(checks / "kanpai-sweep-wrist.json")
        if wrist != check_wrist(wrist["initial"], wrist["revised"]):
            raise ValueError("Recheck the right wrist measurement")
        vicinity = read(checks / "kanpai-sweep-nearby.json")
        mutual = neighbours(vicinity)
        sweep_armhole.check(read(checks / "kanpai-sweep-armhole.json"))
        receipt = [
            message,
            "",
            sweep_axis_check.require(takes, read(checks / "kanpai-sweep-axis.json")),
            "",
            require_collars(takes),
            "",
            require_sides(takes),
            "",
            sweep_collar.require_coat(takes),
            "",
            require_barrels(takes, read(checks / "kanpai-sweep-barrel.json")),
            "",
            require_sip(takes["13"], read(checks / "kanpai-sweep-sip.json")),
            "",
            sweep_handle.require(takes["13"], checks),
            "",
            sweep_listener_check.require(takes, read(checks / "kanpai-sweep-listeners.json")),
            "",
            sweep_greeters.require(takes, read(checks / "kanpai-sweep-greeters.json")),
            "",
            sweep_nearby.require(
                takes,
                vicinity,
                read(checks / "kanpai-sweep-applause.json"),
            ),
            "",
            sweep_platter_check.require(
                takes["10"],
                read(checks / "kanpai-sweep-platter.json"),
                read(checks / "kanpai-sweep-applause.json"),
            ),
            "",
            sweep_notice_check.require(takes["20"], read(checks / "kanpai-sweep-notices.json")),
            "",
            sweep_rally_check.require(takes["20"], read(checks / "kanpai-sweep-rally.json"), rig),
            "",
            sweep_dial_check.require(takes["28b"], read(checks / "kanpai-sweep-dial.json"), rig),
            "",
            sweep_dial_exit.require(read(checks / "kanpai-sweep-lower.json")),
            "",
            require_watch(takes, read(checks / "kanpai-sweep-point.json")),
            "",
            require_mirror(takes["24"], read(checks / "kanpai-sweep-mirror.json")),
            "",
            require_lining(takes, read(checks / "kanpai-sweep-lining.json")),
            "",
            sweep_wave_check.require(takes["19"], read(checks / "kanpai-sweep-wave.json")),
            "",
            sweep_thumb_check.require(read(checks / "kanpai-sweep-thumb.json"), rig),
            "",
            require_office(takes, read(checks / "kanpai-sweep-office.json")),
            "",
            sweep_stationery_check.require(
                takes, read(checks / "kanpai-sweep-stationery.json"), rig
            ),
            "",
            sweep_stock.require(takes, read(checks / "kanpai-sweep-stock.json")),
            "",
            sweep_reaction.require(takes["17"], read(checks / "kanpai-sweep-reaction.json")),
            "",
            sweep_pocket_check.require(takes, read(checks / "kanpai-sweep-pockets.json")),
            "",
            sweep_desk.require(takes["04"], read(checks / "kanpai-sweep-desk.json"), rig),
            "",
            sweep_clinic.require(takes["15"], read(checks / "kanpai-sweep-clinic.json"), rig),
            "",
            sweep_scope.require(takes["15"], read(checks / "kanpai-sweep-scope.json")),
            "",
            sweep_sight.require(takes["15"], read(checks / "kanpai-sweep-sight.json")),
            "",
            sweep_seam.require(
                takes["15"],
                read(checks / "kanpai-sweep-seam.json"),
                read(checks / "kanpai-sweep-sight.json"),
            ),
            "",
            sweep_contact.require(
                takes,
                {k: read(checks / f"kanpai-sweep-contact-{k}.json") for k in sweep_contact.CAST},
                rig,
            ),
            "",
            pairs.require(
                takes, {k: read(checks / f"kanpai-sweep-cuffs-{k}.json") for k in pairs.CAST}, rig
            ),
            "",
            raised_glasses(
                read(checks / "kanpai-sweep-hands.json"), read(checks / "kanpai-sweep-tankard.json")
            ),
            "",
            f"主角空手一側對前輩，持杯一側對後輩，逐格完成 {between:,} 次[相鄰手臂與酒杯的網格檢查](kanpai-sweep-flanks.json)。",
            "",
            sweep_claps.describe(read(checks / "kanpai-sweep-claps.json")),
            "",
            high_fives(read(checks / "kanpai-sweep-hands.json")),
            "",
            cuffs + "第 07、17 鏡另查[右襯衫袖口的間距](kanpai-sweep-wrist.json)。",
            "",
        ]
    evidence = []
    if print_check is not None:
        from sweep_quality import proof

        evidence = proof(movie, meta, *print_check)
    review_text = ""
    if references:
        names = "、".join(
            f"[第 {k} 鏡]({references[k].name})（{LENGTH[k]} 格）" for k in sorted(references)
        )
        review_text = f"{names}的畫面也與已發出的短片逐格相同。"
    import sweep_peaks

    keyframes = sweep_peaks.table(rig, shots, LENGTH, BOUNDS, stamp) if strict else []
    return "\n".join(
        [
            "# 逐鏡交片紀錄",
            "",
            f"[新版全曲]({movie.name}) 與[前一版]({BASE.name})的解碼畫面逐格比對，共 **{len(takes)} 鏡、{values:,} 格**換成重拍畫面。其餘 {TOTAL-values:,} 格完全相同。{review_text}兩版的 AAC、36 章標題及時間相同。歌詞保留日文、正體中文兩排。",
            "",
            *evidence,
            f"**這次剪入步態修正的鏡頭**　{gait}。河堤和五人離店沿用已修過的第 23、30a 鏡。第 28d 鏡沿用上一次的碰杯。",
            "",
            f"**做過骨架檢查但畫面沿用前版**　{carried}。",
            "",
            "時間從全曲起點算。換格欄顯示變更格數與鏡頭總格數。骨架欄是這輪試演的角色數，不能推論試演已剪進正片。後四欄以角色影格為單位，兩個人同框一格算兩次。破折號表示此處沒有這一輪的紀錄。",
            "",
            "| 鏡頭 | 起點 | 正片 | 換格 | 骨架 | 袖管 | 桌板 | 襪口 | 步態 |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            *rows,
            "",
            f"袖管共 {totals['sleeves']:,} 個角色影格，桌板 {totals['tables']:,}，襪口 {totals['hems']:,}。第 10 鏡店長出現在前 61 格。{status}",
            "",
            *(
                [
                    f"另外在第 {'、'.join(measured)} 鏡量了前輩的左右外套前襟、內襯和口袋蓋與褲子的交界，合計 {lap_checks:,} 對面料檢查，沒有偵測到這六處相交。桌板檢查另計。",
                    "",
                ]
                if lap_checks
                else []
            ),
            *keyframes,
            *mutual,
            *receipt,
            *["- " + msg for msg in warnings],
            "",
            "袖管檢查使用拍攝鏡位，桌板檢查使用已登記的場景表面。遮擋、道具與手指的接觸、動作自然度仍要回看成片。詳見[製作筆記](sweep.md)、[正片剪接紀錄]("
            + movie.with_suffix(".json").name
            + ")與[鞋底量測](kanpai-sweep-feet.json)。",
            "",
            f"全曲 SHA-256 為 `{meta['sha256']}`。",
            "",
        ]
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("movie", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--require", nargs="+", choices=IDS, default=[])
    ap.add_argument("--jump", type=Path)
    ap.add_argument(
        "--print-check",
        type=Path,
        nargs=2,
        metavar=("QUALITY_JSON", "COMPARISON_MP4"),
        help="Cross-check all clean chapter hashes and report compression losses",
    )
    ap.add_argument("--match", action="append", nargs=2, metavar=("SHOT", "CLIP"), default=[])
    ap.add_argument(
        "--strict",
        action="store_true",
        help="Require the full film, both shirt and arm reports, and no open camera reviews",
    )
    ap.add_argument(
        "--checks",
        type=Path,
        default=HERE,
        help="Directory of the published rig, feet, fitting, shirt, pinch, wrist and cuff reports",
    )
    opts = ap.parse_args()
    text = report(
        opts.movie,
        opts.require,
        opts.jump,
        opts.match,
        strict=opts.strict,
        checks=opts.checks,
        print_check=opts.print_check,
    )
    with opts.report.open("x", encoding="utf-8") as out:
        out.write(text)
    print(text.splitlines()[2])

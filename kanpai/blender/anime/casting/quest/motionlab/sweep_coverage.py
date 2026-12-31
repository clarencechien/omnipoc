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
        if isinstance(info, dict) and info.get("sha256") == signed and shot in info.get("retakes", {}):
            candidates.append(path)
    if len(candidates) != 1:
        raise ValueError((shot, "Pass the checked clip with --match"))
    return candidates[0]


def report(movie, required, jump=None, matches=()):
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
    rig = read(HERE / "kanpai-sweep-rig.json")
    feet = read(HERE / "kanpai-sweep-feet.json")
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
    checks = sum(takes[k]["lap"]["panel_pairs"] for k in measured)
    values = sum(delta.values())
    gait = "、".join(seen) or "無"
    carried = "、".join(k for k in rig if k not in shots) or "無"
    status = (
        "這批有下列格號或覆蓋範圍需要複查。"
        if warnings
        else "這批已記錄的檢查沒有標出待覆核的格號。"
    )
    review_text = ""
    if references:
        names = "、".join(f"[第 {k} 鏡]({references[k].name})（{LENGTH[k]} 格）" for k in sorted(references))
        review_text = f"{names}的畫面也與已發出的短片逐格相同。"
    return "\n".join(
        [
            "# 逐鏡交片紀錄",
            "",
            f"[新版全曲]({movie.name}) 與[前一版]({BASE.name})的解碼畫面逐格比對，共 **{len(takes)} 鏡、{values:,} 格**換成重拍畫面。其餘 {TOTAL-values:,} 格完全相同。{review_text}兩版的 AAC、36 章標題及時間相同。歌詞保留日文、正體中文兩排。",
            "",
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
                    f"另外在第 {'、'.join(measured)} 鏡量了前輩的左右外套前襟、內襯和口袋蓋與褲子的交界，合計 {checks:,} 對面料檢查，沒有偵測到這六處相交。桌板檢查另計。",
                    "",
                ]
                if checks
                else []
            ),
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
    ap.add_argument("--match", action="append", nargs=2, metavar=("SHOT", "CLIP"), default=[])
    opts = ap.parse_args()
    text = report(opts.movie, opts.require, opts.jump, opts.match)
    with opts.report.open("x", encoding="utf-8") as out:
        out.write(text)
    print(text.splitlines()[2])

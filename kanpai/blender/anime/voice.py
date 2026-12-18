"""Hand timed on the uploaded mix, in seconds from the edited MV cut.
The consonant anticipations below are articulatory targets, not subtitle cues.
"""

from bisect import bisect_right
from math import sin

# Time on the 25 fps MV, measured from its first frame.
BOUNDS = {"11": (1422, 1538), "19": (2469, 2585), "28d": (4271, 4417), "30b": (4707, 4852)}
# onset, syllable, viseme. P includes /p/, /b/, /m/ lip closures.
SCORE = {
    "11": [
        (0, "か", "A"),
        (0.17, "ん", "N"),
        (0.225, "p", "P"),
        (0.284, "ぱ", "A"),
        (0.414, "い", "I"),
        (0.54, "ha", "A"),
        (0.735, "p", "P"),
        (0.813, "ppy", "I"),
        (1.018, "b", "P"),
        (1.108, "birth", "E"),
        (1.347, "th", "T"),
        (1.445, "day", "E"),
        (1.612, "y", "I"),
        (1.714, "to", "U"),
        (1.98, "m", "P"),
        (2.067, "me", "I"),
        (2.317, "", "rest"),
        (2.496, "こ", "O"),
        (2.653, "ん", "N"),
        (2.733, "や", "A"),
        (2.901, "の", "O"),
        (3.038, "しゅ", "U"),
        (3.202, "や", "A"),
        (3.318, "く", "U"),
        (3.481, "は", "A"),
        (3.734, "こ", "O"),
        (3.876, "の", "O"),
        (4.024, "お", "O"),
        (4.224, "れ", "E"),
        (4.402, "に", "I"),
        (4.59, "", "rest"),
    ],
    "19": [
        (0, "", "rest"),
        (0.168, "ひ", "I"),
        (0.272, "と", "O"),
        (0.321, "m", "P"),
        (0.395, "も", "O"),
        (0.557, "エー", "E"),
        (0.788, "ア", "A"),
        (0.962, "イ", "I"),
        (1.037, "m", "P"),
        (1.113, "も", "O"),
        (1.298, "お", "O"),
        (1.403, "な", "A"),
        (1.526, "じ", "I"),
        (1.673, "テー", "E"),
        (1.861, "b", "P"),
        (1.935, "ブ", "U"),
        (2.055, "ル", "U"),
        (2.189, "な", "A"),
        (2.307, "か", "A"),
        (2.405, "m", "P"),
        (2.489, "ま", "A"),
        (2.628, "が", "A"),
        (2.812, "ふ", "F"),
        (2.934, "え", "E"),
        (3.096, "る", "U"),
        (3.232, "た", "A"),
        (3.382, "b", "P"),
        (3.46, "び", "I"),
        (3.57, "あ", "A"),
        (3.694, "が", "A"),
        (3.826, "る", "U"),
        (4.019, "レ", "E"),
        (4.14, "b", "P"),
        (4.219, "ベ", "E"),
        (4.366, "ル", "U"),
        (4.586, "", "rest"),
    ],
    "28d": [
        (0, "ha", "A"),
        (0.121, "p", "P"),
        (0.20, "ppy", "I"),
        (0.481, "b", "P"),
        (0.556, "birth", "E"),
        (0.868, "th", "T"),
        (1.013, "day", "E"),
        (1.255, "y", "I"),
        (1.407, "to", "U"),
        (1.635, "m", "P"),
        (1.712, "me", "I"),
        (2.313, "", "rest"),
        (2.673, "ah", "A"),
        (2.875, "", "rest"),
        (3.113, "m", "P"),
        (3.194, "ま", "A"),
        (3.5, "た", "A"),
        (3.795, "た", "A"),
        (3.945, "b", "P"),
        (4.031, "び", "I"),
        (4.277, "に", "I"),
        (4.562, "で", "E"),
        (5.008, "る", "U"),
        (5.417, "", "rest"),
    ],
    "30b": [
        (0, "oh", "O"),
        (0.45, "", "rest"),
        (0.59, "oh", "O"),
        (0.96, "", "rest"),
        (1.076, "oh", "O"),
        (1.42, "", "rest"),
        (1.533, "oh", "O"),
        (1.95, "", "rest"),
        (2.263, "oh", "O"),
        (2.653, "", "rest"),
        (2.759, "oh", "O"),
        (3.102, "", "rest"),
        (3.251, "oh", "O"),
        (3.449, "", "rest"),
        (3.538, "oh", "O"),
        (3.713, "", "rest"),
        (3.807, "oh", "O"),
        (4.138, "", "rest"),
    ],
}

# jaw, stretch, purse, seal, upper lip elevation, lower lip depression
VISEMES = {
    "rest": (0.014, 0.02, 0, 0, 0, 0),
    "P": (0, 0, 0.1, 1, 0, 0),
    "A": (0.92, 0.28, 0, 0, 0.64, 0.76),
    "E": (0.47, 0.71, 0, 0, 0.83, 0.36),
    "I": (0.225, 0.96, 0, 0, 0.9, 0.1),
    "O": (0.655, 0, 0.865, 0, 0.43, 0.42),
    "U": (0.27, 0, 1, 0, 0.18, 0.17),
    "F": (0.085, 0.14, 0.35, 0, 0.5, 0.01),
    "T": (0.135, 0.42, 0.06, 0, 0.72, 0.12),
    "N": (0.106, 0.29, 0.05, 0, 0.49, 0.02),
}


def transition(cut, t):
    notes = SCORE[cut]
    i = max(0, bisect_right([n[0] for n in notes], t) - 1)
    a, _, phon = notes[i]
    b, _, nxt = notes[i + 1] if i < len(notes) - 1 else (10, None, phon)
    # Blend into the next phoneme before its onset. Finish a plosive seal
    # over a short window so a single 40 ms frame can show it.
    dt = min(0.102, (b - a) * 0.63, 0.058 if phon == "P" or nxt == "P" else 0.112)
    w = max(0, min(1, 1 - (b - t) / dt))
    w = w * w * (3 - 2 * w)
    return i, a, b, phon, nxt, w


def articulation(cut, t):
    _, a, b, phon, nxt, w = transition(cut, t)
    vals = [x + (y - x) * w for x, y in zip(VISEMES[phon], VISEMES[nxt])]
    if phon not in ("rest", "P"):
        vals[0] *= 0.88 + 0.12 * sin(3.14159 * (t - a) / (b - a))
    return vals


def controls(a, s):
    first, last = BOUNDS[s.name]
    main = a.who == "Lead"
    for k, (smile, laugh, dx, dy, lift, lid) in enumerate(a.expression):
        t = k * (last - first) / s.frame_end / 25
        sing = (
            main
            or (a.who != "Host" and s.name == "11" and t < 2.36)
            or (s.name == "28d" and t < 2.36)
        )
        if sing:
            jaw, stretch, purse, seal, up, down = articulation(
                s.name, max(0, t if main else t - 0.016 * (a.index % 3))
            )
            if not main:
                amount = {"Junior": 0.83, "Bob": 0.89, "Senior": 0.51, "Pony": 0.76, "Host": 0.96}[
                    a.who
                ]
                jaw *= amount
                stretch *= amount
                up *= amount
                down *= amount
                smile = max(smile, 0.31)
            if s.name == "30b":
                jaw *= 0.64
                purse *= 0.78
            smile *= 0.84 - 0.59 * purse - 0.4 * seal
        else:
            jaw, stretch, purse, seal, up, down = (
                laugh * 0.79,
                smile * 0.11,
                0,
                0,
                laugh * 0.85,
                laugh * 0.37,
            )
        values = {
            "AU26 Jaw drop": jaw,
            "AU20 Risorius": stretch,
            "AU18 Orbicularis oris": purse,
            "AU24 Lip press": seal,
            "AU10 Levator labii": up,
            "AU16 Depressor labii": down,
            "AU17 Mentalis": 0.42 * purse + 0.34 * seal,
            "AU04 Corrugator": 0.14 * (1 - smile) * (1 - lift * 0.65),
        }
        for i, side in [(-1, "R"), (1, "L")]:
            skew = sin(0.053 * k + 1.74 * a.index)
            values.update(
                {
                    "AU01 Frontalis medial." + side: lift * (0.82 + i * 0.145 * skew),
                    "AU02 Frontalis lateral." + side: 0.24 * smile + 0.42 * lift + i * 0.16 * dx,
                    "AU06 Orbicularis oculi." + side: 0.57 * smile + 0.33 * (1 - lid),
                    "AU07 Lid tightener." + side: (1 - lid) * (0.84 + i * 0.1 * skew),
                    "AU09 Nasalis." + side: 0.31 * laugh + 0.12 * up,
                    "AU12 Zygomaticus." + side: smile * (0.84 + 0.145 * i * skew) + 0.06 * stretch,
                    "AU14 Buccinator." + side: smile * (0.46 + i * 0.23 * skew),
                    "AU15 Depressor anguli." + side: 0.11 * (1 - smile) * (1 + i * 0.41 * skew),
                }
            )
        yield {name: max(0.0, min(1.0, val)) for name, val in values.items()}

"""One-based editor's numbers. Source intervals in voice are zero-based and half open."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from voice import BOUNDS

FPS = 25
CUTS = {"11": [1, 33, 74], "19": [1, 29, 54, 74, 97], "28d": [1, 40, 61, 81, 107], "30b": [1, 66, 105]}
DURATIONS = {name: end - start for name, (start, end) in BOUNDS.items()}
TOTAL = sum(DURATIONS.values())
assert list(CUTS) == list(BOUNDS)
assert TOTAL == 523

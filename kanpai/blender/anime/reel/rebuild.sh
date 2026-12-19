#!/usr/bin/env bash
# Rebuild the four stage files from the legacy full-body shots in ../shots.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${1:-reel/out/rebuilt}
mkdir -p "$work"
work=$(realpath "$work")
if [[ -L "$work/shots" || -L "$work/final/shots" ]]; then echo "Choose a new build directory without linked shots." >&2; exit 2; fi
export OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-3}
export LP_NUM_THREADS=${LP_NUM_THREADS:-4}
g++ -O3 -std=c++17 -fPIC -shared reel/solver.cpp -o "$work/solver.so"
g++ -O3 -std=c++17 reel/test_solver.cpp -o "$work/test_solver"
"$work/test_solver"
stage() {
    blender -b -t 4 --python-exit-code 1 -P "reel/$1.py" -- "${@:2}"
}
stage tailor "$work" 11 19 28d 30b
for cut in 11 19 28d 30b; do
    stage direct "$work" "$cut"
done
stage finish "$work" 11 19 28d 30b
stage clearance "$work/final"
stage verify "$work/final"

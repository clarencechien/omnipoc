#!/usr/bin/env bash
# Use an empty scratch directory on the same machine as the LFS checkout.
set -euo pipefail
work=$(realpath -m "${1:?provide a new scratch directory}")
cd "$(dirname "$0")/.."
mkdir -p "$work"
if [[ ! -e "$work/shots" ]]; then
    ln -s "$PWD/atelier/shots" "$work/shots"
fi
[[ "$(realpath "$work/shots")" == "$PWD/atelier/shots" ]]
g++ -std=c++17 -O3 -fPIC -shared native/contacts.cpp -o "$work/contact.so"
run_blender() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P "$1" -- "${@:2}"
}
cuts=(11 19 28d 30b)
if [[ "${2:-}" == rebuild ]]; then
    run_blender atelier/build.py "${cuts[@]}"
fi
bash atelier/check.sh "$work"
run_blender atelier/lineup.py "$work"
for pair in '11 13 54' '19 64 35' '28d 83 64' '30b 105 129'; do
    read -r cut close wide <<<"$pair"
    run_blender native/render.py --work "$work" "$work/frames" "$cut" --frames "$close" "$wide" --samples 7
done
python3 native/sheet.py "$work" atelier/stills.jpg "$work/stills.zip"
for cut in "${cuts[@]}"; do
    run_blender atelier/film.py "$work" "$cut"
done
python3 atelier/edit.py "$work"
python3 native/cut.py "$work" --reuse --out atelier --full
python3 atelier/report.py "$work"

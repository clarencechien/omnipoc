#!/usr/bin/env bash
# Optional third argument "full" cuts the full song and the comparison in the LFS checkout.
set -euo pipefail
work=$(realpath -m "${1:?provide a scratch directory}")
audio=$(realpath "${2:?provide the path to the original MP3}")
cd "$(dirname "$0")/.."
mkdir -p "$work/grade"
if [[ ! -e "$work/grade/shots" ]]; then
    ln -s "$PWD/native/shots" "$work/grade/shots"
fi
for cut in 11 19 28d 30b; do
    if [[ ! -s "$work/grade/shots/$cut.blend" ]] || [[ $(stat -c %s "$work/grade/shots/$cut.blend") -lt 1000000 ]]; then
        echo "Missing Blender project for $cut. Fetch the Git LFS objects." >&2
        exit 1
    fi
done
g++ -std=c++17 -O3 native/test_contacts.cpp -o "$work/test_contacts"
"$work/test_contacts"
g++ -std=c++17 -O3 -fPIC -shared native/contacts.cpp -o "$work/grade/contact.so"
run_blender() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P "$1" -- "${@:2}"
}
cuts=(11 19 28d 30b)
run_blender cycles/check.py "$work/grade"
run_blender native/drape.py "$work/grade" "$work/grade" --verify
run_blender native/jaw.py "$work/grade" "${cuts[@]}"
for cut in "${cuts[@]}"; do
    run_blender native/audit_geometry.py "$work/grade" "$cut"
    ln -sf "$work/grade/$cut-poses.json" "$work/"
done
run_blender native/render.py --work "$work/grade" "$work/frames" "${cuts[@]}"
python3 native/summary.py "$work" "$work/checks.json"
python3 native/summary.py "$work" "$work/probes.json" --probes
python3 native/sheet.py "$work" "$work/stills.jpg" "$work/stills.zip"
python3 native/cut.py "$work" --out "$work" --mp3 "$audio"
python3 cycles/bones.py "$work" "$work"
if [[ ${3:-} == full ]]; then
    python3 native/cut.py "$work" --out "$work" --full --compare --reuse
    python3 native/compare_hair.py "$work" "$work/hair.jpg"
    python3 cycles/audit.py "$work"
fi

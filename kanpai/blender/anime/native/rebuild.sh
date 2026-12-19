#!/usr/bin/env bash
# Rebuild from the four previous Cycles stages in a NEW scratch directory.
set -euo pipefail
root=$(realpath -m "${1:?provide a new scratch directory}")
cd "$(dirname "$0")/.."
mkdir "$root"
g++ -std=c++17 -O3 -fPIC -shared native/contacts.cpp -o "$root/contact.so"
cuts=(11 19 28d 30b)
run_blender() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P "native/$1.py" -- "${@:2}"
}
for stage in prepare clearance polish; do
    run_blender "$stage" "$root" "${cuts[@]}"
done
ln -s "$root/contact.so" "$root/delivery/contact.so"
run_blender finish720 "$root/delivery" "$root/grade" "${cuts[@]}"
run_blender drape "$root/grade" "$root/draped"
cp "$root/draped/shots/30b.blend" "$root/grade/shots/"
cp "$root/draped/scarf.json" "$root/grade/"

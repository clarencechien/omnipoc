#!/usr/bin/env bash
set -euo pipefail
work=$(realpath -m "${1:?give a new scratch directory}")
cd "$(dirname "$0")/.."
mkdir -p "$work"
if [[ ! -e "$work/shots" ]]; then
    ln -s "$PWD/atelier/shots" "$work/shots"
fi
[[ "$(realpath "$work/shots")" == "$PWD/atelier/shots" ]]
g++ -std=c++17 -O3 -fPIC -shared sculpt/contact.cpp -o "$work/contact.so"
stage() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P sculpt/run_cast.py -- "$work" "$@"
}
cuts=(11 19 30b 28d)
case "${2:-all}" in
    export)
        for cut in "${cuts[@]}"; do stage "$cut" --export "$work/fitted"; done ;;
    audit|all)
        for cut in "${cuts[@]}"; do
            stage "$cut" --audit --export "$work/fitted"
        done
        blender -b -t "${THREADS:-4}" --python-exit-code 1 -P turn/verify_scene.py -- "$work" "${cuts[@]}"
        if [[ "${2:-all}" == all ]]; then
            stage 28d --studio --spp 8 --folder studies
            for cut in "${cuts[@]}"; do stage "$cut" --film; done
            python3 sculpt/edit.py "$work"
        fi ;;
    prepare) ;;
    *) echo 'Expected all, export, audit or prepare' >&2; exit 1 ;;
esac

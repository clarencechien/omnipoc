#!/usr/bin/env bash
set -euo pipefail
work=$(realpath -m "${1:?give a scratch directory}")
mode=${2:-all}
cd "$(dirname "$0")/.."
mkdir -p "$work"
actors=(Lead Junior Senior Bob Pony Host)
cuts=(11 19 28d 30b)
build() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P "$1" -- "${@:2}"
}
heads() {
    for actor in "${actors[@]}"; do
        build sculpt/portrait.py "$work/$actor" 444 --actor "$actor" 0 90 180 sa25 b0
    done
    build company/test_heads.py "$work"
    python3 company/edit.py "$work" --photos
}
stage() {
    for cut in "${cuts[@]}"; do
        build company/stage.py "$work" "$cut" "$@"
    done
}
case "$mode" in
    all) heads; stage; python3 company/edit.py "$work" --film ;;
    heads) heads ;;
    export) stage export ;;
    film) stage; python3 company/edit.py "$work" --film ;;
    edit) python3 company/edit.py "$work" --film ;;
    *) echo "Expected all, heads, export, film or edit" >&2; exit 1 ;;
esac

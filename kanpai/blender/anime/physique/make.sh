#!/usr/bin/env bash
set -euo pipefail
work=$(realpath -m "${1:?give a scratch directory}")
mode=${2:-all}
cd "$(dirname "$0")/.."
mkdir -p "$work"
cuts=(11 19 28d 30b)

build() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P physique/perform.py -- "$@"
}
stage() {
    for cut in "${cuts[@]}"; do
        build "$work" "$cut" "$@"
    done
}
check_studio() {
    blender -b "$work/Lead.blend" -t "${THREADS:-4}" --python-exit-code 1 -P physique/check_actor.py -- "$work"
}
studio() {
    build "$work" 28d solo library
    check_studio
}
gallery() {
    poses=(R-64 r-64 L-64 l-64 front-1 front-55 side-64)
    build "$work" 28d solo study Lead "${poses[@]}"
    build "$work/baseline" 28d previous study Lead "${poses[@]}"
    build "$work" 19 solo study Lead keys-28 keys-51
    python3 physique/edit.py "$work" --gallery
}
case "$mode" in
    all) studio; gallery; stage; python3 physique/edit.py "$work" ;;
    library) studio ;;
    gallery) gallery ;;
    export) stage export ;;
    film) studio; stage; python3 physique/edit.py "$work" ;;
    edit) python3 physique/edit.py "$work" ;;
    *) echo "Expected all, library, gallery, export, film or edit" >&2; exit 1 ;;
esac

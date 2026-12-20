#!/usr/bin/env bash
set -euo pipefail
work=$(realpath -m "${1:?give a scratch directory}")
mode=${2:-all}
cd "$(dirname "$0")/.."
mkdir -p "$work/film" "$work/studio" "$work/original"
build() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P physique/perform.py -- "$@"
}
studio() {
    build "$work/studio" 28d solo fitted library
    blender -b "$work/studio/Lead.blend" -t "${THREADS:-4}" --python-exit-code 1 -P silhouette/proof.py -- "$work"
}
gallery() {
    studio
    blender -b physique/Lead.blend -t "${THREADS:-4}" --python-exit-code 1 -P silhouette/proof.py -- --original "$work/original"
    python3 silhouette/assemble.py "$work" --gallery
}
stage() {
    for shot in 11 19 28d 30b; do
        build "$work/film" "$shot" fitted "$@"
    done
}
case "$mode" in
    all) gallery; stage audit-all; python3 silhouette/assemble.py "$work" ;;
    library) studio ;;
    gallery) gallery ;;
    export) stage export ;;
    film) studio; stage audit-all; python3 silhouette/assemble.py "$work" ;;
    edit) python3 silhouette/assemble.py "$work" ;;
    *) echo "Expected all, library, gallery, export, film or edit" >&2; exit 1 ;;
esac

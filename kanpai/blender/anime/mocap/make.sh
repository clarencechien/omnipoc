#!/usr/bin/env bash
set -euo pipefail
work=$(realpath -m "${1:?supply a work directory}")
mode=${2:-all}
cd "$(dirname "$0")/.."
mkdir -p "$work"/{film,studio}
run_blender() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P mocap/render.py -- "$@"
}
before() {
    blender -b silhouette/Lead.blend -t "${THREADS:-4}" --python-exit-code 1 -P mocap/old.py -- "$work"
}
case "$mode" in
    all) before
        run_blender "$work/film" 11
        run_blender "$work/film" 19 gallery
        run_blender "$work/film" 28d gallery
        run_blender "$work/film" 30b
        python3 mocap/edit.py "$work" ;;
    export) for shot in 11 19 28d 30b;do
        run_blender "$work/studio" "$shot" export
        done ;;
    actor) run_blender "$work/studio" 28d solo actor ;;
    fit) before
        run_blender "$work/solo" 28d solo test gallery
        python3 mocap/edit.py "$work" --solo ;;
    edit) python3 mocap/edit.py "$work" ;;
    *) echo "Expected all, actor, export, fit or edit" >&2;exit 1;;
esac

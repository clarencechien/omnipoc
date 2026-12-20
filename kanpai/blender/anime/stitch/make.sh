#!/usr/bin/env bash
set -euo pipefail
work=$(realpath -m "${1:?supply a work directory}")
mode=${2:-all}
cd "$(dirname "$0")/.."
mkdir -p "$work"/{film,studio}
export KANPAI_CLOTH="$work/drape.so"
"${CXX:-g++}" -std=c++17 -O3 -fPIC -shared stitch/drape.cpp -o "$KANPAI_CLOTH"
run_blender() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P stitch/render.py -- "$@"
}
case "$mode" in
    all)
        blender -b mocap/Lead.blend -t "${THREADS:-4}" --python-exit-code 1 -P mocap/old.py -- "$work"
        run_blender "$work/film" 11
        run_blender "$work/film" 19 gallery
        run_blender "$work/film" 28d gallery
        run_blender "$work/film" 30b
        python3 stitch/edit.py "$work" ;;
    export) for shot in 11 19 28d 30b;do
        run_blender "$work/studio" "$shot" export
        done ;;
    test) python3 stitch/test_drape.py ;;
    actor) run_blender "$work/studio" 28d solo actor ;;
    fit) run_blender "$work/solo" 28d Bob Pony test gallery look ;;
    edit) python3 stitch/edit.py "$work" ;;
    *) echo "Expected all, test, actor, export, fit or edit" >&2;exit 1;;
esac

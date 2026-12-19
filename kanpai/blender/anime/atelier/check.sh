#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(realpath "${1:?provide the work directory with a shots symlink}")
run_blender() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P "$1" -- "${@:2}"
}
run_blender atelier/rig_check.py "$work" 11 19 28d 30b
for cut in 11 19 28d 30b; do
    run_blender native/audit_geometry.py "$work" "$cut"
done
run_blender native/drape.py "$work" "$work" --verify

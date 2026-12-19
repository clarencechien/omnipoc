#!/usr/bin/env bash
# Run from the LFS checkout, using a new scratch directory.
set -euo pipefail
work=$(realpath -m "${1:?provide an empty scratch directory}")
cd "$(dirname "$0")/.."
mkdir -p "$work"
if [[ ! -e "$work/shots" ]]; then
    ln -s "$PWD/atelier/shots" "$work/shots"
fi
[[ "$(realpath "$work/shots")" == "$PWD/atelier/shots" ]]
g++ -std=c++17 -O3 -fPIC -shared native/contacts.cpp -o "$work/contact.so"
stage() {
    blender -b -t "${THREADS:-4}" --python-exit-code 1 -P pattern/run.py -- "$work" "$@"
}
cuts=(11 19 28d 30b)
case "${2:-film}" in
    export)
        for cut in "${cuts[@]}"; do stage "$cut" --export "$work/fitted"; done ;;
    film)
        for cut in "${cuts[@]}"; do
            stage "$cut" --audit
            stage "$cut" --film
        done
        stage 28d --studio --spp 9 --folder studies
        python3 pattern/cut.py "$work" ;;
    prepare) ;;
    *) echo 'Expected film, prepare or export' >&2; exit 1 ;;
esac

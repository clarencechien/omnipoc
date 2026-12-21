#!/usr/bin/env bash
# From any directory: bash casting/make.sh /absolute/scratch/path test
set -euo pipefail

work=$(realpath -m "${1:?give a work directory}")
mode=${2:-test}
shift "$(( $# >= 2 ? 2 : $# ))"
cd "$(dirname "$0")/.."
mkdir -p "$work"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export MALLOC_CONF="${MALLOC_CONF:-narenas:4,background_thread:true,dirty_decay_ms:312,muzzy_decay_ms:0,thp:never,metadata_thp:disabled}"
threads=${THREADS:-4}
cast=(Bob Pony Lead Junior Senior Host)
shots=(11 19 28d 30b)

run_blender() {
    local script=$1
    shift
    "${BLENDER:-blender}" -b --factory-startup -t "$threads" --python-exit-code 1 -P "casting/$script.py" -- "$@"
}
motion() {
    run_blender capture "$work/motion"
    python3 casting/blocking.py "$work/motion"
}
require_motion() {
    if [[ ! -f "$work/motion/joints.json" ]]; then motion; fi
}
proofs() {
    mkdir -p "$work"/{faces,turns}
    for who in "${cast[@]}"; do
        run_blender viewer "$work/turns" "$who" 1.0 41 alpha front side back
        case "$who" in
            Bob)  poses=(soft:0 open:0 laugh:-28 cast) ;;
            Pony) poses=(soft:0 open:0 laugh:-27 cast) ;;
            *)    poses=(cast) ;;
        esac
        run_blender viewer "$work/faces" "$who" 2.85 66 portrait "${poses[@]}"
    done
    python3 casting/proofs.py "$work/turns" "$work/lineup" --turns "${cast[@]}"
    python3 casting/proofs.py "$work/faces" "$work/cast.jpg" --cast
    python3 casting/proofs.py "$work/faces" "$work/expression.jpg"
    python3 casting/proofs.py "$work/faces" "$work/smiles.jpg" --prior casting/ref/previous.webp
}
film() {
    require_motion
    python3 casting/deliver.py "$work" "$work/four.mp4" --threads "$threads" --blender "${BLENDER:-blender}" "$@"
}
audit() {
    require_motion
    python3 casting/blocking.py "$work/motion"
    run_blender inspect_body "$work"
    run_blender inspect_seats "$work"
    run_blender inspect_face "$work"
    run_blender study/temples "$work"
    run_blender inspect_lens "$work"
    run_blender key_fit "$work" --check
    run_blender inspect_hands "$work" 1 between trace cuffs laps layers
    run_blender inspect_hands "$work" 1 between trace cuffs laps layers editor
    run_blender inspect_toast "$work" 1 sew
    python3 casting/verify.py "$work" "$work/surface.json"
}
check() {
    python3 casting/verify.py "$work" "$work/quality.json" --movie "$work/four.mp4" "$@"
    python3 casting/compare.py "$work/four.mp4" "$work"
}
case "$mode" in
    test) python3 casting/test_casting.py ;;
    prepare) motion ;;
    still)
        require_motion
        shot=${1:-28d}
        frame=${2:-112}
        run_blender sequence "$work" "$shot" "$work/still" --proof --width 1280 --spp 10 --shutter 105 --frames "$frame" ;;
    faces) proofs ;;
    reactions) python3 casting/study/render.py "$work" "$work/reactions.mp4" --threads "$threads" "$@" ;;
    portraits) run_blender study/scene "$work/portraits" "$@" --solve "$work" --check ;;
    pack)
        run_blender study/scene "$work/portraits" --solve "$work" --cache-only
        python3 casting/rig_pack.py "$work/rigs-and-reactions.zip" --guides "$work/portraits/guides" ;;
    rigs) run_blender rigs "$work/rigs" "$@" --check ;;
    audit) audit ;;
    film) film "$@" ;;
    verify) check "$@" ;;
    export)
        require_motion
        if [[ $# -gt 0 ]]; then shots=("$@"); fi
        for shot in "${shots[@]}"; do
            run_blender export "$work" "$shot" "$work/scenes" --check
        done ;;
    all)
        python3 casting/test_casting.py
        motion
        proofs
        audit
        python3 casting/study/render.py "$work" "$work/reactions.mp4" --threads "$threads"
        film
        check ;;
    *)
        echo "Use test, prepare, still, faces, reactions, portraits, pack, rigs, audit, film, verify, export or all." >&2
        exit 1 ;;
esac

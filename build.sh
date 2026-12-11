#!/usr/bin/env bash
# VAIC build wrapper – runs the Blender pipeline in background mode.
#
# Phase 1 (architectural shell, models/VAIC_Shell.blend):
#   ./build.sh                     build shell, validate, render (default: --all)
#   ./build.sh --shell-only        generate models/VAIC_Shell.blend only
#   ./build.sh --validate          validate the shell (builds it first if missing)
#   ./build.sh --render            render the five Phase 1 views (builds it first if missing)
#   ./build.sh --verify-phase1     rebuild the shell in memory, compare its fingerprint (writes nothing)
#
# Phase 2 (furnished interior, models/VAIC_Furnished.blend; Phase 1 files untouched):
#   ./build.sh --furnished         furnished build, exports, validation, negative tests, renders
#   ./build.sh --furnished-build   generate models/VAIC_Furnished.blend and docs manifests
#   ./build.sh --export            FrameVR GLB + OpenSim COLLADA pilot exports with reimport checks
#   ./build.sh --furnished-validate  Phase 2 validation (docs/phase2_validation_report.md)
#   ./build.sh --negative-tests    Phase 1 and Phase 2 injected-defect tests
#   ./build.sh --furnished-render [--preview] [--only 04_x.png ...]   renders/phase2/
#
# Set BLENDER_BIN to override the Blender executable.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

DEFAULT_BLENDER="/home/chad/Applications/blender-4.5.17-linux-x64/blender"
BLENDER_BIN="${BLENDER_BIN:-$DEFAULT_BLENDER}"
BLEND="models/VAIC_Shell.blend"
FURNISHED="models/VAIC_Furnished.blend"
LOG_DIR="logs"
REQUIRED_VERSION="4.5"

usage() {
    sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'
}

die() { echo "build.sh: $*" >&2; exit 1; }

check_blender() {
    [[ -x "$BLENDER_BIN" ]] || die "Blender executable not found or not executable: $BLENDER_BIN"
    local version
    version="$("$BLENDER_BIN" --version 2>/dev/null | head -n1)"
    [[ "$version" == "Blender $REQUIRED_VERSION"* ]] || die "Blender $REQUIRED_VERSION required, found: ${version:-unknown} ($BLENDER_BIN)"
    echo "Using $version ($BLENDER_BIN)"
}

run_blender() {
    local log="$1"; shift
    mkdir -p "$LOG_DIR"
    "$BLENDER_BIN" --background --factory-startup --python-exit-code 1 "$@" 2>&1 | tee "$LOG_DIR/$log"
    return "${PIPESTATUS[0]}"
}

do_build() {
    echo "== Building architectural shell =="
    run_blender build.log --python scripts/build_vaic.py -- --build
}

ensure_model() {
    [[ -f "$BLEND" ]] || do_build
}

do_validate() {
    ensure_model
    echo "== Validating $BLEND =="
    run_blender validate.log "$BLEND" --python scripts/validate_model.py
}

do_render() {
    ensure_model
    echo "== Rendering presentation views =="
    run_blender render.log "$BLEND" --python scripts/build_vaic.py -- --render
}

do_verify_phase1() {
    echo "== Verifying the Phase 1 baseline fingerprint (dry run) =="
    run_blender verify_phase1.log --python scripts/build_vaic.py -- --verify-phase1
}

do_furnished_build() {
    echo "== Building furnished model =="
    run_blender furnished_build.log --python scripts/build_vaic.py -- --build-furnished
}

ensure_furnished() {
    [[ -f "$FURNISHED" ]] || do_furnished_build
}

do_export() {
    ensure_furnished
    echo "== Pilot exports (FrameVR / OpenSim) =="
    run_blender export.log "$FURNISHED" --python scripts/build_vaic.py -- --export-pilot
}

do_furnished_validate() {
    ensure_furnished
    echo "== Validating $FURNISHED =="
    run_blender furnished_validate.log "$FURNISHED" --python scripts/validate_phase2.py
}

do_negative() {
    ensure_model
    ensure_furnished
    echo "== Negative tests =="
    local s=0
    run_blender negative_phase1.log "$BLEND" --python tests/test_validator_negative.py || s=$?
    run_blender negative_phase2.log "$FURNISHED" --python tests/test_phase2_negative.py || s=$?
    return "$s"
}

do_furnished_render() {
    ensure_furnished
    echo "== Rendering renders/phase2 =="
    run_blender furnished_render.log "$FURNISHED" --python scripts/build_vaic.py -- --render-furnished "${RENDER_ARGS[@]}"
}

STEPS=()
RENDER_ARGS=()
if [[ $# -eq 0 ]]; then
    STEPS=(build validate render)
fi
while [[ $# -gt 0 ]]; do
    case "$1" in
        --shell-only) STEPS+=(build) ;;
        --validate)   STEPS+=(validate) ;;
        --render)     STEPS+=(render) ;;
        --all)        STEPS+=(build validate render) ;;
        --verify-phase1)      STEPS+=(verify_phase1) ;;
        --furnished)          STEPS+=(furnished_build export furnished_validate negative furnished_render) ;;
        --furnished-build)    STEPS+=(furnished_build) ;;
        --export)             STEPS+=(export) ;;
        --furnished-validate) STEPS+=(furnished_validate) ;;
        --negative-tests)     STEPS+=(negative) ;;
        --furnished-render)   STEPS+=(furnished_render) ;;
        --preview)            RENDER_ARGS+=(--preview) ;;
        --only)
            RENDER_ARGS+=(--only)
            shift
            while [[ $# -gt 0 && "$1" != --* ]]; do RENDER_ARGS+=("$1"); shift; done
            continue ;;
        -h|--help)    usage; exit 0 ;;
        *) usage; die "unknown option: $1" ;;
    esac
    shift
done

check_blender
status=0
for step in "${STEPS[@]}"; do
    case "$step" in
        build)              do_build ;;
        validate)           do_validate || status=$? ;;
        render)             do_render ;;
        verify_phase1)      do_verify_phase1 || status=$? ;;
        furnished_build)    do_furnished_build ;;
        export)             do_export || status=$? ;;
        furnished_validate) do_furnished_validate || status=$? ;;
        negative)           do_negative || status=$? ;;
        furnished_render)   do_furnished_render ;;
    esac
done

if [[ $status -ne 0 ]]; then
    echo "build.sh: a validation, export or negative-test step reported FAIL results (see docs/)" >&2
fi
exit "$status"

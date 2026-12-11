#!/usr/bin/env bash
# VAIC Phase 1 build wrapper – runs the Blender pipeline in background mode.
#
#   ./build.sh                 build shell, validate, render (default: --all)
#   ./build.sh --shell-only    generate models/VAIC_Shell.blend only
#   ./build.sh --validate      validate the model (builds it first if missing)
#   ./build.sh --render        render the five views (builds it first if missing)
#
# Set BLENDER_BIN to override the Blender executable.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

DEFAULT_BLENDER="/home/chad/Applications/blender-4.5.17-linux-x64/blender"
BLENDER_BIN="${BLENDER_BIN:-$DEFAULT_BLENDER}"
BLEND="models/VAIC_Shell.blend"
LOG_DIR="logs"
REQUIRED_VERSION="4.5"

usage() {
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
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

STEPS=()
if [[ $# -eq 0 ]]; then
    STEPS=(build validate render)
fi
while [[ $# -gt 0 ]]; do
    case "$1" in
        --shell-only) STEPS+=(build) ;;
        --validate)   STEPS+=(validate) ;;
        --render)     STEPS+=(render) ;;
        --all)        STEPS+=(build validate render) ;;
        -h|--help)    usage; exit 0 ;;
        *) usage; die "unknown option: $1" ;;
    esac
    shift
done

check_blender
status=0
for step in "${STEPS[@]}"; do
    case "$step" in
        build)    do_build ;;
        validate) do_validate || status=$? ;;
        render)   do_render ;;
    esac
done

if [[ $status -ne 0 ]]; then
    echo "build.sh: validation reported FAIL results (see docs/validation_report.md)" >&2
fi
exit "$status"

# Virtual Apparel Innovation Center (VAIC)

Procedural Blender model of the Virtual Apparel Innovation Center, a single-story university apparel design
learning facility for the University of Missouri ISLT 7888 Virtual Reality Instructional Design course.

Team: Chad Alessi; Cheyenne Staib, MS
Target platforms: FrameVR and OpenSim (platform runtime behavior is not yet tested)

**Current phase: Development Phase 1 – Architectural Shell.** Furnishings, garments, graphics, learning
activities and platform deployment are deferred until the shell has been reviewed and approved.

## Requirements

- Ubuntu Linux
- Blender 4.5 LTS (verified with 4.5.17) at `/home/chad/Applications/blender-4.5.17-linux-x64/blender`,
  or another 4.5.x build supplied through `BLENDER_BIN`

No other packages are required. The scripts run inside Blender's bundled Python.

## Usage

```bash
./build.sh                 # build, validate and render (same as --all)
./build.sh --shell-only    # generate models/VAIC_Shell.blend and the build manifests
./build.sh --validate      # run automated validation (builds the model first if it is missing)
./build.sh --render        # render the five views (builds the model first if it is missing)

BLENDER_BIN=/path/to/blender-4.5/blender ./build.sh --shell-only
VAIC_RENDER_PERCENT=40 ./build.sh --render   # quick low-resolution preview renders
```

The validator's own detection ability is checked by injecting defects in memory (the model is not modified):

```bash
/home/chad/Applications/blender-4.5.17-linux-x64/blender -b models/VAIC_Shell.blend --factory-startup \
    --python tests/test_validator_negative.py
```

Options can be combined (for example `./build.sh --shell-only --validate`). `build.sh` refuses to run with a
Blender version other than 4.5, and exits non-zero when validation reports any FAIL. Logs are written to `logs/`.
Rendering takes about 10–15 minutes on a laptop (EEVEE).

## Repository layout

| Path | Purpose |
|---|---|
| `reference/` | Original blueprint PDF, coordinate CSV and floor plan preview (never modified) |
| `config/environment.json` | Building parameters, CSV type→role map, collections, site elements, cameras, lighting, render and validation settings |
| `config/materials.json` | Material palette (sRGB) and per-role/per-object face assignment rules |
| `config/coordinate_corrections.json` | Reviewed corrections applied to the CSV at build time, plus documented inconsistencies |
| `scripts/build_vaic.py` | Entry point: `--build`, `--render`, `--report` |
| `scripts/architecture.py` | Walls, floors, roof, ceiling, openings, door pockets, frames, glazing, site and accents |
| `scripts/materials.py` | Principled BSDF materials and face-level assignment |
| `scripts/cameras.py`, `scripts/lighting.py` | Camera rig, sun, world and color management |
| `scripts/render_views.py` | Per-view visibility (roof/ceiling hidden, door state, plan section cut, plan labels) |
| `scripts/validate_model.py` | Automated validation (PASS / FAIL / WARNING / NOT TESTED) |
| `scripts/vaic_utils.py`, `scripts/report.py` | CSV parsing, geometry primitives, build report |
| `models/VAIC_Shell.blend` | Generated model (doors closed) |
| `renders/` | Five architectural renderings + `render_manifest.json` |
| `docs/` | Development plan, build report, validation report, coordinate change log, JSON manifests |

## How the model is generated

1. The CSV is parsed and each row's `object_type` is mapped to an architectural role. Furnishing rows are
   reported as deferred.
2. Reviewed corrections from `config/coordinate_corrections.json` are applied in memory. Every change is
   written to `docs/coordinate_changes.csv`.
3. Each scheduled element becomes one object named with its identifier (`S02`, `D01`, `W03-INFILL`, ...).
   Openings are genuine gaps between wall segments. Circular openings are cut into square infill meshes.
4. Sliding door panels are independent objects that travel into concealed pocket cavities cut into the host
   wall. Their open and closed positions are stored as custom properties.
5. Materials, cameras and lighting are added and the model is saved. Generation is deterministic: the build
   manifest records a geometry fingerprint that must stay the same across rebuilds.

## Coordinate system

The origin is the southwest exterior floor corner, with +X east, +Y north and +Z up. The finished floor is at
Z = 0. When placing the model in a platform, add the assigned plot origin to all coordinates.

## Collections

`VAIC_Shell` contains `VAIC_01_Floors`, `VAIC_02_Exterior_Walls`, `VAIC_03_Interior_Partition`,
`VAIC_04_Door_Headers`, `VAIC_05_Door_Panels`, `VAIC_06_Door_Frames`, `VAIC_07_Window_Frames`,
`VAIC_08_Window_Glazing`, `VAIC_09_Ceiling`, `VAIC_10_Roof`, `VAIC_11_Site_Circulation` and `VAIC_12_Accents`.
`VAIC_Context` (render ground plane) and `VAIC_Presentation` (cameras, sun) are not part of the shell.

## Status

See `docs/build_report.md` and `docs/validation_report.md`. Phase 2 must not begin until the architectural
shell has been reviewed and approved.

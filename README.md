# Virtual Apparel Innovation Center (VAIC)

Procedural Blender model of the Virtual Apparel Innovation Center, a single-story university apparel design
learning facility for the University of Missouri ISLT 7888 Virtual Reality Instructional Design course.

Team: Chad Alessi; Cheyenne Staib, MS
Target platforms: FrameVR and OpenSim (platform runtime behavior is NOT TESTED)

**Current phase: Development Phase 2 – Interior development (submitted for review).** Phase 2 extends the
Phase 1 pipeline into a furnished model, `models/VAIC_Furnished.blend`, with preliminary FrameVR and OpenSim
exports. The validated Phase 1 shell, `models/VAIC_Shell.blend`, is preserved unchanged. Final CLO garments,
instructional content, assessments, live deployment and runtime interactions are out of scope.

## Requirements

- Ubuntu Linux
- Blender 4.5 LTS (verified with 4.5.17) at `/home/chad/Applications/blender-4.5.17-linux-x64/blender`,
  or another 4.5.x build supplied through `BLENDER_BIN`

No other packages are required. The scripts run inside Blender's bundled Python. `scripts/phase2_report.py`
also runs under plain `python3`.

## Usage

Phase 1 (architectural shell):

```bash
./build.sh                    # build, validate and render the shell (same as --all)
./build.sh --shell-only       # regenerate models/VAIC_Shell.blend (overwrites the Phase 1 baseline!)
./build.sh --validate         # validate the shell
./build.sh --render           # render the five Phase 1 views
./build.sh --verify-phase1    # rebuild the shell in memory and compare its fingerprint (writes nothing)
```

Phase 2 (furnished interior):

```bash
./build.sh --furnished            # build, export, validate, negative tests and final renders
./build.sh --furnished-build      # models/VAIC_Furnished.blend + inventory, anchor and garment manifests
./build.sh --export               # FrameVR GLB + OpenSim COLLADA pilot exports with reimport verification
./build.sh --furnished-validate   # docs/phase2_validation_report.md (exit 1 on any FAIL)
./build.sh --negative-tests       # Phase 1 and Phase 2 injected-defect tests
./build.sh --furnished-render --preview                          # 40% preview renders
./build.sh --furnished-render --only 06_Lecture_Studio_Front.png # one full-resolution view
python3 scripts/phase2_report.py  # regenerate docs/phase2_build_report.md from the manifests
```

`build.sh` refuses to run with a Blender version other than 4.5 and exits non-zero when validation, export
verification or a negative test reports FAIL. Logs are written to `logs/`. The furnished build takes about
10 s. Final renders take about 3 minutes per view with EEVEE on a laptop.

## Repository layout

| Path | Purpose |
|---|---|
| `reference/` | Original blueprint PDF, coordinate CSV and floor plan preview (never modified) |
| `config/environment.json` | Phase 1 building parameters, roles, collections, cameras, lighting, render and validation settings |
| `config/materials.json`, `config/materials_phase2.json` | Shell and interior material palettes (sRGB) |
| `config/coordinate_corrections.json` | Phase 1 reviewed CSV corrections |
| `config/phase2.json` | Phase 2: architecture options (ramps, ceiling mode), Phase 2 corrections, facings, stations, signage content, anchors, lighting, cameras, navigation, validation and export settings |
| `scripts/build_vaic.py` | Entry point (`--build`, `--render`, `--verify-phase1`, `--build-furnished`, `--render-furnished`, `--export-pilot`) |
| `scripts/architecture.py` | Shell generator (Phase 2 options: ramps, `roof_underside` ceiling mode) |
| `scripts/furnished.py` | Phase 2 orchestrator: shell + interior, navigation, manifests, protected save |
| `scripts/furniture.py`, `scripts/meshkit.py` | Parametric low-poly furniture generators and the mesh/UV kit |
| `scripts/lecture_studio.py`, `scripts/garment_laboratory.py` | Lecture studio (media board) and laboratory stations S1–S4 / collaboration area |
| `scripts/mannequins.py` | Shared mannequin and pedestal meshes; garment placeholders G01–G06 |
| `scripts/signage.py` | Signage/display texture generation (Workbench typography) and replaceable display materials |
| `scripts/interaction_anchors.py`, `scripts/interior_lighting.py` | Interaction anchors; fixtures and render-only lights |
| `scripts/navigation.py` | Height-aware avatar-probe grid, route widths, `__nm` navmesh |
| `scripts/export_platforms.py` | FrameVR/OpenSim pilot exports, physics proxies, reimport verification, export report |
| `scripts/validate_model.py`, `scripts/validate_phase2.py` | Phase 1 and Phase 2 validators (PASS / FAIL / WARNING / NOT TESTED) |
| `scripts/report.py`, `scripts/phase2_report.py` | Build reports |
| `tests/` | Injected-defect tests for both validators |
| `assets/signage/generated/` | Generated sign/display textures (also packed in the furnished blend) |
| `models/VAIC_Shell.blend` | Phase 1 baseline (protected) |
| `models/VAIC_Furnished.blend` | Phase 2 furnished model |
| `renders/`, `renders/phase2/` | Phase 1 and Phase 2 Blender presentation renders (not platform screenshots) |
| `exports/framevr/pilot/`, `exports/opensim/pilot/` | Preliminary platform exports |
| `docs/` | Reports, coordinate change log, inventory, anchor and garment manifests, JSON results |

## How the furnished model is generated

1. The CSV is parsed. Phase 1 and then Phase 2 corrections are applied in memory, and every change is logged
   with its phase in `docs/coordinate_changes.csv`.
2. Sign and display textures are generated, and the refined shell is built: ramps added, redundant ceiling
   planes removed.
3. Every CSV furnishing row is built by a parametric generator that fills the row's bounding box exactly.
   Repeated items share mesh datablocks. Station accessories, signs, mannequins, garment placeholders,
   fixtures and anchors follow from `config/phase2.json`.
4. Navigation is analyzed with the doors open and the navmesh is generated. The model is saved; the script
   refuses to write to the Phase 1 file. Inventory, anchor, garment and build manifests are then written.

## Coordinate system and facing

The origin is the southwest exterior floor corner, with +X east, +Y north and +Z up. The finished floor is at
Z = 0 and site grade at Z −0.2.

Facing yaw is N 0°, W 90°, S 180°, E −90°. Asset fronts are local +Y. For desks and workstations, facing is
the direction the user looks. For displays and signs it is the face normal.

Each platform uses a different origin:
- FrameVR exports are shifted so the exterior spawn point (8, −8, −0.2) becomes the GLB origin.
- OpenSim exports keep world meters. Rez offsets are listed in `docs/phase2_export_manifest.json`.

## Collections

The shell uses the Phase 1 collections in `VAIC_Shell`, without `VAIC_09_Ceiling` in the furnished model.
`VAIC_Interior` contains `VAIC_20_Lecture_Furniture`, `VAIC_21_Media_Displays`, `VAIC_22_Laboratory_Stations`,
`VAIC_23_Collaboration`, `VAIC_24_Mannequins`, `VAIC_25_Signage`, `VAIC_26_Light_Fixtures`,
`VAIC_28_Interaction_Anchors` and `VAIC_29_Garment_Placeholders`.

`VAIC_27_Navigation` holds the navmesh, which is hidden in renders. Render-only lights are in
`VAIC_Render_Lights` under `VAIC_Presentation` and are never exported.

## Status

Phase 2 reports:
- `docs/phase2_build_report.md`
- `docs/phase2_validation_report.md`
- `docs/phase2_export_report.md`

Inventories and manifests:
- `docs/furniture_inventory.csv`
- `docs/interaction_anchor_manifest.json`
- `docs/garment_asset_manifest.csv`

FrameVR and OpenSim functionality remains NOT TESTED until it is verified on those platforms with authorized
access. Development stops after Phase 2 for review.

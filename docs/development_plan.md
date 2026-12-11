# VAIC Development Phase 1 – Architectural Shell: Development Plan

Project: Virtual Apparel Innovation Center (VAIC)
Course: University of Missouri ISLT 7888 – Virtual Reality Instructional Design
Team: Chad Alessi; Cheyenne Staib, MS
Target platforms: FrameVR, OpenSim (runtime behavior is **not** tested in this phase)
Toolchain: Blender 4.5.17 LTS (`/home/chad/Applications/blender-4.5.17-linux-x64/blender`), background mode, Python API

## 1. Scope

In scope (Phase 1):

- Architectural shell generated procedurally from `reference/VAIC_Build_Coordinates.csv`
- Floors, four exterior walls, interior partition, door headers, flat roof, ceiling
- Three genuine doorway openings (main entrance D01, interior connector D02, emergency exit D03)
- Two rectangular windows (W01, W02) and two circular windows (W03, W04) as genuine wall openings
- Window frames, window glazing, door frames, independent sliding door panels with concealed wall pockets
- Exterior entrance walkway and emergency exit landing
- Materials, architectural lighting, five renderings, automated validation, documentation

Out of scope (deferred to later phases, pending approval of this shell):

- Interior furnishings, garment models, mannequins, displays, signage, instructional graphics
- Learning activities, interactivity scripting, FrameVR/OpenSim export and deployment

## 2. Reference inspection summary

| Reference | Role |
|---|---|
| `VAIC_Build_Coordinates.csv` | Primary source of dimensions and placement (94 data rows; 35 architectural, 59 furnishing rows deferred) |
| `VAIC_Architectural_Blueprint.pdf` | Design intent: datums, opening schedule, door travel, material palette |
| `VAIC_Floor_Plan_Preview.png` | Plan organization, walkway and landing extents |

Key datums (blueprint A02): finished floor Z = 0.00, slab underside Z = −0.20, ceiling underside Z = 4.50,
roof top Z = 4.70, rectangular sill Z = 2.00, circular sill Z = 1.90, all window centers Z = 2.80.

Inconsistencies found during inspection (resolved in `config/coordinate_corrections.json` and reported in
`docs/coordinate_changes.csv`):

1. Exterior corner overlaps: `WEST`/`EAST` (Y 0–16) overlap `S01`, `S03`, `N01`, `N05` at all four corners.
2. Partition overlaps: `P01` (Y 0–7) overlaps `S02`; `P02` (Y 9–16) overlaps `N03`.
3. Door travel: the scheduled slide offsets place open panels inside solid wall segments (`S02`, `P02`).
   The blueprint directs "model a pocket", so concealed pocket cavities are cut into the host walls.
4. The ceiling, walkway, landing, door frames and window frames are not scheduled; they are generated as
   documented supplemental or derived elements.
5. Blueprint elevations show two-leaf doors; the CSV schedules a single 2.0 m panel per door. The CSV governs.

## 3. Architecture of the build system

```
build.sh                    CLI wrapper (--shell-only | --validate | --render | --all)
config/environment.json     building parameters, CSV type→role map, collections, site, cameras, lighting, render, validation
config/materials.json       material palette (sRGB) and per-role / per-object face assignment rules
config/coordinate_corrections.json   reviewed corrections applied to the raw CSV + documented inconsistencies
scripts/build_vaic.py       entry point: build / render / report modes
scripts/vaic_utils.py       config + CSV parsing, corrections, geometry primitives
scripts/architecture.py     shell construction (boxes, circular infill, frames, glazing, pockets, site, accents)
scripts/materials.py        Principled BSDF materials and face-level assignment
scripts/cameras.py          architectural camera rig
scripts/lighting.py         world, sun and color management
scripts/render_views.py     per-view visibility profiles (roof/ceiling hidden, door state, plan section cut)
scripts/validate_model.py   automated validation → docs/validation_report.md
scripts/report.py           build report generation (pure Python)
```

Design rules:

- Deterministic: no randomness; geometry is fully derived from CSV + JSON configuration. A geometry
  fingerprint (SHA-256 of rounded world-space vertices) is recorded for reproducibility checks.
- The CSV is parsed dynamically; rows are classified by `object_type` via `schedule_type_roles`.
  Unrecognized types are reported as deferred rather than silently dropped.
- Corrections are explicit, reviewed overrides – the raw CSV is never modified.
- Every object keeps its architectural identifier as the object name (e.g. `S02`, `D01`, `W03-INFILL`) and
  carries custom properties (`vaic_id`, `vaic_role`, `vaic_room`, `vaic_source`, schedule line).
- Object origins are at element centers; transforms have unit scale and zero rotation.
- Materials use plain Principled BSDF parameters so they survive future glTF/COLLADA export.

## 4. Construction approach

| Element | Method |
|---|---|
| Floors, roof, walls, headers | Axis-aligned boxes from corrected CSV centers/sizes |
| Rectangular windows | Opening formed by scheduled wall segments; black frame ring + center mullion; two glazing panes |
| Circular windows | `W0x-INFILL` built as square-minus-circle mesh (64 segments); annular frame; disc glazing |
| Door panels | Separate objects; glass inset with black metal stile; open/closed positions stored as properties |
| Door pockets | Exact boolean cavity in the host wall (0.17 m cavity, 0.04 m skins) sized for 2.2 m travel |
| Door frames | U-shaped casings on both wall faces; main entrance exterior casing in gold accent |
| Ceiling | Downward-facing finish planes at Z = 4.50 per room (clear interior footprint) |
| Roof | Independent slab, Z 4.50–4.70, own collection; charcoal fascia edge |
| Site | Walkway (D01) and landing (D03) slabs flush with finished floor |
| Accents | Gold reveal band on all façades at Z 4.05–4.15 |

## 5. Rendering plan

EEVEE (Blender 4.5 "EEVEE Next") with laptop-appropriate samples; Cycles CPU fallback configured.
Five views: front (south) exterior, aerial, north exterior, orthographic floor plan (roof and ceiling hidden,
section cut at 2.4 m, doors open), and aerial cutaway (roof and ceiling hidden, doors open).

## 6. Validation plan

Automated checks classified PASS / FAIL / WARNING / NOT TESTED:

- Schedule conformance; overall, room, wall, floor, ceiling and roof dimensions
- Doorway clear width/height and ray-cast obstruction tests in open and closed states
- Window openings are genuine (ray tests with glazing excluded; circular shape verified at corners)
- Door panel independence; mesh validity (manifold, normals, degenerate/duplicate geometry)
- Volumetric overlap detection (closed and open door states)
- Avatar-scale circulation (0.3 m radius flood fill at three heights) for entrance, connector and exit routes
- FrameVR / OpenSim runtime behavior and exports: NOT TESTED in this phase

## 7. Exit criteria

Phase 1 is complete when the model, renders and reports exist, validation has no FAIL results, and the
shell has been reviewed and approved by the project team. No furnishing work begins before approval.

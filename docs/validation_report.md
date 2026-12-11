# VAIC Development Phase 1 – Validation Report

Project: Virtual Apparel Innovation Center – Development Phase 1 - Architectural Shell  
Model: `models/VAIC_Shell.blend`  
Validator: `scripts/validate_model.py` on Blender 4.5.17 LTS  
Generated: 2026-12-10T23:48:47+00:00 (runtime 1.4 s)

## Summary

| PASS | FAIL | WARNING | NOT TESTED |
|---|---|---|---|
| 65 | 0 | 2 | 7 |

**Result: no FAIL results.** The architectural shell meets the automated Phase 1 criteria and is ready for team review.

Classification: PASS = requirement met within tolerance; FAIL = requirement not met; WARNING = met in Blender but needs attention downstream; NOT TESTED = outside what this phase can verify.

Dimensional tolerance ±0.005 m. Circulation uses a 0.1 m grid and a 0.6 m diameter avatar probe at heights [0.3, 1.0, 1.7] m.


## Environment

| Status | Check | Detail |
|---|---|---|
| PASS | Blender version | Running 4.5.17 LTS; required 4.5.x |
| PASS | Model file | Validated VAIC_Shell.blend |

## Schedule conformance

| Status | Check | Detail |
|---|---|---|
| PASS | Architectural CSV rows present as named objects | 35/35 scheduled architectural identifiers present |
| PASS | Object names retain architectural identifiers | Every object name equals its vaic_id |
| PASS | Objects organized in role collections | 50 objects in 12 collections |
| PASS | Object extents match corrected schedule (doors closed) | 31 objects within ±0.005 m of corrected CSV extents |

## Dimensions

| Status | Check | Detail |
|---|---|---|
| PASS | Overall building length × depth (exterior wall faces) | 24.000 × 16.000 m, SW exterior corner at (0.000, 0.000) |
| PASS | Floor slab footprint | 24.000 × 16.000 m |
| PASS | Overall height (slab underside to roof top) | Z -0.200 to 4.700 = 4.900 m |
| PASS | 01 Lecture Studio gross dimensions | 10.000 × 16.000 m (floor F01) |
| PASS | 01 Lecture Studio clear interior (ray-measured) | 9.625 × 15.500 m clear; floor area 149.2 m² (gross 160 m²) |
| PASS | 02 Garment Evaluation Laboratory gross dimensions | 14.000 × 16.000 m (floor F02) |
| PASS | 02 Garment Evaluation Laboratory clear interior (ray-measured) | 13.625 × 15.500 m clear; floor area 211.2 m² (gross 224 m²) |
| PASS | Wall thickness (walls, infill, headers) | 25/25 wall elements are 0.25 m thick |
| PASS | Interior partition centerline | Partition segments P01, P02 centered at X = [10.0] |
| PASS | Exterior walls lie inside the footprint | All exterior wall elements within 0–24 × 0–16 m |

## Elevations

| Status | Check | Detail |
|---|---|---|
| PASS | F01 finished floor and slab | Top Z = 0.000, underside Z = -0.200, thickness 0.200 m |
| PASS | F02 finished floor and slab | Top Z = 0.000, underside Z = -0.200, thickness 0.200 m |
| PASS | LAND-01 flush with finished floor | Emergency exit landing: top Z = 0.000 (step-free threshold at D03) |
| PASS | WALK-01 flush with finished floor | Exterior entrance walkway: top Z = 0.000 (step-free threshold at D01) |
| PASS | Walls bear on finished floor and stop at ceiling datum | All wall elements within Z 0.00–4.50 |

## Ceiling

| Status | Check | Detail |
|---|---|---|
| PASS | Wall top elevation | Maximum wall top Z = 4.500 m |
| PASS | 01 Lecture Studio clear ceiling height | Vertical ray from finished floor hits CEIL-LEC at Z = 4.500 m |
| PASS | 02 Garment Evaluation Laboratory clear ceiling height | Vertical ray from finished floor hits CEIL-LAB at Z = 4.500 m |
| PASS | Ceiling finish faces downward | 2 ceiling planes, normals −Z |

## Roof

| Status | Check | Detail |
|---|---|---|
| PASS | Roof slab extents | R01: 24.00 × 16.00 m, Z 4.500–4.700 |
| PASS | Roof independent of building (not merged) | R01 is a standalone object in VAIC_10_Roof with its own mesh; can be hidden/removed |

## Ceiling

| Status | Check | Detail |
|---|---|---|
| WARNING | Ceiling planes coincide with roof underside | CEIL-* planes are coplanar with the R01 underside at Z = 4.50 (blueprint datum). Both surfaces use VAIC_Ceiling_White so no visible artifact in Blender; confirm no z-fighting in FrameVR/OpenSim or drop the ceiling planes on export. |

## Doors

| Status | Check | Detail |
|---|---|---|
| PASS | Three sliding door panels | Found ['D01', 'D02', 'D03'] |
| PASS | D01 independent object | Main entrance: standalone object, own mesh, origin at panel center, slide +2.2 m X, pocket host S02 |
| PASS | D02 independent object | Interior connector: standalone object, own mesh, origin at panel center, slide +2.2 m Y, pocket host P02 |
| PASS | D03 independent object | Emergency exit: standalone object, own mesh, origin at panel center, slide -2.2 m X, pocket host S02 |
| PASS | D01 clear opening size | Clear width 2.000 m, clear height 3.000 m (header underside) |
| PASS | D01 opening unobstructed when open | 99/99 through-rays clear across the full 2.00 × 3.00 m opening (all doors open; frames, walls, panels tested) |
| PASS | D01 closed panel fills opening | 99/99 through-rays intercepted by the closed panel |
| PASS | D02 clear opening size | Clear width 2.000 m, clear height 3.000 m (header underside) |
| PASS | D02 opening unobstructed when open | 99/99 through-rays clear across the full 2.00 × 3.00 m opening (all doors open; frames, walls, panels tested) |
| PASS | D02 closed panel fills opening | 99/99 through-rays intercepted by the closed panel |
| PASS | D03 clear opening size | Clear width 2.000 m, clear height 3.000 m (header underside) |
| PASS | D03 opening unobstructed when open | 99/99 through-rays clear across the full 2.00 × 3.00 m opening (all doors open; frames, walls, panels tested) |
| PASS | D03 closed panel fills opening | 99/99 through-rays intercepted by the closed panel |

## Windows

| Status | Check | Detail |
|---|---|---|
| PASS | Rectangular window count | 2 rectangular windows |
| PASS | Circular window count | 2 circular windows |
| PASS | W01 genuine rectangular opening | 63/63 rays pass the wall (glazing/frame excluded); measured 2.400 × 1.600 m, sill Z = 2.000, head Z = 3.600 |
| PASS | W01 frame and glazing installed in opening | W01 glazing intercepts the opening ray; W01-FRAME present |
| PASS | W02 genuine rectangular opening | 63/63 rays pass the wall (glazing/frame excluded); measured 2.400 × 1.600 m, sill Z = 2.000, head Z = 3.600 |
| PASS | W02 frame and glazing installed in opening | W02 glazing intercepts the opening ray; W02-FRAME present |
| PASS | W03 genuine circular opening | 49/49 interior rays pass the wall; 4/4 corner rays blocked by W03-INFILL |
| PASS | W03 circular opening diameter | Radial rays (16) measure Ø 1.799–1.799 m (64-segment polygon), sill Z = 1.900 |
| PASS | W03 frame and glazing installed in opening | W03 glazing intercepts the opening ray; W03-FRAME present |
| PASS | W04 genuine circular opening | 49/49 interior rays pass the wall; 4/4 corner rays blocked by W04-INFILL |
| PASS | W04 circular opening diameter | Radial rays (16) measure Ø 1.799–1.799 m (64-segment polygon), sill Z = 1.900 |
| PASS | W04 frame and glazing installed in opening | W04 glazing intercepts the opening ray; W04-FRAME present |

## Mesh validity

| Status | Check | Detail |
|---|---|---|
| PASS | Closed manifold solids, outward normals, no degenerate/duplicate/loose geometry | 51/51 meshes clean (3 intentional open surfaces: ceilings, ground) |
| PASS | Point contacts between shells within one object | Circular infill corner pieces meet only at the four circle/square tangent points (CSV circle diameter equals infill size); each piece is a closed manifold shell: W03-INFILL (8 coincident vertex pairs between 4 separate shells); W04-INFILL (8 coincident vertex pairs between 4 separate shells) |
| PASS | Every face has an assigned material | All faces reference valid material slots |

## Overlaps

| Status | Check | Detail |
|---|---|---|
| PASS | No unintended volumetric overlap (doors closed) | 48 solids; 20 bounding-box-adjacent pairs sampled at ≤0.05 m; no shared volume (contacts are face-to-face only) |
| PASS | No unintended volumetric overlap (doors open) | 48 solids; 20 bounding-box-adjacent pairs sampled at ≤0.05 m; no shared volume (contacts are face-to-face only) |

## Circulation

| Status | Check | Detail |
|---|---|---|
| PASS | Exterior-to-interior circulation | Walkway → D01 → Lecture studio (only D01 open): reachable by a 0.6 m wide avatar probe (heights [0.3, 1.0, 1.7] m); path length 10.0 m |
| PASS | Lecture-to-laboratory circulation | Lecture studio → D02 → Laboratory (only D02 open): reachable by a 0.6 m wide avatar probe (heights [0.3, 1.0, 1.7] m); path length 12.0 m |
| PASS | Emergency exit accessibility | Laboratory → D03 → Emergency landing (only D03 open): reachable by a 0.6 m wide avatar probe (heights [0.3, 1.0, 1.7] m); path length 10.9 m |
| PASS | Full building route | Walkway → Lecture → Laboratory → Emergency landing (all doors open): reachable by a 0.6 m wide avatar probe (heights [0.3, 1.0, 1.7] m); path length 16.3 m |
| PASS | Closed panels block passage | With all three doors closed the interior is sealed from the exterior |
| PASS | Laboratory floor coverage to emergency exit | 19370/19370 unobstructed laboratory cells reach LAND-01 via D03; longest exit travel 20.9 m (empty shell; informational, no code compliance asserted) |
| PASS | Emergency landing serves D03 | LAND-01 spans X 19.50–22.50 (opening 20.00–22.00), depth 2.00 m (min 1.5 m), flush with Z = 0 |
| PASS | Entrance walkway serves D01 | WALK-01 spans X 3.25–6.75 (opening 4.00–6.00), depth 3.00 m, flush with Z = 0 |
| WARNING | Site ground to walkway/landing edge | The render context ground plane is 0.20 m below the walkway and landing edges (exposed slab plinth). The site grade is not part of the shell; set grade or ramps during platform import. |

## Not tested

| Status | Check | Detail |
|---|---|---|
| NOT TESTED | FrameVR runtime behavior | Model has not been imported into FrameVR in Phase 1. |
| NOT TESTED | OpenSim runtime behavior | Model has not been imported into OpenSim in Phase 1. |
| NOT TESTED | GLB / COLLADA export of the shell | Export is a later-phase deliverable (exporters verified separately). |
| NOT TESTED | Interactive door scripting | Door panels carry open/closed metadata only; no platform scripts exist yet. |
| NOT TESTED | Platform avatar collision and physics | Circulation verified only with a geometric avatar probe in Blender. |
| NOT TESTED | Real-time performance budgets | Triangle/material budgets per platform not yet defined. |
| NOT TESTED | Building-code compliance | Concept drawing per blueprint; not a construction or code-compliance model. |

## Scope statement

FrameVR and OpenSim runtime functionality has not been tested. All results describe the Blender model only.

# VAIC Development Phase 2 – Validation Report

Model: `models/VAIC_Furnished.blend`  
Validator: `scripts/validate_phase2.py` on Blender 4.5.17 LTS  
Generated: 2026-12-11T20:46:53+00:00 (runtime 5.5 s)

## Summary

| PASS | FAIL | WARNING | NOT TESTED |
|---|---|---|---|
| 343 | 0 | 1 | 10 |

**Result: no FAIL results.** The furnished model meets the automated Phase 2 criteria; WARNING items are documented exceptions for review.

Classification: PASS = requirement met within tolerance; FAIL = not met; WARNING = met in Blender or retained from the schedule but needs a design decision or downstream attention; NOT TESTED = outside what Blender can verify (platform runtime).

Tolerances: dimensions ±0.005 m, placement ±0.03 m. Circulation uses a 0.1 m height-aware grid and a 0.6 m avatar; route width = narrowest corridor on the widest route.

## Warnings (documented exceptions)

- **Media board – Window obstruction:** Viewed from the seating, the board (CSV center X 5.00, 4.90 m wide incl. bezel) screens W01 48% of width x 100% of height; W02 48% of width x 100% of height. It stands 1.20 m clear of the north wall, so daylight passes around it. Scheduled position retained; relocating windows or the board is a design decision for review.


## Environment

| Status | Check | Detail |
|---|---|---|
| PASS | Blender version | Running 4.5.17 LTS; required 4.5.x |
| PASS | Model file | Validated VAIC_Furnished.blend |
| PASS | Phase 1 baseline and references unchanged | models/VAIC_Shell.blend, Phase 1 renders, Phase 1 configs and reference/ match Git HEAD |

## Shell regression: Schedule conformance

| Status | Check | Detail |
|---|---|---|
| PASS | Architectural CSV rows present as named objects | 35/35 scheduled architectural identifiers present |
| PASS | Object names retain architectural identifiers | Every object name equals its vaic_id |
| PASS | Objects organized in role collections | 50 objects in 11 collections |
| PASS | Object extents match corrected schedule (doors closed) | 31 objects within ±0.005 m of corrected CSV extents |

## Shell regression: Dimensions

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

## Shell regression: Elevations

| Status | Check | Detail |
|---|---|---|
| PASS | F01 finished floor and slab | Top Z = 0.000, underside Z = -0.200, thickness 0.200 m |
| PASS | F02 finished floor and slab | Top Z = 0.000, underside Z = -0.200, thickness 0.200 m |
| PASS | LAND-01 flush with finished floor | Emergency exit landing: top Z = 0.000 (step-free threshold at D03) |
| PASS | RAMP-01 flush with finished floor | Main entrance access ramp: top Z = 0.000 (step-free threshold at WALK-01) |
| PASS | RAMP-02 flush with finished floor | Emergency exit access ramp: top Z = 0.000 (step-free threshold at LAND-01) |
| PASS | WALK-01 flush with finished floor | Exterior entrance walkway: top Z = 0.000 (step-free threshold at D01) |
| PASS | Walls bear on finished floor and stop at ceiling datum | All wall elements within Z 0.00–4.50 |

## Shell regression: Doors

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

## Shell regression: Windows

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

## Shell regression: Mesh validity

| Status | Check | Detail |
|---|---|---|
| PASS | Closed manifold solids, outward normals, no degenerate/duplicate/loose geometry | 50/50 meshes clean (0 intentional open surfaces: ceilings, ground) |
| PASS | Point contacts between shells within one object | Circular infill corner pieces meet only at the four circle/square tangent points (CSV circle diameter equals infill size); each piece is a closed manifold shell: W03-INFILL (8 coincident vertex pairs between 4 separate shells); W04-INFILL (8 coincident vertex pairs between 4 separate shells) |
| PASS | Every face has an assigned material | All faces reference valid material slots |

## Architecture: ceiling/roof

| Status | Check | Detail |
|---|---|---|
| PASS | Redundant ceiling planes removed | No CEIL-* planes; the R01 underside is the finished ceiling |
| PASS | Lecture clear ceiling height | Upward ray from the floor hits the R01 underside at Z = 4.500 m, face normal -Z, material VAIC_Ceiling_White |
| PASS | Lab clear ceiling height | Upward ray from the floor hits the R01 underside at Z = 4.500 m, face normal -Z, material VAIC_Ceiling_White |
| PASS | Roof (with ceiling finish) independently hideable | R01 is one standalone object in VAIC_10_Roof; hiding it removes roof and ceiling together for plan/cutaway views |
| PASS | No coplanar same-facing overlapping faces (z-fighting) | Checked 184 solid meshes; no overlapping coplanar faces with the same orientation |

## Architecture: ramps

| Status | Check | Detail |
|---|---|---|
| PASS | RAMP-01 dimensions | Rise 0.200 m, run 3.000 m, width 2.500 m (required 0.20 / 3.00 / 2.50) |
| PASS | RAMP-01 slope | Slope 0.0667 (1:15.0); limit 1:12 |
| PASS | RAMP-01 connects grade to WALK-01 / D01 | Top edge at Y -3.00, Z 0.00 meets WALK-01 edge (Y -3.00, Z 0.00); foot at site grade Z -0.20; width X 3.75-6.25 spans the D01 opening X 4.00-6.00 and lies within WALK-01 |
| PASS | RAMP-02 dimensions | Rise 0.200 m, run 3.000 m, width 2.500 m (required 0.20 / 3.00 / 2.50) |
| PASS | RAMP-02 slope | Slope 0.0667 (1:15.0); limit 1:12 |
| PASS | RAMP-02 connects grade to LAND-01 / D03 | Top edge at Y -2.00, Z 0.00 meets LAND-01 edge (Y -2.00, Z 0.00); foot at site grade Z -0.20; width X 19.75-22.25 spans the D03 opening X 20.00-22.00 and lies within LAND-01 |

## Inventory: lecture studio

| Status | Check | Detail |
|---|---|---|
| PASS | Two-person student desks | 6 found (L11, L12, L13, L14, L15, L16) |
| PASS | Student chairs | 12 found (LC11, LC12, LC21, LC22, LC31, LC32, LC41, LC42, LC51, LC52, LC61, LC62) |
| PASS | Instructor desk | 1 found (L03) |
| PASS | Instructor chair | 1 found (L04) |
| PASS | Podium | 1 found (L02) |
| PASS | Lecture mannequins | 2 found (L21, L22) |
| PASS | Bookshelves | 2 found (L23, L24) |
| PASS | Plants | 2 found (L25, L26) |
| PASS | Poster frames | 4 found (LP1, LP2, LP3, LP4) |
| PASS | Media board (frame + independent screen) | 2 found (L01, L01_Media_Board_Screen) |
| PASS | Welcome display | ['L27'] |
| PASS | Learning Objectives display | ['L28'] |
| PASS | Knowledge Check display | ['L29'] |
| PASS | Room identification sign | SG-RM-LEC 'DIGITAL APPAREL DESIGN / LECTURE STUDIO' beside the main entrance |
| PASS | Student chairs face the instructor and media board | All 12 chairs face north toward the board (facing vector within 45 deg of the board direction) |
| PASS | Desk construction | L11: 8 solid parts; materials ['VAIC_Metal_Charcoal', 'VAIC_Wood_Natural']; beveled wood top, charcoal frame, legs, apron and modesty panel |
| PASS | Chair construction | LC11: 10 solid parts; materials ['VAIC_Metal_Charcoal', 'VAIC_Upholstery_Gray']; upholstered seat and backrest on a charcoal frame with four legs |
| PASS | Central aisle width | Clear aisle between seating groups X 3.50-6.50 = 3.00 m (required 3.00 m) |
| PASS | Cross aisle to D02 unobstructed | No floor-standing furniture in the cross aisle band X 0.25-9.875, Y 7.00-9.00 (the D02 opening width) across the full room |

## Inventory: laboratory stations

| Status | Check | Detail |
|---|---|---|
| PASS | S1 01 | FIT ANALYSIS LAB components | 11 objects; mannequin 2/2, pedestal 2/2, workstation 1/1, comparison_display 1/1, station_sign 1/1, instruction_display 1/1, feedback_control 1/1 |
| PASS | S2 02 | MATERIAL INNOVATION LAB components | 15 objects; workstation 1/1, sample_display_area 3/3, swatch_placeholder 3/3, comparison_display 1/1, info_card 3/3, station_sign 1/1, selection_control 3/3 |
| PASS | S3 03 | CONSTRUCTION QUALITY LAB components | 8 objects; mannequin 1/1, workstation 1/1, detail_display 1/1, inspection_area 1/1, station_sign 1/1, feedback_control 1/1 |
| PASS | S4 04 | DESIGN DECISION STUDIO components | 8 objects; mannequin 1/1, workstation 1/1, pedestal 1/1, assessment_display 1/1, submission_control 1/1, station_sign 1/1 |
| PASS | Four stations present | Stations with objects: ['S1', 'S2', 'S3', 'S4'] |
| PASS | S2 swatches carry no unverified fabric data | Swatch/card placeholders show labels only ('Information pending SME validation'); no fiber, weight or performance values |
| PASS | S4 displays no assessment answers | S4 surfaces show instructions/workspace placeholders only ('No expert answers are displayed at this station') |

## Inventory: collaboration area

| Status | Check | Detail |
|---|---|---|
| PASS | Collaboration table | 1 found (B01) |
| PASS | Collaboration chairs | 6 found (BC11, BC12, BC21, BC22, BC31, BC32) |
| PASS | Whiteboard | 1 found (B02) |
| PASS | Submission board | 1 found (B03) |
| PASS | Storage cabinets | 2 found (B04, B05) |
| PASS | Plants | 2 found (B06, B07) |
| PASS | Whiteboard headings | Observed Issue / Supporting Evidence / Recommended Modification / Expected Improvement / Remaining Questions |

## Inventory: mannequins and garments

| Status | Check | Detail |
|---|---|---|
| PASS | Six mannequin placements | ['L21', 'L22', 'S1A', 'S1B', 'S3B', 'S4B'] |
| PASS | Mannequins share one mesh datablock | 6 mannequins use ['VAIC_Mannequin_Figure_mesh'] |
| PASS | Mannequin triangle budget | Figure 992 + pedestal = 1132 triangles per mannequin (limit < 5000) |
| PASS | Garment placeholders (unvalidated) | 6/6 placeholders present and flagged NOT VALIDATED: G01_Proper_Fit, G02_Intentional_Fit_Issue, G03_Corrected_Fit, G04_Construction_Issue, G05_Alternative_Material, G06_Independent_Assessment |
| PASS | Garment asset manifest | 6 rows, all sme_validated = NO |

## Media board

| Status | Check | Detail |
|---|---|---|
| PASS | Screen dimensions | 4.800 x 2.700 m (required 4.80 x 2.70) |
| PASS | Screen aspect ratio 16:9 | 1.7778 (16:9 = 1.7778) |
| PASS | Independent screen mesh | L01_Media_Board_Screen has its own mesh (VAIC_MediaBoard_Screen_mesh), separate from the L01 bezel/stand |
| PASS | Replaceable screen material and UVs | Material VAIC_Display_media_board (single image node 'VAIC_Replaceable_Content', 2048x1024), front face UV 0-1; replace the image to change content |
| PASS | Screen placement and orientation | Center (5.000, 14.190 face / 14.180 center, 2.350); screen face Y 14.170; bottom Z 1.000, top Z 3.700; faces south (-Y) toward the seating; text reads left-to-right |
| PASS | Independent media anchor | INT_L01_Media_Board at (5.000, 14.180, 2.350) |
| WARNING | Window obstruction | Viewed from the seating, the board (CSV center X 5.00, 4.90 m wide incl. bezel) screens W01 48% of width x 100% of height; W02 48% of width x 100% of height. It stands 1.20 m clear of the north wall, so daylight passes around it. Scheduled position retained; relocating windows or the board is a design decision for review. |

## Signage

| Status | Check | Detail |
|---|---|---|
| PASS | Required sign text present | 15/15 required messages placed (exterior identity, room IDs, 4 station signs, entrance, emergency exit, welcome, objectives, knowledge check, framework, team review, submit evaluation) |
| PASS | No University of Missouri marks | Sign text contains no university names or logos; graphics are generated typography and a generic garment outline |
| PASS | Display faces oriented and readable | 31 textured surfaces: face normal matches the configured facing and text runs left-to-right, upright |
| PASS | Wall-mounted displays bear on a wall surface | Every wall-mounted sign/display back face is within 2-10 mm of a wall/header face (surface-mounted, no gap) |
| PASS | Display faces open to the viewer side | No wall within 1 m in front of any wall-mounted display face |
| PASS | Display surfaces replaceable | 33 display materials, one image node each (node 'VAIC_Replaceable_Content'); content PNGs in assets/signage/generated/ |

## Placement

| Status | Check | Detail |
|---|---|---|
| PASS | Scheduled furniture matches corrected CSV extents | 59/59 scheduled interior rows built with world bounds within ±0.03 m of the (Phase 2 corrected) CSV box |
| PASS | Object facing matches facing schedule | Yaw of every interior object matches config facing (N 0°, W 90°, S 180°, E -90°) |
| PASS | L28 surface-mounted | Revised center (7.60, 0.33, 1.65), size 2.40 x 0.15 x 1.50; built back face Y 0.250, front Y 0.400 vs wall face Y 0.250: on the wall face, no penetration into the pocket skin |
| PASS | S4P surface-mounted | Revised center (18.00, 0.33, 1.65), size 2.70 x 0.15 x 1.40; built back face Y 0.250, front Y 0.400 vs wall face Y 0.250: on the wall face, no penetration into the pocket skin |
| PASS | No wall-adjacent object covers a window opening | Objects within 0.75 m of a glazed wall stay outside every opening in elevation (S2P lowered below the W04 sill; station signs above W03/W04 heads) |

## Collisions

| Status | Check | Detail |
|---|---|---|
| PASS | Furniture-to-wall/shell intersections (doors closed) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Furniture-to-door intersections (doors closed) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Furniture-to-furniture intersections (doors closed) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Shell elements intersections (doors closed) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Door panels/frames to shell intersections (doors closed) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Furniture-to-wall/shell intersections (doors open) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Furniture-to-door intersections (doors open) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Furniture-to-furniture intersections (doors open) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Shell elements intersections (doors open) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |
| PASS | Door panels/frames to shell intersections (doors open) | 184 solids; 24 pairs with overlapping bounds (all categories) volume-sampled at ≤0.05 m: none in this category share volume |

## Door sweep

| Status | Check | Detail |
|---|---|---|
| PASS | D01 full travel into S02 pocket | 23 positions every 0.1 m over 2.20 m (X): panel never intersects walls, pocket skins, frames, furniture or displays |
| PASS | D02 full travel into P02 pocket | 23 positions every 0.1 m over 2.20 m (Y): panel never intersects walls, pocket skins, frames, furniture or displays |
| PASS | D03 full travel into S02 pocket | 24 positions every 0.1 m over 2.20 m (X): panel never intersects walls, pocket skins, frames, furniture or displays |

## Doorway and emergency clearance

| Status | Check | Detail |
|---|---|---|
| PASS | D01 exterior side clear zone | 2.00 m (opening width) x 1.2 m deep x 2.1 m high zone free of furniture |
| PASS | D01 threshold clear | 2.00 m opening x 0.25 m wall depth x 2.1 m free of furniture |
| PASS | D01 lecture side clear zone | 2.00 m (opening width) x 1.2 m deep x 2.1 m high zone free of furniture |
| PASS | D02 lecture side clear zone | 2.00 m (opening width) x 1.2 m deep x 2.1 m high zone free of furniture |
| PASS | D02 threshold clear | 2.00 m opening x 0.25 m wall depth x 2.1 m free of furniture |
| PASS | D02 laboratory side clear zone | 2.00 m (opening width) x 1.2 m deep x 2.1 m high zone free of furniture |
| PASS | D03 exterior side clear zone | 2.00 m (opening width) x 1.2 m deep x 2.1 m high zone free of furniture |
| PASS | D03 threshold clear | 2.00 m opening x 0.25 m wall depth x 2.1 m free of furniture |
| PASS | D03 laboratory side clear zone | 2.00 m (opening width) x 1.2 m deep x 2.1 m high zone free of furniture |
| PASS | Emergency exit approach zone | X 19.5-22.5, Y 0.25-2.25 (3.0 x 2.0 m in front of D03) clear to 2.1 m |

## Circulation

| Status | Check | Detail |
|---|---|---|
| PASS | Navigation grid | 311x296 cells at 0.1 m; avatar Ø 0.6 m probed at [0.25, 0.6, 1.0, 1.6] m above the local floor; max step 0.05 m; 73547 cells reachable from the exterior spawn (8.0, -8.0); all doors open (pocketed) |
| PASS | Spawn → Main entrance (D01 threshold) | Reachable; path 8.6 m; narrowest point on the widest route 2.30 m (primary target 2.0 m) |
| PASS | Spawn → Lecture studio seating (cross aisle) | Reachable; path 16.4 m; narrowest point on the widest route 2.00 m (primary target 2.0 m) |
| PASS | Spawn → Instructor demonstration area (behind podium) | Reachable; path 22.3 m; narrowest point on the widest route 1.57 m (secondary target 1.5 m) |
| PASS | Spawn → Main media board (front of screen) | Reachable; path 22.5 m; narrowest point on the widest route 1.58 m (secondary target 1.5 m) |
| PASS | Spawn → Laboratory entrance (D02 threshold) | Reachable; path 19.1 m; narrowest point on the widest route 2.00 m (primary target 2.0 m) |
| PASS | Spawn → Station 1 - Fit Analysis | Reachable; path 24.2 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| PASS | Spawn → Station 2 - Material Innovation | Reachable; path 30.3 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| PASS | Spawn → Station 3 - Construction Quality | Reachable; path 22.8 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| PASS | Spawn → Station 4 - Design Decision | Reachable; path 25.4 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| PASS | Spawn → Collaboration area | Reachable; path 26.7 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| PASS | Spawn → Submission board (B03) | Reachable; path 23.1 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| PASS | Spawn → Emergency exit (D03 threshold) | Reachable; path 17.8 m; narrowest point on the widest route 2.30 m (primary target 2.0 m) |
| PASS | Spawn → Exterior exit ramp foot | Reachable; path 13.3 m; narrowest point on the widest route ≥2.4 m (primary target 2.0 m) |
| PASS | Primary route main_entrance → lab_entrance | Path 10.5 m; narrowest point 2.00 m (primary target 2.0 m) |
| PASS | Primary route lab_entrance → emergency_exit | Path 13.9 m; narrowest point 2.00 m (primary target 2.0 m) |
| PASS | Primary route emergency_exit → exit_ramp | Path 4.8 m; narrowest point 2.00 m (primary target 2.0 m) |
| PASS | RAMP-01 included in circulation | Ramp midpoint reachable from spawn; outside the building the WALK-01 entrance walkway is reachable from the exterior spawn only via RAMP-01 (walkway/landing edges are 0.20 m steps) |
| PASS | RAMP-02 included in circulation | Ramp midpoint reachable from spawn; outside the building site grade at the exit ramp foot is reachable from the LAND-01 exit landing only via RAMP-02 (walkway/landing edges are 0.20 m steps) |
| PASS | Seat access | 19/19 chairs have a reachable avatar position within 0.8 m of the seat center |
| PASS | L21 maneuvering space | 12/16 standoff points (0.85 m from center) reachable (75%); front (S) accessible |
| PASS | L22 maneuvering space | 13/16 standoff points (0.85 m from center) reachable (81%); front (E) accessible |
| PASS | S1A maneuvering space | 16/16 standoff points (0.90 m from center) reachable (100%); front (S) accessible |
| PASS | S1B maneuvering space | 16/16 standoff points (0.90 m from center) reachable (100%); front (S) accessible |
| PASS | S3B maneuvering space | 16/16 standoff points (0.90 m from center) reachable (100%); front (N) accessible |
| PASS | S4B maneuvering space | 12/16 standoff points (0.90 m from center) reachable (75%); front (N) accessible |

## Interaction anchors

| Status | Check | Detail |
|---|---|---|
| PASS | Required anchors in model | 15/15 present as empties in VAIC_28_Interaction_Anchors |
| PASS | Anchor manifest completeness | 15 entries with identifier, object name, room, world position, rotation, station, intended interaction and FrameVR/OpenSim notes |
| PASS | Anchor positions and targets | Manifest positions match the model within 1 mm and every target object exists |
| PASS | Anchors located at their targets | Every anchor lies within 0.75 m of its target object's bounds (max 0.53 m) |

## Mesh topology (interior)

| Status | Check | Detail |
|---|---|---|
| PASS | Closed manifold solids, outward normals, no degenerate/duplicate/loose geometry | 59/59 unique interior meshes clean (134 objects) (0 intentional open surfaces: ceilings, ground) |
| PASS | Point contacts between shells within one object | Circular infill corner pieces meet only at the four circle/square tangent points (CSV circle diameter equals infill size); each piece is a closed manifold shell: B02 (12 coincident vertex pairs between 5 separate shells); B03 (12 coincident vertex pairs between 5 separate shells); BC11 (8 coincident vertex pairs between 10 separate shells); L01 (12 coincident vertex pairs between 9 separate shells); L03 (1 coincident vertex pairs between 7 separate shells); L04 (8 coincident vertex pairs between 14 separate shells); L11 (4 coincident vertex pairs between 8 separate shells); L21 (1 coincident vertex pairs between 7 separate shells); L23 (10 coincident vertex pairs between 89 separate shells); L27 (12 coincident vertex pairs between 5 separate shells); L28 (12 coincident vertex pairs between 5 separate shells); L29 (12 coincident vertex pairs between 5 separate shells); LC11 (8 coincident vertex pairs between 10 separate shells); LP1 (12 coincident vertex pairs between 5 separate shells); LP2 (12 coincident vertex pairs between 5 separate shells); LP3 (12 coincident vertex pairs between 5 separate shells); LP4 (12 coincident vertex pairs between 5 separate shells); S2-TRAY-A (12 coincident vertex pairs between 5 separate shells); S2P (12 coincident vertex pairs between 5 separate shells); S3P (12 coincident vertex pairs between 5 separate shells); S4P (12 coincident vertex pairs between 5 separate shells) |
| PASS | Every face has an assigned material | All faces reference valid material slots |
| PASS | No unused material slots | Every material slot on the 59 unique interior meshes is used by at least one face (unused slots are dropped by glTF and miscount OpenSim faces) |
| PASS | UV maps present | All 59 unique interior meshes carry a UV map |
| PASS | Navigation mesh (FrameVR __nm requirements) | NAV-MESH: 549 triangles, 1 connected component(s), faces up, one plain untextured material; ramps included |

## Performance

| Status | Check | Detail |
|---|---|---|
| PASS | Static environment triangle count | 21,996 triangles rendered (3,356 shell + 18,640 interior) across 184 objects; 9,092 triangles in 109 unique meshes (linked duplicates) |
| PASS | Texture sizes | 33 generated textures, power-of-two, ≤1024 px (≤2048 only for the media board, whiteboard, exterior identity and material comparison for readability); 10.49 MP total ≈ 40.0 MiB RGBA in memory |
| PASS | Materials per object (OpenSim ≤ 8 faces) | Maximum 4 material slots per object |

## Lighting

| Status | Check | Detail |
|---|---|---|
| PASS | Render lights separate from deployable geometry | 38 Blender lights, all in VAIC_Presentation/VAIC_Render_Lights (excluded from exports) |
| PASS | Fixture coverage | Lecture ceiling 12, lab ceiling 16, garment accent 6, instructor presentation 2, collaboration pendant 1 |

## Export integrity

| Status | Check | Detail |
|---|---|---|
| PASS | OpenSim modules cover the shell | All 50 shell objects assigned to one of 9 COLLADA modules (Walls, Floors, Roof, Windows, Door_Frames, Site, Door_D01, Door_D02, Door_D03) |
| PASS | VAIC_Shell_Pilot.glb: file size | 0.18 MB (48 objects, 3,274 triangles); limit 50 MB |
| PASS | VAIC_Shell_Pilot__nm.glb: file size | 0.01 MB (1 objects, 159 triangles); limit 50 MB |
| PASS | VAIC_Door_D01.glb: file size | 0.00 MB (1 objects, 28 triangles); limit 50 MB |
| PASS | VAIC_Door_D02.glb: file size | 0.00 MB (1 objects, 28 triangles); limit 50 MB |
| PASS | VAIC_Door_D03.glb: file size | 0.00 MB (1 objects, 28 triangles); limit 50 MB |
| PASS | VAIC_Furnished_Preview.glb: file size | 9.11 MB (203 objects, 21,914 triangles); limit 50 MB |
| PASS | VAIC_Furnished_Preview__nm.glb: file size | 0.02 MB (1 objects, 549 triangles); limit 50 MB |
| PASS | VAIC_Walls.dae: file size | 0.11 MB (29 objects, 1,364 triangles); limit 50 MB |
| PASS | VAIC_Walls_physics.dae: file size | 0.05 MB (25 objects, 340 triangles); limit 50 MB |
| PASS | VAIC_Floors.dae: file size | 0.01 MB (2 objects, 24 triangles); limit 50 MB |
| PASS | VAIC_Floors_physics.dae: file size | 0.00 MB (2 objects, 24 triangles); limit 50 MB |
| PASS | VAIC_Roof.dae: file size | 0.01 MB (1 objects, 12 triangles); limit 50 MB |
| PASS | VAIC_Roof_physics.dae: file size | 0.00 MB (1 objects, 12 triangles); limit 50 MB |
| PASS | VAIC_Windows.dae: file size | 0.10 MB (8 objects, 1,664 triangles); limit 50 MB |
| PASS | VAIC_Windows_physics.dae: file size | 0.03 MB (4 objects, 552 triangles); limit 50 MB |
| PASS | VAIC_Door_Frames.dae: file size | 0.01 MB (3 objects, 168 triangles); limit 50 MB |
| PASS | VAIC_Door_Frames_physics.dae: file size | 0.01 MB (3 objects, 216 triangles); limit 50 MB |
| PASS | VAIC_Site.dae: file size | 0.01 MB (4 objects, 40 triangles); limit 50 MB |
| PASS | VAIC_Site_physics.dae: file size | 0.01 MB (4 objects, 40 triangles); limit 50 MB |
| PASS | VAIC_Door_D01.dae: file size | 0.01 MB (1 objects, 28 triangles); limit 50 MB |
| PASS | VAIC_Door_D01_physics.dae: file size | 0.00 MB (1 objects, 12 triangles); limit 50 MB |
| PASS | VAIC_Door_D02.dae: file size | 0.01 MB (1 objects, 28 triangles); limit 50 MB |
| PASS | VAIC_Door_D02_physics.dae: file size | 0.00 MB (1 objects, 12 triangles); limit 50 MB |
| PASS | VAIC_Door_D03.dae: file size | 0.01 MB (1 objects, 28 triangles); limit 50 MB |
| PASS | VAIC_Door_D03_physics.dae: file size | 0.00 MB (1 objects, 12 triangles); limit 50 MB |
| PASS | VAIC_Shell_Pilot.glb: FrameVR extent | Farthest vertex 45.6 m from the spawn origin (limit 500 m radius) |
| PASS | VAIC_Shell_Pilot__nm.glb: FrameVR extent | Farthest vertex 33.8 m from the spawn origin (limit 500 m radius) |
| PASS | VAIC_Door_D01.glb: FrameVR extent | Farthest vertex 9.1 m from the spawn origin (limit 500 m radius) |
| PASS | VAIC_Door_D02.glb: FrameVR extent | Farthest vertex 17.4 m from the spawn origin (limit 500 m radius) |
| PASS | VAIC_Door_D03.glb: FrameVR extent | Farthest vertex 16.5 m from the spawn origin (limit 500 m radius) |
| PASS | VAIC_Furnished_Preview.glb: FrameVR extent | Farthest vertex 45.6 m from the spawn origin (limit 500 m radius) |
| PASS | VAIC_Furnished_Preview__nm.glb: FrameVR extent | Farthest vertex 33.8 m from the spawn origin (limit 500 m radius) |
| PASS | FrameVR spawn origin | Exterior spawn (8.0, -8.0) on site grade maps to the GLB origin; apron top at Y(up) 0.000 in the spawn frame; building SW corner at (-8.0, 8.0) Blender XY |
| PASS | VAIC_Shell_NavMesh__nm: FrameVR navmesh requirements | '__nm' in object and file name; one mesh, 159 triangles, 834 m² walkable, 1 connected component(s); single plain material (VAIC_NavMesh, no textures) |
| PASS | VAIC_Furnished_NavMesh__nm: FrameVR navmesh requirements | '__nm' in object and file name; one mesh, 549 triangles, 740 m² walkable, 1 connected component(s); single plain material (VAIC_NavMesh, no textures) |
| PASS | VAIC_Walls: physics proxies keep doorways open | 25 physics objects (31 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening; phantom (no physics): ['ACC-GOLD-S', 'ACC-GOLD-N', 'ACC-GOLD-W', 'ACC-GOLD-E'] |
| PASS | VAIC_Floors: physics proxies keep doorways open | 2 physics objects (2 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Roof: physics proxies keep doorways open | 1 physics objects (1 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Windows: physics proxies keep doorways open | 4 physics objects (6 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening; phantom (no physics): ['W01', 'W02', 'W03', 'W04'] |
| PASS | VAIC_Door_Frames: physics proxies keep doorways open | 3 physics objects (18 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Site: physics proxies keep doorways open | 4 physics objects (4 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Door_D01: physics proxies keep doorways open | 1 physics objects (1 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Door_D02: physics proxies keep doorways open | 1 physics objects (1 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Door_D03: physics proxies keep doorways open | 1 physics objects (1 convex pieces: one hull per loose part, parts spanning a doorway split into boxes around it); no hull intrudes into a door opening |
| PASS | VAIC_Walls.dae: OpenSim mesh limits | Max 1 materials per object (limit 8 faces); largest object dimension 24.04 m (limit 256 m) |
| PASS | VAIC_Floors.dae: OpenSim mesh limits | Max 2 materials per object (limit 8 faces); largest object dimension 16.00 m (limit 256 m) |
| PASS | VAIC_Roof.dae: OpenSim mesh limits | Max 3 materials per object (limit 8 faces); largest object dimension 24.00 m (limit 256 m) |
| PASS | VAIC_Windows.dae: OpenSim mesh limits | Max 1 materials per object (limit 8 faces); largest object dimension 2.40 m (limit 256 m) |
| PASS | VAIC_Door_Frames.dae: OpenSim mesh limits | Max 2 materials per object (limit 8 faces); largest object dimension 3.08 m (limit 256 m) |
| PASS | VAIC_Site.dae: OpenSim mesh limits | Max 2 materials per object (limit 8 faces); largest object dimension 3.50 m (limit 256 m) |
| PASS | VAIC_Door_D01.dae: OpenSim mesh limits | Max 2 materials per object (limit 8 faces); largest object dimension 3.00 m (limit 256 m) |
| PASS | VAIC_Door_D02.dae: OpenSim mesh limits | Max 2 materials per object (limit 8 faces); largest object dimension 3.00 m (limit 256 m) |
| PASS | VAIC_Door_D03.dae: OpenSim mesh limits | Max 2 materials per object (limit 8 faces); largest object dimension 3.00 m (limit 256 m) |
| PASS | VAIC_Shell_Pilot.glb: objects survive reimport | 48/48 mesh objects matched by name |
| PASS | VAIC_Shell_Pilot.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Shell_Pilot.glb: geometry (triangle counts) | 3274/3274 triangles; per-object counts identical |
| PASS | VAIC_Shell_Pilot.glb: materials | Material slots, names and base colors preserved |
| PASS | VAIC_Shell_Pilot.glb: orientation (no mirroring/rotation) | Reimported RAMP-01 still rises 0.200 m toward +Y (north, toward the building): low edge Y 2.00, high edge Y 5.00; all object bounds match, so the layout is not mirrored or rotated |
| PASS | VAIC_Shell_Pilot.glb: glTF axis convention (Y-up, -Z north) | glTF 2.0 container; RAMP-01 node bounds in file X -4.250..-1.750, Y(up) 0.000..0.200, Z -5.000..-2.000 = Blender (x, z, -y) after the spawn offset (-8.0, 8.0, 0.2) |
| PASS | VAIC_Shell_Pilot__nm.glb: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Shell_Pilot__nm.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Shell_Pilot__nm.glb: geometry (triangle counts) | 159/159 triangles; per-object counts identical |
| PASS | VAIC_Shell_Pilot__nm.glb: materials | Material slots, names and base colors preserved |
| PASS | VAIC_Shell_Pilot__nm.glb: navmesh survives reimport | One mesh object (VAIC_Shell_NavMesh__nm), 159 triangles, 1 connected component(s), material ['VAIC_NavMesh'] |
| PASS | VAIC_Door_D01.glb: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D01.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D01.glb: geometry (triangle counts) | 28/28 triangles; per-object counts identical |
| PASS | VAIC_Door_D01.glb: materials | Material slots, names and base colors preserved |
| PASS | VAIC_Door_D02.glb: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D02.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D02.glb: geometry (triangle counts) | 28/28 triangles; per-object counts identical |
| PASS | VAIC_Door_D02.glb: materials | Material slots, names and base colors preserved |
| PASS | VAIC_Door_D03.glb: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D03.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D03.glb: geometry (triangle counts) | 28/28 triangles; per-object counts identical |
| PASS | VAIC_Door_D03.glb: materials | Material slots, names and base colors preserved |
| PASS | VAIC_Furnished_Preview.glb: objects survive reimport | 182/182 mesh objects matched by name |
| PASS | VAIC_Furnished_Preview.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.004 mm) |
| PASS | VAIC_Furnished_Preview.glb: geometry (triangle counts) | 21914/21914 triangles; per-object counts identical |
| PASS | VAIC_Furnished_Preview.glb: materials | Material slots, names and base colors preserved; image textures reimported: 33 |
| PASS | VAIC_Furnished_Preview.glb: orientation (no mirroring/rotation) | Reimported RAMP-01 still rises 0.200 m toward +Y (north, toward the building): low edge Y 2.00, high edge Y 5.00; all object bounds match, so the layout is not mirrored or rotated |
| PASS | VAIC_Furnished_Preview.glb: glTF axis convention (Y-up, -Z north) | glTF 2.0 container; RAMP-01 node bounds in file X -4.250..-1.750, Y(up) 0.000..0.200, Z -5.000..-2.000 = Blender (x, z, -y) after the spawn offset (-8.0, 8.0, 0.2) |
| PASS | VAIC_Furnished_Preview__nm.glb: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Furnished_Preview__nm.glb: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Furnished_Preview__nm.glb: geometry (triangle counts) | 549/549 triangles; per-object counts identical |
| PASS | VAIC_Furnished_Preview__nm.glb: materials | Material slots, names and base colors preserved |
| PASS | VAIC_Furnished_Preview__nm.glb: navmesh survives reimport | One mesh object (VAIC_Furnished_NavMesh__nm), 549 triangles, 1 connected component(s), material ['VAIC_NavMesh'] |
| PASS | VAIC_Walls.dae: objects survive reimport | 29/29 mesh objects matched by name |
| PASS | VAIC_Walls.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.002 mm) |
| PASS | VAIC_Walls.dae: geometry (triangle counts) | 1364/1364 triangles; per-object counts identical |
| PASS | VAIC_Walls.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Walls_physics.dae: objects survive reimport | 25/25 mesh objects matched by name |
| PASS | VAIC_Walls_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Walls_physics.dae: geometry (triangle counts) | 340/340 triangles; per-object counts identical |
| PASS | VAIC_Walls_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Floors.dae: objects survive reimport | 2/2 mesh objects matched by name |
| PASS | VAIC_Floors.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Floors.dae: geometry (triangle counts) | 24/24 triangles; per-object counts identical |
| PASS | VAIC_Floors.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Floors_physics.dae: objects survive reimport | 2/2 mesh objects matched by name |
| PASS | VAIC_Floors_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Floors_physics.dae: geometry (triangle counts) | 24/24 triangles; per-object counts identical |
| PASS | VAIC_Floors_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Roof.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Roof.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Roof.dae: geometry (triangle counts) | 12/12 triangles; per-object counts identical |
| PASS | VAIC_Roof.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Roof_physics.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Roof_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Roof_physics.dae: geometry (triangle counts) | 12/12 triangles; per-object counts identical |
| PASS | VAIC_Roof_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Windows.dae: objects survive reimport | 8/8 mesh objects matched by name |
| PASS | VAIC_Windows.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Windows.dae: geometry (triangle counts) | 1664/1664 triangles; per-object counts identical |
| PASS | VAIC_Windows.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Windows_physics.dae: objects survive reimport | 4/4 mesh objects matched by name |
| PASS | VAIC_Windows_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Windows_physics.dae: geometry (triangle counts) | 552/552 triangles; per-object counts identical |
| PASS | VAIC_Windows_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_Frames.dae: objects survive reimport | 3/3 mesh objects matched by name |
| PASS | VAIC_Door_Frames.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_Frames.dae: geometry (triangle counts) | 168/168 triangles; per-object counts identical |
| PASS | VAIC_Door_Frames.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_Frames_physics.dae: objects survive reimport | 3/3 mesh objects matched by name |
| PASS | VAIC_Door_Frames_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.002 mm) |
| PASS | VAIC_Door_Frames_physics.dae: geometry (triangle counts) | 216/216 triangles; per-object counts identical |
| PASS | VAIC_Door_Frames_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Site.dae: objects survive reimport | 4/4 mesh objects matched by name |
| PASS | VAIC_Site.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Site.dae: geometry (triangle counts) | 40/40 triangles; per-object counts identical |
| PASS | VAIC_Site.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Site.dae: orientation (no mirroring/rotation) | Reimported RAMP-01 still rises 0.200 m toward +Y (north, toward the building): low edge Y -6.00, high edge Y -3.00; all object bounds match, so the layout is not mirrored or rotated |
| PASS | VAIC_Site_physics.dae: objects survive reimport | 4/4 mesh objects matched by name |
| PASS | VAIC_Site_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Site_physics.dae: geometry (triangle counts) | 40/40 triangles; per-object counts identical |
| PASS | VAIC_Site_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_D01.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D01.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D01.dae: geometry (triangle counts) | 28/28 triangles; per-object counts identical |
| PASS | VAIC_Door_D01.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_D01_physics.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D01_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D01_physics.dae: geometry (triangle counts) | 12/12 triangles; per-object counts identical |
| PASS | VAIC_Door_D01_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_D02.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D02.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D02.dae: geometry (triangle counts) | 28/28 triangles; per-object counts identical |
| PASS | VAIC_Door_D02.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_D02_physics.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D02_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.001 mm) |
| PASS | VAIC_Door_D02_physics.dae: geometry (triangle counts) | 12/12 triangles; per-object counts identical |
| PASS | VAIC_Door_D02_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_D03.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D03.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D03.dae: geometry (triangle counts) | 28/28 triangles; per-object counts identical |
| PASS | VAIC_Door_D03.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |
| PASS | VAIC_Door_D03_physics.dae: objects survive reimport | 1/1 mesh objects matched by name |
| PASS | VAIC_Door_D03_physics.dae: dimensions and placement | Every reimported object's world bounds within 1 mm of the export snapshot (max deviation 0.000 mm) |
| PASS | VAIC_Door_D03_physics.dae: geometry (triangle counts) | 12/12 triangles; per-object counts identical |
| PASS | VAIC_Door_D03_physics.dae: materials | Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost) |

## Not tested

| Status | Check | Detail |
|---|---|---|
| NOT TESTED | FrameVR runtime behavior | GLB not uploaded; requires authorized FrameVR access (not attempted). |
| NOT TESTED | FrameVR custom navmesh behavior | __nm.glb produced per FrameVR documentation; avatar navigation in Frame not verified. |
| NOT TESTED | OpenSim runtime behavior | COLLADA not uploaded to an OpenSim region (no authorized grid access). |
| NOT TESTED | OpenSim physics shapes | Physics recommendations and box physics files prepared; in-world collision not verified. |
| NOT TESTED | Platform avatar collision | Circulation verified only with a geometric avatar probe in Blender. |
| NOT TESTED | Interactive doors and anchors | Anchors and door metadata only; no platform scripts exist. |
| NOT TESTED | Platform rendering and lighting | Renders are Blender EEVEE presentation images, not platform screenshots. |
| NOT TESTED | Real-device performance | Triangle/texture budgets checked in Blender; frame rate on target devices not measured. |
| NOT TESTED | Instructional content, garments and assessment | Placeholders only; requires SME and instructional review (out of Phase 2 scope). |
| NOT TESTED | Building-code compliance | Concept model; ramp slope and clearances reported, not a code review. |

## Scope statement

All results describe the Blender model. FrameVR and OpenSim functionality, collision and navigation remain NOT TESTED until verified on those platforms.

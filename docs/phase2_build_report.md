# VAIC Development Phase 2 – Build Report

Model: `models/VAIC_Furnished.blend` – Blender 4.5.17 LTS – build 9.0 s  
Report generated 2026-12-11 20:46 UTC by `scripts/phase2_report.py`.

## 1. Summary

Phase 2 extends the Phase 1 framework (same scripts, CSV schedule and conventions) into a furnished, validated Blender model with preliminary FrameVR and OpenSim exports. The Phase 1 baseline (`models/VAIC_Shell.blend`) is not written by any Phase 2 command.

- Interior: 134 mesh objects (59 unique meshes, linked duplicates), 21 empties (anchors and garment placeholders), 18,640 interior triangles; shell 51 objects.
- Validation (`docs/phase2_validation_report.md`): 343 PASS, 0 FAIL, 1 WARNING, 10 NOT TESTED.
- Negative tests: 6/6 injected defects detected (`docs/phase2_negative_test_results.json`).
- Exports (`docs/phase2_export_report.md`): 25 files; reimport verification 161 PASS, 0 FAIL, 0 WARNING, 0 NOT TESTED. Platform behavior NOT TESTED.
- Renders: 13 Blender EEVEE presentation images in `renders/phase2/` (not platform screenshots).

## 2. Phase 1 baseline preservation

- `models/VAIC_Shell.blend` is protected: `furnished.py` refuses to save over it, and the Phase 1 build is only re-run as an in-memory dry run (`./build.sh --verify-phase1`).
- Phase 1 fingerprint `050e9f9beeebde954b22bbf8ae7440a99403ba3ab650c2dcbf2399b4186ef658`; the dry run reproduces it after the Phase 2 refactor (architecture options default to Phase 1 behavior).
- Furnished shell fingerprint `ac8ab529733c6da593e99127afe2469bb26e7f562c4423a4e28c676b49bf700a` (differs by design: ramps added, redundant ceiling planes removed). Interior fingerprint `c3d72c88fc65df286ed28cba9a0edf3d38163fe516c00f8adcf12e2584ff8e83`.

## 3. Architectural corrections

| Item | Change | Result |
|---|---|---|
| Coplanar ceiling/roof | `architecture.ceiling_mode = roof_underside`: CEIL-LEC/CEIL-LAB planes (coplanar with the R01 underside at Z 4.50) are no longer built; R01's underside carries the ceiling material | No coplanar same-facing faces in 184 solids |
| RAMP-01 | Wedge X 3.75–6.25, Y -6.00–-3.00; rise 0.20 m over 3.00 m (1:15), 2.50 m wide; serves WALK-01 | Only step-free link between grade and the walkway/landing (circulation-verified) |
| RAMP-02 | Wedge X 19.75–22.25, Y -5.00–-2.00; rise 0.20 m over 3.00 m (1:15), 2.50 m wide; serves LAND-01 | Only step-free link between grade and the walkway/landing (circulation-verified) |
| Door travel | Each pocket door swept in 0.1 m steps from closed to fully open | No intersections with walls, pocket skins, frames, furniture or displays (D01, D02, D03) |
| L28 / S4P | Surface-mounted on the south wall face (back face Y 0.250) over the D01/D03 pockets | Zero penetration into the 0.04 m pocket skins; door sweep clear |

## 4. Phase 2 coordinate changes

23 Phase 2 records in `docs/coordinate_changes.csv` (Phase 1 records retained). Revised values:

| Object | Type | Field | Original | Revised | Reason |
|---|---|---|---|---|---|
| CEIL-LEC | CEILING_COPLANAR_FIX | geometry | plane at Z 4.5 coplanar with R01 underside | removed | Redundant plane removed to eliminate z-fighting on export; the R01 underside (VAIC_Ceiling_White) is the finished ceiling at Z 4.50 and hides with the roof. |
| CEIL-LAB | CEILING_COPLANAR_FIX | geometry | plane at Z 4.5 coplanar with R01 underside | removed | Redundant plane removed to eliminate z-fighting on export; the R01 underside (VAIC_Ceiling_White) is the finished ceiling at Z 4.50 and hides with the roof. |
| RAMP-01 | ADDED_ELEMENT | geometry | not scheduled | wedge X 3.75–6.25, Y -6–-3, Z -0.2 to 0 (rise 0.2 m over run 3 m, 1:15) | Step-free connection from site grade (Z -0.2) to WALK-01 (Z 0). |
| RAMP-02 | ADDED_ELEMENT | geometry | not scheduled | wedge X 19.75–22.25, Y -5–-2, Z -0.2 to 0 (rise 0.2 m over run 3 m, 1:15) | Step-free connection from site grade (Z -0.2) to LAND-01 (Z 0). |
| L01 | MEDIA_BOARD_ASSEMBLY | center_z_m | 2.35 | 1.875 | CSV 4.80 x 2.70 m is used as the active 16:9 screen (L01_Media_Board_Screen, unchanged position). A 0.05 m dark metal bezel (4.90 x 2.80 m) and a freestanding floor stand (feet 0.60 m deep) are added, so the assembly bou… |
| L01 | MEDIA_BOARD_ASSEMBLY | size_x_m | 4.8 | 4.9 | CSV 4.80 x 2.70 m is used as the active 16:9 screen (L01_Media_Board_Screen, unchanged position). A 0.05 m dark metal bezel (4.90 x 2.80 m) and a freestanding floor stand (feet 0.60 m deep) are added, so the assembly bou… |
| L01 | MEDIA_BOARD_ASSEMBLY | size_y_m | 0.18 | 0.6 | CSV 4.80 x 2.70 m is used as the active 16:9 screen (L01_Media_Board_Screen, unchanged position). A 0.05 m dark metal bezel (4.90 x 2.80 m) and a freestanding floor stand (feet 0.60 m deep) are added, so the assembly bou… |
| L01 | MEDIA_BOARD_ASSEMBLY | size_z_m | 2.7 | 3.75 | CSV 4.80 x 2.70 m is used as the active 16:9 screen (L01_Media_Board_Screen, unchanged position). A 0.05 m dark metal bezel (4.90 x 2.80 m) and a freestanding floor stand (feet 0.60 m deep) are added, so the assembly bou… |
| L27 | SURFACE_MOUNT | center_y_m | 0.38 | 0.325 | Scheduled center leaves the display 0.055 m off the south wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| L28 | SURFACE_MOUNT | center_y_m | 0.38 | 0.325 | Brief: surface-mount L28. Scheduled back face is 0.055 m off the south wall over the D01 pocket zone (X 6.00-8.25). Moved so the back face bears on the wall face (Y 0.25) with zero penetration into the 0.04 m pocket skin… |
| L29 | SURFACE_MOUNT | center_x_m | 0.38 | 0.325 | Scheduled center leaves the display 0.055 m off the west wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| LP1 | SURFACE_MOUNT | center_x_m | 0.32 | 0.3 | Scheduled center leaves the display 0.02 m off the west wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| LP2 | SURFACE_MOUNT | center_x_m | 0.32 | 0.3 | Scheduled center leaves the display 0.02 m off the west wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| LP3 | SURFACE_MOUNT | center_x_m | 0.32 | 0.3 | Scheduled center leaves the display 0.02 m off the west wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| LP4 | SURFACE_MOUNT | center_x_m | 0.32 | 0.3 | Scheduled center leaves the display 0.02 m off the west wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| S2P | WINDOW_CONFLICT | center_y_m | 15.55 | 15.675 | Scheduled S2P (Z 0.925-2.375) covers the lower 0.475 m of circular window W04 (sill Z 1.90) and stands 0.125 m off the north wall. Height reduced to 0.85 m (Z 0.975-1.825, fully below the sill) and surface-mounted on the… |
| S2P | WINDOW_CONFLICT | center_z_m | 1.65 | 1.4 | Scheduled S2P (Z 0.925-2.375) covers the lower 0.475 m of circular window W04 (sill Z 1.90) and stands 0.125 m off the north wall. Height reduced to 0.85 m (Z 0.975-1.825, fully below the sill) and surface-mounted on the… |
| S2P | WINDOW_CONFLICT | size_z_m | 1.45 | 0.85 | Scheduled S2P (Z 0.925-2.375) covers the lower 0.475 m of circular window W04 (sill Z 1.90) and stands 0.125 m off the north wall. Height reduced to 0.85 m (Z 0.975-1.825, fully below the sill) and surface-mounted on the… |
| S3P | SURFACE_MOUNT | center_y_m | 0.38 | 0.325 | Scheduled center leaves the display 0.055 m off the south wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| S4P | SURFACE_MOUNT | center_y_m | 0.38 | 0.325 | Brief: surface-mount S4P. Scheduled back face is 0.055 m off the south wall over the D03 pocket zone (X 17.75-20.00). Moved so the back face bears on the wall face (Y 0.25) with zero penetration into the pocket skin; siz… |
| B02 | SURFACE_MOUNT | center_x_m | 23.62 | 23.675 | Scheduled center leaves the display 0.055 m off the east wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| B03 | SURFACE_MOUNT | center_x_m | 23.62 | 23.675 | Scheduled center leaves the display 0.055 m off the east wall face with no support. Moved perpendicular to the wall so the back face bears on the wall face (surface-mounted); size unchanged. |
| B05 | DISPLAY_CONFLICT | center_x_m | 17 | 15.9 | Scheduled B05 cabinet (X 16.35-17.65, 1.6 m tall) stands in front of the S4P assessment display (X 16.65-19.35, Z from 0.70). Moved 1.1 m west (X 15.25-16.55) to clear the display; still against the south wall and clear … |

Design decision for review: the CSV places most wall displays 0.02–0.125 m off the wall face with no support. To keep displays consistent with the requested L28/S4P surface mounting, every wall display was moved perpendicular to its wall until its back face bears on the wall (sizes unchanged). Each move is a separate, reversible entry in `config/phase2.json → coordinate_corrections`.

## 5. Interior inventory

| Area | Components (count) | Triangles |
|---|---|---|
| COLLAB | cabinet 2, chair 6, collaboration_light 1, collaboration_sign 1, collaboration_table 1, plant 2, wall_display 2 | 2,336 |
| Exterior | sign 4 | 48 |
| Lab | ceiling_fixture 16, sign 2 | 216 |
| Lecture | accent_light 2, bookshelf 2, ceiling_fixture 12, chair 13, instructor_desk 1, mannequin 2, media_board 1, media_screen 1, pedestal 2, plant 2, podium 1, poster 4, presentation_light 2, sign 1, student_desk 6, wall_display 3 | 9,796 |
| S1 | accent_light 2, comparison_display 1, feedback_control 1, instruction_display 1, mannequin 2, pedestal 2, station_sign 1, workstation 1 | 2,684 |
| S2 | comparison_display 1, info_card 3, sample_display_area 3, selection_control 3, station_sign 1, swatch_placeholder 3, workstation 1 | 608 |
| S3 | accent_light 1, detail_display 1, feedback_control 1, inspection_area 1, mannequin 1, pedestal 1, station_sign 1, workstation 1 | 1,464 |
| S4 | accent_light 1, assessment_display 1, mannequin 1, pedestal 1, station_sign 1, submission_control 1, workstation 1, workstation_monitor 1 | 1,488 |

Full per-object inventory (location, facing, bounds, triangles, materials, source): `docs/furniture_inventory.csv`.

Stations and required components:

- **S1 01 | FIT ANALYSIS LAB** – mannequin ×2, pedestal ×2, workstation ×1, comparison display ×1, station sign ×1, instruction display ×1, feedback control ×1 (validated present).
- **S2 02 | MATERIAL INNOVATION LAB** – workstation ×1, sample display area ×3, swatch placeholder ×3, comparison display ×1, info card ×3, station sign ×1, selection control ×3 (validated present).
- **S3 03 | CONSTRUCTION QUALITY LAB** – mannequin ×1, workstation ×1, detail display ×1, inspection area ×1, station sign ×1, feedback control ×1 (validated present).
- **S4 04 | DESIGN DECISION STUDIO** – mannequin ×1, workstation ×1, pedestal ×1, assessment display ×1, submission control ×1, station sign ×1 (validated present).

## 6. Media board

- `L01_Media_Board_Screen`: separate mesh and material, active area 4.80 × 2.70 m (16:9), faces south toward the seating, bottom Z 1.00, UV 0–1 on the front face. Material `VAIC_Display_media_board` has one image node labelled `VAIC_Replaceable_Content`; replacing that image changes the content.
- `L01`: bezel (4.90 × 2.80 m) and floor stand, CSV position retained; anchor `INT_L01_Media_Board` at the screen center.
- WARNING kept open for review: from the seating the board screens about half of windows W01/W02; it stands 1.20 m clear of the north wall so daylight passes around it.

## 7. Mannequins and garment placeholders

- Six mannequins (L21, L22, S1A, S1B, S3B, S4B) share one mesh datablock (lofted neutral figure, ~1.0k triangles) on shared pedestal meshes; total per mannequin including pedestal is under 1.2k triangles (limit 5k).
- S4B faces north toward the S4A learner position (the scheduled west facing pointed at the desk end, leaving no approach to its front).

| Garment | Mannequin | Station | Status | SME validated |
|---|---|---|---|---|
| G01_Proper_Fit | L21 | LECTURE | PLACEHOLDER | NO |
| G02_Intentional_Fit_Issue | S1A | S1 | PLACEHOLDER | NO |
| G03_Corrected_Fit | S1B | S1 | PLACEHOLDER | NO |
| G04_Construction_Issue | S3B | S3 | PLACEHOLDER | NO |
| G05_Alternative_Material | L22 | LECTURE | PLACEHOLDER | NO |
| G06_Independent_Assessment | S4B | S4 | PLACEHOLDER | NO |

No garment geometry, fabric properties, defects or expert feedback were created; each placeholder is an empty at the mannequin with `vaic_validated = False` (see `docs/garment_asset_manifest.csv`).

## 8. Signage and display content

33 generated textures in `assets/signage/generated/` (typography and a generic garment outline only; no university marks), packed into the blend. Each display has its own material with one replaceable image node.

| Content key | Template | Physical size (m) | Texture (px) |
|---|---|---|---|
| assessment_instructions | panel | 2.70 × 1.40 | 1024×512 |
| card_a | card | 0.30 × 0.20 | 256×256 |
| card_b | card | 0.30 × 0.20 | 256×256 |
| card_c | card | 0.30 × 0.20 | 256×256 |
| construction_details | tiles | 2.50 × 1.40 | 1024×512 |
| emergency_exit | exit | 1.80 × 0.45 | 512×256 |
| exterior_main | exterior | 7.00 × 1.10 | 2048×512 |
| framework | panel | 1.60 × 1.00 | 512×512 |
| knowledge_check | panel | 1.80 × 1.20 | 512×512 |
| main_entrance | door | 1.80 × 0.45 | 512×256 |
| material_comparison | tiles | 3.20 × 0.85 | 1024×256 |
| media_board | screen | 4.80 × 2.70 | 2048×1024 |
| monitor_s1 | screen_small | 0.96 × 0.46 | 512×256 |
| monitor_s4 | screen_small | 0.96 × 0.46 | 512×256 |
| objectives | panel | 2.40 × 1.50 | 1024×512 |
| poster_1 | poster | 1.05 × 1.30 | 512×512 |
| poster_2 | poster | 1.05 × 1.30 | 512×512 |
| poster_3 | poster | 1.05 × 1.30 | 512×512 |
| poster_4 | poster | 1.05 × 1.30 | 512×512 |
| room_lab | room | 1.20 × 0.60 | 512×256 |
| room_lecture | room | 1.80 × 0.60 | 512×256 |
| station_1 | station | 2.60 × 0.50 | 1024×256 |
| station_1_instructions | panel | 1.60 × 0.90 | 512×256 |
| station_2 | station | 2.60 × 0.50 | 1024×256 |
| station_3 | station | 2.60 × 0.50 | 1024×256 |
| station_4 | station | 2.60 × 0.50 | 1024×256 |
| submission | panel | 1.80 × 1.40 | 512×512 |
| swatch_a | swatch | 0.40 × 0.30 | 256×256 |
| swatch_b | swatch | 0.40 × 0.30 | 256×256 |
| swatch_c | swatch | 0.40 × 0.30 | 256×256 |
| team_review | door | 2.40 × 0.40 | 1024×256 |
| welcome | panel | 2.40 × 1.50 | 1024×512 |
| whiteboard | whiteboard | 2.90 × 1.40 | 1024×512 |

## 9. Interaction anchors

| Anchor | Target | Room | Position (m) | Facing | Intended interaction |
|---|---|---|---|---|---|
| INT_D01_Main_Entrance | D01 | Exterior/Lecture | (5.00, -0.47, 1.20) | S | Door open/close trigger for sliding panel D01 (slide +2.2 m X) |
| INT_D02_Laboratory_Entrance | D02 | Lecture/Lab | (9.40, 8.00, 1.20) | W | Door open/close trigger for sliding panel D02 (slide +2.2 m Y) |
| INT_D03_Emergency_Exit | D03 | Lab | (21.00, 0.72, 1.20) | N | Door open/close trigger for sliding panel D03 (slide -2.2 m X); exit route |
| INT_L01_Media_Board | L01_Media_Board_Screen | Lecture | (5.00, 14.18, 2.35) | S | Main instructional media surface (16:9, 4.80 x 2.70 m) |
| INT_S01_Garment_A | S1A | Lab | (12.40, 13.60, 1.38) | S | Garment A view / reveal (G02 placeholder) |
| INT_S01_Garment_B | S1B | Lab | (14.45, 13.60, 1.38) | S | Garment B view / reveal (G03 placeholder) |
| INT_S01_Feedback | S1-CTRL | Lab | (12.50, 14.85, 1.02) | S | Feedback control placeholder |
| INT_S02_Material_A | S2-CTRL-A | Lab | (18.95, 13.22, 1.02) | S | Material A selection control (data pending SME) |
| INT_S02_Material_B | S2-CTRL-B | Lab | (20.00, 13.22, 1.02) | S | Material B selection control (data pending SME) |
| INT_S02_Material_C | S2-CTRL-C | Lab | (21.05, 13.22, 1.02) | S | Material C selection control (data pending SME) |
| INT_S03_Construction_Detail | S3P | Lab | (12.60, 0.33, 1.65) | N | Enlarged construction detail images (seams, closures, pockets, hems) |
| INT_S03_Feedback | S3-CTRL | Lab | (14.60, 3.85, 1.02) | N | Feedback control placeholder |
| INT_S04_Assessment | S4-CTRL | Lab | (19.45, 4.05, 1.02) | N | Independent assessment entry; withholds expert answers until submission |
| INT_B02_Collaboration_Whiteboard | B02 | Lab | (23.68, 8.00, 1.65) | W | Collaborative whiteboard (five headings) |
| INT_B03_Submission | B03 | Lab | (23.68, 4.80, 1.65) | W | Assessment submission board |

Anchors are placement metadata only (runtime NOT TESTED); platform notes are in `docs/interaction_anchor_manifest.json`.

## 10. Lighting

- Deployable geometry: 37 light-fixture meshes (`VAIC_26_Light_Fixtures`): linear ceiling fixtures with an emissive diffuser underside, garment accent spots, instructor spots and the collaboration pendant.
- Render-only: 37 Blender lights in `VAIC_Render_Lights` under the presentation collection; they are excluded from every export.

## 11. Navigation

- Furniture-aware grid: 92,056 cells at 0.1 m, 73,547 reachable from the exterior spawn with a 0.6 m avatar probed at 0.25/0.6/1.0/1.6 m; 938 step-edge cells (>0.05 m) treated as barriers. Analysis 2.9 s.
- `NAV-MESH`: 549 triangles on a 0.2 m lattice, one connected component, plain material; hidden in renders. Primary routes target 2.0 m, secondary 1.5 m.

| Route | Status | Detail |
|---|---|---|
| Spawn → Main entrance (D01 threshold) | PASS | Reachable; path 8.6 m; narrowest point on the widest route 2.30 m (primary target 2.0 m) |
| Spawn → Lecture studio seating (cross aisle) | PASS | Reachable; path 16.4 m; narrowest point on the widest route 2.00 m (primary target 2.0 m) |
| Spawn → Instructor demonstration area (behind podium) | PASS | Reachable; path 22.3 m; narrowest point on the widest route 1.57 m (secondary target 1.5 m) |
| Spawn → Main media board (front of screen) | PASS | Reachable; path 22.5 m; narrowest point on the widest route 1.58 m (secondary target 1.5 m) |
| Spawn → Laboratory entrance (D02 threshold) | PASS | Reachable; path 19.1 m; narrowest point on the widest route 2.00 m (primary target 2.0 m) |
| Spawn → Station 1 - Fit Analysis | PASS | Reachable; path 24.2 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| Spawn → Station 2 - Material Innovation | PASS | Reachable; path 30.3 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| Spawn → Station 3 - Construction Quality | PASS | Reachable; path 22.8 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| Spawn → Station 4 - Design Decision | PASS | Reachable; path 25.4 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| Spawn → Collaboration area | PASS | Reachable; path 26.7 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| Spawn → Submission board (B03) | PASS | Reachable; path 23.1 m; narrowest point on the widest route 2.00 m (secondary target 1.5 m) |
| Spawn → Emergency exit (D03 threshold) | PASS | Reachable; path 17.8 m; narrowest point on the widest route 2.30 m (primary target 2.0 m) |
| Spawn → Exterior exit ramp foot | PASS | Reachable; path 13.3 m; narrowest point on the widest route ≥2.4 m (primary target 2.0 m) |
| Primary route main_entrance → lab_entrance | PASS | Path 10.5 m; narrowest point 2.00 m (primary target 2.0 m) |
| Primary route lab_entrance → emergency_exit | PASS | Path 13.9 m; narrowest point 2.00 m (primary target 2.0 m) |
| Primary route emergency_exit → exit_ramp | PASS | Path 4.8 m; narrowest point 2.00 m (primary target 2.0 m) |

## 12. Performance

- PASS: Static environment triangle count – 21,996 triangles rendered (3,356 shell + 18,640 interior) across 184 objects; 9,092 triangles in 109 unique meshes (linked duplicates)
- PASS: Texture sizes – 33 generated textures, power-of-two, ≤1024 px (≤2048 only for the media board, whiteboard, exterior identity and material comparison for readability); 10.49 MP total ≈ 40.0 MiB RGBA in memory
- PASS: Materials per object (OpenSim ≤ 8 faces) – Maximum 4 material slots per object

## 13. Renders

Blender EEVEE presentation renders of the furnished model – **not** FrameVR or OpenSim screenshots.

| File | Camera | Resolution |
|---|---|---|
| `renders/phase2/01_Exterior_Front.png` | P2_01_Exterior_Front | 1920×1080 |
| `renders/phase2/02_Exterior_Aerial.png` | P2_02_Exterior_Aerial | 1920×1080 |
| `renders/phase2/03_Exterior_North.png` | P2_03_Exterior_North | 1920×1080 |
| `renders/phase2/04_Furnished_Floor_Plan.png` | P2_04_Furnished_Floor_Plan | 2048×1536 |
| `renders/phase2/05_Furnished_Architectural_Cutaway.png` | P2_05_Furnished_Cutaway | 1920×1080 |
| `renders/phase2/06_Lecture_Studio_Front.png` | P2_06_Lecture_Studio_Front | 1920×1080 |
| `renders/phase2/07_Lecture_Studio_Rear.png` | P2_07_Lecture_Studio_Rear | 1920×1080 |
| `renders/phase2/08_Laboratory_Overview.png` | P2_08_Laboratory_Overview | 1920×1080 |
| `renders/phase2/09_Fit_Analysis_Station.png` | P2_09_Fit_Analysis_Station | 1920×1080 |
| `renders/phase2/10_Material_Innovation_Station.png` | P2_10_Material_Innovation_Station | 1920×1080 |
| `renders/phase2/11_Construction_Quality_Station.png` | P2_11_Construction_Quality_Station | 1920×1080 |
| `renders/phase2/12_Design_Decision_Station.png` | P2_12_Design_Decision_Station | 1920×1080 |
| `renders/phase2/13_Collaboration_Area.png` | P2_13_Collaboration_Area | 1920×1080 |

## 14. Commands

```bash
./build.sh --furnished            # build, export, validate, negative tests, render (full Phase 2 run)
./build.sh --furnished-build      # models/VAIC_Furnished.blend + docs manifests
./build.sh --export               # FrameVR/OpenSim pilot exports + reimport verification
./build.sh --furnished-validate   # docs/phase2_validation_report.md
./build.sh --negative-tests       # Phase 1 + Phase 2 injected-defect tests
./build.sh --furnished-render [--preview] [--only 06_Lecture_Studio_Front.png]
./build.sh --verify-phase1        # Phase 1 fingerprint dry run (writes nothing)
python3 scripts/phase2_report.py  # regenerate this report
```

## 15. Limitations and open items

- FrameVR and OpenSim runtime behavior, collision, navmesh use and appearance are NOT TESTED (no uploads attempted).
- Circulation and clearances are verified with a geometric avatar probe in Blender, not a platform character controller.
- Furniture, mannequins and fixtures are original low-poly placeholders generated by script; no external assets were imported.
- Display content is placeholder typography; instructional text, assessments and garment content need SME/instructional review.
- Garments G01–G06 are unvalidated placeholders; no fabric performance data, defects or expert feedback are represented.
- The media board partially screens W01/W02 (WARNING); moving the board or the windows is a design decision.
- Ramp slope (1:15) and clearances are reported for the concept model; this is not a building-code review.

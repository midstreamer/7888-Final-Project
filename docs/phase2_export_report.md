# VAIC Phase 2 – Preliminary Export Report

Source: `models/VAIC_Furnished.blend` (sha256 `8bb028d0451d269e…`), Blender 4.5.17 LTS. Exports took 12.2 s.

Nothing was uploaded. **FrameVR and OpenSim runtime behavior, collision and navigation are NOT TESTED.** The checks below verify the exported files by reimporting them into Blender.

## Files

| File | Platform | Purpose / module | Objects | Triangles | Size |
|---|---|---|---|---|---|
| `exports/framevr/pilot/VAIC_Shell_Pilot.glb` | FrameVR | FrameVR pilot: refined shell + temporary site apron; doors are separate files | 48 | 3,274 | 0.18 MB |
| `exports/framevr/pilot/VAIC_Shell_Pilot__nm.glb` | FrameVR | FrameVR custom navmesh for the shell pilot (doors open) | 1 | 159 | 0.01 MB |
| `exports/framevr/pilot/VAIC_Door_D01.glb` | FrameVR | Sliding door D01 panel, closed position, spawn-origin frame | 1 | 28 | 0.00 MB |
| `exports/framevr/pilot/VAIC_Door_D02.glb` | FrameVR | Sliding door D02 panel, closed position, spawn-origin frame | 1 | 28 | 0.00 MB |
| `exports/framevr/pilot/VAIC_Door_D03.glb` | FrameVR | Sliding door D03 panel, closed position, spawn-origin frame | 1 | 28 | 0.00 MB |
| `exports/framevr/pilot/VAIC_Furnished_Preview.glb` | FrameVR | Furnished preview (shell + interior + anchors) for size/budget review; doors are separate files | 203 | 21,914 | 9.11 MB |
| `exports/framevr/pilot/VAIC_Furnished_Preview__nm.glb` | FrameVR | Furniture-aware navmesh for the furnished preview | 1 | 549 | 0.02 MB |
| `exports/opensim/pilot/VAIC_Walls.dae` | OpenSim | Walls | 29 | 1,364 | 0.11 MB |
| `exports/opensim/pilot/VAIC_Walls_physics.dae` | OpenSim | Walls physics | 25 | 340 | 0.05 MB |
| `exports/opensim/pilot/VAIC_Floors.dae` | OpenSim | Floors | 2 | 24 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Floors_physics.dae` | OpenSim | Floors physics | 2 | 24 | 0.00 MB |
| `exports/opensim/pilot/VAIC_Roof.dae` | OpenSim | Roof | 1 | 12 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Roof_physics.dae` | OpenSim | Roof physics | 1 | 12 | 0.00 MB |
| `exports/opensim/pilot/VAIC_Windows.dae` | OpenSim | Windows | 8 | 1,664 | 0.10 MB |
| `exports/opensim/pilot/VAIC_Windows_physics.dae` | OpenSim | Windows physics | 4 | 552 | 0.03 MB |
| `exports/opensim/pilot/VAIC_Door_Frames.dae` | OpenSim | Door_Frames | 3 | 168 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Door_Frames_physics.dae` | OpenSim | Door_Frames physics | 3 | 216 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Site.dae` | OpenSim | Site | 4 | 40 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Site_physics.dae` | OpenSim | Site physics | 4 | 40 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Door_D01.dae` | OpenSim | Door_D01 | 1 | 28 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Door_D01_physics.dae` | OpenSim | Door_D01 physics | 1 | 12 | 0.00 MB |
| `exports/opensim/pilot/VAIC_Door_D02.dae` | OpenSim | Door_D02 | 1 | 28 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Door_D02_physics.dae` | OpenSim | Door_D02 physics | 1 | 12 | 0.00 MB |
| `exports/opensim/pilot/VAIC_Door_D03.dae` | OpenSim | Door_D03 | 1 | 28 | 0.01 MB |
| `exports/opensim/pilot/VAIC_Door_D03_physics.dae` | OpenSim | Door_D03 physics | 1 | 12 | 0.00 MB |

## FrameVR conventions

- Origin: spawn point (8.0, -8.0, -0.20) Blender world -> GLB origin; offset applied (-8.0, 8.0, 0.2) m.
- Axes: glTF Y-up, right-handed; Blender +Y north -> glTF -Z.
- Shell navmesh: 159 triangles on a 0.2 m lattice (largest connected region only), file `VAIC_Shell_Pilot__nm.glb`.
- Upload order (when authorized): the pilot GLB as the environment, then the `__nm` GLB as the custom navmesh, then the three door GLBs at the origin (they are pre-positioned).

## OpenSim conventions

- Units meters, axes Z-up (Blender world coordinates preserved).
- Upload each .dae as one linkset; rez its root at region_origin + rez_position_region_offset (module bounding-box center in Blender world meters).

| Module | Visual objects | Physics objects | Convex hulls | Phantom | Rez offset (m) |
|---|---|---|---|---|---|
| Walls | 29 | 25 | 31 | ACC-GOLD-S, ACC-GOLD-N, ACC-GOLD-W, ACC-GOLD-E | (12.0, 8.0, 2.25) |
| Floors | 2 | 2 | 2 | – | (12.0, 8.0, -0.1) |
| Roof | 1 | 1 | 1 | – | (12.0, 8.0, 4.6) |
| Windows | 8 | 4 | 6 | W01, W02, W03, W04 | (11.35, 15.875, 2.8) |
| Door_Frames | 3 | 3 | 18 | – | (13.0, 4.525, 1.54) |
| Site | 4 | 4 | 4 | – | (12.875, -3.0, -0.1) |
| Door_D01 | 1 | 1 | 1 | – | (5.0, 0.125, 1.5) |
| Door_D02 | 1 | 1 | 1 | – | (10.0, 8.0, 1.5) |
| Door_D03 | 1 | 1 | 1 | – | (21.0, 0.125, 1.5) |

Physics recommendation: use the `_physics.dae` files (convex hulls, doorways open) as the physics model, set glazing to phantom or a single thin box, and keep door panels as their own linksets so a script can slide them.

## Verification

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

## Limitations

| Platform | Limitation |
|---|---|
| FrameVR | Doors are separate static GLBs in the closed position; FrameVR has no sliding-door behavior in the file. Opening/closing requires platform-side scripting or leaving the panels out (NOT TESTED). |
| FrameVR | The pilot GLB is shell-only per the brief; the furnished preview GLB is provided for size and budget review only and has not been loaded in Frame. |
| FrameVR | Interaction anchors and garment placeholders export as empty glTF nodes with custom properties (extras). Frame does not consume them automatically; assets must be placed manually at those positions (see docs/interaction_anchor_manifest.json). |
| FrameVR | The navmesh is generated from a 0.1 m geometric avatar probe (0.6 m avatar, doors open) and decimated to a 0.2 m lattice; Frame's avatar collision and navmesh handling are NOT TESTED. |
| FrameVR | Emissive display materials and EEVEE lighting do not transfer; Frame applies its own lighting. Glass uses glTF alpha blending, which may sort differently in Frame. |
| FrameVR | The 48 x 42 m site apron replaces the 160 m presentation ground to keep the space compact. |
| OpenSim | COLLADA carries Phong diffuse colors and diffuse textures only; roughness, metalness, emission and alpha settings must be re-set in-world. |
| OpenSim | Physics files contain one convex hull per loose part. The uploader scales the physics model to the visual bounding box, which matches by construction. Glazing and accents are left phantom. |
| OpenSim | Upload cost, land impact and the viewer's own physics decomposition are NOT TESTED. |
| OpenSim | Sliding doors need an LSL script (llSetPos along the slide axis by the documented travel); none is provided. |
| Both | Reimport into Blender verifies the files themselves (dimensions, orientation, geometry, material names). It does not demonstrate platform compatibility, which stays NOT TESTED. |

## Platform status

| Item | Status |
|---|---|
| FrameVR upload, rendering, navmesh, collision | NOT TESTED |
| OpenSim upload, physics, land impact | NOT TESTED |
